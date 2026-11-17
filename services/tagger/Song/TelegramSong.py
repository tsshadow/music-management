from services.common.config_store import ConfigStore as Settings
from services.tagger.Song.SoundcloudSong import SoundcloudSong

s = Settings()


class TelegramSong(SoundcloudSong):
    """A song downloaded from Telegram: tagged like a SoundCloud download, with Telegram as its publisher."""

    def __init__(self, path, extra_info=None):
        super().__init__(path, extra_info)
        self._publisher = 'Telegram'
