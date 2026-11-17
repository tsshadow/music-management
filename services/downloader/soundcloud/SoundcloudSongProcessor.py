import json
import logging
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from yt_dlp.postprocessor import PostProcessor

from services.common.Helpers.NotificationService import notification_service
from services.tagger.announce import announce
from services.tagger.constants import SongTypeEnum
from services.tagger.Song.ReleaseDate import completed_date
from services.tagger.soundcloud_date_repair import read_date
from services.tagger.tagger import Tagger

from .SoundcloudArchive import SoundcloudArchive

#: Its own logger, so the alerts brake (one push per logger per five minutes) and the nightly
#: prod check's fingerprint both treat every occurrence as the one cause it is.
date_logger = logging.getLogger('downloader.soundcloud.date')


def warn_if_date_was_cut(path: str, info: dict, read=read_date) -> bool:
    """Warn when a download arrived with only the year although its upload date is full.

    That is bug report 088 coming back: something in the post-processor chain rewrote the
    file and dropped month and day. The tagger still completes the date from the info dict,
    so nothing visible breaks -- which is exactly why it has to be said out loud. A WARNING
    reaches the event log and the alerts topic, and the nightly prod check reports it.
    """
    upload_date = info.get('upload_date')
    if not upload_date:
        return False
    if completed_date(read(path), upload_date):
        date_logger.warning(
            'SoundCloud download arrived with a year-only date although upload_date is %s '
            '(bug report 088 regression): %s',
            upload_date,
            path,
        )
        return True
    return False


class SoundcloudSongProcessor(PostProcessor):
    """
    A yt-dlp postprocessor for SoundCloud downloads.

    After a track is downloaded, this postprocessor:
    - Fetches enriched metadata using yt-dlp's --dump-single-json.
    - Checks if the track already exists in the downloads_soundcloud_archive table.
    - If not present, inserts metadata into the database.
    - Finally, passes the file to SoundcloudSong for tagging and processing.

    This class ensures that all SoundCloud downloads are archived in the database
    and enriched with metadata for later tagging or analysis.

    `ydl_opts` are the options the download itself ran with. The enrichment is a
    second request for a track this process has just fetched, so it has to present
    the same session; see `_credential_args`.
    """

    def __init__(self, ydl_opts: dict | None = None, downloader=None):
        super().__init__(downloader)
        self._ydl_opts = ydl_opts or {}

    def run(self, info):
        """Archive and tag the downloaded file, then announce it; yt-dlp gets `([], info)` back.

        The track metadata comes from a second, enriched lookup of the URL. Without it the
        file is still tagged from the download-time data, but not archived.
        """
        path = info.get('filepath') or info.get('_filename')
        url = info.get('webpage_url')
        if not path or not url:
            logging.warning('Postprocessor: no path or URL found in info dict')
            return ([], info)
        logging.info(f'Postprocessing downloaded file: {path}')
        enriched_info = self._fetch_enriched_info(url)
        if not enriched_info:
            song = Tagger.parse_song(Path(path), SongTypeEnum.SOUNDCLOUD)
            if song:
                announce(path)
                notification_service.notify(str(song), title='SoundCloud Download Complete')
            return ([], info)
        info.update(enriched_info)
        account_name = self._extract_account_name_from_url(enriched_info.get('uploader_url'))
        account_id = enriched_info.get('channel_id') or enriched_info.get('uploader_id')
        video_id = enriched_info.get('id')
        if SoundcloudArchive.exists(account_id, video_id):
            logging.info(f'Track already in downloads_soundcloud_archive: {account_name}/{video_id} — skipping.')
        else:
            SoundcloudArchive.insert(
                {
                    'account_name': account_name,
                    'account_id': account_id,
                    'video_id': video_id,
                    'path': path,
                    'url': enriched_info.get('original_url'),
                    'title': enriched_info.get('title'),
                },
                # The enriched dict, not the download-time one: `--dump-single-json`
                # is what carries the genre, the tags and the description, and none
                # of those reach a tag. Kept so a later question can be answered
                # without a second request to a service that answers a burst with 403.
                raw_info=enriched_info,
            )
        warn_if_date_was_cut(path, enriched_info)
        song = Tagger.parse_song(Path(path), SongTypeEnum.SOUNDCLOUD, extra_info=enriched_info)
        if song:
            # Bookkeeping, LMS and the scanner -- the file is tagged, now make it exist
            # for everyone else without waiting for the walk.
            announce(path)
            notification_service.notify(str(song), title='SoundCloud Download Complete')
        return ([], info)

    @staticmethod
    def _extract_account_name_from_url(uploader_url: str) -> str | None:
        try:
            path = urlparse(uploader_url).path
            return path.strip('/').split('/')[0] or None
        except Exception as e:
            logging.warning(f"Failed to parse uploader_url '{uploader_url}': {e}")
            return None

    @staticmethod
    def _credential_args(ydl_opts: dict) -> list[str]:
        """The session the download presented, as `yt-dlp` command-line flags.

        The download runs through `YoutubeDL` with the logged-in Firefox cookies and
        the user agent that matches them (`soundcloud.py`, `_apply_config`), because
        SoundCloud only resolves a private or follower-only track for the session that
        may see it. The enrichment below asks for the very same track, so leaving the
        cookies out makes SoundCloud answer 401 for exactly the tracks this downloader
        exists to fetch -- and only for those, which is why it reads as an occasional
        upstream hiccup rather than a missing header.

        `cookies` is read next to `cookiefile` on purpose: the config writes the former
        and yt-dlp's Python API names it the latter, so the flag is produced whichever
        of the two a caller set.
        """
        args: list[str] = []
        from_browser = ydl_opts.get('cookiesfrombrowser')
        cookie_file = ydl_opts.get('cookiefile') or ydl_opts.get('cookies')
        if from_browser:
            browser = from_browser[0]
            profile = from_browser[1] if len(from_browser) > 1 else None
            args += ['--cookies-from-browser', f'{browser}:{profile}' if profile else str(browser)]
        elif cookie_file:
            args += ['--cookies', str(cookie_file)]
        user_agent = (ydl_opts.get('http_headers') or {}).get('User-Agent')
        if user_agent:
            args += ['--user-agent', user_agent]
        return args

    def _fetch_enriched_info(self, url: str):
        """
        Fetch full metadata from a SoundCloud URL using yt-dlp's --dump-single-json.

        This typically includes fields like:
        - uploader_id
        - title
        - original_url
        - id
        - description
        - tags

        Returns:
            dict: Enriched metadata, or None if the fetch failed.
        """
        command = ['yt-dlp', '--dump-single-json', '--no-playlist', *self._credential_args(self._ydl_opts), url]
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            logging.error(f'Failed to enrich metadata for {url}: {e.stderr}')
        except Exception as e:
            logging.error(f'Unexpected error enriching metadata for {url}: {e}', exc_info=True)
        return None
