# Release Notes - Music Management Suite

This project is now modularized. Detailed release notes for each module can be found in their respective directories:

- [Scanner Module](services/scanner/RELEASE_NOTES.md)
- [Tagger Module](services/tagger/RELEASE_NOTES.md)
- [Downloader Module](services/downloader/RELEASE_NOTES.md)
- [Importer Module](services/importer/RELEASE_NOTES.md)
- [Music Manager](services/music_manager/RELEASE_NOTES.md)
- [ML Analyzer](services/ml-analyzer/RELEASE_NOTES.md)

## Unreleased

## Global Version 0.108.1 (2026-12-07)

- **The full-screen player lost its versions and queue buttons in the bottom right.** A tap on the
  title now opens the song page with every version (a track without one opens the details sheet,
  like ⋮). The queue is one scroll down: "Hierna" lists five songs instead of three, has "Alles
  tonen" for the whole queue, and stays on the queue's last song with a line saying so.

## Global Version 0.108.0 (2026-12-07)

- **Daily mixes on hardness can be narrowed to genres, artists and labels.** The mix editor has
  a "Geavanceerd" section with a slider for how much of the mix is recent (by release date).
  Your current mixes stay as they are.

## Global Version 0.107.1 (2026-12-06)

- **Car mode is gone; Now Playing has a microphone.** Connecting the phone to the car no longer
  opens a separate screen. The normal app stays, with album and year. Tap the microphone on Now
  Playing to ask for music by voice. Listens in the car still count as car listens.

## Global Version 0.107.0 (2026-12-05)

- A genre that is not approved has an Approve button on its own page, so you no longer have to
  look it up under Management → Genre curation.

- **Help per page.** The `?` button in the top bar, F1 or `?` opens help for the page you are on.
  Beheer > Labels, Genre curatie and Bronnen have their own article.

## Global Version 0.106.0 (2026-12-02)

- Jam guests can now browse the newest songs, filter on genre and label, and search on artist and
  title together.

- A song that a jam guest adds now plays on the host, with its cover.

## Global Version 0.105.0 (2026-12-02)

- **Jam.** Start a jam from the player and let others add songs with a code or a QR code, without
  an account. It replaces the sync button.

- Albums and Artiesten can show a list instead of the cards. Use the toggle at the top right; each
  page remembers its own choice. Click a heading to sort.

- The column settings of a song list are now the gear above the table, top right.

- **Wrapped has five new cards:** Time Machine, Listening Age (with a guess first), Sound Status,
  Listening Place and an artist card for your top artist.

## Global Version 0.104.0 (2026-12-02)

- Filter the artists by genre and label, and see in the sets view only the artists with a set.
- Each artist shows how many tracks and releases it has, and a tag when it is not yet approved.

- **The MuMa logo at the top of the sidebar always goes to Home,** also from Beheer and
  Instellingen, so the separate "Terug" button there is gone.

- **Beheer > Downloaders is now Beheer > Bronnen**: one page per source with accounts, completeness,
  links, timing and a "Nu checken" button that starts a download of one account right away.
- **Telegram channels are managed in the interface**, and SoundCloud accounts can be paused.

- Song lists in the web player: sort by clicking a column heading, drag a column wider, and choose
  your columns with the gear at the right of the header.

- A playlist no longer turns public or private by itself when you edit it.
- A stream you stop no longer leaves an open file or transcoder on the server.
- Smaller fixes from LMS itself: the scanner, zip downloads, starred artists per music folder and
  album lists sorted by sort name.

## Global Version 0.103.0 (2026-11-26)

- Export to Spotify: a playlist, a dynamic playlist or a song list such as a festival lineup with
  its filters becomes a playlist in your own Spotify account. Connect Spotify once (account
  settings), choose private or public per export, and look at the match report before MuMa writes
  the playlist: matched, other version, to check, not found. A repeat of the same list refills the
  same Spotify playlist. Each match is remembered for every user, so a repeat costs no searches.
  The server needs `spotify_client_id` and `spotify_redirect_uri` set (Beheer > Config), and the
  redirect address registered in the Spotify app.

## Global Version 0.102.6 (2026-11-26)

- **A festival lineup includes the collaborations of the artists on it.** A track showed on a
  lineup only when its whole artist credit was a line in the lineup file, so "Heatwaves" by
  Invaderz, Cardination and MC Pez was missing from a lineup that lists Invaderz. A track now shows
  when one of its own artists is on the lineup (a remixer does not count), and a line that names a
  whole credit still works. "Controleren" on Beheer > Lineups counts those artists as matched too.
  See docs/designs/lineup-per-artist/.

## Global Version 0.102.5 (2026-11-26)

- The web sidebar has three items: Home, Nummers (or Sets) and Bibliotheek. Bibliotheek opens a
  page with one tile per page, the same grid the phone shows under Bladeren. Playlists,
  favorites, history, the daily mixes, memories, listening statistics, Wrapped and the browse
  pages moved there from the sidebar, and Bibliotheek stays lit on each of them. Every page keeps
  its address.

## Global Version 0.102.4 (2026-11-25)

- The list of genres you can give an artist or a label is in alphabetical order.

- Listens from the old LMS history import are no longer counted twice, and 2026-07-23 is no
  longer a very busy day in Wrapped, once the repair tool has run.

- Wrapped shows your subgenre, such as Uptempo Hardcore, where it used to say Hardcore.

## Global Version 0.102.3 (2026-11-19)

- Schermen hebben duidelijkere namen: Offline (je telefoon), Bronnen en Radiokanalen (Beheer),
  slimme afspeellijst (was snelkoppeling).
- Instellingen: Account (wachtwoord, externe apps, je ListenBrainz-import), Weergave, Dit apparaat,
  Over en hulp.
- Beheer heeft een badge en een amberkleurige lijn bovenin.

## Global Version 0.102.2 (2026-11-19)

On the phone, Bladeren has a "Dagelijkse mixen" tile that opens the page where you add and edit your mixes, instead of the edit controls on Bladeren itself.

## Global Version 0.102.1 (2026-11-18)

- **Op de computer vind je je dagelijkse mixen nu in de zijbalk en via "Alles tonen" op Home.**

## Global Version 0.102.0 (2026-11-18)

- **Stel je eigen dagelijkse mixen samen.** Onder Bladeren pas je elke mix aan met het potlood
  (naam, hardheid, lengte, verhouding nieuw/oud) en voeg je met "+" een nieuwe toe, tot 10 stuks.

## Global Version 0.101.0 (2026-11-17)

- One device with a wrong password no longer locks out every other device that logs in through the same proxy.

- **Beatport downloads get their real release date.** The tagger now reads the release date
  Beatport writes into the file, instead of falling back to the day the release arrived.

- The BPM analyzer can again apply its newest tempo rules to tracks it measured earlier.

- **A rejected artist name stayed in new downloads after a database outage.** The downloader now
  reloads the list of rejected names every minute.
- **Two names that corrected each other no longer swap on every retag.**

- The music mirror can run on a Synology NAS, with a DSM snapshot after each good run.

- The music mirror on the Synology no longer warns about disk space every night.

- Deleting an account also deletes its stored Wrapped pages.

- A weekly test run looks for gaps in the tests of the shared backend code.

- The CI pipeline starts the unit tests earlier and checks only the changed C++ files on a merge request.

- The CI test jobs are faster.

- The lint check now makes sure every function and class in the backend says what it is for.

- **The release script now updates the app's in-app changelog too.** `scripts/release/assemble_changelog.py` wrote the new section into `services/muma-mobile/CHANGELOG.md` but left the copy in `app/src/main/assets/` behind, so `release:version-check` failed until it was copied by hand. The copy now gets the same text.

- Admins can switch on a demo mode that hides the names and covers of the library, for screenshots.

- Imported listens no longer pile up at 03:00 in Wrapped once the repair tool has run.

- **"Recent uitgebracht" puts new releases at the top, also when they only carry a year.** Such a
  release now sorts on the day it arrived in the library instead of below everything from that
  year.

## Global Version 0.100.0 (2026-11-14)

- **Nine old API routes that nothing called are deleted.** Scripts or sensors outside this repository
  that still call one get a 404. The changelog names the routes and their replacements.

- **Soundcloud and YouTube tempos use the uploader as a hint.** When a track's own genre, label or
  artist says nothing, the tempo of the other uploads in the same channel now decides between half
  and double tempo. Most tempos that were marked unsettled are now settled.

- **Fast tracks without genre are no longer halved on a guess.** A Soundcloud or YouTube track
  measured above 205 BPM keeps its tempo unless its genre, label, artist or folder says it is
  slower. Such a tempo is shown, but not marked reliable and not written into the file.

- **The car's rating button shows the rating a track has when the web player queued it.**

- **Miniplayer op de PC.** In Chrome en Edge opent een knop naast de wachtrij een klein venster
  dat boven je andere vensters blijft, met de hoes, afspelen, vorige, volgende en de sterren.

- Old tracks without a file from the weekly release packs can now be cleaned up, with their
  listens and ratings moved to the track that has the file.

- Tracks from a weekly release pack no longer stay behind without a file after the import, and
  their listens and ratings move with them.

- **Zwevende speler** in de Android-app: MuMa als klein venster boven andere apps.

- **The backup check works from the LAN again.** `/health/backup` on the player's address now gives
  the age of the newest database backup.

- **Playlists deleted or given away in the player now follow in music-manager within an hour.**

- **A new account with the name of a deleted one now starts empty in the player too.**

- **Alleen-lezen-toegang tot de servers voor een agent.** Een agent kan op een server kijken
  (mappen, logs, schijfruimte, back-ups) zonder iets te kunnen veranderen. Teun installeert het per
  server met een script; tot dan verandert er niets.

- **The music library can now have a nightly copy on a second NAS.** Deleted files stay on the copy,
  and snapshots keep older versions. `/health/music-mirror` tells a monitor whether last night
  worked. A person must install it on both NAS machines first.

- **nginx trusts the client address only from the proxy you name.** Behind a reverse proxy on the
  LAN, set `NGINX_TRUSTED_PROXY` in the player stack's env to that proxy's address before you
  deploy, or all logins share one rate limit.

- **A star changed quickly after another one no longer gets lost on its way to the library.**

- **Remixers are now credited in the library**, so Wrapped can show your top remixer.

- **Grote speler in split screen** in de Android-app, naast Google Maps.

- **A new account with the name of a deleted one now starts empty.** The old ratings and listens
  stay in the totals under `deleted-<id>`.

- **MuMa Wrapped: the server side.** Your year in music, and the whole library's, as a set of cards.
  The page itself follows in the web player.

- **MuMa Wrapped in the web player.** Your year in music, and the library's, as a stack of cards
  you can share as an image. From 1 December a tile on the home screen opens it.

## Global Version 0.99.0 (2026-11-11)

- The README and the contributing and security guides are correct for someone who finds the project on GitHub. Security reports go through GitHub's private vulnerability reporting.

- The download page of the app shows the release notes of each version again.

- **Before you deploy, point Uptime Kuma at `https://<domain>/health`, and move any other direct user of port 8000 to the nginx route.** The music-manager API now answers on the server itself only. Browsers and the app reach it through nginx as before.
- The login rate limit no longer believes a client address that a host on the home network sends with its request.
- The health check is reachable through the website at `/health`. Without a key it says only whether the service is healthy.

- Artist pages show the channels linked to the artist, and the label edit page lets a curator unlink
  a channel.

- Release checks are stricter: a release stops when a player key is missing, and two releases can no longer publish images at the same time.

- The default playlists are no longer added again each time you ask for them, and a playlist with an invalid definition is refused instead of failing later.

- In the app you choose your server on the first start, and you can change it later.

- With a GetSongBPM key in the configuration, mainstream tracks get the right octave of their tempo (128 instead of 64) from getsongbpm.com, credited in the track details.

- A rating you set while the server was restarting is no longer lost: it waits on the server and
  arrives once the restart is done.

- Only admins can reload a track's tags from the player.
- An archive that expands too far is stopped before it fills the disk.

- **The Android build-config check passed its refusal cases when Gradle never started.** Any
  non-zero exit counted as the expected refusal, so a docker error or a broken wrapper also looked
  green. Each refusal case now needs the message Gradle prints for it (#196).

- **SECURITY.md said LMS's `/muma` proxy never sends MuMa the system key; three routes do.** The
  generic `/api/` proxy forwards the caller's own key, but per-user settings, an artist image and a
  track refresh go out with the system key once LMS checked the caller. The text now says so, and
  the proxy's verb mapping and the `/users/sync` rule have their own GTest cases (#228).

- **The frontend's lint tooling pulled in a minimatch with a denial-of-service advisory
  (GHSA-g3hv-75wg-m249).** eslint and typescript-eslint still ask for minimatch 10; an npm
  override pins 11.0.5, which eslint runs on unchanged, and `security:dependency-audit` is green
  again. deepmerge (GHSA-gcqx-w48m-w2h4, low, no fixed release, dev only through
  vite-plugin-svelte) stays below the audit level (#212).

- The release pipeline builds and publishes only: the deploy scripts and the production settings live with the installation that deploys.

- Changing a track's tags no longer loses its BPM, measured or set by hand.

- Only curators can start tagging and scanning runs. A path outside the library is refused.

- A server that could not create its database tables at start-up now reports an error and shows as unhealthy, instead of starting as if all was well.

- **A copied `.env.example` now renders the compose file without an unset variable.** The workers'
  `AUTH_SERVICE_URL` was the last one missing; a new host got workers that could not announce a
  tagged file. `docs/self-hosting.md` also says which folder names under the music root the tagger
  walks: a download written elsewhere is never tagged (#210).

## Global Version 0.98.0 (2026-11-07)

- The back-merge of master into develop after a release is now a merge commit made with git under the neutral release identity. Before, GitLab wrote it as the bot of the token, whose address names the private GitLab host, and `public:history` failed on develop (bug report 157).

- A versioned commit-msg hook refuses a commit whose author, committer or message has personal data. It runs the checks of `public:history` before the commit exists.

- The repository no longer holds the addresses of the radio stations. A new installation starts with no stations, and a curator adds them in Beheer > Radio. An installation that already has stations keeps them.

## Global Version 0.97.1 (2026-11-07)

- A track that you pick while a station or MuMa Radio plays now ends the radio and plays. Before, the station kept playing and the track did not start (bug report 156).

## Global Version 0.97.0 (2026-11-07)

- **Radio has 67 stations, with logos, favorites and recent stations.** Mark a station with the star to
  keep it at the top, also in the car.

- **A station no longer flashes an error when it starts, pause works, and the disc button is gone.**

## Global Version 0.96.1 (2026-11-07)

- Radio is now a page in the sidebar and under Browse, with the live stations and MuMa Radio in one list that scrolls. The radio button in the player is gone; a stop button shows only while radio plays.

## Global Version 0.96.0 (2026-11-06)

- Release tags (`release-vX.Y.Z`, `muma-mobile-vX.Y.Z`) are made with `git tag -a` as `ci-release-tagging <ci-release-tagging@users.noreply.example.com>` and pushed with the project token. Through the GitLab API the tagger was always the project bot, whose address names the private GitLab host (issue #207).

- CI checks commit and tag metadata for personal data. `public:history` runs the public patterns, a banned-word digest list and an identity allowlist over the author, committer and message of every commit and the tagger of every tag: the commits of a merge request as a hard gate, the full history of develop, master and the tags as a tolerated check until #209.
- The partner's name and account name, the employer and the OAuth project number are guarded by sha256 digests (`scripts/ci/public-banned-tokens.txt`), no longer by patterns that spell them out.

- The history of the repository was rewritten (#209): the private addresses, the bot identity of the private host, the partner's account name and two old secret values are gone from every commit and tag. `public:history` is now a hard gate on develop too, and Renovate branches are no longer skipped.

- The `firefox` container is now behind the `youtube` and `soundcloud` compose profiles (the workers that read its cookies) and publishes port 7003 on `127.0.0.1` by default. Set `FIREFOX_BIND_ADDRESS` (for example `0.0.0.0` or a LAN address) to reach it from another machine (#210).
- `docs/self-hosting.md` covers the Google OAuth clients, the Telegram login, the SoundCloud and YouTube cookies, the first admin and the Android server address; the README no longer calls the APK host built in (#210).

- The web player is no longer called "Spotify UI" or "Spotify-style" in the docs. A root `NOTICE` lists the three parts and their licences (AGPL-3.0, the LMS fork and MuMa Mobile under GPL-3.0), and the LMS fork README credits upstream LMS. The downloader docs say users follow the platforms' terms of service. The Dutch API error messages and downloader timing labels are English now, so the Delete, Approve and Undo failures of the user endpoints show English text, and docs name the UI pages "Management" and "Links" (refs #211).

- **Docs no longer describe the owner's daily routine or network.** Bug reports 036, 071, 074 and 020, the feeds design, the backup scripts and a few old `CHANGELOG.md` entries (edited in place for privacy, outside the usual release-time assembly) say "a listen", "a car session", relative times and "an authenticating reverse proxy" instead of clock times, an office network, a container number or a provider account. The bugs and their causes are unchanged. Refs #211.

- **Public files no longer name the owner's private operations repository or its production scripts folder.** Runbook pointers in docs, comments, compose files and scripts now say "the operator's own runbook" or name the operator script without a path. `CODEOWNERS` is one placeholder rule that is valid on GitHub and GitLab, the unused `.run/` PyCharm configurations and `.pylint_scrobbler.txt` are gone, and the CI comments about the `fast` runners describe roles instead of hosts. `public:check` rejects both names from now on. Refs #211.

- Radio: live stations from outside MuMa, to start with SLAM, Q-dance and 538, in the web player and in the app. A curator changes the list in Beheer > Radio. Your device connects to the broadcaster, and a station adds no listens to your history. The channels MuMa makes from your library are now called MuMa Radio; a channel name you chose yourself stays.

- `public:history` failed on develop after the history rewrite because the CI runner kept the old tags in its reused clone. The check now fetches tags with `--force --prune-tags`.

- The images and the CI run on Python 3.15 instead of 3.14. The local lint and type-check container follows, and Renovate now updates its default image with the Dockerfiles.

- `.env.example` now has every image variable the compose file uses, with working defaults, plus `COMPOSE_PROFILES` and `FIREFOX_PASSWORD`; the `PHPMYADMIN_URL` typo is gone and `debug` defaults to false. `docs/self-hosting.md` gains a Build the images step and documents `reverse-proxy.conf`, `LMS_DATA_PATH` and `NEWS_DATA_PATH`, and the README Quick Start matches what `install.sh` does (issue #210).

## Global Version 0.95.0 (2026-10-30)

- A release is deployed from its tag by the operations repository. The release pipeline here
  builds and publishes the images and the APK, and tags only when both exist (#200).

- **The web player shows a throbber on the play button while a track buffers**, so a slow start
  no longer looks like a fault. The app is not changed.

## Global Version 0.94.1 (2026-10-30)

- **A schema reconcile dry run no longer ends with "schema reconciled".** `--dry-run` changes nothing
  in the database. Its last line said the schema was reconciled anyway, which reads as if the
  statements above it had run. It now says `dry run, schema not changed`.

## Global Version 0.94.0 (2026-10-30)

- **A guided script rotates every credential that was ever committed.**
  `rotate-leaked-credentials.sh` reads the leaked values from git history
  (the database password of #188 and the `.env` and `.server-env.json` values in
  `.gitleaksignore`), checks by hash which ones production still uses, and replaces those. Only a
  clear refusal counts as dead: an unreachable service or a 429 stops the run. It refuses to start
  when a holder of a value cannot be handled. It backs up every GitLab variable and the database
  account first, then changes the database user, the GitLab variables and the containers that
  held an old value, in that order, checks `/health`, and puts everything back if a step fails.
  It also refuses while a pipeline runs on develop, master or release/*. `--dry-run` only reads and
  presents no credential. `--auto-fix` asks nothing, except for the root password and for a
  database password held outside GitLab and the containers. Refs #188, #189.

- Development fix: the pre-commit check no longer touches the commit it checks.

- **Two helper scripts had the production database password in their code.**
  `scripts/cleanup_redundant_indices.py` and `tools/quick_inspect.py` now read host, user and
  password from `DB_HOST`, `DB_USER` and `DB_PASS` (optional `DB_PORT`, `DB_NAME`) and exit with a
  message that names the missing variables. `quick_inspect.py` no longer retries on localhost when
  the connection fails. A test in `tests/ci/` fails the build when a tracked Python file gives a
  database `connect()` a string literal as password. Rotating the password itself is tracked in
  #188.

- The importer and the SoundCloud, YouTube and Telegram workers are now Compose profiles (`importer`, `soundcloud`, `youtube`, `telegram`), so a self-hosted stack starts them only when `COMPOSE_PROFILES` names them. Production keeps all four: `COMPOSE_PROFILES=soundcloud,youtube,telegram,importer` is a required key of `PROD_ENV_FILE`, checked by `release:check-secrets`, `scripts/deploy.sh` and the post-deploy verification (#189).

- **A listener's e-mail address and account name are gone from the docs.** Bug report 020 and the
  Wrapped research note now use `user@example.org` and `listener-2`. A test in `tests/ci/` fails
  when the old values come back; it stores only their sha256 digests.

- The About screen of the web player and the app has a Source code section that links to the address in the new setting `public_source_url` (environment variable `PUBLIC_SOURCE_URL`, default the placeholder `https://github.com/OWNER/music-management`), so users of the server can get its source as AGPL-3.0 section 13 requires. `GET /health` reports it as `source_url` (#189).

- **A CI job, `public:check`, fails a pipeline that brings a personal value back.** It runs gitleaks over the
  working tree and greps the tracked files for the owner's names, personal hostnames, a Google OAuth project number
  and LAN addresses (`scripts/ci/public-patterns.txt`; the Android package, the contact address and
  `192.168.0.0/16` pass). The last 100 hits are gone: hosts in docs and bug reports are `example.com`
  names, LAN addresses are RFC 5737 addresses, private GitLab links and badges are removed, and the LMS
  fork's publish docs, maintainer label and test fixtures no longer name the owner. `migrate_*.sql` stays untouched. Refs #189.

- **The owner's login no longer appears in the repository.** Examples, fixtures, test data, design
  notes and old changelog entries named the lowercase login of the owner as a user. They now say
  `user` (`alice` and `bob` where a test needs two names, `User` where a test checks that a login
  in another case finds the same account). `public:check` fails a tracked file that has the login
  as a whole word, in lower case; the capitalised first name in copyright lines, the Android
  package id and the GitHub contact address stay allowed. Only comments, examples and test data
  changed, no behavior.

- **The repository history is rewritten without personal data.** Committed credentials, crash
  dumps, ops material and personal names, hosts and addresses are gone from every commit (#189).
  `.gitleaksignore` is empty, `.git-blame-ignore-revs` points at the new commits, and
  `public:check` also rejects the name of the owner's employer. Existing clones must be made anew.

- **Backend and scripts no longer name one person's hosts**: the User-Agent of the importer's store lookup, the artist image fetcher, MusicBrainz, the popular tracks client and the artist evidence client is built by `services/common/user_agent.py` from the new `project_url` setting (environment `PROJECT_URL`, group About). It is empty by default, and then the User-Agent carries no address. `PHPMYADMIN_URL` defaults to empty. `tools/` and `scripts/` take hosts from the environment (`tools/env_required.py`: exit 2 and the missing names) instead of a built-in LAN address. `scripts/ci/prod-ssh-setup.sh` needs the CI/CD variable `PROD_REMOTE_HOST`, and `release:check-secrets` checks it. `DOCKER_USER` defaults to `muma` only for local development (`.env.example`, `dev.sh`, the Dockerfile); `deploy.sh` exits with an error naming it when it is unset, the disk janitor skips only its release-image sweep with a warning (the other sweeps still run), and `release:check-secrets` requires it in `PROD_ENV_FILE` and equal to `DOCKERHUB_USERNAME`. A production host without a pinned SSH key stops `release:check-secrets` and the deploy unless `PROD_SSH_ACCEPT_NEW_HOST_KEY=true`. The User-Agent is built on first request, not at import, and a WARNING says once per process when `project_url` is empty. Also, and `renovate.sh` takes its endpoint and project from the CI environment. Production deploys behave the same while `PROD_REMOTE_HOST` and `DOCKER_USER` are set. Issue #189, step 4.

- **The web frontend no longer uses the owner's name, domain or hosts in its placeholders and test fixtures.** The ScrobbleTab ListenBrainz placeholder reads `demo-user`, and the test fixtures use the user `demo-user` and the domain `example.org`. No behavior changes.

- Docs cleanup for the public edition (#189, step 7c-1): `docs/branding/candidates/` (51 rejected logo
  drafts), `docs/open-work.md`, `docs/branch-hygiene.md`, `docs/festival-lineup-open-names.md`,
  `docs/machine-learning.md` and `docs/ml-tutorial.md` are deleted. The facts worth keeping from the two
  machine-learning documents are now in `services/ml-analyzer/DEPRECATED.md`. Links to the agent plans
  that were already moved to the operator's own repository point at the design under `docs/designs/`
  or are gone. `tests/ci/test_doc_links.py` fails on any broken relative Markdown link in `docs/`, `services/`, `scripts/`,
  `AGENTS.md`, `README.md`, `CONTRIBUTING.md` and `SECURITY.md`.

- **Public self-hosting guide; the production runbook moved to the operator's own repository.**
  `docs/self-hosting.md` replaces `docs/deployment.md` and covers the compose stacks, the `.env`
  keys, `COMPOSE_PROFILES`, migrations, backups, rollback and the generic CI deploy variables.
  The owner's hosts, runbooks and incidents moved with `docs/release-management.md`. Scripts,
  comments and tests that pointed at the old files point at the new ones (#189).

- **One architecture document**: `docs/architecture.md` now covers what each service does, how a track travels from download to playback, how listens and ratings flow back, which component owns which data and how the apps talk. It replaces `docs/OVERVIEW.md`, `docs/system-data-flow.md` and `docs/architecture/responsibilities.md`, which are deleted, and every link to them points at the new file. The old text described analyzer and scrobbler modules that no longer exist and a rating path that does not exist. Refs #189, step 7c-3.

- **Security checks and the mobile cover-art design are now in English.** The security checks page moved from `docs/security-en-controles.md` to `docs/security-checks.md`. Refs #189.

- **Operations and agent material moved to the private ops repository.** The production
  scripts, the crash-triage and nightly-check services, the Claude skills and agent
  plans (`.claude/`, `.ai/`, `.junie/`, the agent plans under `docs/`), `scripts/vw.sh`, `scripts/ssh/known_hosts`
  and the LMS `remote-build.sh` are no longer tracked here, and their tests moved with them. The
  production host key now comes from the file-type CI/CD variable `PROD_SSH_KNOWN_HOSTS`; a pipeline
  without it stops in `prod-ssh-setup.sh` instead of falling back to accept-new. Refs #189.

- **Owner-only agent rules moved out of `AGENTS.md`.** The host-specific parts (production host and its
  runbook pointers, the password-manager wrapper, the owner's issue board and labels, the self-hosted push
  server) now live in the private `AGENTS.private.md`, which the operator's install script links as
  `AGENTS.local.md`. The public rules 14 and 16 are generic. `services/muma-mobile/.junie/` moved to
  the private ops repository too, and `.production` is ignored by path and covered by the not-tracked test. Refs #189.

- **Upgrade through 0.93.x first.** The database schema is now declared in one place, and each
  deploy adds what is missing. An installation older than 0.93.0 must deploy 0.93.x before this
  release.

- Security updates for the image library behind artist photos (Pillow 13.0) and for a build tool.

- **pytest is pinned below 9.2 for the BDD suite.** pytest 9.2 removed a private attribute that pytest-bdd 8.1 uses, so `muma:e2e` failed every test in setup with `AttributeError: 'FixtureManager' object has no attribute '_arg2fixturedefs'`. The pin lives in `requirements.txt` and `tests/bdd/requirements.txt`, and Renovate is told to keep to it.

- The security audit no longer fails on a build-tool library that the services do not use.

## Global Version 0.93.2 (2026-10-22)

- Android Auto shows the Songs lists "Recent toegevoegd" and "Recent uitgebracht" again. Both were
  empty while the same lists under Sets worked. LMS answered the `getSongs` call for short tracks
  with a 500 ("database or disk is full"): to sort them it first put every matching track, with
  all its columns, in a temporary table, and for nearly the whole library that is more than the
  container's 64 MB `/tmp` holds. The filters are now conditions on the track, so SQLite reads
  the newest tracks in order and stops at the page size.

## Global Version 0.93.1 (2026-10-15)

- SoundCloud downloads work again. Since 2026-10-13 SoundCloud serves only AAC streams, and the
  downloader asked for MP3 only, so every new track failed with "Requested format is not
  available". A track without MP3 now downloads its best AAC stream as `.m4a`, without a transcode.
  The tracks missed since then have no archive row, so the next run picks them up.

## Global Version 0.93.0 (2026-10-04)

- **The Now Playing screen shows the track's place in the queue.** The position ("4/100") sits
  right-aligned on the artist line and follows shuffle and reordering.

## Global Version 0.92.0 (2026-10-04)

- **The queue list shows each track's place in the queue.** A row has the title on the first line,
  the artist and the position ("3/500") on the second line, and the album and the date on the third.
  The position counts in the current play order, so shuffle and reordering update it.

## Global Version 0.91.1 (2026-10-04)

- The server log no longer shows the login token of a request.

## Global Version 0.91.0 (2026-10-04)

- Interviews and DVD previews are marked as non-music. The songs view, the artist page, the daily
  mix and the radio leave them out, and search still finds them.

## Global Version 0.90.0 (2026-10-03)

- The importer no longer places a release folder that holds no audio, only scene files such as `00-*.m3u`, `.nfo`, `.sfv` and a cover. It deletes the folder from the import queue and writes an event that names the files it held. Before, such a folder went to the label tree, and LMS reported its playlist as missing entries after every scan. A folder with audio in a sub folder, an archive that is not extracted yet, or any other file stays (#167).

- **1,314 label releases now get the exact date from their .nfo.** The tagger skipped date lines
  padded with dots, such as `Date..........: 11.23.2022`.

- The scanner can now remove files that are gone from disk from the library. Ratings and listens stay. Nothing is removed when the music share is not mounted. It is off until the old backlog is cleaned up.

- The deprecated `GET /api/downloaders/schedule/{source}` answers 200 again for a source with checked accounts. It answered 500 for each such source, because it read the check record as a date. The response shape is unchanged. The whole-tree type check (`backend:typecheck-all`) has no errors left and now fails the pipeline on a new one (#171, #41, bug report 148).

- A label track whose `CATALOGNUMBER` still holds the whole release folder name, written before bug report 145 (`D-Teq_-_Dark_Energy-(BIR030)-WEB-2011-HB`), gets a real number on its next retag. The tagger writes the number in the folder name's brackets when it passes the catalogue number test, with or without an `.nfo`, and clears the tag when the name has no such number. When the `.nfo` states a different number, the tag stays for a person to decide. Any other value, such as a number a person typed, stays as it is (#172).

- The catalogue-number repair script can now take the number from the release folder's name for
  releases without a confirming .nfo.

- The weekly dependency audit is green again: one frontend build tool is updated, and two findings in pip's own bundled copy of urllib3 are recorded as accepted until pip ships a fix.

- Person scripts to park duplicate release folders, delete media rows of vanished files and fix
  catalogue-number tags that disagree with the folder and its .nfo.

## Global Version 0.89.4 (2026-10-03)

- **The release-date backfill read month-first .nfo dates day-first.** `release_date_backfill`
  ignored `rules_scene_group_date_format`, which the tagger rule obeys. For the 29 groups that write
  month-first (OMA, PUTA, BC, NBD and others) its dry run took `Rip.date: 05.09.2022` for
  5 September. The rule and Deezer agree on 9 May. A correct date therefore looked like a person's,
  and a date stored day-first before the table existed looked like the rule's own. On production
  that made 765 swapped files in 120 releases look correct. The backfill now reads the dates the
  way the rule does.

## Global Version 0.89.3 (2026-10-03)

- A repair script fixes 19 releases in the label tree that had a festival anthem as their
  catalogue number. Dry run first.

## Global Version 0.89.2 (2026-10-03)

- The release-date backfill now asks Deezer about a release even when its tracks' date already
  equals the `.nfo` rip date. It skipped those tracks as "already at the best date" before Deezer
  had answered, so it never asked, and a single like Minus Militia and Nolz "Recover The Archive"
  kept its rip date (2026-10-01) instead of the Deezer date.

## Global Version 0.89.1 (2026-10-02)

- The release-date backfill now also picks up tracks that already have a full date from a lower
  rung of the date ladder (an `.nfo` rip date, the arrival date, or the file's own date) when
  their release now offers a better one, such as a Deezer date. Before, only year-only tracks
  were selected, so a track dated from the rip date stayed a day or a week off after its Deezer
  answer came in. The dry run counts these as `upgrade-from-<source>` (and `upgrade-pending`
  while Deezer is not asked yet). A person's date, or one from an equal or better rung, is never
  selected.
- The release-date rule no longer skips a full date without `DATE_SOURCE` that equals the
  release's `.nfo` date or the file's own `DATE`. Those dates were written by the same rule before
  the date ladder existed, and were taken for a person's date: the first backfill round on
  production left 4.141 of 15.385 files unchanged for that reason, some of them days off the
  Deezer date. Such a date now counts as its source, so a better source replaces it, and
  otherwise it gets its `DATE_SOURCE`.

## Global Version 0.89.0 (2026-10-02)

- **Only admins see everyone's ListenBrainz imports and can delete accounts.** Other accounts see
  only their own imports and can no longer delete themselves.

- The folder-label cleanup script (`clear-folder-labels.sh`) gives a file whose label was its release folder's name the label folder above that release folder (`247 Hardcore`) instead of leaving it empty.
- The same script also repairs the label tree's own name (`EPs`, `Eps`) written as a label: it becomes the label folder the file sits in, and is cleared in `__Free&None`.

- **The app opens faster.** The home screen appears straight away; the mini player shows that the
  queue is being restored and fills in when it is ready. Starting something else meanwhile wins.

- **Releases named after a festival anthem no longer get the anthem as their catalogue number**, and
  a release without a catalogue number keeps its name in the import folder.

- **New releases land under their label more often and carry their real release date.** The
  importer reads the `.nfo` and the Deezer album it links; "recently released" stops listing
  yesterday's release after January's.

- **Two one-off cleanups for the library's leftovers:** 1,493 duplicate track rows from July are
  folded into the real tracks (ratings and listens kept), and 574 broken scene playlists that LMS
  complained about after every scan are deleted.

## Global Version 0.88.2 (2026-10-02)

- **Folder names such as `__Free&None`, `__TODO` and whole release folder names no longer show up
  as labels.** New imports no longer get them; a one-off script removes the existing ones.

## Global Version 0.88.1 (2026-10-01)

- **About 33,000 releases get their cover back.** Scene-style cover files (`00-...jpg`) are now
  recognised, and proofs, back covers and disc scans are skipped. The covers appear after the
  first full library scan following the update.

## Global Version 0.88.0 (2026-10-01)

- **Fix a wrong BPM yourself**: halve it, double it or type it in the track details (needs the new
  `bpm.override` permission; admins have it).

- **Wrong double or half BPMs fixed**: a ballad no longer shows 256, a slow industrial track no longer
  230. The tempo is now chosen using what the label, the artist's own tracks and the genre usually
  play, and a guessed tempo is no longer marked reliable or written into the file.

- The "Zachter" daily mix (and any mix holding a track whose hardness comes from its measured BPM) no longer fails with a server error (bug report 143).

- Songs from a release series (Q-dance presents SPEQTRUM, Gearbox Presents Lockdown, ...) and
  remixes are no longer hidden behind one song; the release becomes the album.

## Global Version 0.87.1 (2026-10-01)

- Track lists show their first rows much sooner, also while the library is being scanned.

- **The web player stays fast while new downloads come in.** LMS used to rescan the whole library's
  artwork and genre counts for every single downloaded file, which kept it busy most of the hour
  and made the track list take 12-17 s. It now only redoes what changed. The "recent" list is also
  much faster thanks to a new index.

## Global Version 0.87.0 (2026-09-30)

- **Other Subsonic apps now show the BPM** that is in the file. The first library scan after the
  update reads every file once to pick it up.

## Global Version 0.86.0 (2026-09-30)

- **Measured tempos are now written into the files' BPM tag**, so DJ software and other players
  show the same tempo as MuMa. It runs slowly in the background (two to three days for the whole
  library) and can be paused under Beheer → Config → BPM.

## Global Version 0.85.6 (2026-09-30)

- **Artist portraits no longer flip back to album covers.** Other apps than the web player
  showed a release cover, or no picture, for most artists within minutes of every portrait sync.

## Global Version 0.85.5 (2026-09-30)

- **MuMa Mobile 7.15.0 checks the server at start-up** and offers Opnieuw proberen / Wachten op server / Offline verder when it is unreachable. See the muma-mobile changelog.

## Global Version 0.85.4 (2026-09-30)

- **Artist portraits stay put during a library scan.** Most artists lost their portrait while
  LMS scanned the library, and the scan spent more than an hour removing them.

- **A new download shows up in LMS within minutes again while a library scan runs.** It could take
  half an hour, while the scan was cleaning up thousands of removed images.

## Global Version 0.85.3 (2026-09-30)

- **New tracks get their scrobble-matching keys the moment they are scanned.** `normalized_title` and `normalized_base_title` were never written by the scanner; a background pass filled 500 rows an hour, and after the 67,331-row label-tree rescan of 2026-09-26 every track added since sat without them, so a listen spelled slightly differently from the tag (case, accents, a "(Radio Edit)") waited in the retry queue instead of linking. The scanner now writes both keys with the row, and the background pass drains whatever other writers leave behind in one go (up to five minutes, `SCROBBLE_BACKFILL_BUDGET`). The ~16,000 rows still missing them on production are filled by the first pass after the deploy. Bug report 137.

- Internal: Klassiek, Zachter, Middenin and Harder now share one pair of day-stable library
  samples per listener instead of each drawing the same two (issue #138). The nightly
  feeds-refresh spent ~24 s of SQL per listener sampling the library four times for one answer;
  it now spends ~6 s. The mixes themselves are unchanged -- the same ids in the same order, reused
  in-process for up to ten minutes. The label mix keeps its own samples, since it filters on its
  label.

## Global Version 0.85.2 (2026-09-30)

- **Ratings and the hourly sync no longer wait for a big library scan to finish.**
- **A busy database no longer restarts the music server from the podcast or ListenBrainz
  features.**

## Global Version 0.85.1 (2026-09-30)

- **MuMa Mobile 7.14.0 adds a BPM folder to Android Auto** (Nummers → Bladeren → BPM). See the muma-mobile changelog (issue #140).

- A track now shows the same tempo everywhere -- library table, search, BPM filter, chart, track
  details and the BPM browse -- with "≈" when it is not measured. Sorting the library by BPM went
  from 7.5 seconds to under two, with tracks without a BPM at the bottom.

## Global Version 0.85.0 (2026-09-29)

- **Precise BPM.** MuMa now measures each track's tempo itself, newest first, so browsing by BPM gets
  exact values ("150" instead of "≈152") as the measuring works through the library. The first pass
  takes a day or two; new tracks are measured within minutes.

## Global Version 0.84.1 (2026-09-29)

- **A release that changes the web UI now always ships a new app build.** The app serves the web
  interface baked into its APK, but the release check only asked for an app version bump when
  `services/muma-mobile` changed, and compared against develop, where every change merged before the
  cut is invisible. So 0.84.0's BPM browsing and statistics filters reached the web player but no
  phone. The check now compares both the app and the frontend against the last release (bug report
  133).

- **Visual reference refreshed for the BPM tile** on the phone browse page.

## Global Version 0.84.0 (2026-09-29)

- **Browse by BPM.** A new BPM page under Bladeren: pick a tempo or a range, narrow it to a genre,
  and play everything at that tempo. Most tempos are still rough ("≈152"); precise measurements
  follow in a later update.

- **Listening statistics by genre and year.** New charts for your most played genres and the
  release years of what you played, and filters for genre and year that apply to the whole page --
  tap a bar to filter on it. Listens that were never linked to a track cannot have a genre or year,
  so the page tells you how many fall outside a filter.

## Global Version 0.83.0 (2026-09-29)

- **Daily mixes mix old and new.** Half of each daily mix is now from the last year, half from older
  tracks that match your taste, without the ones you rated 1-2 stars. Release Radar and the artist
  mix stay as they were.

- **"Load more" on a daily mix is instant.** The next page is ready instead of the mix being rebuilt,
  and building a daily mix is two to three times faster.

- **The music server no longer restarts now and then while new downloads are being scanned in.**

- **The LMS log no longer carries an ERROR every 30 seconds from its own healthcheck.** The probe
  called `/rest/ping.view` without credentials, which LMS logged as "Required parameter 'c' is
  missing" 2,880 times a day. It now asks `getOpenSubsonicExtensions`, the one Subsonic call that
  needs no login, and still only checks that an HTTP thread answers.

- **New feed "Oude hitjes".** Old favourites you have not heard in a while, old songs you used to
  play a lot, and the well-known old hits of artists you like -- on Home after the daily mixes.
  Popularity comes from Deezer's top tracks per artist (only artist names are sent); Last.fm is
  used too once an API key is set.

- **Visual references refreshed for the Oude hitjes card** on the daily mixes page (desktop and phone).

## Global Version 0.82.2 (2026-09-29)

- **Server images include the latest operating-system security fixes** at every release.

- **Fewer false alarms from the downloader.** DRM-protected SoundCloud tracks are no longer
  retried every sweep, YouTube audio downloads no longer fetch the whole video, and download
  errors show their cause in the notification title.

- **Grouped song versions reach the player within minutes even while it scans**, and the alerts
  topic no longer fires dozens of times a day about it.

- **MuMa Mobile 7.12.2 only updates its test and lint tooling.** No change in the app itself.

- **The nightly production check summarises YouTube download failures by cause again** instead of
  by video.

## Global Version 0.82.1 (2026-09-27)

- **MuMa Mobile 7.12.1 resends its Android Auto buttons when repeat or shuffle changes, and logs a fuller diagnostics line for the missing car buttons.** See the muma-mobile changelog (issue #130, bug report 127).

## Global Version 0.82.0 (2026-09-27)

- A label page now shows the SoundCloud, YouTube and Telegram channels linked to that label.

- **New downloads show up in the app while LMS is scanning the whole library**, within a few
  minutes instead of after the library scan (which takes over an hour) has finished.

- Containers run with fewer privileges (capabilities dropped, process limits, read-only
  filesystem for LMS and its proxy).

- Scripts and CI jobs no longer show passwords or tokens in the process list.

- The artist curation queue is now checked against Deezer, iTunes and MusicBrainz every night.
  It starts in dry run: switch it on in Beheer -> Config -> Artist curation once a round looks
  right, and review what it approved under Goedgekeurd -> Automatisch.

- A channel linked to its label or artist now puts that label and artist on its downloads, and a
  channel without a proposal can be linked by hand under Beheer -> Downloaders -> Koppelingen.

## Global Version 0.81.5 (2026-09-27)

- The settings page opens faster, and the web player's start-up code shrank again while Now
  Playing still opens instantly.

## Global Version 0.81.4 (2026-09-27)

- A shuffled preset no longer repeats tracks when it loads more.

- The web player starts a little faster again, and artist and album pages still open instantly.

## Global Version 0.81.3 (2026-09-27)

- The web player starts faster: the first screen loads less than half the code it used to, and
  pages like Beheer, settings and statistics load when you open them.

## Global Version 0.81.2 (2026-09-27)

- The web player no longer remembers your password after you sign in. If your account's key is
  revoked, you now see the sign-in page instead of being signed in again in the background.

## Global Version 0.81.1 (2026-09-27)

- Opening a genre, label, festival, podcast, year or lineup no longer briefly shows the previous
  list; going back to one you just saw is instant.
- Search shows that it is searching instead of "No results" while it waits, in the search box and
  on the results page.
- History, Favourites and Memories show placeholders while they load, and a retry button when
  loading fails.

- Daily mixes, the release radar and a song's other versions now open straight away and fill in
  while you look.

- The play button on daily-mix cards is now visible on phones and tablets.

## Global Version 0.81.0 (2026-09-27)

- Starting the app now shows what it is doing instead of a black screen, and tapping an artist or
  album opens its page straight away while the tracks load in.

- The web player no longer puts your password in any web address, not even before it has fetched
  its sign-in token. If the token cannot be fetched you now see "server not reachable" or "sign in
  again" instead of an empty library.

## Global Version 0.80.0 (2026-09-27)

- A queue started from any long list keeps going past the first page: "Recent uitgebracht" and the
  other sorts and filters of the songs and sets lists, genres, labels, search results, artists,
  presets and the listen history. The queue ends in "Meer laden" while the list has more, and in
  "Einde van de lijst" when it has not.

- A daily mix started by tapping one of its tracks now keeps going after the first 100, and the
  queue has a "Meer laden" button while the mix has more. A mix whose tracks the server does not
  all have yet says how many are missing.

- The pre-deploy database backup can no longer be corrupted by a second writer. On 2026-09-27 a
  `DEPLOY_DB=1` deploy refused to continue because its dump did not decompress: Watchtower's hourly
  session had recreated the running `db-backup` container, which started a second dump in the same
  second as the deploy's fallback, into the same file. The backup run now opts out of Watchtower,
  a failed run's container is removed before the fallback starts (or the deploy is refused), a
  running nightly backup refuses the fallback, every writer's temporary file has a name of its own,
  and the nightly prune leaves a partial file alone until it is an hour old (bug report 123).

- Logging out now asks for confirmation first, so a stray tap no longer stops your music.

- Plays made while the server restarts or updates are no longer lost: the music server now holds
  each one until the history has it.

## Global Version 0.79.4 (2026-09-27)

- The music server's scan log now says what kind of problems it found, and no longer repeats the
  same hundreds of playlist warnings after every small scan.

## Global Version 0.79.3 (2026-09-27)

- New and retagged music reaches the app without restarting the music server's library scan every
  five minutes, and the "Failed to trigger/notify LMS" alerts are gone.

## Global Version 0.79.2 (2026-09-27)

- A video or other non-music file in the import folder is now reported once and listed in Beheer,
  instead of raising the same warning and error every five minutes.

- Tracks whose title had been repeated hundreds of times over now appear in the library, and the
  repeated titles are cleaned up.

- Fixed a flood of date warnings for WAV files.

## Global Version 0.79.1 (2026-09-27)

- Settings changed on your phone and in the web player at the same time no longer overwrite each
  other.

## Global Version 0.79.0 (2026-09-27)

- Presets remember the Soort (sets & mixes, live sets, podcasts), on the web and in the car.

- Confirming a label, renaming a podcast, changing an artist's picture, signing a user out
  everywhere and grouping song versions can no longer leave half-done data behind when something
  fails midway.

## Global Version 0.78.1 (2026-09-26)

- Artist image downloads can no longer be steered to an internal address by a DNS server that
  changes its answer between the check and the download.

- Deleting a news source or radio channel and merging a podcast show can no longer leave half-done
  data behind when something fails midway.

## Global Version 0.78.0 (2026-09-26)

- Release Radar and the daily mixes now hold 100 tracks instead of 30 (adjustable in Beheer), and a
  feed can be continued with "Meer laden"; playing a feed keeps going past its first 100 tracks.

## Global Version 0.77.2 (2026-09-26)

- The daily artist and label mixes now only pick an artist or label with enough songs to fill them,
  and an artist mix is no longer cut to three tracks.

- A long track or a label's festival mix album under `EPs/` is no longer filed under "Live sets"
  just because its title names a festival ("Radium - Decibel Dictature" matched Decibel Outdoor;
  "Defqon.1 2015 Mix 1" is the label's mix album, not a recording). In the label tree a festival
  now makes a live set only together with "live" or "DVD" in the title or folder, so the "Live at
  Reverze" DVD rips and live-registration releases stay live sets. The hourly form pass moves about
  310 files from live set to set after deploy (issue #76, bug report 109).

## Global Version 0.77.1 (2026-09-26)

- **Uitloggen in de app blijft uitgelogd.** Na uitloggen logt de app bij de volgende start niet meer
  vanzelf opnieuw in, en in de app kun je weer met Google inloggen. In de browser verandert niets.

- **The orphan relink runs in minutes, not hours.** The title-and-artist key queried the whole track table once per orphan, so a dry run over production's 81,879 fileless tracks took hours while holding the scanner lock. A bulk run now reads the candidates once. Bug report 107.

- **Je wachtwoord staat niet meer in elk webadres naar de muziekserver.** De webspeler bewees wie
  je bent door je wachtwoord in de URL van elk nummer, elke hoes en elke lijst te zetten, en
  daarmee in elk logbestand onderweg. Nu krijgt elke gebruiker automatisch een eigen
  Subsonic-token en ondertekent de speler daarmee; het wachtwoord gaat alleen nog mee bij het
  inloggen zelf.
## Global Version 0.77.0 (2026-09-26)

- LMS now blocks, in its database, a second account whose name differs from an existing one only
  in upper/lower case.

- **The hourly song-version sync, track-form push, release-date sync and feed rebuild summaries now reach the event log.** They log under `services.music_manager.*`, a namespace the event stream only accepted from WARNING, so their INFO lines existed only in `docker logs` and were lost at every deploy. The artist image fetcher, which logs per artist, stays at WARNING. Bug report 105.

- `POST /api/scanner/purge-orphans` (admin only, `?dry_run=1` supported) deletes fileless track
  rows that nothing a user made points at: no listen, no rating, no work pin and no reviewed ml
  label. It works in batches of 1000 and takes the rows' link rows with them. Orphans that do have
  references are kept and listed on `GET /purge-orphans` for a person to decide. The operator
  script `relink-orphans-by-filename.sh` backs everything up first, then runs
  the relink and then the purge (bug report 104).

- The orphan relink (`POST /api/scanner/relink-orphans`) now also matches on the file name. About
  50,000 fileless track rows from the first scan in May 2026 have the raw file name as their title
  and no artist or duration, so the metadata match could never find their successor. An orphan
  whose title is the file name (without extension) of exactly one track's file is now relinked to
  that track, and its listens and ratings move with it. A name that several tracks share is left
  alone. The totals, the event and `GET /relink-orphans` report how many rows each key relinked,
  and `?dry_run=1` counts without writing (bug report 104, issue #71).
## Global Version 0.76.2 (2026-09-26)

- **New and moved tracks reach their song within the hour, not days later.** The song-versions worker grouped at most 500 tracks per hourly pass, and on 2026-09-26 42,915 were waiting after a label-tree rescan and the regroup, so they were missing from everything that shows one version per song. A pass now keeps grouping in batches of 500 until nothing is left, for up to five minutes (`SONG_VERSION_TICK_BUDGET`). Bug report 101.
## Global Version 0.76.1 (2026-09-26)

- **The Versies page no longer lists 77,000 songs without a file as changed.** The first rescore under the new ranking (0.76.0) set the best version to "none" for every song none of whose tracks has a file any more, which is right, but flagged each of them for review and counted it: "79267 canonicals changed" where about 2,300 real changes exist. A song that loses its only playable version is now not a change to review, and migrate_v45 clears the flag on the songs it was set on. Bug report 100.
## Global Version 0.76.0 (2026-09-26)

- **Setting `prefer_lossless` (Beheer → Configuratie, "Song versions").** On by default: FLAC plays
  before MP3. Off: MP3 320 first, for when storage or bandwidth matters more. Changing it re-ranks
  every song within the hour, and the file LMS shows follows the same order.
- **Beheer → Curatie → Versies.** Every song with more than one version, searchable and sortable by
  number of versions or by recent change, with each version's source, format, bitrate, kind, path,
  rating and plays and which one plays. Pick another version as best, reset to automatic, or accept
  a choice the re-ranking changed; songs whose choice changed are flagged.

- **Which version of a song plays is now decided by format first, then by the kind of edit.**
  The old order put "official release" first, and a release still waiting in `EPs/__TODO` has no
  label yet, so it counted as unofficial and lost to a SoundCloud or YouTube rip (549 songs on
  production, e.g. Hysta & RDØ – TOGETHER; 1,428 picked a worse format than a sibling). The new
  order: lossless over MP3 (or MP3 320 first when `prefer_lossless` is off), then pro edit > radio
  edit > edit > original > no marker > extended > instrumental > music video, then bitrate, then
  official release (anything under the label tree, including the import queue, counts), then the
  oldest. A pin still wins. Every song is re-ranked once after the deploy; the log says how many
  choices changed before it changes them (about 2,700 of 32,000 multi-version songs by a SQL
  estimate). Pinning a version now needs the `rules.manage` permission.

- **Internal:** random test failures that blocked releases are fixed.

- **Versions of one song now meet, and a misparsed upload series no longer hides behind one
  song.** The grouping key strips "(Official Audio)", "(Official Music Video)", "(Pro Mix)",
  "(Pro Edit)" and "Visualizer" markers, a trailing " - Official ..." dash suffix ("Lost On You -
  Official Hardcore Visualizer") and a bare "official video" tail, and reads genre words only inside
  an official upload marker, so "(Official Hardcore Visualizer)" goes and "(Hardcore Mix)" stays
  its own song. Any unknown word still keeps a suffix, so remixes, VIPs, bootlegs and named edits
  stay apart. A collaboration ("CHEEVA & D-sire") groups on its first artist when the title matches
  exactly, and an artist field holding only a kind phrase ("Official Preview") counts as no artist.
  A work with more than 12 different lengths -- production's `q dance:::next` held 88 different
  songs -- is split automatically, each track locked in a work of its own; smaller suspicious works
  are listed by `scripts/repair_song_works.py --report` for review in the Versies page. The repair
  script now counts in its dry run how many tracks move and where, and leaves a work's pinned
  version where it is. Existing tracks move only when `regroup-song-works.sh`
  is run. Bug report 098.
## Global Version 0.75.2 (2026-09-26)

- **Deploys clean up old server images**, so the production disk no longer fills up release by
  release. Database upgrades now always happen after a fresh backup.

- **Tapping "next" twice quickly in the app no longer makes the player flicker between two tracks
  without settling.**

- **The Release Radar and daily mixes no longer list a song twice, and play the official version
  instead of a SoundCloud or YouTube rip.** A song heard in any version now counts as heard.
- **Search, favourites, shuffle, genre lists, radio and the home shelves show each song once**, with
  the rating you gave any of its versions.

- **The importer no longer repeats the same folder-conflict warning every five minutes.** Each
  conflict is reported once and listed in Beheer under Label proposals, so it can be resolved by hand.

- **Songs no longer show up twice, or go missing, in the player's lists when only the preferred
  version is shown.**

- **Fewer rating errors during the hourly sync, and about 38,000 older EP tracks get their proper
  title and track/set classification** after the next library scan.
## Global Version 0.75.1 (2026-09-25)

- **The `__TODO` label repair answered 500 on production.** The music-manager image did not
  contain `services/importer`, whose label resolver the repair reuses. It is copied now, and a CI
  test fails whenever code in the container imports a package the image does not carry. See bug
  report 092.
## Global Version 0.75.0 (2026-09-25)

- The tagger only recognises approved artist names; new names wait in Artiestcuratie as "Nieuw" instead
  of being trusted on sight.
- Rejected artists are now actually removed from files on their next tag pass.

- Beheer -> Downloaders -> Koppelingen proposes which label or artist a channel is; confirm or reject
  per channel. The Volledigheid table shows the link.
- The Volledigheid table shows the last download of SoundCloud channels again.

- Every production container now has a memory ceiling, so one runaway service can no longer push
  the database out of memory.
- The local development stack (`scripts/dev.sh`) starts again.

- The `services/music_manager/tests` router modules no longer stub `pymysql`, `dbutils`, `mutagen` or `markdown`: they run against the real libraries. The one test that leaned on the stubbed pool (`test_radio`'s permission check) now overrides the dependency the route actually uses. Test-only; no behaviour change.

- SoundCloud tracks downloaded since 22 September get their full release date back once the repair
  has been run.

- **Files that still said `__TODO` as their label can be repaired**, and new ones are no longer
  created. The import queue's location is now a single setting, and crooked import folder names
  whose catalogue number is known can be renamed (with rollback).

- **New Soort filter in the sets view: sets & mixes, live sets or podcasts.** A live set now also
  shows up under the year it was played, not the year it was uploaded, when MuMa knows the
  festival edition.
## Global Version 0.74.3 (2026-09-25)

- On a tablet in landscape the search box and the profile button are back in the top bar.
## Global Version 0.74.2 (2026-09-25)

- New SoundCloud downloads show their full release date again instead of only the year.
## Global Version 0.74.1 (2026-09-25)

- **Server logs can no longer fill the disk.** Every service keeps at most a few tens of megabytes
  of log.

- **Artist curation keeps its redirects consistent.** Rejecting or undoing an artist no longer
  leaves other names pointing at it.
- **Clearing an artist photo sticks.** The photo no longer keeps showing in the player after you
  remove it.

- **The ML analyzer is switched off for now, not deleted.** It never ran in production and would
  not have worked. BPM and other analysis already in the library stays visible; new tracks get
  none until it is repaired.

- **The web interface speaks one language.** Messages, dialogs and numbers that stayed Dutch after
  switching to English now follow your language setting.

- **Web player: a rating now shows in every view at once, radio cannot start twice from a double
  tap, long queues save again (no more "URI too long"), and the player writes less to storage.**

- **Google sign-in** now requires a Google account with a verified e-mail address.
- **One device with an old password** no longer locks everyone else out of that account.

- **Disabling or deleting an account in MuMa now also locks it out of the music server.** Its
  history and ratings are kept, and come back if the account is enabled again.

- **Internal: the test suite no longer lets its stand-in libraries leak between tests.** No change
  in the app or the server.

- **The automatic crash triage and nightly check run on an allowlist.** They can no longer
  do more than their job, even when a crash report or a log line tries to tell them to.

- **Nine API routes that nothing in the repository calls are deprecated, and three redundant aliases are removed.**
  The deprecated routes are `GET /api/about`, the three `/api/rules/artist-redirects` routes,
  `POST /api/tagger/rescan/file`, `POST /api/songs/tracks/{id}/split`,
  `GET /api/downloaders/schedule/{source}`, `GET /api/users/permissions` and
  `POST /api/users/sync/lms-db`. They still work and are flagged `deprecated` in the OpenAPI
  schema. The first call to each one per process now logs an INFO event naming the caller, so any
  real use shows up in `/api/events`. Routes that stay unused are deleted on 2026-11-01. The
  removed aliases are `GET|PUT /api/users/{id}/lb-account` (use `/listenbrainz`),
  `POST /api/users/sync/lms` (use `/sync/muma-server`) and `POST /api/rating/server-event` (use
  `/lms-event`, which LMS calls). **Breaking** only for a client outside this repository that
  still calls one of those three aliases. `/api/listening/clock`, `/api/listening/sources`,
  `/api/curation/retag` and `/api/rating/ratings/{username}` were on the audit list but have a
  consumer and stay. See bug report 084.
- **Five identical genre-style name keys now share one implementation in
  `services/common/text_normalize.py`.** They are in `GenreRulesHelper`, `GenreNameAnalyzer`,
  `PodcastHelper`, `curation_rules`, plus the padded variant in `FestivalHelper`. The artist key
  in `ArtistNameAnalyzer` also moved there. A characterisation table pins every normalizer's
  output on the same tricky inputs, and none of it changed. The scrobble matcher, the artist image
  fetcher and `Tag.set` normalize differently on purpose and now say why.
  `scripts/restore_lms_ratings.py` imports `candidate_paths` instead of carrying a copy.
## Global Version 0.74.0 (2026-09-25)

- **Listens from the app are no longer lost on the phone's side.** Listens LMS could not pass on to
  MuMa during a restart can still go missing; that is next.

- **The event log no longer grows without limit.** Old events are removed per level (WARNING
  after 30 days, ERROR after 90), in small batches, and a size cap is the safety net. The windows
  can be changed on the config page.

- Listens made while MuMa was restarting are no longer lost: MuMa now copies them over from LMS's
  own history within about half an hour.

- **Signing in with your name in another case no longer creates a second account.** Plays made
  that way were filed under a separate user. The login now always uses the account's own
  spelling. A repair script merges the history that was split this morning.

- The listen reconcile no longer counts one play twice or splits one user into two by
  capitalisation. A stale second server database no longer fills the log.

- **Running the tests no longer sends real phone notifications.** `config_store` loads the
  developer's `.env` at import time, so a local test run picked up the real `NOTIFY_URL`, and the
  artist-image router test pushed "Downloads failed: <MagicMock ...>" to the milestones topic. The
  root `conftest.py` now blanks `NOTIFY_URL` before anything imports the config store, and a CI
  test pins it. See bug report 082.

- A CI runner that was full of old build cache no longer blocks a release deploy. The cleanup job
  now also removes build cache that has not been used for days. The Android smoke test says
  clearly when the disk is too full, instead of failing with an unclear emulator error.

- **A blocked YouTube no longer floods the event log.** When YouTube asks the downloader to sign
  in, you now get one warning and a note in Beheer that tells you to log in again in the Firefox
  container.
## Global Version 0.73.2 (2026-09-25)

- **Deploys:** a database migration blocked by another session now stops the deploy after two
  minutes, showing who holds the lock, instead of hanging it for an hour. Migrations that already
  ran are skipped.

- **The LMS listen reconcile no longer fails on a stale LMS database.** On production every dry run
  answered 500 with `no such table: user`: besides the live `stable/lms.db`, music-manager also sees
  `alpha/lms.db`, a leftover at LMS schema 114 without a `user` table. A database that lacks one of
  the tables the listen query joins is now skipped with a warning naming the file, and the
  reconcile runs against the rest. See bug report 069.
## Global Version 0.73.1 (2026-09-25)

- **The artist-image run no longer sends an alert per artist when MusicBrainz is slow or a portrait
  download fails.** It reports those once, in the summary at the end of the run.

- **A failed save could leave genre parents, festival aliases or a track's links empty.** Saves
  that replace a list now land completely or not at all.

- **Fetching a single artist's portrait no longer sends a "credentials missing" alert every time.**

- **Genre hierarchy:** a genre can no longer be placed under one of its own subgenres; existing
  loops are reported and no longer make the daily mixes skip those genres.

- **The importer no longer re-reads thousands of unplaceable folders after every restart.** A
  folder it could not place is read again only when it, a catalogue rule, or its proposal changes,
  and the per-folder warnings every five minutes are replaced by one summary line.

- **Fixed a possible server crash when an artist picture was still loading as you scrolled past it.**

- **Player and track details:** the label chip is amber, so it no longer reads as another genre.

- **Phone player (web):** rating stars centred, unrated stars shown as outlines, and the news
  button is back next to the radio.

- **Builds:** every downloaded build input and third-party image is pinned to a version and
  checksum; yt-dlp updates now arrive as their own reviewed change.

- **Tagging:** new and changed files are tagged with less overhead per file, which leaves more
  room for the app while a large retag runs.
## Global Version 0.73.0 (2026-09-24)

- **The artist-image run no longer sends an alert every five minutes when Spotify slows it down.** It
  now waits as long as Spotify asks and reports once at the end of the run.

- **Speler:** de bediening blijft altijd in beeld, genres op één scrollbare rij, datum rechts,
  en een tik op een genre of label opent die pagina weer. Liggend staan hoes en bediening naast
  elkaar.
- **Tablet:** de nummerlijst loopt niet meer over elkaar heen, en de systeembalken bedekken het
  logo en de spelerbalk niet meer.
- Artiesten staan weer met een spatie na de komma.

- Admins can repair listening-history times that an earlier bug moved, using the play times LMS
  kept: a dry run first, then the restore.

- **Signing in on the web now gives you your own key, not one shared by everybody.** What the
  management screens let you do follows your own account. Everyone signs in once more after this
  update.
## Global Version 0.72.3 (2026-09-24)

- **Accounts and login:** the last active admin can no longer be demoted or disabled, first-time
  setup can no longer produce two admins, login no longer reveals whether a username exists, and a
  database outage now reads as an outage (503) instead of "invalid API key". Listens can only be
  written to your own history, and old refresh tokens are cleaned up.

- Internal clean-up only; nothing changes for users.

- **The nightly production check now runs with an explicit permission allowlist.** It can read
  production but not change it, and can open a fix merge request but not merge one.

- **A file the tagger cannot read no longer causes an alert every five minutes.** It is retried a
  few times with growing pauses and then set aside; the tagger page shows how many are set aside.
- **Files whose names differ only in capitals, accents or emoji are no longer retagged on every
  pass.**
- **One refusal from SoundCloud or YouTube now costs one step of backoff and one notification**, and
  resetting the backoff during a download round sticks.
- **Redownload fetches the right track and actually replaces the file on YouTube**; if the download
  fails, the old file stays.

## Global Version 0.72.2 (2026-09-24)

- **Artist portraits:** a long portrait run no longer stops finding anything after an hour, a
  portrait you remove stays removed, and a temporary download error no longer hides an artist for
  a month.
- **Settings:** values from the environment are no longer frozen into the settings file, secrets are
  no longer echoed back after saving, and the database settings are shown read-only.
- **Radio:** a down LMS no longer sends an alert every five seconds.

- **`POST /api/config` echoed secrets in the clear.** The response carried the real value of every
  posted key; it now carries the masked value the GET shows. API consumers that read the response
  body receive the sentinel for secrets (the web config page reloads the fields and is unaffected).

- **Background jobs (tagging, scanning, radio, news, feeds) now survive a database restart**
  instead of stopping until the next deploy, and the health check notices when one of them stalls.
- **The health check tells the truth about the database** and always answers within seconds.
- **Alerts reach the phone immediately during a database outage.**

- **Every user route existed twice.** The users router was mounted at `/api/users` and again at
  `/api` (to reach `/api/auth/*`), so `DELETE /api/{user_id}` and every other user route answered under the
  bare prefix too. The session endpoints (`/api/auth/*`) and `GET /api/roles`, which the web
  player's Beheer page calls there, are now a router of their own at `/api`; everything else is under
  `/api/users` only. No client used the duplicates. `/api/users/auth/*`, which
  `docs/api-specification.md` documented and no client called, no longer exists.
- **The analytics, config, feeds, stats and listening routers check a key through the one
  `users.verify_api_key`**, as scanner already does (management and rating follow in !916). A user key no account
  holds, or a disabled account, now gets that function's 403 there instead of a local copy's 401;
  a missing key is still a 401. The web player treats both the same.
- **`docker/docker-compose.workers.yml` is marked local-only** (`scripts/dev.sh` layers it on top;
  production never reads it), and `run_telegram_auth.sh` points at `docker/docker-compose.yml`
  instead of a `work-context/` file that no longer exists.

- **Dead code removed.** `services/other/` (an artist fixer, converter, EPs flattener that
  duplicated `services/importer/flattener.py`, file repair, sanitizer and an unimportable
  `yt-fixer.py`, 461 lines that only their own tests imported) and its tests;
  `services/tagger/run_tagger.py`; `VerifyArtistRule`, reachable only through `services/other`;
  seven one-off tools (`check_media`, `finalize_genres`, `init_remote_db`, `list_imports`,
  `replace_table_names`, `repro_mutagen`, `migrate_db_renames`); the frontend's Vite template
  leftovers (`Counter.svelte`, `hero.png`, `svelte.svg`, `vite.svg`); the unused
  `subsonic/VideoPlayer.kt`; and an empty `ultrasonic-database.db` committed into the Android tree.
- **The `/api/jobs` registry and its WebSocket are gone.** Nothing read them: the downloader and
  importer side only pushed when `HUB_API_URL` was set, which no deployment did, and the WebSocket
  took no key. The curation pages' own job progress (artist and genre analysis, a rule's retag) now
  lives in `services/music_manager/job_store.py`, which keeps the last 50 finished jobs instead of
  every job for the life of the process.

- **The seven accepted starlette advisories are gone from `security/accepted-vulnerabilities.txt`.**
  They were accepted for fastapi 0.111; the requirements pin 0.141, and
  `scripts/ci/dependency-audit.sh` reports no Python, npm or Android finding with the list empty.

- **Deploys are safer.** The database is backed up and migrated before any new code starts, a
  deploy no longer restarts the database, and a bad release can be rolled back by redeploying the
  previous version's images. The post-deploy check now notices a service that keeps restarting.
- **Database and phpMyAdmin are no longer reachable from the whole network by default**, the
  Firefox helper needs a real password, and container logs and memory are capped.

- **A deploy no longer exposes production secrets on the runner or the server.** The env file and
  the database password are no longer visible in the process list, no copy stays behind in `/tmp`,
  and the Docker Hub token and deploy key no longer outlive their CI job.

- **YouTube now backs off when YouTube blocks it, and its download errors appear in the event
  log.**
- **A deploy stops the downloaders and the importer cleanly.** A half-finished download no longer
  ends up in the library under its final name.
- **Telegram downloads keep posts with the same name apart** and can no longer be written outside
  their channel folder.
- **Downloading a single YouTube video no longer subscribes you to its channel.**

- Je dagmixen vullen zich nu dezelfde dag nog zodra je iets hebt geluisterd, in plaats van pas de
  volgende dag. Een aangepaste hardheid van een genre is direct zichtbaar, en de mixen wisselen om
  middernacht in plaats van om 01:00 of 02:00.

- Logging out now clears the previous user's queue and settings from the browser.
- Settings changed in quick succession are no longer lost.
- An expired password now returns to the login page instead of showing an empty library.
- Sets mode keeps its blue accent everywhere.
- Artist and album pages no longer show details of the previous one.

- Genres such as "Drum & Bass" and "Hardcore: Uptempo" are no longer cut in two by the tagger.

- Internal: the automated checks are stricter and report honest numbers.

- A new installation now gets exactly the database layout production has; the artist edit page no
  longer fails on a fresh install.

- **One notification per imported release** (label, catalogue number, number of tracks) instead of
  one per track. The individual tracks are still in the event log.

- **Importing a large archive can no longer put a half-finished release in the library**, and a
  release still being copied into the import folder is left alone until the copy is done.
- **A second download of a release you already have is now recognised as a duplicate** instead of
  sitting in the import folder for ever.
- **Split RAR archives import cleanly.**
- **The nightly database backup recovers on its own when its disk fills up.**

- **Luistermomenten schoven naar "nu" bij elke mislukte herkoppelpoging.** Dat gebeurt niet meer;
  wat al verschoven is, wordt nog niet hersteld.
- **Twee ontbrekende database-indexen toegevoegd**, voor snellere statistieken en herkoppeling.

- **Fixed a hole that let any key act as an admin on the server's own management routes.** Keys are
  now verified before they grant anything, and the server no longer lends its system key to
  requests that did not bring their own.

- **Clearing a rating now also clears it in MuMa.**
- **Scrolling through versions-merged track lists no longer skips tracks.**

- **Fixed a settings request that let any user crash the music server.**
- **Fixed three smaller holes in the server:** unbounded page sizes, a queue that a busy MuMa could
  freeze, and Subsonic tokens that two users could share.

- News recordings no longer leave stray files behind, and a second news source is recorded at the
  same time as the first instead of ten minutes later.
- A long ListenBrainz history is imported completely over successive runs instead of stopping at
  10.000 listens.

- **Any account could start a ListenBrainz import into any other account's history.**
  `POST /api/scrobble/import/listenbrainz` took `username` from the body without checking it against
  the caller. An ordinary account may now only import into its own history (403 otherwise); admins
  and the system key may still name anyone.

- **Security: management actions now require the right role.** Rules, downloader sources, container
  logs, event deletion and the server sync were available to every account; they now need the
  curator permission or the admin role. The user list no longer exposes access keys, and changing
  your own password asks for the current one.

- **Ratings and listening history now survive a retag that changes a track's title or artist**, and
  a corrected label replaces the old one instead of piling up next to it. Tracks damaged before this
  can be repaired with a one-off admin action.

- **Promo- en follower-only tracks van SoundCloud kwamen binnen zonder genre, tags en
  omschrijving.** De stap die die gegevens ophaalt was niet ingelogd en gebruikt nu dezelfde
  sessie als de download.

- The tagger no longer rewrites already-tagged files on every run, keeps the artist order and
  slashes in names like AC/DC, and writes album, album artist, remixer and original title on m4a
  files where LMS and the tagger itself can read them back.

- **Een m4a-bestand zonder tags liet de tagger elke ronde opnieuw struikelen.** Zo'n bestand krijgt
  nu gewoon een leeg tagblok en wordt normaal getagd.
## Global Version 0.72.1 (2026-09-23)

- **Luisterbeurten in de app werden dubbel geteld.** De app scrobbelde elke track twee keer; dat
  is nu één keer, en de melding "Scrobble mislukt" bij het terugkeren naar de app verdwijnt.
## Global Version 0.72.0 (2026-09-22)

- **Gedownloade nummers krijgen weer een hoes.** De downloaders schreven de thumbnail niet weg,
  waardoor yt-dlp niets had om in te bedden. Geldt voor nieuwe downloads; bestaande bestanden
  kunnen hun hoes alsnog krijgen met `scripts/backfill_artwork.py`.
- **De nummerlijst toont de artiestfoto** als een nummer zelf geen hoes heeft, net als de kaarten
  en de speler al deden.
- **Artiestfoto's worden opnieuw opgehaald voor de 45.000 artiesten** die als "geen foto te
  vinden" waren weggeschreven door een fetcher die geen sleutels had.

## Global Version 0.71.1 (2026-09-21)

- **De speler toont altijd album, releasedatum en de radioknop**, en "Afspelen vanuit" noemt de
  sortering waaruit je koos ("Nummers · Recent uitgebracht") in plaats van alleen "Nummers".
- **De Volledigheid-tab werkt weer.** Hij gaf sinds zijn oplevering geen enkele rij terug.

## Global Version 0.71.0 (2026-09-21)

- **Nummerdetails tonen nu het bestand en alle tags.** Tik op de titel in de speler (of `⋮`) voor
  bestandsnaam, formaat, map, kanaal, bron-URL, BPM, catalogusnummer en alle overige tags.
- **Festivals worden nu echt geïndexeerd.** De scanner leest de festivaltag voortaan mee; na de
  eerstvolgende volledige scan zijn de festivalpagina's en -chips gevuld.
- **Kanaal in de nummerdetails is tikbaar** als het aan een label of artiest gekoppeld is.
- **De labelchip in de speler rendert weer.** Hij las een veld dat de server nooit stuurde, dus
  geen enkel nummer toonde zijn label onder de genres.

## Global Version 0.70.0 (2026-09-21)

- Beheer → Downloaders → Volledigheid laat per SoundCloud-account en YouTube-kanaal zien hoeveel
  tracks er zijn, hoeveel je hebt, hoeveel er bewust zijn overgeslagen en hoeveel de downloader
  nog moet ophalen -- plus wanneer de laatste download binnenkwam.

- **Hoe compleet de catalogus van een label is, staat nu op de labelpagina.** Per reeks (`DWX`,
  `DWXCD`, ...) het waargenomen bereik, hoeveel daarvan aanwezig is, en de niet-aanwezige nummers
  als reeksen, met een knop die ze als zoektermen kopieert. "Niet aanwezig", niet "ontbreekt":
  een label kan nummers overslaan.

## Global Version 0.69.1 (2026-09-21)

- **De artiestfoto-fetcher draaide een maand zonder sleutels en zette 45.000 artiesten op
  "niet gevonden".** De Spotify client id en secret kwamen alleen ooit mee in de `.env` die het
  image kopieerde; toen die COPY op 2026-07-24 terecht verdween, kreeg de container ze van niets
  meer -- `docker-compose.yml` noemde ze niet. Een provider zonder sleutel antwoordde met een lege
  lijst, precies wat een zoekopdracht zonder treffers ook geeft, en de fetcher schreef
  `image_status = 'failed'`: Sefa, Partyraiser, Dr. Peacock, Warface, alles vanaf 22 augustus
  (11.759 actief, allemaal van juli; 44.972 failed, geen enkele foto sinds). De velden op
  Beheer > Config bestonden al en werden door niemand gelezen, en `data/config.json` stond niet op
  een volume, dus wat je daar invulde overleefde geen deploy. Nu: `credential()` in
  `config_store` (configpagina eerst, omgeving daarna) voor fetcher én tagger-lookup;
  `ProviderUnavailable` voor een ontbrekende of afgewezen sleutel, 429, 5xx of netwerkfout, zodat
  alleen een 200 zonder treffers "niet gevonden" is; een run zonder geconfigureerde provider
  kijkt niets op en schrijft niets; `migrate_v30` zet de blinde verdicten terug naar "nooit
  gevraagd" totdat de eerste providerfoto na 22 augustus binnen is; compose geeft
  `SPOTIFY_*`/`LASTFM_API_KEY`/`DISCOGS_TOKEN` door en mount `/app/data`. De 404 op
  `/api/artists/{naam}/image` doet niet meer alsof hij een lookup start -- Starlette liet die
  background task altijd al vallen. Zie docs/bug-reports/034.

- **Een nummer zonder hoes toont in een rij of kaart de foto van zijn eerste artiest, niet een
  tegel met alleen de titel.** De speler deed dat al (hoes, dan portret, dan het getinte
  paneel); `TrackCard` en `TrackRowCompact` sloegen het portret bewust over, en een plank
  "Recent uitgebracht" zonder hoezen werd zo een kolom grijze titelblokjes. De keten is nu in
  `coverArt.artistImageFallback()` gedeeld, met `primaryArtistOf()` als de ene plek die de eerste
  artiest kiest (de `artists`-lijst met ids gaat voor de samengevoegde string). MuMa zegt "geen
  portret" met een 404 die de browser niet cachet, dus een mislukte URL wordt per sessie
  onthouden en de volgende rij van dezelfde artiest begint meteen bij het paneel. Van de 56.800
  artiesten hebben er 11.759 een portret; de 44.972 met status `failed` komen pas bij de
  volgende opstart na de 30-daagse wachttijd opnieuw aan de beurt, dus de planken vullen zich
  niet in één keer.
## Global Version 0.69.0 (2026-09-20)

- Elke deploy zette de hele Youtube-boom (32.000 bestanden) opnieuw in de retag-wachtrij.
  `scripts/deploy.sh` draait elke `migrate_*.sql` bij elke deploy, en stap 3 van
  `migrate_v7_youtube_category_genres.sql` markeerde onvoorwaardelijk `%/Youtube/%` voor een
  rescan -- zonder reden, dus in de wachtrij zichtbaar als "(walk)". Sinds het wachtrijmodel van
  0.67.0 werkt de tagger dat direct na de start op volle snelheid af, en dat is wat op 2026-09-19
  de API ruim een uur onbereikbaar maakte. De markering gebeurt nu alleen op de run die
  daadwerkelijk een categorie-rij toevoegde of besliste; op elke volgende deploy raakt de migratie
  geen bestand meer aan.

- **Filteren op geluidskwaliteit.** In Bladeren staat een chip Kwaliteit: alleen lossless, of
  alles vanaf 320 kbps. Sla hem op als preset en hij werkt ook in de auto.

- Een losse bestandsscan wachtte onbeperkt op een lopende volledige scan, en dat legde de API alsnog
  plat nadat de retag-wachtrij leeg was. `scan_single` nam dezelfde lock die `run_full` urenlang
  vasthoudt; elke `announce()` van de tagger vroeg via `/api/scanner/scan/file` zo'n scan aan,
  gaf het na 10 s op, maar de serverthread bleef wachten tot de volledige scan klaar was. Na
  veertig van die aanvragen had geen enkel sync-endpoint -- `/health` incluis -- nog een thread,
  terwijl de CPU vrijwel niets deed en de async endpoints in milliseconden antwoordden (prod,
  2026-09-19: `/api/scanner/health` zei `busy: true`, `/health` bleef 60 s stil). Een losse scan
  wacht nu hooguit 5 s (`SCANNER_SINGLE_LOCK_TIMEOUT`) en geeft anders op; het bestand is niet
  kwijt, want zijn mtime is veranderd en de volgende volledige scan leest het sowieso. Het
  antwoord van `/api/scanner/scan/file` meldt met `scanned` of de scan is uitgevoerd.

- De tagger legde de API plat zodra een grote retag-wachtrij leegliep. Hij draait in hetzelfde
  proces als music-manager en gaf 16 threads een pagina van 500 bestanden zonder adempauze; na de
  0.67.0-deploy stonden 32.000 Youtube-bestanden in de wachtrij en gaven `/health` en
  `/api/auth/login` ruim een uur geen antwoord, terwijl LMS in milliseconden reageerde -- inloggen
  op de webpagina leek daardoor "stuk". De pool krijgt nu 12 threads (`TAGGER_WORKERS`) en werkt
  per plak van twee bestanden per thread, met daarna een pauze van 0,5 s (`TAGGER_BATCH_PAUSE`)
  waarin alleen de event loop het proces heeft. Een plak waarin niets geparsed hoefde te worden
  kost geen pauze, dus een ongewijzigde dagwandeling wordt er niet langzamer van.
## Global Version 0.68.0 (2026-09-19)

- **Artiesten worden goedgekeurd op extern bewijs.** Een script vraagt Deezer, iTunes en
  MusicBrainz of de nummers van een naam daar op die naam staan; wat niet te bewijzen is
  blijft in de wachtrij.

- **De tagger draaide elke ronde rondjes om 768 verdwenen bestanden.** Gestopt.
## Global Version 0.67.0 (2026-09-19)

- **LMS scant niet meer de hele nacht door achter een tagger-ronde aan** die niets veranderde.
  Een map komt alleen nog bij LMS terecht als er echt een tag in is herschreven.

- **De tagger las per bestand drie keer de hele artiestenlijst uit de database.** Nu één
  keer per minuut; een Soundcloud-bestand kost een fractie van wat het kostte.

- **De tagger dacht elke ronde dat 70 % van de bieb was gewijzigd.** Afrondingsfout in de
  opgeslagen bestandstijd; een walk zonder werk is nu ook echt een walk zonder werk.

- **Bestanden werden herschreven terwijl er niets veranderde.** De tagger schrijft nu alleen
  als de tag écht anders is dan hij was.

- **Een tagger-ronde zonder werk kostte ruim een uur aan databaseverbindingen.** De tagger
  leest zijn eigen administratie nu één keer per ronde in plaats van per bestand.

- **De tagger werkt alleen nog de wachtrij af en loopt de mappen één keer per dag.** Een
  beslissing in Curatie gaat nu vóór een "rescan all" van een maand geleden, en een bestand
  dat je met de hand neerzet wordt gevonden zodra de scanner het kent.

- **De tagger is vanaf Beheer › Tagger te stoppen en opnieuw van voren te starten.** De teller
  van wachtende bestanden blijft in beeld en zakt terwijl de wachtrij wordt weggewerkt.

- **Een download of import staat direct in de app.** De worker die het bestand tagt meldt
  het zelf bij LMS en de scanner; Telegram-downloads worden nu ook getagd.
## Global Version 0.66.1 (2026-09-18)

- **De Python-tooling in CI installeert niet meer bij elke job opnieuw.** `backend:format`,
  `backend:lint` en `backend:typecheck` draaien in een `python:3.14-slim`-container en deden elk
  een verse `pip install -r requirements-dev.txt` naar een weggooi-`/tmp`; drie keer dezelfde
  wheels per pipeline, en op 2026-09-18 — PyPI leverde een uur lang 80–260 KB/s — liep elk van de
  drie tegen de 10-minutengrens van de job, op beide runners, twee pipelines achter elkaar. De
  installatie landt nu in `~/.cache/muma-python-tooling/<sleutel>` op de runner (sleutel = hash van
  `requirements-dev.txt` plus het image), als bind mount in de container; alleen de eerste job na
  een requirements-bump praat nog met PyPI, de rest vindt de tools klaarstaan. Drie jobs die
  tegelijk starten delen de map onder een `flock`; een afgebroken installatie laat geen
  `.complete`-marker achter en wordt gewoon opnieuw gedaan. Sleutels die een maand niet zijn
  aangeraakt worden opgeruimd. `PYTHON_TOOLING_CACHE=none` zet het uit. Gemeten: eerste run 14 s
  voor drie gelijktijdige jobs, warme run 1 s.

- **De startpagina haalt van geen enkele feed meer tracks op.** Na 0.65.3 vroeg Home nog steeds
  tien tracks per band-mix op voor een genretint, en een rij van tien voor de Release Radar —
  vier feed-builds voor een scherm waar niemand die tracks leest. Een kaart is een deur; wat
  erachter zit laadt pas als je hem opent. De Release Radar is nu de eerste kaart in dezelfde rij
  als de vijf daily mixes, onder de kop "Voor jou"; de band-kaarten houden hun vaste kleuren, de
  artiestkaart haalt alleen nog zijn foto. Op de telefoon rendert "Overzicht" voor radar en/of
  mixen die ene kaartenrij, en de radar-tegel beschrijft zichzelf met zijn eigen tekst in plaats
  van zijn eerste track. De enige `/api/feeds`-aanroep die Home nog doet is de lijst zelf.

- **Een afgekeurde "artiest" als `001` zette bijna de hele bibliotheek in de retag-wachtrij.**
  Een afkeuring raakt nu alleen de nummers die die naam echt als artiest hebben, in plaats van
  elk bestand met dat cijfer ergens in het pad.

- **Een regelwijziging wordt nu eerst verwerkt, niet pas als de tagger toevallig langs die map
  komt.** Een herstart of deploy zet de wachtrij niet meer terug naar het begin.
## Global Version 0.66.0 (2026-09-18)

- **Advies bij Genre Curatie.** De wachtrij stond op 821 genres, en het meeste daarvan is
  mechanisch te herkennen: twee genres met een schuine streep ertussen (`Frenchcore/Terror`,
  ook `\` en `,`), aan elkaar geplakt (`Jungleterror`), samengetrokken (`Upterror` is het begin
  van `Uptempo Hardcore` plus heel `Terror`; `Frenchtempo`), verkeerd gespeld (`Harddcore`,
  `Oldksool Rave`), met ruis erbij (`Hardstyle 2018`, `Happy Hardcore Classics`, `Add "uptempo"`),
  of helemaal geen genre — een artiest, een label, een woord (`Tafelpoot`). Naast elke naam in de
  wachtrij staat nu een **advies** met de redenering en een zekerheid: "vervangen door Uptempo
  Hardcore + Terror", "verwijderen", of niets, want `Energycore` leest als een genre en matcht
  nergens op, en dat blijft mensenwerk. Het woordenboek is je eigen eerdere werk: de goedgekeurde
  genres, elke correctie die al gemaakt is (`Vocal Trance → Trance` leert dat `vocal` een
  bijvoeglijk woord is dat je weglaat), de afgekeurde namen, en de artiest- en labelkoppelingen
  van de taggerpagina — `Dr Peacock` in het genreveld is een artiest die aan Frenchcore hangt,
  dus dat is het advies; een artiest zonder koppeling wordt "verwijderen, koppel hem op de
  taggerpagina". "Overnemen" per rij, "Advies opvolgen" per pagina voor alles met minstens 60%
  zekerheid; een advies doet nooit iets uit zichzelf, en een analyse raakt geen enkele beslissing.
  Droog gedraaid op de echte wachtrij: 126 vervangingen, 172 splitsingen, 372 verwijderingen,
  151 zonder advies. `POST /api/rules/genres/analyze`, `GET /api/rules/genres/summary`,
  `rules_genre_proposals` (`migrate_v27`), drempels onder `genre_curation_analyzer` in de config.
- **De genrelijst op de taggerpagina toont alleen goedgekeurde genres.** `GET /api/rules` gaf
  de hele `rules_genres`-tabel terug, dus het Genre Overzicht telde 1.767 rijen en de keuzelijst
  bij "artiest/label koppelen aan genre" bood ook afgekeurde en nog te beoordelen genres aan.
  Nu alleen `white`; de playlist-genrefilter gebruikt dezelfde lijst en gaat mee.

- **Genre Curatie is nu de plek voor alles rond genres; het Genre Overzicht van de taggerpagina is
  weg.** De pagina onder Curatie › Genres heeft vier onderdelen: de **wachtrij** (met het advies
  van hierboven), **Genres** (elk goedgekeurd genre met aantal nummers, hardheid, waar het onder
  valt en hoeveel artiest- en labelregels erop wijzen; Bewerken opent de genrepagina), en twee
  regelpanelen **Artiest → genre** en **Label → genre**: zoeken op naam óf genre, sorteren op
  bereik, toevoegen met een naam uit de bibliotheek en een goedgekeurd genre (een dubbele regel
  wordt geweigerd vóór de knop), verwijderen, en per rij wie de regel maakte en hoeveel nummers
  hij raakt; een regel voor een naam die niet meer in de bibliotheek staat krijgt een label. De
  taggerpagina houdt alleen nog wat van de tagger is — rescan en retag — en wijst naar Genres.
  Het oude "Genre Overzicht" toonde de hele `rules_genres`-tabel, afgekeurde en nog te beoordelen
  genres incluis, en de koppelkeuzelijst bood die ook aan. `GET /api/rules/artist-genres` en
  `label-genres` geven per regel nu ook `artist_id`/`label_id`, `track_count`, `created_at` en
  `created_by`; `GET /api/curation/genres` is nieuw en levert het overzicht.
## Global Version 0.65.3 (2026-09-18)

- CI runs what a push actually touched. A feature branch no longer gets a branch pipeline: its
  first push — the one before the MR exists — ran the entire file (66 job minutes for an 11-file
  frontend change) because a new branch has no commit to diff against, and the MR pipeline that
  followed seconds later ran the 13 jobs that mattered. A push to master, whose tree is identical
  to the release tip that just passed, now runs only the `release:*` sequence instead of re-testing
  backend and server first; the tag and the back-merge no longer wait twenty minutes for that.
- A mobile job that times out no longer leaves its Gradle container running. The runner killed the
  job's shell but not its `docker run`, and the orphan's daemon held the shared Gradle lock, so
  every mobile job on that runner died in sixty seconds with "Timeout waiting to lock journal
  cache" for the next hour. Containers carry a `ci.job` label and `after_script` removes them,
  with `RUNNER_SCRIPT_TIMEOUT` set so that step also runs on a timeout.

- **De startpagina laadde seconden en de onderdelen hielden elkaar op.** Release radar, de
  vijf daily mixes en de presets kwamen pas tegelijk in beeld, en elk van de feeds kostte de
  server seconden. Twee oorzaken (`docs/designs/feeds/home-load.md`). Aan de serverkant rekende
  elke feed-aanroep alles opnieuw uit: `GET /api/feeds` loste het luisterprofiel zeven keer op
  (één keer per policy, telkens dezelfde 90 dagen `scrobble_listens`), en de drie
  band-mixes bouwden voor een kaartkleur een volledige feed, tot en met de hele bibliotheek als
  kandidaat wanneer het venster verruimd werd. Eén startpagina was elf profiel-berekeningen.
  Aan de clientkant wachtten songs en sets op de radar (`Promise.all`), de mix-kaarten op alle
  drie de band-feeds én de artiestfoto, en zaten sessiecheck, instellingen en presets in
  dezelfde wachtrij van drie achter een feed-build — de wachtrij was gemaakt voor de LMS-proxy,
  waar deze aanroepen sinds 0.65.1 niet meer langs komen. Nu: het profiel wordt per aanroep één
  keer opgelost; elke feed en de feedlijst worden per luisteraar per dag opgeslagen in
  `feeds_snapshot` (de daily mixes zijn per ontwerp dag-stabiel, de radar wordt elk uur ververst,
  een gewijzigde instelling maakt alles direct oud) en een achtergrondlus `feeds-refresh` houdt
  ze voor iedereen met een luisterbeurt in de laatste dertig dagen alvast warm; een uitsluiting
  wist de snapshots van die luisteraar. `?limit=10` is voortaan de kop van dezelfde ranking als
  de pagina waar de rij naartoe linkt, niet een tweede verdeling over tien plaatsen. De client
  toont elke rij zodra die er is, tekent de mix-kaarten meteen uit de feedlijst met de vaste
  kleuren en vult genretint en artiestfoto later los in, en houdt twee wachtrijen: drie plekken
  voor wat nog via de LMS-proxy loopt, acht voor wat rechtstreeks naar MuMa gaat.
  `X-MuMa-Feed-Source` op een feed-antwoord zegt of het uit de snapshot kwam of live gebouwd is.
- **`verify_api_key` in `routers/users.py` blokkeerde de event loop.** De dependency was
  `async def` en riep de synchrone `verify_token` (een databaseronde) rechtstreeks aan, dus elke
  presets- of instellingen-aanroep hield alle andere verzoeken op tot de sleutelcheck klaar was.
  Nu een gewone `def`, zoals `feeds.verify_api_key` al was; de rbac-, scanner- en
  tagger-wrappers gaan mee.

- A release is cut in two pushes: the empty branch first with `-o ci.skip`, the stabilize commit
  second. GitLab evaluates every `changes:` rule as true on the first push of a new branch, so
  cutting and stabilizing in one push ran `muma:images`, `server:lint`, the integration and e2e
  jobs on a commit that touched only VERSION and the changelogs — the very jobs the CI comment
  claimed a release skipped. Nothing in the pipeline changed; the runbook and the comment now
  describe what actually happens.
## Global Version 0.65.2 (2026-09-18)

- **Het openen van de startpagina gaf 503's op vrijwel elke MuMa-aanroep.** Elke `/muma/api`-call
  loopt via de LMS-proxy, die niet meer dan de helft van zijn HTTP-threads aan MuMa laat wachten
  en de rest weigert met `Too many requests to MuMa in flight`. Op productie (8 cores) is die
  grens vier; de startpagina vuurde er een stuk of twaalf tegelijk af — sessiecheck,
  accountinstellingen, genretinten, feedlijst, release radar, drie daily mixes,
  artiestafbeeldingen — elk vanuit een eigen module met een eigen limiet, samen ruim erover. De
  weigeringen werden bovendien in de maat opnieuw geprobeerd, zodat ze elkaar opnieuw troffen.
  De web-UI houdt nu één wachtrij voor alle MuMa-aanroepen bij elkaar (drie tegelijk, zodat de
  speler zijn eigen plek houdt), probeert een weigering met jitter tot ruim vijf seconden opnieuw
  en vraagt de artiestafbeelding via diezelfde wachtrij op. Van de proxy hoort een gebruiker niets
  te merken, of het nu één of honderd aanroepen zijn. LMS krijgt daarnaast een vaste pool van
  zestien HTTP-threads in plaats van "aantal cores", wat de proxygrens op productie van vier naar
  acht brengt.

- **Gewone MuMa-aanroepen gaan niet meer door LMS heen.** De reverse proxy stuurt `/muma/api/…`
  nu rechtstreeks naar MuMa; alleen wat LMS zelf implementeert (login, bibliotheekbeheer,
  artiestafbeelding en artiest-id voor de speler, track-refresh, `/muma/users/`) blijft bij LMS.
  De LMS-proxy hield per aanroep een Wt-thread vast, stuurde ze één voor één door en weigerde
  boven de helft van zijn pool — de oorzaak van de 503's bij het openen van de startpagina, en
  een grens die bij elke nieuwe aanroep op een scherm opnieuw in beeld kwam. MuMa controleert de
  `X-API-Key` zelf; LMS voegde daar niets aan toe behalve de flessenhals. Een nieuwe CI-job
  (`muma:proxy-routing`) draait de echte nginx-config tegen stubs en bewijst per route waar die
  heen gaat. Wat wél via LMS blijft lopen krijgt bij een weigering nu een `Retry-After`, en de
  web-UI wacht precies zo lang. De job-endpoints van MuMa (`/api/jobs/register`, `/active`,
  `/history`) vragen voortaan zelf een sleutel; ze leunden op de check die LMS ervoor deed.
## Global Version 0.65.1 (2026-09-17)

- **Een radiokanaal bewerken of verwijderen in Beheer gaf een 405.** De proxy tussen de webkant
  en MuMa maakte van elke PUT en DELETE een POST. Hij stuurt nu het echte werkwoord door.
## Global Version 0.65.0 (2026-09-17)

- De speler in de app laat zien via welke uitvoer je luistert en opent met één tik de
  uitvoerkiezer van Android.

- De web-UI wordt bij elke wijziging op desktop en telefoon gerenderd en vergeleken met een vaste
  set schermafbeeldingen, zodat een kapotte layout opvalt voordat hij live staat.

- Startscherm-tegels tonen nu wat er te zien is (leeg, mislukt of nog aan het laden) in plaats van
  altijd dezelfde lege tekst, en een oneven aantal tegels laat geen halve rij meer over. De
  "onlangs"-rijen zijn compacte lijstjes geworden. Bladeren opent op het rooster; geavanceerd
  zoeken zit achter een filterknopje naast het zoekveld.

- Home toont nu "Jouw artiesten deze maand" en "Jouw labels", gebaseerd op je
  luistergeschiedenis van de afgelopen maand.

- Het startscherm van de telefoon toont nu een "Memories"-rij per jaar en, als er verder niets te
  zien was, één rij met recente nummers of sets.

- **De importer blijft van downloads af die nog bezig zijn.** Een bestand dat de browser nog
  schrijft wordt overgeslagen tot het af is, in plaats van half uitgepakt te worden.

- De speler toont bij een track zonder cover nu de artiestfoto of anders de titel op een gekleurd
  vlak in plaats van altijd hetzelfde logo, en het scherm krijgt een vleugje van de genre-kleur in
  plaats van vlak zwart.

- De speler op de telefoon toont nu wat hierna komt, meer van dezelfde artiest en andere versies
  van hetzelfde nummer, direct onder de bedieningsknoppen.

- De speler op de telefoon heeft een opgeruimde koptekst zonder hoofdletters, genres en label als
  tikbare pilletjes die niet meer afkappen, één ⋮-menu voor artiest/album/wachtrij/songtekst/
  details, en grotere sterren en iconen.

- Bladeren toont nu een "Recent"-rij met de laatst geopende artiesten, genres, labels en meer; de
  speler noemt de echte bron van de wachtrij in plaats van steeds het album.
## Global Version 0.64.1 (2026-09-16)

- **Een andere taal kiezen werkt weer in de app** — het scherm ververst en komt in de gekozen
  taal terug, in plaats van in de oude.
## Global Version 0.64.0 (2026-09-16)

- Web en telefoon bieden dezelfde bibliotheekingangen in dezelfde volgorde; de telefoon heeft er
  "Nummers"/"Sets" bij en "Luisteren" heet nu "Luisterstatistieken".

- Beheer heeft nu Artiestcuratie: per naam goedkeuren, afkeuren of samenvoegen, met een advies
  erbij ("verwijderen", "samenvoegen met Angerfist") en een knop om dat advies per pagina op te
  volgen.

- Beheer › Curatie heeft nu een pagina per soort taggerinput: Labels, Festivals (met
  spellingen en editiedatums) en Lineups (plakken, controleren, opslaan) zijn erbij.

- De drie spectrum-dagelijkse-mixen (Zachter/Middenin/Harder) gebruiken nu een vaste hardheidsgrens
  in plaats van de eigen luistergeschiedenis, zodat veel uptempo draaien "het midden" niet meer
  verschuift.

- Home toont nu vijf dagelijkse mixen naast elkaar (zacht/midden/hard, plus de artiest en het
  label van de dag) in plaats van één.

- **`muma-soundcloud-worker-full-once` is uit de stack.** De eenmalige volledige SoundCloud-sweep
  (`--no-break-on-existing`, zonder `--repeat`) stond sinds 0.27.0 voor niets: de downloader doet
  zelf elke `deep_sweep_days` een deep pass, en juist het uitzetten van break-on-existing was wat
  de 429's opleverde. De container stond als "offline" op het Beheer-overzicht en als vaste
  uitzondering in de nachtelijke check; beide zijn weg. `--remove-orphans` bij de volgende deploy
  ruimt hem op prod op.

- Bij je eerste bezoek loopt MuMa met je door de belangrijkste instellingen; komt er later een
  instelling bij, dan zie je alleen die. De handleiding staat onder Instellingen en in het
  profielmenu.
## Global Version 0.63.0 (2026-09-16)

- **Vijf daily mixes in plaats van één.** `rules_genres` kreeg een `hardness`-kolom (0-100,
  bewerkbaar op de genre-edit-pagina naast de hiërarchie): geseed met een handmatige lijst
  ankers (Deep House 10 tot Speedcore 100) en overgeërfd via `rules_subgenre_hierarchy` voor
  elk genre zonder eigen anker. Een track leent, als hij zelf geen gescoord genre draagt, de
  hardheid van zijn label, dan van zijn artiest, dan van zijn tempo. `GET /api/feeds` somt nu
  zes tegels op met titel en subtitel: `daily-mix-soft`/`-mid`/`-hard` verdelen de eigen
  luistergeschiedenis in drie tertielen (Zachter, Middenin, Harder), `daily-mix-artist` en
  `daily-mix-label` draaien dagelijks door de top 10 artiesten/labels — welke van de tien het
  wordt, bepaalt een hash van gebruikersnaam en datum, niet een toevalsgenerator. `daily-mix`
  blijft de klassieke, ongefilterde mix — geen band, dus een track zonder gescoord genre verliest
  er nooit zijn plek door — zodat auto en telefoon niets hoeven te wijzigen. Een band die na het
  verruimen van het releasevenster (90 → 365 dagen → geen venster) nog te weinig kandidaten heeft,
  vult de resterende plekken aan met tracks zonder bekende hardheid in plaats van leeg te blijven;
  het aantal zo aangevulde plekken staat in de respons (`filled_from_unknown`).

- De tegels op Home en Favorieten zien er weer strak en gekleurd uit, zoals in Bladeren. De groet
  boven Home is op de telefoon weg.

- The phone's full-screen player again shows genre, release date and label under the track, and a new details button opens a track info sheet (cover, chips for genre/label/festival/mood, technical details, artist/album navigation) matching what the retired Kotlin player offered -- plus a "Song" button that jumps straight to every version of the current track.

- De Nummers/Sets-schakelaar op de telefoon staat nu in de bovenbalk, naast zoeken en je profiel.
  De telefoon-schermen zijn ook wat compacter geworden.

- Release Radar en Daily Mix laden nu weer op alle apparaten.
## Global Version 0.62.0 (2026-09-15)

- **Over-pagina toont nu alle versies**: server, API en webinterface.

- **De app opnieuw openen leverde soms lege lijsten en foutmeldingen op** — een serverthread
  bleef na een race op je login-token elke aanvraag afwijzen. Opgelost.

- **De webspeler kent geen "Terug naar de klassieke interface" meer.** De knop op het
  inlogscherm en de rij in Instellingen → Apparaat riepen `switchToLegacyUi` aan op de telefoon;
  die interface bestaat sinds muma-mobile 7.0.0 niet meer, dus de knop, de rij, de groep
  "Interface" op de Apparaat-tab en de plug-in-methoden `switchToLegacyUi`/`openLegacySettings`
  zijn uit de shell-laag gehaald.

- **Telefoon: onderbalk Home | Bladeren | Favorieten**, startscherm met blokjes voor Memories,
  Release radar, Daily mix en Favorieten, een detailblad per nummer via "⋯", de instelling
  voor 2 of 3 regels per nummer, en compactere instellingen.

- **Geavanceerd zoeken.** Zoek op meerdere genres, artiesten, labels, festivals en jaren
  tegelijk, met rating en sortering, en bewaar het als snelkoppeling op je startscherm — en in
  de auto. Bestaande snelkoppelingen zijn nu ook te bewerken.
## Global Version 0.61.0 (2026-09-14)

- De "Apparaat"-instellingen zijn compleet: netwerk, cache, auto-koppeling en cachelocatie kiezen
  kan nu allemaal zonder het oude scherm te openen, en een deel van de instellingen volgt voortaan
  het account op elk apparaat.

- Instellingen → Over MuMa legt nu uit hoe de automodus aangaat.

- Grondwerk voor de toekomstige app-schil: elk verzoek aan de server loopt nu via één plek in de
  code. Aan wat je ziet of hoort verandert niets.

- Inside de Android-app draait de nieuwe interface nu op de bestaande afspeeldienst: de webspeler logt zichzelf in met de server en het account die op de telefoon staan, geeft de wachtrij aan de notificatie en Android Auto door, en vindt na een herstart van de WebView zijn plek in het nummer terug. In de browser verandert er niets.

- De app heeft weer een instellingenscherm voor downloads, streamingkwaliteit, koptelefoon- en
  bluetoothgedrag en automodus, nu in de nieuwe interface zelf.

- **Een crashrapport uit de nieuwe interface leest nu als een verhaal in plaats van een leeg
  logbestand.** Navigatie, afspelen, wachtrijwijzigingen, waarderingen, downloads, in- en uitloggen
  en instellingen schrijven allemaal één regel naar hetzelfde actielogboek dat de Kotlin-app al
  gebruikte; een JavaScript-fout die de app nooit toonde, komt er nu ook met stacktrace in terecht.
  Een rapport vermeldt voortaan ook of het uit de webinterface of de klassieke app komt, welke
  frontend-build draaide en welke WebView hem toonde.

- In de app is de muziek die je gedownload hebt nu zonder verbinding te doorbladeren en af te spelen — nummers, sets, albums, artiesten, genres, labels, favorieten en zoeken komen van de telefoon zodra de server niet bereikbaar is — met een eigen Downloads-pagina die per album en per set laat zien wat er staat, hoe groot het is en hoe ver een download is, een downloadteken in de nummerlijst en een maatvraag voordat je een set van honderden megabytes binnenhaalt. In de browser verandert er niets.

- De speler toont nu songtekst wanneer LMS die heeft: een knop naast de wachtrij op het
  bureaublad, een bottom sheet in "Nu speelt" op de telefoon.

- De minispeler blijft op de telefoon even hoog, ook bij een nummer zonder hoes.

- De app toont na een update kort wat er veranderd is in plaats van de oude setup-wizard te
  openen; bij een nieuwe installatie verschijnt niets.

- **Afspelen op de telefoon-app kon blijven hangen op 0:00 na een wachtrijwijziging.** Nu niet meer.

- **"Toevoegen aan wachtrij" deed niets in de nieuwe interface op de telefoon.** Het toegevoegde
  nummer gaat nu echt de wachtrij in, zonder dat het spelende nummer opnieuw begint.

- **De knop "Sets" onderin de app navigeerde niet.** Nu wel.

- Een tik op de minispeler opent op de telefoon nu een "Nu speelt"-scherm met cover, sterren, seekbar
  en alle afspeelknoppen, met een eigen wachtrij-bottom-sheet.

- **Management en Bibliotheek toonden soms "geen verbinding" terwijl de telefoon online was.** Eén
  mislukte aanvraag zet de app niet meer blijvend offline.

- **De app is dichter bevolkt op een telefoon.** Home scrollt nu horizontaal per rij in plaats van
  verticaal per twee kaarten, overzichten tonen meer per scherm, en een ontbrekende cover valt niet
  langer op als een groot wit vlak.

- Op de telefoon nemen de filters van Songs, Sets en Playlists niet langer een half scherm in voordat de eerste rij komt. Genre, Jaar, Rating, Sorteren en een Ongewaardeerd-schakelaar staan nu in één horizontaal scrollbare rij chips; een actieve chip toont zijn waarde en is groen gevuld, met een × om hem te wissen. Een tik opent een van onderen inschuivend paneel (nieuw `BottomSheet.svelte`) met de opties, in plaats van een `<select>`. Zoeken is een loep-chip die uitklapt in plaats van een altijd zichtbaar veld. Playlists krijgt dezelfde aanpak: Favorieten/Alle/Van mij/Openbaar/Privé als chips in één rij, een sorteerchip met veld én richting in het paneel, en het aantal staat nu in de sectieregel ("296 playlists") in plaats van los rechts te zweven. De nummerlijst toont geen "TITLE"-kolomkop meer op de telefoon en de sterren staan onder de artiestnaam. Desktop blijft ongewijzigd.

- De navigatie op de telefoon is nu Spotify-stijl: onderaan staan alleen nog Home, Zoeken en Bibliotheek — Songs/Sets is geen tab meer maar een modus-knop boven Home, Zoeken en Bibliotheek, Downloads is een keuzeknop in de Bibliotheek-tab geworden en Beheer zit in het profielmenu. De Zoeken-tab toont, zolang er niet gezocht wordt, een raster met alle sidebar-secties (genres, labels, podcasts, festivals, jaren, lineups, artiesten, albums, memories, geschiedenis, luisterstatistieken, favorieten) zodat niets van de desktop-sidebar op de telefoon onbereikbaar blijft. De desktop-indeling verandert niet.

- Now Playing op de telefoon ligt nu echt bovenop: sluitknop, "speelt uit" en de knoppen
  onderin zijn weer zichtbaar en bedienbaar.

- De wachtrij op de telefoon is weer een gewone lijst: geen reuzenhoezen, geen zijwaarts
  scrollen, en verwijderen/downloaden per nummer direct zichtbaar.

- Je presets (Random Uptempo, Recent Hardstyle, …) staan nu bovenaan het startscherm van de
  webspeler en de nieuwe interface op de telefoon. Nieuwe maak je met "Opslaan als preset" op
  een gefilterde lijst.

- **Uitloggen in de nieuwe interface op de telefoon werkt nu echt.** Voorheen leek de knop dood:
  na het "uitloggen" was je meteen weer ingelogd.

- Playlists werken nu ook zonder verbinding, net als de rest van de bibliotheek. Een oude,
  ongebruikte kopie van de "alleen via wifi downloaden"-instelling is opgeruimd.

- MuMa Voice werkt nu ook in de nieuwe interface: een microfoon op het zoektabblad, en dezelfde
  vraag-en-antwoord-flow als op de telefoon als een naam dubbelzinnig is.

- De webspeler is van binnen opgeruimd: het afspelen zelf staat nu los van het scherm eromheen,
  zodat de telefoon-app er later dezelfde code voor kan gebruiken. Aan wat je ziet of hoort
  verandert niets.

- Sets krijgen ±30 s-knoppen, een h:mm:ss-tijdweergave en een sleepbare seekbalk in de speler, en
  onthouden voortaan waar je gebleven was — op elk apparaat.

- De webspeler heeft nu een rijscherm: grote knoppen, sterren om te beoordelen en snelle
  genre-mixtegels, dat zelf opent zodra de telefoon een gekoppelde auto ziet.

- Radio en het nieuws van het uur werken nu ook op de telefoon in de nieuwe interface.

- Shuffle en herhalen werken nu ook echt in de nieuwe interface op de telefoon, en de muziek stopt
  niet meer zomaar aan het einde van een wachtrij met herhalen aan.

- **In de nieuwe interface op de telefoon begon een aangetikt nummer niet te spelen.** Nu wel.

- **Mappen met `.mp3` in de naam worden niet langer als nummer ingelezen.** Ze leverden elke
  tagronde dezelfde foutmelding op.
## Global Version 0.60.2 (2026-09-11)

- **LMS stierf zodra een andere schrijver zijn database vasthield.** De verbinding zette
  `journal_mode=WAL` en `synchronous=normal`, maar geen `busy_timeout` — dus stond die op nul, gaf
  SQLite bij elke botsing meteen `SQLITE_BUSY`, en bij het opstarten kwam dat als onafgevangen
  exception uit `ANALYZE`: proces weg, autoheal herstart, volgende opstart botst opnieuw. Twee
  achtergrondschrijvers van muma kostten de server op één dag 102 en 43 herstarts.
- `busy_timeout=15000`: LMS wacht nu tot vijftien seconden op een slot in plaats van te sterven. WAL
  laat lezers al altijd door, dus dit serialiseert alleen ooit twee schrijvers — en een schrijver van
  muma houdt het slot een paar seconden, niet vijftien.
- Een rating of scrobble vanaf de telefoon mislukte tien minuten per uur, zolang muma op de
  achtergrond zijn versie-model naar de server schreef. Die sync houdt het slot van de server nu
  niet meer vast.
## Global Version 0.60.1 (2026-09-11)

- **"Algemene API-fout", "Playback could not start", "Scrobble failed HTTP 500" — één oorzaak.** Elk
  geauthenticeerd verzoek deed een schrijftransactie op het auth-token: gebruiksteller ophogen,
  `last_used` bijwerken. Dbo versioneert die rij, dus twee verzoeken met hetzelfde token — het nieuwe
  startscherm van de app vuurt er meerdere tegelijk af — laden allebei versie 165, de tweede
  schrijver verliest, en dát verzoek wordt afgebroken met `Uncaught exception from handleRequest`.
  Negen keer in een uur op één token; om 08:55:36 drie binnen een halve seconde: stream, scrobble en
  cover art tegelijk.
- De schrijfactie gebeurt nu alleen als hij ertoe doet: een token met een gebruikslimiet houdt zijn
  teller, en `last_used` schuift hooguit één keer per minuut in plaats van bij elke aanroep. Al het
  andere blijft een leesactie.
- Verliest een verzoek die race alsnog, dan wordt dat genegeerd in plaats van het verzoek af te
  breken. De andere kant heeft dezelfde rij net bijgewerkt; het token was geldig toen we keken, en
  een aanroep laten mislukken over een boekhoudkundige botsing is de ene uitkomst die niet kan.
## Global Version 0.60.0 (2026-09-11)

- **Het startscherm van de app is instelbaar.** Onder Instellingen → Startscherm krijgt elke sectie
  één keuze — **knop**, **overzicht** of **uit** — plus hoeveel hij toont. Alles op knop vult samen
  één raster bovenaan (Memories, Release radar, Dagelijkse mix, favorieten, shortcuts, in vaste
  volgorde), alles op overzicht houdt zijn eigen kop eronder. Favorieten staan er nieuw bij en
  beginnen uit. `HomeLayout.resolve()` is een pure functie over de opgeslagen waarden, dus wat een
  bestaande gebruiker na de upgrade krijgt is te testen zonder Android: het oude memories-vinkje zet
  memories nog steeds uit, `home_shortcut_count` en `home_list_count` gaan ongewijzigd mee, en een
  waarde die de app niet kent valt terug op een standaard. Ontwerp in `docs/designs/home-sections/`.
- **Recent uitgebracht en Recent toegevoegd waren in 6.34.0 van het startscherm verdwenen.**
  `primary.xml` had vier vaste sectieslots en `MainFragment.render()` koppelde die op index aan de
  secties van de view model, dus de twee feeds namen de plekken van de twee recent-lijsten in — met
  hun "Meer"-knop, die daarna de verkeerde lijst opende. De slots zijn weg: er wordt er één
  geïnflate per sectie die de view model noemt, en de acties komen uit de sectie zelf.
- `HomeCard.key` was `type:itemId`, waardoor hetzelfde album dat zowel Favorieten als Shortcuts
  aanleveren één identiteit was en de diffing één van de twee knoppen liet vallen. De aanleverende
  sectie zit er nu in.
- De dagelijkse mix en de release radar hebben een eigen pagina op de telefoon
  (`trackCollectionFragment` met een `feed`-argument): MuMa's volgorde, geen filters eroverheen,
  niet sorteerbaar en geen paginering.
## Global Version 0.59.0 (2026-09-11)

- **De dagelijkse mix en de release radar staan nu ook in de web-UI en op de telefoon**, niet alleen
  in de auto. Op het startscherm staan ze bovenaan als twee rijen; "toon alles" opent de hele feed
  met een afspeelknop, op `/daily-mix` en `/release-radar`.
- **De rij die "Release Radar" heette op het webstartscherm was de radar niet.** Dat was
  `getSpotifyPlaylist?id=spotify:release_radar`: de hele bibliotheek onder tien minuten, gesorteerd
  op releasedatum — dezelfde lijst voor elke luisteraar, persoonlijk in naam alleen. MuMa's echte
  radar weet wat dit account draait en neemt de naam en de plek over. Het server-endpoint blijft
  bestaan voor wie het nog aanroept.
- Een feed die leeg terugkomt laat zijn rij weg in plaats van een kop boven niets te zetten. Leeg is
  een echt antwoord — er kwam deze week niets uit dat past — en dat hoort er anders uit te zien dan
  een lijst die nog laadt.

- **Productie wordt elke nacht om 02:00 nagelopen.** Nieuwe fouten worden beoordeeld en,
  als de oorzaak eenduidig is, als fix-MR klaargezet; elke nacht komt er één
  ntfy-bericht, ook als er niets was.

- **De lms.db-sync liep zes keer per uur in plaats van één keer.** Er draait een tweede
  LMS-instantie (`alpha`) die de migratie naar databaseversie 118 nooit heeft gedraaid. De
  herhaalpoging uit 0.55.0 zag daardoor elke ronde "server nog niet gemigreerd" en herhaalde de
  vólledige pass — 285.360 tracks, ook voor de server die net correct was weggeschreven. Zes keer
  per uur, tegen een database die de speler open heeft staan.
- Een herhaalpoging gaat nu alleen nog over de servers die daadwerkelijk zijn overgeslagen. De eerste
  ronde dekt alles, elke volgende noemt precies de instantie waarop gewacht wordt — en de
  waarschuwing daarna zegt welke dat is, in plaats van hoeveel het er waren.

- **De versie-sync legde de speler plat.** LMS sterft aan een vergrendelde database — een
  onafgevangen exception, het proces stopt — en de sync hield dat slot vast: elke ronde alle 285.671
  rijen herschrijven, met dertig seconden geduld per statement en vijftien seconden tussen elke
  nieuwe poging. Resultaat: **102 herstarts** en een onbereikbare bibliotheek.
- De rolverdeling was omgekeerd. Dit is een achtergrondtaak en LMS is de speler; als beide hetzelfde
  slot willen, hoort degene naar wie niemand luistert te wijken. De wachttijd gaat van dertig
  seconden naar twee, het aantal pogingen van tien naar drie, en de pauze ertussen van vijftien
  seconden naar een minuut — wachten in plaats van duwen. Wat blijft liggen kost niets: de volgende
  ronde schrijft dezelfde rijen.
- **En er wordt alleen nog geschreven wat verandert.** De `UPDATE` draagt dezelfde vier waarden
  nogmaals als voorwaarde, dus een rij die het al goed heeft wordt niet aangeraakt. Na de eerste
  ronde is dat vrijwel alles: 285.000 ongewijzigde rijen per uur herschrijven is wat deze taak
  überhaupt in het pad van de speler bracht.
- **Een mislukte sync liet zijn verbinding open staan.** `sqlite_conn.close()` stond ná de
  `try`-body, dus bij een fout werd hij overgeslagen en bleef de transactie hangen — een slot dat
  niemand meer losliet. Nu in een `finally`.
## Global Version 0.58.0 (2026-09-10)

- De release radar en de dagelijkse mix zijn nu te starten vanuit de auto. MuMa rangschikt de feed
  en kent zijn tracks alleen bij bestandspad; de server kent ze bij id. Het nieuwe
  Subsonic-endpoint `getSongsByPath` legt die brug — het lost bibliotheekrelatieve paden op naar
  afspeelbare songs, in de volgorde waarin ze gevraagd zijn, en laat een pad dat de server niet
  heeft weg in plaats van de hele aanvraag te laten mislukken.
- `library_tracks.release_date`, elk uur overgenomen uit de server (`ORIGINALDATE`, anders `DATE`)
  door dezelfde lms.db-pas die gebruikers, playlists en song-versies al synchroniseert. Beide feeds
  filteren op een releasedatum en lazen die tot nu toe uit `library_track_audio_features`, een
  kolom die de ml-analyzer vult: op productie stond die nul keer gevuld en dekte hij een kwart van
  de bibliotheek, dus zowel de radar als de dagelijkse mix gaf altijd nul tracks terug. Twee
  bestanden onder één track die het oneens zijn leveren geen datum op, en een datum die verdwijnt
  wordt teruggeschreven als NULL — anders blijft een track na een tagcorrectie voor altijd in de
  radar staan.

- **De releasedatum-sync had de bibliotheek elk uur leeggehaald.** Productie draait twee servers:
  `stable`, waar iedereen van speelt, en `alpha`, waarvan de database zes weken oud is en 330.153
  tracks bevat tegen 338.662, met 194.816 datums tegen 238.207. De sync draaide per server, net als
  de sync die gebruikers, playlists en song-versies naar elke server schrijft — dus wie het laatst
  draaide besliste, en alpha zou zo'n 43.000 datums wissen en de 8.500 tracks die hij nooit gezien
  heeft leegmaken. Een feit dat je *uit* de servers leest moet je over alle servers samen beslissen
  voordat je iets wegschrijft; dat is de omgekeerde richting van de syncs ernaast en vraagt de
  omgekeerde opzet. "Deze server kent dit bestand niet" en "dit nummer heeft geen datum" zijn nu
  twee verschillende antwoorden.
- **`library_tracks.release_date` kent drie toestanden en het verschil tussen twee ervan telt.**
  NULL betekent dat geen enkele server het bestand heeft — een gat, en de feed valt dan nog terug op
  de kolom van de ml-analyzer. De lege string betekent dat een server het bestand wél heeft en er
  geen datum is waar iedereen het over eens is; dat is een besluit, en de feed respecteert het in
  plaats van terug te vallen op precies de waarde die zojuist tegengesproken werd. Daarom leest
  `feeds/queries.py` nu een CASE en geen COALESCE.
- **Een jaartal naast een dagdatum is precisie, geen tegenspraak.** Een FLAC met `2026` en een MP3
  met `2026-09-04` zijn één release op twee precisies; `2019` naast `2026-09-04` is dat niet en
  levert geen datum op. De sync gooide het jaartal eerder weg vóórdat hij op tegenspraak controleerde.
- **De feeds in de auto deden niets na een herstart van de dienst.** Een tik komt binnen op de
  session-callback-thread, en daar werd de netwerkcall rechtstreeks gedaan: op de main thread levert
  dat `NetworkOnMainThreadException` op, wat de app opving als "lege feed" — een knop die stilletjes
  niets doet. Loopt nu via de service-scope, net als de sterren- en random-paden ernaast.
- De tweede feed-cache naast de repository is weg. Die kende dag noch server, dus na middernacht
  speelde "alles afspelen" de ranglijst van gisteren, en na het wisselen van account of server die
  van de vorige gebruiker — met de track-ids van de vorige server. De cache die overblijft is op
  slug, dag én server gesleuteld, en onthoudt een half opgeloste feed niet meer voor de rest van de
  dag.
## Global Version 0.57.1 (2026-09-10)

- **De sync gaf het op zodra LMS zijn database even vasthield.** Bij de deploy van 0.56.0 startte LMS
  zijn eigen scan, de database zat op slot, en de sync stopte na **één van de 285.332 tracks**.
  Daarna probeerde niets het opnieuw, want hij draaide alleen bij het opstarten — dus LMS werkte een
  dag lang met een verouderd beeld en toonde nog gewoon elke kopie van een nummer.
- Een lock is de server die werkt, geen fout. Een blok dat op slot loopt wordt nu afgewacht (tien
  pogingen, vijftien seconden ertussen) in plaats van de hele ronde weg te gooien, en de wachttijd op
  een statement gaat van 5 naar 30 seconden — vijf was precies te kort voor een scanstap. Een blok
  dat op slot blijft wordt overgeslagen en geteld; de volgende ronde schrijft dezelfde rijen.
- Een fout die géén lock is wordt niet afgewacht: wachten op een kapot schema helpt niemand en
  begraaft de echte melding.
- **En de sync draait nu in een lus, niet alleen bij het opstarten.** De versie-worker groepeert
  ongeveer 500 tracks per uur zolang hij achterstand heeft, en wat hij leert bereikte de server pas
  bij de volgende deploy. Elk uur, in te stellen met `LMS_DB_SYNC_SLEEPTIME`.
## Global Version 0.57.0 (2026-09-10)

- **Een Room-schema dat van vorm verandert zonder van versienummer te veranderen laat CI nu vallen.**
  `services/muma-mobile/app/schemas/identity-hashes.json` legt de identity hash van elk geëxporteerd
  schema vast, en `tests/ci/test_room_schema_versions.py` vergelijkt. Zo'n wijziging was tot nu toe
  een schone diff in een gegenereerd bestand, en de app merkte het pas op de telefoon van iemand die
  zijn cache al gevuld had.
## Global Version 0.56.0 (2026-09-10)

- **`canonicalOnly` is een filter in de query geworden, geen lus die pagina's bij elkaar scant.** De
  webspeler klapt rijen samen door in batches door te scannen tot een pagina vol is — dat moest, want
  de oude heuristiek was niet in SQL uit te drukken. `is_canonical` wel: één predicate in de gedeelde
  queryopbouw van `find_advanced` en `countAdvanced`, waardoor paginering, sorteren én tellen het
  onderling eens blijven.
- Het predicate laat een track zonder groepering expliciet staan
  (`is_canonical <> 0 OR work_id IS NULL`). Alleen op `is_canonical` filteren zou de helft van de
  bibliotheek laten verdwijnen zolang de worker zijn achterstand wegwerkt.
- Een `workId` schakelt het filter uit: alle versies van één nummer opvragen en samenklappen tot één
  ervan zijn tegengestelden, en dat mag niet van de volgorde van parameters afhangen.
## Global Version 0.55.0 (2026-09-10)

- **`getSongs` accepteert nu `workId`,** zodat ook de app alle versies van één nummer kan opvragen.
  Die filter zat alleen in `getSpotifyTracks`, en de app bladert via `getSongs` — een versielijst die
  alleen de web-UI kon opvragen zou de telefoon een canonical laten tonen waar hij niet langs kan
  kijken.

- **De lms.db-sync gaf het op als de server nog aan het migreren was.** Bij een deploy herstarten
  beide diensten tegelijk en muma wint meestal: hij synchroniseert vóórdat de server zijn eigen
  schemamigratie heeft toegepast, ziet geen versiekolommen en slaat over. Overslaan is juist —
  schrijven in een schema dat halverwege een migratie staat is precies wat je niet doet — maar er
  kwam daarna niets meer terug, dus de kolommen bleven leeg tot iemand de container met de hand
  herstartte.
- Dat gebeurde bij de deploy van 0.54.0: de sync sloeg over om 20:16, en zonder die handmatige
  herstart had die release een functie uitgebracht die stilletjes niets deed.
- De sync probeert het nu opnieuw zolang een database om die ene reden is overgeslagen: zes pogingen,
  een minuut ertussen, en daarna een waarschuwing met hoeveel servers nog niet klaar zijn. Alles
  anders — een vergrendelde database, een onbereikbare server, helemaal geen lms.db — is al
  best-effort binnen de sync zelf en krijgt hier bewust geen tweede ronde.
- De logregel zegt nu ook wélke server hij overslaat. Er draaien er twee, een stabiele en een alpha,
  en een regel zonder naam kost je de tijd om dat uit te zoeken.
## Global Version 0.54.0 (2026-09-09)

- **"Eén regel per nummer" gebruikt nu het oordeel van de server in plaats van twee gokken.** De
  schakelaar in de web-UI deed twee dingen tegelijk: LMS kreeg `deduplicate=true` en klapte rijen
  samen op een genormaliseerde artiest plus titel, en de browser deed daarna hetzelfde nog een keer.
  Beide telden hun score op, en dat is precies de omkering die het versiemodel moest wegnemen — een
  320kbps SoundCloud-rip (+5200) versloeg een officiële 192kbps radio-edit (+2500).
- Allebei groeperen ze nu op `work_id` en houden ze de versie die muma als canonical aanwees. De
  score dient alleen nog als tie-break voor een werk waarvan de winnaar nog niet herberekend is, en
  die score is die van de server, niet een tweede berekening.
- **Wat de server niet heeft gegroepeerd blijft staan.** Een track zonder `workId` krijgt een sleutel
  van zichzelf en verdwijnt dus niet. Dat is geen randgeval: terwijl de worker zijn achterstand
  wegwerkt draagt ongeveer de helft van de bibliotheek geen werk, en die verbergen zou de lijst legen
  van muziek die er gewoon is. Hetzelfde geldt voor een antwoord van een server die migratie 118 nog
  niet heeft gedraaid: een ontbrekende `isCanonical` betekent "wel tonen".
- 106 regels heuristiek uit `Spotify.cpp` en de volledige inhoud van `deduplicate.js` zijn vervangen
  door het toepassen van wat er al besloten was.
- Nieuw: `getSpotifyTracks?workId=<id>` geeft alle versies van één nummer, met afspeelbare id's — dat
  is wat de versielijst achter een regel straks nodig heeft. muma's eigen `/api/songs/{id}` kent
  paden en muma-id's, en daar kan de speler niets mee. Een `workId` zet dedupliceren uit, want anders
  klapt het antwoord terug naar de ene versie waar je juist langs wilde kijken.

- **LMS weet nu welke bestanden hetzelfde nummer zijn.** muma bepaalde dat al — het heeft de
  label-provenance en de downloadarchieven die beslissen welke versie wint, en LMS heeft geen van
  beide — maar het bleef in muma's eigen database staan. De server krijgt vier kolommen op `track`
  (`work_id`, `is_canonical`, `version_kind`, `version_score`, migratie naar databaseversie 118) en
  muma vult ze in dezelfde lms.db-ronde die al gebruikers, playlists en artiestafbeeldingen
  synchroniseert. Geen endpoint, geen API-sleutel, geen HTTP in het bladerpad.
- Het Subsonic-antwoord voor een nummer draagt `workId`, `isCanonical` en `versionKind` mee. Er wordt
  **niets gefilterd**: de web-UI heeft juist alle versies nodig om ze tot één regel te bundelen en de
  rating en genres van die bundel op te tellen. Additieve velden; bestaande clients merken niets.
- **De brug is het bestandspad**, want een LMS-track-id en een muma-track-id hebben niets met elkaar
  te maken. `library_paths.candidate_paths()` kent elke schrijfwijze die het proberen waard is en
  wordt hier hergebruikt in plaats van een tweede matcher — twee kopieën van die regel die uit elkaar
  lopen is precies hoe gespiegelde ratings ooit op een dood id belandden.
- **Alles wat onbekend is blijft zichtbaar.** Een track die muma nog niet heeft gegroepeerd — op elk
  moment ongeveer de helft van de bibliotheek, terwijl de worker zijn achterstand wegwerkt — houdt
  `is_canonical` op 1 en krijgt een lege `work_id`. Hetzelfde voor een pad dat niet matcht. Een
  filter hierop moet falen richting een bestand twee keer tonen, nooit richting muziek verbergen die
  bestaat.
- Een rij die eerder een antwoord kreeg wordt actief gecorrigeerd in plaats van met rust gelaten:
  zonder dat blijft een track die na een split zijn werk verliet voorgoed verborgen.
- De sync slaat een server die de migratie nog niet heeft gedraaid over in plaats van te falen — dat
  gat bestaat tussen het uitrollen van de images en de eerste start van de server — en een vergrendelde
  database kost deze ronde en niets meer.

- **De SAST-baseline gooide de onderbouwing weg die iemand er met de hand in had gezet.** Het hele
  bestand wordt bij elke `SAST_WRITE_BASELINE=1` opnieuw opgebouwd uit `REASONS`, maar de redenen
  staan óók in dat bestand — en dat is waar je ze leest, dus daar werden ze bewerkt. Dat is twee keer
  misgegaan: één keer zo hard dat degene die het herstelde een waarschuwing voor de volgende lezer in
  het bestand achterliet, en op 2026-09-08 opnieuw, goed voor 36 regels audit-werk. Er stond geen
  enkele test op dit script, en dat is precies hoe hetzelfde ongeluk zich kon herhalen.
- Elke sectiekop draagt nu een stempel (`# --- <regel> --- [r:abc12345]`) van de tekst die de
  generator er zelf neerzette. Klopt de tekst nog bij dat stempel, dan mag hij vervangen worden — een
  reden bijwerken blijft dus een gewone bewerking. Klopt hij niet meer, dan heeft een mens er getypt
  en **weigert de generator te schrijven**: hij toont wat er verloren zou gaan en zegt dat het in
  `REASONS` thuishoort. `SAST_BASELINE_FORCE=1` overrulet dat en gooit het alsnog weg.
- Vergelijken met `REASONS` in plaats van met een stempel kan niet: dan is "iemand heeft hier getypt"
  niet te onderscheiden van "de reden is bijgewerkt", en zou elke normale bewerking de generator
  blokkeren.
- De vijf secties die alleen in het bestand stonden zijn naar `REASONS` verhuisd — de ntfy-URL, de
  LmsScanTrigger-noot, de audit van `SoundcloudArchive.py` en `events.py`, de geschiedenis van de
  tools-container van x3 naar x5, en de rechtenreden van de importer. Woord voor woord nagelopen: er
  is niets inhoudelijks verdwenen.
- `tests/ci/test_sast_baseline_rationale.py` pint het vast, inclusief een test die de baseline van
  déze repository leest en faalt zodra er weer een alinea in staat die een regeneratie niet kan
  reproduceren.

- **Een nummer heeft nu een eigen pagina met al zijn versies.** Route `/song/<id>`, in dezelfde vorm
  als de album- en artiestpagina: de canonical bovenaan, daaronder elke versie, allemaal direct
  afspeelbaar. De knop ernaartoe staat naast de songtekst-knop en verschijnt alleen bij een nummer
  dat de server heeft gegroepeerd — een knop naar een lege pagina is erger dan geen knop, en terwijl
  de worker zijn achterstand wegwerkt draagt ongeveer de helft van de bibliotheek nog geen werk.
- De pagina haalt de versies zelf op en leidt ze niet af uit de lijst waar je vandaan kwam. Dat moet
  ook: de regel die je aanklikte ís de versie die de server koos, en de andere waren samengeklapt
  voordat de browser ze zag. `getSpotifyTracks?workId=<id>` levert ze mét afspeelbare id's, wat
  muma's eigen versie-API niet kan — die kent paden en muma-id's, en daar heeft de speler niets aan.
- Een nummer met maar één versie zegt dat, en een mislukte oproep zegt dát het mislukte in plaats van
  een lege pagina te tonen. Subsonic meldt zijn eigen fouten met HTTP 200 en een fout in de body, dus
  de status in die body is het enige dat vertelt of het werkte.
## Global Version 0.53.0 (2026-09-09)

- Nieuwe imports komen binnen met dezelfde rechten als de rest van de bibliotheek, zodat het taggen
  en de backfills er daarna nog bij kunnen.

- Wat de downloader over een nummer te horen kreeg, wordt nu ook gebruikt als MuMa datzelfde
  bestand later opnieuw tagt.

- Afleveringen van een radioshow met dezelfde naam worden niet langer als versies van één nummer
  behandeld.
- Een SoundCloud-rip kan de officiële release waar hij vandaan komt niet meer verslaan.
## Global Version 0.52.0 (2026-09-08)

- **MuMa onthoudt nu wat een nummer zei toen het binnenkwam.** Tot nu toe overschreef de tagger de
  tags zonder iets te bewaren, dus een verkeerde regel was niet meer terug te zien.

- De backfill die artiestennamen uit NFO-bestanden herstelt, controleert vlak voor het schrijven
  opnieuw of het bestand nog steeds die naam mist, in plaats van te vertrouwen op een plan van uren
  eerder.

- **"Premiere" is geen artiest.** Een SoundCloud-titel begint vaak met een marker als PREMIERE of
  FREE DOWNLOAD, en die belandde als artiestennaam op de track — 9.188 keer, terwijl de echte
  artiest in de titel bleef staan. Elf van die markers staan nu op de negeerlijst en worden niet
  meer als artiest gekozen; bestaande bestanden worden bijgewerkt zodra de tagger ze opnieuw leest.

- **De importer gooit niets meer meteen weg.** Uitgepakte archieven, dubbele releases en
  onleesbare bestanden gaan een maand in quarantaine, zodat een verkeerde beoordeling terug te
  draaien is.

- **Wat in quarantaine gaat blijft nu ook uit de speler.** Gequarantainede dubbele releases konden
  via LMS alsnog in de bibliotheek opduiken.
## Global Version 0.51.0 (2026-09-07)

- **Pipelines belasten de server minder.** Zware bouw- en testjobs verhuizen naar het werkstation
  zodra dat aan staat, in plaats van naast GitLab te draaien.

- **Nummers van SoundCloud en YouTube tonen weer de artiestenregel zoals die geschreven stond.**
  "Lil Texas & Albino" werd overal uit elkaar getrokken tot twee losse namen en de oorspronkelijke
  schrijfwijze was nergens meer te zien.

- **Downloads bewaren nu wat SoundCloud en YouTube erover vertelden.** Genre, tags, omschrijving en
  de artiestcredits gingen tot nu toe verloren zodra het bestand binnen was.

- `GET /api/library/genres` geeft per genre een `tint` mee: de kleur waarin dat genre getekend
  wordt. De web UI en de mobiele app tonen een genre allebei als gekleurde tegel, en met een tabel
  aan beide kanten was Hardstyle vroeg of laat oranje op de ene plek en magenta op de andere — een
  verschil dat niemand ziet tot beide naast elkaar openstaan, en dat van geen van beide kanten te
  testen is. De kleur wordt afgeleid van de naam en niet opgeslagen. Additief veld; bestaande
  consumers merken niets.
- De genre-tegels in de web UI dragen die kleur nu. Een genre dat MuMa niet kent houdt de
  brand-kleur die de tegel altijd al had.

- Beveiligingsupdates voor de telegram- en importer-containers landen nu elke nacht in plaats van
  pas bij de volgende release.

- **Een release op een label met één stijl kreeg geen genre meer mee.** De regel die het genre van
  het label overneemt stond wel klaar, maar werd voor labelreleases nooit gedraaid. Dat is hersteld.
## Global Version 0.50.0 (2026-09-07)

- **Nieuwe pagina "Luisteren".** Wat je gedraaid hebt, wanneer en hoe vaak — totalen, een tijdlijn,
  je luisteruren per dag en per weekdag, en je meest gedraaide tracks, artiesten en labels, over 30
  dagen, 12 maanden of je hele geschiedenis.
- De pagina is eerlijk over wat MuMa niet weet: 62% van de opgeslagen luisterbeurten is nooit aan
  een track gekoppeld en telt daarom wel in de totalen mee maar niet in de ranglijsten, en de
  luistertijd is een schatting. Allebei staan ze boven de grafieken in plaats van in een voetnoot.
## Global Version 0.49.2 (2026-09-06)

- Een track opnieuw laten inlezen raakt zijn genres niet meer kwijt.
- De scanner laat muziekbestanden nu met rust: hij leest ze alleen nog, en verwijdert of
  herschrijft er geen meer.
## Global Version 0.49.1 (2026-09-06)

- **Elke afgeronde map werd een eigen scanverzoek aan LMS.** Zodra de melding in 0.49.0
  daadwerkelijk aankwam, logde LMS er vijf per seconde, urenlang — één per map die de tagger
  afrondde. Hij overleeft dat, want zijn eigen verzamelaar voegt de paden toch samen, maar elk
  verzoek bezet een Wt-thread en een uitgeputte Wt-threadpool is precies hoe deze server eerder
  de hele site 504's heeft laten geven. De wachtrij vertrekt nu als één verzoek met alle paden
  die er al in stonden, dubbele eruit. Er wordt nergens op gewacht: het punt van die wachtrij is
  dat een verplaatsing nooit blijft hangen op een muziekserver.
## Global Version 0.49.0 (2026-09-06)

- **Het bevestigen van een labelvoorstel kon een release in zichzelf stoppen.** `shutil.move`
  faalt niet als de bestemming al een map is: hij verplaatst de bron er *in*. De release komt
  dan één niveau dieper te staan, de scan indexeert hem twee keer, en niets meldt dat er iets
  misging. De mover van de importer leerde dat op 4 september; dit endpoint doet dezelfde
  aanroep en had die controle nooit. Op productie is het hier nog niet misgegaan — de 552
  mappen die zichzelf bevatten komen allemaal van de mover, van vóór die datum — maar de
  aanroep is identiek en de schade zou dat ook zijn. De regel staat nu op één plek,
  `services/common/Helpers/ReleaseFolder.py`, waar zowel de importer als music-manager bij kan:
  music-manager bevat `services/importer` niet, en dat is precies waarom de controle daar
  ontbrak. Botst de bestemming, dan verplaatst er niets, blijft het voorstel openstaan en telt
  de beheerpagina het apart in plaats van het als bevestigd op te tellen.

- **Wijzigingen kwamen niet in de muziekserver terecht tot de volgende volledige scan.** muma
  wist niet waar hij hem moest bereiken, en zei dat niet.

- **"Henk feat Kees" is terug te halen voor releases die al in de bibliotheek stonden.** Een nieuw
  script leest de originele schrijfwijze uit het NFO-bestand dat met de release meekwam.
## Global Version 0.48.0 (2026-09-06)

- **De back-merge naar develop faalde bij elke release op `muma:changelog`.** Dat script eist een
  fragment van elke merge request, met een uitzondering voor `release/*` en `hotfix/*` — maar niet
  voor de merge request die master terugbrengt naar develop. Die voegt per definitie niets toe: de
  fragmenten die hij zou moeten dragen zijn net door de release opgegeten. Het gevolg is groter dan
  een rood vinkje, want een back-merge die niet kan mergen blijft openstaan, en een openstaande
  back-merge onderdrukt de branch-pipeline van master — waarmee de eerstvolgende release zijn tag
  én zijn eigen back-merge verliest. `master` → `develop` is nu net zo'n uitzondering als een
  release-branch, met tests voor alle vrijstellingen erbij; een branch die alleen "master" in zijn
  naam heeft, valt er niet onder.

- **De release notes van de app worden niet langer onder de serverversie gezet.**

- **De muziekserver kan nu één map opnieuw inlezen in plaats van de hele bibliotheek.** Een
  verplaatste of hertagde map is binnen seconden zichtbaar in plaats van na uren, en de grote
  scan die daarvoor liep wordt gepauzeerd in plaats van afgebroken.

- **Nieuws afspelen in de webinterface mislukte nog steeds.** Het bulletin komt nu in seconden
  binnen in plaats van minuten.

- **Elke merge request van Renovate bleef rood op `muma:changelog`.** Het script eist een
  changelog-fragment van iedere merge request, en Renovate schrijft die niet — er is aan die kant
  niemand om aan iets te herinneren. Het gevolg was niet alleen een rood vinkje: de meeste van die
  merge requests horen zichzelf te mergen, en een gate die nooit groen wordt zet die automerge
  gewoon stil, zodat de bumps blijven liggen tot iemand ze met de hand `no-changelog` geeft.
  `renovate/*` is nu een vrijstelling zoals `release/*` en de back-merge dat al waren. Een
  dependency-bump die wél een regel verdient, is er een die iemand gelezen heeft, en die kan het
  fragment toevoegen zoals op elke andere branch.
## Global Version 0.47.0 (2026-09-06)

- **Bibliotheekbeheer toont voortaan "Henk feat Kees" in plaats van "Henk, Kees" waar dat bekend
  is.** Geldt voor nieuw getagde bestanden; bestaande bestanden krijgen het bij hun volgende
  tagronde.

- **Release Radar en Daily Mix, eerste versie.** De ranker leidt een smaakprofiel af uit je
  luistergeschiedenis, telt een luisterbeurt één keer op zijn diepste genre, en verdeelt de plekken
  over je genres in plaats van ze op score te sorteren -- anders vult het genre dat je het meeste
  speelt alle dertig plekken en zie je de rest nooit. Nog geen scherm: `GET /api/feeds/release-radar`
  en `scripts/feeds_dryrun.py` zijn wat er is, zodat de vensters op echte cijfers gekozen kunnen
  worden voordat er UI omheen komt.

- **Een verkeerd geconfigureerde muma-container kon ongemerkt de productieserver bevragen.** Dat kan
  niet meer: zonder expliciete LMS-instelling stopt de radio met een duidelijke melding in plaats van
  een adres te gokken.

- **117 niet-verwante nummers stonden als één song in de bibliotheek.** Nummers zonder bruikbare
  titel — leeg, of alleen een emoji — werden allemaal op één hoop gegooid. Ze krijgen nu elk hun
  eigen plek. Er is nog niets van te zien in de app: het versiemodel wordt achter de schermen
  opgebouwd.
## Global Version 0.46.0 (2026-09-05)

- **Wijzigingen worden voortaan per stuk vastgelegd en pas bij een release samengevoegd.** Dat
  voorkomt dat een regel onder de verkeerde versie belandt, wat eerder gebeurde zonder dat iets
  het merkte.

- **Een genreregel op een artiest of label werd opgeslagen maar niet toegepast.** De betrokken
  nummers worden nu vanzelf opnieuw getagd, en je ziet meteen om hoeveel bestanden het gaat.

- **Een melding dat er iets gedownload is, vermeldt nu de releasedatum.**

- **Een release die twee keer geïmporteerd werd, kwam in zichzelf terecht** en verscheen daardoor
  dubbel in de bibliotheek. Dubbele downloads worden nu herkend en opgeruimd; bij twijfel blijft
  alles staan met een melding.

- **De lege hoes in de webinterface toonde nog het Spotify-logo.** Dat is nu het MuMa-teken.

- **Nieuws afspelen in de webinterface mislukte, en blokkeerde daarbij tijdelijk de rest van de
  app.** Het bulletin komt nu meteen door.

- **Claude kan productie nu veilig uitlezen** — logs, containerstatus en de database — via een
  account dat op databaseniveau alleen mag lezen, in plaats van via een root-shell.

- **Het script dat het read-only databaseaccount aanmaakt kon niet draaien, en gaf soms stilletjes een
  leeg wachtwoord.** Twee onafhankelijke fouten, allebei zichtbaar geworden toen musicserver op
  2026-09-05 herstartte. Het root-wachtwoord werd gelezen uit `/tmp/.env.music-management`, en `/tmp`
  overleeft een reboot niet — de database was de hele tijd op en gezond, maar het bestand was weg. Er
  wordt nu eerst in de draaiende container gekeken (`docker inspect`), wat net zo goed "wat de stack
  echt gebruikt" is en wél een herstart doorstaat; het bestand blijft de terugval. En de
  wachtwoordgeneratie gebruikte `tr -dc ... | head -c 32`, wat onder `set -o pipefail` een val is:
  `head` sluit de pipe na 32 bytes, `tr` krijgt SIGPIPE en de pipeline eindigt op 141 — maar alleen
  soms, afhankelijk van of `tr` nog een keer schrijft voordat hij het merkt. De eerste run haalde het
  net wel, daarna niet meer, en het script stopte zonder één regel uitvoer. De invoer wordt nu vooraf
  begrensd en met `cut` afgeknipt, en een wachtwoord dat geen 32 tekens is laat het script hard falen.

- **Nummers tonen weer hun echte releasedatum in de web-speler en de tracklijst**, in plaats van
  alleen het jaar. De app deed dit al goed.
## Global Version 0.45.0 (2026-09-04)

- **Een archief met een enkele rare bestandsnaam liet de helft van zijn releases nooit binnen.**
  De uitpakker die de importer koos stopt bij de eerste naam die hij niet naar de taalinstelling
  van de container kan omzetten, en gooit daarmee de rest van het archief weg. In het weekpakket
  van week 34 waren dat 31 van de 44 releases. De importer probeert nu een andere uitpakker zodra
  de eerste faalt, en die leest zulke namen wel.
- **Een release die je twee keer downloadde bleef in de importmap hangen.** De tweede kopie kon
  niet hernoemd worden omdat de eerste er al stond, en dat werd elke ronde opnieuw geprobeerd.
  Zijn de twee mappen identiek, dan verdwijnt de dubbele nu vanzelf; verschillen ze, dan blijven
  ze allebei staan met een duidelijke melding.
- **De releasedatum-backfill kan nu op productie draaien.** Het script zat in geen enkele image,
  dus er was geen manier om het daar te starten. Het draait nu als eenmalige taak, en meldt
  vooraf welke bestanden de opslag weigert te laten schrijven -- precies waar de vorige poging
  op stukliep.

## Global Version 0.44.4 (2026-09-04)

- **Een artiest met een spatie in zijn naam gaf 400 op zijn eigen bewerkpagina.** De proxy in
  de server kreeg het pad al gedecodeerd terug van Wt en stuurde het zo door, met een echte
  spatie erin -- daar kan de API alleen 400 Bad Request op antwoorden, nog voor hij weet welke
  route je bedoelde. Het pad wordt nu opnieuw gecodeerd. Dit gold voor elke naam met een
  spatie, een `&` of een letter met een accent, dus ook voor labels en genres.

## Global Version 0.44.3 (2026-09-03)

- **Lineups bladeren nu per niveau: festival, editie, podium.** Elke map op een lineuppad is
  zelf ook een lineup, dus de lijst toonde het festival, elke editie en elk podium naast
  elkaar -- 393 kaarten die grotendeels hetzelfde zeggen. Web en app tonen nu één niveau
  tegelijk, met "Alles van ..." bovenaan om een festival of editie in zijn geheel af te
  spelen. Zoeken doorzoekt alle lineups tegelijk en zet er het pad bij.

## Global Version 0.44.2 (2026-09-03)

- **Beheer en Instellingen hebben een knop terug.** Sinds de speler/beheer-schakelaar verdween was
  de vorige-knop van de browser de enige weg terug, en niets in beeld zei dat. De knop loopt
  diezelfde geschiedenis terug, en gaat naar de startpagina als je rechtstreeks op een beheer-URL
  binnenkwam.
- **De bibliotheek toont alleen de ingangen die de gekozen modus kan beantwoorden.** Podcasts en
  festivals zijn opnames en verschijnen alleen bij Sets -- de tagger schrijft geen van beide tags
  onder de tien minuten, dezelfde grens waar de nummers-modus onder zoekt. Labels en lineups gaan
  over releases en geboekte artiesten en staan alleen bij Nummers. Artiesten, albums, genres en
  jaren staan in allebei.

## Global Version 0.44.1 (2026-09-03)

- **De back-merge naar develop viel bij elke release om, zonder dat er iets mis was.** De job
  opende de MR en wachtte dertig seconden tot GitLab hem "mergeable" zou noemen, maar een MR
  van een seconde oud draait zijn eigen pipeline en die moet groen zijn -- dus die status is
  minutenlang `ci_still_running`. Hij zet nu GitLab's auto-merge aan en stopt: de merge gebeurt
  zodra de pipeline groen is, en alleen een echt conflict laat de job nog rood worden.
- **Waar festival-lineups vandaan komen staat nu opgeschreven** in `docs/festival-lineups.md`,
  inclusief de prompt die een line-uppagina in JSON omzet en waarom Partyflock en de eigen
  festivaltags allebei afvielen.

## Global Version 0.44.0 (2026-09-03)

- **De vorige-knop van de browser sloeg een pagina over.** Alles wat je binnen de app aanklikte --
  een label, een genre, een artiest, een album, een zoekresultaat -- veranderde wel het scherm maar
  niet de URL, dus van Labels naar een label en dan terug kwam je op de startpagina uit. Elk scherm
  heeft weer zijn eigen adres.
- **Vorige in willekeurige modus koos opnieuw willekeurig**, dus A naar F en dan vorige bracht je op
  een derde nummer. Willekeurig afspelen onthoudt nu welk spoor het aflegde.
- **"Nieuws van het uur" meldde dat er geen bulletin was terwijl er een klaarstond.** Een opname van
  tien minuten is ongeveer 15 MB en de proxy naar MuMa bufferde tot 10 MB, dus de overdracht brak af
  en kwam als een fout aan. De proxy heeft nu ruimte voor een opname.
- **Het aantal nummers dat een lijst per keer ophaalt is instelbaar** bij Instellingen > Interface,
  en volgt je account naar je andere apparaten.
- **Beheer staat onder je gebruikersnaam** in plaats van in een schakelaar links, en je verlaat het
  met de vorige-knop.
- **De pagina Labelvoorstellen ziet eruit als de rest van het beheer**; ze werd als kale tekst
  getoond omdat haar opmaak nergens gedefinieerd was.

## Global Version 0.43.0 (2026-09-03)

- **De app laadde geen enkele afspeellijst meer in.** Nummers aan de wachtrij toevoegen deed niets:
  honderd nummers erin, wachtrij bleef leeg, geen foutmelding, geen spoor in het log. De
  speler-sessie kende de app sinds de sprong naar media3 1.11 geen enkel commando meer toe, en
  media3 laat een commando dat niet is toegekend stilzwijgend vallen -- geen fout, geen antwoord,
  het verzoek verdampt. Onder media3 1.4.1 kreeg de app nog vanzelf de volledige set, waardoor
  dezelfde regel code jarenlang goed ging en bij de versiesprong ineens naar niets kantelde.
  Dezelfde fout zat in het bijwerken van de commando's bij het aan- of uitzetten van radio.
- **Een lineup mag nu per podium en per editie worden vastgelegd.** "Defqon.1", "Defqon.1 2014" en
  de RED-stage van die editie waren drie losse bestanden die dezelfde namen herhaalden. Een lineup
  is voortaan het pad naar zijn bestand, en elke map op dat pad is zelf ook een lineup: die van de
  editie over al haar podia, en die van het festival over al zijn edities. Geen artiestennaam staat
  nog twee keer opgeschreven, en bestaande platte bestanden blijven werken.
- **Een lineupnaam uit een verzoek werd rechtstreeks een bestandspad**, dus met `../..` kon je
  buiten de lineupmap wijzen. De naam wordt nu tegen die map opgelost en geweigerd zodra hij eruit
  stapt.

## Global Version 0.42.2 (2026-09-03)

Alleen de app, en alleen om één storing te kunnen aanwijzen.

- **De app meldt nu of het vullen van de wachtrij werkelijk is aangekomen.** Een diagnostiekrapport
  liet zien dat honderd nummers aan de wachtrij werden toegevoegd en dat die een milliseconde later
  nog steeds leeg was, terwijl de speler-sessie het verzoek nooit ontving. Zo'n verzoek wordt
  stilzwijgend weggegooid als de speler-verbinding weg is of als de app het recht mist om zijn eigen
  wachtrij te wijzigen, en geen van beide levert een foutmelding op. Daarom bleef dit onzichtbaar.
  Bij het toevoegen worden nu de verbinding, de betrokken rechten en de lengte van de wachtrij
  direct erna vastgelegd, zodat een volgend rapport aanwijst welke van de twee het is.

## Global Version 0.42.1 (2026-09-03)

Een correctie op 0.42.0. Aan de server verandert bijna niets; het werk zit in de app.

- **De app bewaarde alles onder gebruiker 0, en die bestaat niet.** Het inloggen las het antwoord
  van de server met een model waarin het account-id op de verkeerde plek werd gezocht. Het stond er
  dus niet in, en werd stilzwijgend 0 -- een nummer dat langs elke controle glipt omdat "onbekend"
  als -1 werd geschreven. Elk verzoek dat bij jouw account hoort ging daarna naar een gebruiker die
  niet bestaat: ophalen leverde niets op, opslaan mislukte. Favoriete genres, tegels op het
  beginscherm en app-instellingen werden daardoor nooit bewaard. Toestellen die het foute nummer al
  hebben opgeslagen worden bij de volgende keer inloggen vanzelf hersteld.
- **Een diagnostiekrapport beschreef altijd de verkeerde sessie.** Om bij Instellingen te komen moet
  je een scherm dat blijft laden eerst verlaten, en dat betekent de app afsluiten -- waarna het
  rapport begint bij die herstart en van de storing niets bevat. Vier rapporten op rij kwamen zo
  leeg binnen. Een rapport bevat nu ook de sessie ervoor.
- **Een scherm dat niet laadde liet geen enkel spoor na.** Tien schermen geven een mislukte
  laadactie door aan dezelfde afhandelaar, en die liet alleen een toast zien. Een toast is na een
  paar seconden weg en haalt geen rapport. De fout wordt nu weggeschreven.
- **Een rapport vertelt nu wat je gedaan hebt.** Afspelen, pauzeren, vorige, volgende, shuffle, elke
  wijziging aan de wachtrij, sterren en waarderingen, downloads, elke Beheer-aanroep en elk
  lijstscherm met begin, einde en duur. Een lijst die begint te laden en nooit meldt dat hij klaar
  is, is precies wat een eeuwig draaiend rondje is -- en dat was tot nu toe onzichtbaar. Het log dat
  meegaat houdt driemaal zoveel regels vast als eerst.
- **Instellingen opslaan voor een onbekende gebruiker gaf 500 in plaats van 404.** Dat leest als een
  kapotte server terwijl de aanroeper een gebruiker noemt die er niet is -- precies wat de app een
  dag lang deed.

## Global Version 0.42.0 (2026-09-02)

- **Een genre afkeuren of goedkeuren bereikte de draaiende tagger niet.** De beslissing werd
  opgeslagen en de betrokken bestanden werden voor een retag gemarkeerd, maar de tagger las zijn
  genre-regels uit een lijst die alleen bij het opstarten werd geladen. De retag die de beslissing
  zelf in gang zette schreef het bestand dus terug met het genre nog op de oude manier -- tot de
  volgende herstart. De podcast-beslissing deed dit al goed; nu doen ze het allebei.
- **Een uitgeschakeld account bleef tot vijf minuten doorspelen.** LMS onthoudt een goedgekeurd
  wachtwoord vijf minuten voordat het opnieuw navraag doet, dus uitschakelen bereikte de speler pas
  daarna. Uit- en inschakelen porren nu meteen de gebruikerssync van LMS, die daarbij zijn hele
  auth-cache weggooit. Een account dat zojuist nog binnenkwam wordt bij het volgende verzoek
  geweigerd in plaats van bij het aflopen van een timer.
- **Een festival-lineup kun je nu met de hand invoeren, en vooraf zien wat hij matcht.** De
  Lineups-pagina op het web en de lineup-browse in de app werkten allebei al, maar er stond nooit
  iets in. Een affiche typ je over van het festival zelf; het nieuwe importscript controleert elke
  regel tegen de artiestnamen die de bibliotheek werkelijk heeft en meldt wat matcht, wat niet, en
  welke namen er het dichtst bij liggen -- voordat er iets wordt weggeschreven. Een naam die deze
  bibliotheek anders spelt draagt namelijk stilzwijgend niets bij aan de lijst.
- **De app: Beheer heeft zijn eerste drie systeempagina's.** Overzicht, Gezondheid en Logboek
  stonden er al uitgegrijsd in met de melding dat ze voorlopig op het web woonden; ze openen nu.
  Alle drie zijn lezen en verder niets.
- **Eén document dat zegt waar MuMa voor is.** `docs/product-goal.md` legt het doel vast -- elke
  combinatie van genre, jaar, artiest, label, festival en rating wordt een speelbare lijst -- plus
  vier dingen die nergens stonden: de datumregel per materiaalsoort, dat de regels de waarheid zijn
  en bestanden en database daar uitvoer van, dat MuMa het archief is en LMS de werkkopie, en dat
  onherstelbaar verlies zwaarder weegt dan een storing. Drie docs zijn erop bijgewerkt, één
  verwijderd omdat het een scanner beschreef die niet bestaat.
- **Onderhoud.** De end-to-end keten dekt een gat meer: een afgekeurd genre verdwijnt aantoonbaar
  uit het bestand, de bibliotheek én de speler. Die feature vond bij de eerste run allebei de
  fouten hierboven.

## Global Version 0.41.0 (2026-09-02)

- **De beheerpagina laadde niets meer.** In plaats van het scherm verscheen "Kon gegevens niet
  ophalen van de Management API". De pagina vroeg elf dingen tegelijk op aan de muziekserver, en
  die weigert boven de tien gelijktijdige aanvragen -- de elfde kwam dus altijd als foutmelding
  terug, en die ene mislukte aanvraag nam de hele pagina mee. De pagina houdt er nu vier tegelijk
  in de lucht en wacht een weigering af in plaats van hem te melden. Dezelfde behandeling voor de
  uitgebreide bibliotheek-tab, die zes analyses tegelijk opvroeg en bij een weigering al zijn
  grafieken leeggooide.
- **De podcast-tag bereikte nooit een bestand, dus de podcast-browse bleef leeg.** Erger nog: de
  poging om hem te schrijven brak de hele opslag van dat bestand af, dus alle andere tags die net
  voor dat nummer waren bepaald gingen mee -- 651 keer in 24 uur, zonder ook maar één fout in het
  log. De tag is nu geregistreerd, een tag die het bestandsformaat weigert laat de rest staan, en
  de fout wordt voortaan gelogd. De bestanden zelf zijn nog niet getagd: de tagger pakt ze de
  volgende ronde opnieuw op. Let op dat LMS een podcast pas toont als `PODCAST` bij *extra tags to
  scan* staat.
- **De app: slepen in de jukebox-wachtrij zette een nummer één plek te hoog neer**, en een
  standaard-vervaltijd voor delen opslaan liep stuk in talen met andere cijfers (Arabisch, Perzisch,
  Bengaals). Beide verholpen.
- **Onderhoud, niet zichtbaar in gebruik.** Elke component heeft nu een coverage-vloer die net onder
  het huidige cijfer staat, zodat testdekking niet stilletjes kan eroderen. De end-to-end keten dekt
  vier gaten meer: een scrobble via LMS (de echte route van telefoon en auto), een
  genre-goedkeuring, de standaard-afspeellijst voor een luisteraar zonder ratings, en een account
  dat wordt uitgeschakeld. En de drie minst geteste modules van music-manager hebben nu unit-tests.

## Global Version 0.40.1 (2026-09-01)

Een correctie op 0.40.0. Aan de app verandert niets.

- **De wekelijkse controle die bewijst dat een backup terug te zetten is, kon zelf niet starten.**
  Drie losse oorzaken, alle drie gevonden door de controle met de hand te draaien in plaats van tot
  zondagnacht te wachten: hij kreeg een startbestand mee dat naar een dienst verwees die er niet in
  stond, hij weigerde de map te lezen die hij bewust alleen-lezen krijgt, en hij had beheerdersrechten
  nodig voor twee onderdelen van de database. Alle drie zijn verholpen en de controle is daarna van
  begin tot eind gedraaid: 70 tabellen en bijna 16 miljoen rijen teruggezet en gecontroleerd.
- **De controle op gelekte wachtwoorden was zo traag geworden dat hij releases blokkeerde.** Hij
  doorzocht bij elke run 3,9 GB aan oude crashbestanden die al lang niet meer in het project zitten
  maar wel in de geschiedenis. Die worden nu overgeslagen — nadat ze zijn nagekeken en schoon bleken —
  en de controle duurt 30 seconden in plaats van 14 minuten.

## Global Version 0.40.0 (2026-09-01)

Deze release is er vooral een van onderhoud: er is weinig aan de app zelf veranderd, en veel aan wat
eronder ligt.

- **De database heeft eindelijk backups die zichzelf bewijzen.** Er liep al vijf weken niets, en
  tussen de oude bestanden zat er een van nul bytes die niemand had gezien. Er draait nu elke nacht
  een backup die zichzelf controleert, en wekelijks wordt de nieuwste backup daadwerkelijk
  teruggezet en vergeleken met wat erin hoorde te zitten — want een backup die nooit is
  teruggezet is een bestand, geen backup. Blijft een backup uit, dan meldt het systeem dat op twee
  onafhankelijke manieren, zodat een stilgevallen planning niet opnieuw wekenlang onopgemerkt blijft.
- **De database draait op MariaDB 12.3.** De vorige versie was al ruim een jaar zonder
  beveiligingsupdates. De overstap is gedaan met een volledige export en herimport in plaats van een
  upgrade ter plekke, omdat er meer dan tien hoofdversies tussen zaten.
- **Een standaard-vervaltijd voor delen instellen werkte niet in alle talen.** Op een toestel dat
  Arabische, Perzische of Bengaalse cijfers gebruikt liep die instelling stuk. Nu niet meer.
- **De Android-app is bijgewerkt naar de huidige bouwgereedschappen** — Gradle 9, Android Gradle
  Plugin 9 en compileSdk 37, samen met een reeks bibliotheken. Voor gebruikers verandert er niets;
  het houdt de app bouwbaar en bij.
- **Opgeruimd op het gebied van beveiliging.** Het wachtwoord van de database stond in zeven
  hulpscripts in platte tekst en is daar weg en inmiddels vervangen. Daarnaast zijn alle 22
  hoog-ingeschaalde bevindingen in de productie-images verholpen en dragen de images geen
  compiler en bouwgereedschap meer met zich mee.

## Global Version 0.39.0 (2026-08-31)

- **Een crash in de app kan nu automatisch onderzocht worden.** Stuur je vanuit de app een
  crashrapport op, dan krijgt de server er een haakje aan: een aparte machine leest het rapport,
  zoekt de oorzaak in de code en opent bij een eenduidige oorzaak een kant-en-klare fix ter
  goedkeuring. Elke stap is te volgen via meldingen op het topic `music-management-claude`. De
  goedkeuring blijft altijd handwerk — er wordt nooit iets zonder akkoord samengevoegd of
  uitgerold.
- **Crashes uit de echte app zijn voortaan leesbaar.** Release-versies van de app zijn
  geminificeerd; het vertaalbestand dat nodig is om zo'n crash terug te vertalen werd tot nu toe
  weggegooid. Vanaf deze release wordt het per versie bewaard.

## Global Version 0.38.1 (2026-08-29)

- **De app viel om als het downloaden van een nummer mislukte, en dat gebeurde alleen bij slecht
  bereik.** De downloaddienst haalde een mislukte download uit de lijst met lopend werk en ging
  meteen op zoek naar het volgende nummer, nog voordat die download terug in de wachtrij stond. De
  dienst zag dan niets meer te doen en sloot zichzelf af, terwijl er nog twee downloads liepen — en
  die liepen bij het afronden tegen een afgebroken dienst aan. Bij een wegvallende verbinding
  gebeurt dat vrijwel altijd, want dan vallen alle downloads tegelijk om. Daarmee verdwijnt ook een
  stiller gevolg van dezelfde fout: een download die het opnieuw wilde proberen werd bij dat
  afsluiten uit de wachtrij gegooid en bleef zonder melding hangen.

## Global Version 0.38.0 (2026-08-27)

- **Vier werkwijzes van deze repository staan nu als handleiding in de repository zelf.** Het cutten
  van een release, het door de pijplijn loodsen van een merge request, het opzetten van een worktree
  en het uitlezen van productie stonden alleen in losse aantekeningen. Ze staan nu in
  `.claude/skills/`, geschreven vanuit wat er in de praktijk misging: een groene tak die toch niets
  uitrolt, een samenvoeging zonder conflict die de wijzigingenlijst onder de verkeerde versie zet, en
  taken die om de infrastructuur heen omvallen en de schuld bij de wijziging leggen.
- **De app is gebouwd tegen Android 36.** Zichtbaar verandert er niets; de bouwstenen eronder zijn
  bijgewerkt, waaronder Retrofit en Gradle.
- **Een geplande taak sleepte elke week de hele pipeline mee.** In een geplande pipeline is elke
  `changes:`-voorwaarde altijd waar, dus vijftien taken draaiden onbedoeld mee — op master ook het
  taggen en terugmergen. Dat is nu afgeschermd en met tests vastgelegd.
- **De bot die afhankelijkheden bijwerkt leverde halve voorstellen af.** Het slanke renovate-image
  haalde node en npm pas tijdens de draai op en liep tegen een limiet van GitHub aan, waardoor het
  lockfile niet werd bijgewerkt. Draait nu op de volledige variant.
- **Backups en migraties zouden bij de volgende database-upgrade stilletjes gebroken zijn.** MariaDB
  heeft zijn clientprogramma's hernoemd en de oude namen zijn in versie 12 verdwenen; op vier plekken
  werd de oude naam nog aangeroepen.

## Global Version 0.37.0 (2026-08-25)

- **De knoppen op de beheerpagina zijn weer leesbaar.** Dertien beheertabbladen waren opgemaakt met
  kleurnamen die nergens gedefinieerd stonden, plus een manier om doorzichtigheid op te geven die in
  de huidige versie van Tailwind niet meer bestaat. Bij elkaar 786 opmaakregels die niets deden. Je
  zag dat als knoppen met zwarte tekst op een groen vlak dat er nooit kwam — zwart op zwart dus — en
  als vlakken die licht doorschijnend hoorden te zijn maar massief wit werden, met witte tekst
  erop. Ook de grijstinten waren weg, waardoor bijschriften even fel wit waren als de koppen.
  Alles staat nu op dezelfde kleuren als de rest van de webinterface. Bijkomend voordeel: beheer
  kleurt voortaan mee met de weergavemodus, dus blauw in Sets-modus in plaats van altijd groen.
- **De bot die afhankelijkheden bijwerkt draait nu echt.** De configuratie lag er al sinds 0.24.0,
  maar er was nooit iets dat hem uitvoerde, en de configuratie bleek bovendien ongeldig. Beide zijn
  verholpen; hij draait vanaf een schedule tegen deze eigen GitLab.

## Global Version 0.36.0 (2026-08-25)

- **Beheer heeft geen platte lijst van eenentwintig tabbladen meer, maar acht ingangen.** Collectie,
  Curatie, Kanalen, Toegang, Systeem en Instellingen klappen open; Overzicht en Downloaders staan
  los. De adressen van de tabbladen zijn niet veranderd, dus bestaande links blijven werken, en je
  browser onthoudt welke groep openstond. Twee tabbladen zijn weg: Over stond ook al bij je
  persoonlijke instellingen, en Versies liet één versienummer zien dat het als zes verschillende
  presenteerde.
- **De webspeler heeft nu een equalizer.** Tien banden van 31 Hz tot 16 kHz, een voorversterking en
  zeven voorinstellingen. De instelling hangt aan de browser en niet aan je account, want het is een
  correctie voor jouw speakers of koptelefoon. Kan de audioketen niet gebouwd worden, dan verdwijnt
  de knop en speelt de speler precies zoals hij altijd deed.
- **Een gewijzigde tagger-regel markeert nu zelf de bestanden die eronder vallen.** Tot nu toe moest
  iemand daaraan denken. De tagger-tab laat zien hoeveel bestanden op een retag wachten en waarom,
  artiest-omleidingen zijn vanuit de applicatie te bewerken, en BPM is aan te zetten vanaf de
  configuratiepagina.
- **Beheer op de telefoon opent op een gegroepeerde index in plaats van een rij tabbladen.** Alle
  negentien beheerpagina's staan er; de zestien die de app nog niet heeft, staan gedimd met de
  mededeling dat ze voorlopig alleen op het web zitten. Zo is de index een eerlijk beeld van wat
  beheer omvat.
- **Alles wat het infoscherm van een nummer weet, is nu een ingang naar de bibliotheek.** Genre,
  label, mood en het jaar zijn aantikbaar en openen de nummerlijst met dat filter. Een nummer met
  meerdere artiesten maakt van de artiestenregel een keuzemenu: elke artiest apart, plus wat ze
  samen maakten.

## Global Version 0.35.0 (2026-08-25)

- **De webui bladert nu ook op festival, jaar en lineup.** Onder Bibliotheek staan drie nieuwe
  pagina's, met dezelfde kaartenrasters als Genres en Labels — dezelfde ingangen die de Android-app
  al had. De server kende die lijsten al; wat ontbrak was dat het endpoint waar de hele webui zijn
  nummerlijsten uit haalt niet op festival of lineup kon filteren, dus een kaartje leverde geen
  nummers op. Dat kan het nu wel. Let op wat een lineup is: een tekstbestand met artiestennamen
  onder `/music/metadata/festival-lineups`, en de match gaat op de héle artiestennaam. `Angerfist`
  vindt dus niet wat op naam van `Angerfist & Outsiders` staat. Op prod staat nog geen enkel
  lineup-bestand, dus die pagina begint leeg.
- **Een lege Festivals- of Jaren-pagina zegt nu waaróm hij leeg is.** Er is verschil tussen "er is
  nog niets getagd" en "de scanner indexeert deze tag helemaal niet", en dat laatste hield destijds
  de Podcasts-pagina leeg zonder dat iets dat vertelde. Een beheerder krijgt nu te lezen dat de tag
  bij de extra tags van de scanner moet staan. Wie geen beheerder is krijgt gewoon "nog niets" te
  zien, want het antwoord van de server bevat die instelling voor hen niet eens.

## Global Version 0.34.0 (2026-08-24)

- **Nummers kennen nu hun eigen versies, en er is er één die telt.** Eén nummer stond tot tien keer
  in je bibliotheek: een SoundCloud-rip, een YouTube-rip, de radio edit, de extended mix, en dat
  alles nog eens als FLAC en als MP3 — en niets wist dat dat hetzelfde nummer was. Boven de tracks
  zit nu een laag van nummers, en welke versie de hoofdversie is wordt op volgorde beslist: eerst
  herkomst (een officiële release verslaat altijd een rip), dan de soort (radio, edit, original,
  extended, instrumentaal), dan het formaat. Dat vervangt de oude optelsom, waarin een rip van
  320kbps won van een officiële radio edit van 192kbps. Een remix blijft een eigen nummer. Je ziet
  of hoort er nog niets van: dit is het fundament, de speler en de webinterface gaan er in een
  volgende stap op leunen.
- **Het databasewachtwoord was op te vragen via de instellingen-API.** `GET /api/config` vroeg
  alleen om een geldige sleutel, niet om een recht, dus elke ingelogde gebruiker kreeg alle
  instellingen te zien — het databasewachtwoord, de Telegram-hash en de Spotify-, Discogs- en
  Last.fm-tokens, in platte tekst. De config-endpoints hangen nu aan een eigen recht, en
  wachtwoorden en tokens komen gemaskeerd terug. Het masker terugsturen laat de opgeslagen waarde
  met rust, dus je kunt een formulier opslaan zonder een credential te overschrijven.
- **De instellingen van MuMa zijn nu vanuit de webui te bewerken.** Beheer heeft een tabblad
  Configuratie met elk veld, zijn groep, uitleg en huidige waarde. Komt er in de backend een
  instelling bij, dan staat die er vanzelf tussen. Opslaan stuurt alleen wat je echt veranderd hebt.
- **Hoeveel bestanden één "nu toepassen" mag hertaggen stel je nu zelf in.** Dat stond vast op
  2000. Zo'n batch houdt de tagger bezet, dus de juiste grens hangt af van je collectie en van hoe
  lang je de gewone ronde wil laten wachten. De waarde wordt per verzoek gelezen, dus een
  wijziging geldt bij de volgende retag in plaats van na een herstart.
- **De ntfy-velden op het events-tabblad bleven leeg.** De webui las het antwoord van de
  instellingen-API verkeerd uit, waardoor de ingevulde waarden nergens verschenen.
- **Eén festival kon in twee schrijfwijzen op hetzelfde bestand belanden.** In m4a-bestanden
  schreef de tagger de naam in hoofdletters, terwijl een tweede pad in dezelfde code hem in kleine
  letters wegschreef. MuMa zag het verschil niet, de muziekserver wel: die maakt van twee
  schrijfwijzen twee kaartjes. Zolang er dezelfde naam in stond viel dat niet op, maar zodra een
  set een tweede festival erbij kreeg liepen de twee uit elkaar. De tagger trekt ze nu bij elke
  ronde gelijk, ook als er verder niets aan het bestand verandert.

## Global Version 0.33.0 (2026-08-24)

- **Een set die op twee festivals wijst, krijgt nu beide namen.** Van "Reverze 2024 - Reverze
  Flashback" bleef er eerder één naam over; de andere verdween. Een set kan bij twee evenementen
  horen, en dat staat nu net zo op het bestand als twee genres. Tegelijk zijn er 29 festivals
  bijgekomen die wel in de bibliotheek stonden maar in geen enkele spelling bekend waren — onder
  meer Loudness, I AM HARDSTYLE, Creamfields, EDC Las Vegas en Ultra Music Festival.
- **De naam van een radioshow of podcast is nu te corrigeren.** De detectie stelde het stuk
  bestandsnaam voor waarop hij gegroepeerd had, en dat stuk kwam ongewijzigd op elke aflevering
  terecht: een show werd "KELTEK Presents ｜ Pure Hardstyle ｜" in plaats van "Pure Hardstyle".
  Goedkeuren was de enige knop, dus die naam was niet meer te herstellen. Op de curatiepagina zit
  nu een bewerkscherm met de naam en de schrijfwijzen erin. Dat scheelt ook afleveringen: voor
  Pure Hardstyle werden er 11 van de 15 herkend, met de juiste naam alle 15.
- **Een goedgekeurde show tagde pas iets na een herstart.** De draaiende tagger hield zijn lijst
  showsnamen vast en las die niet opnieuw na een beslissing. Nu wel, meteen.

## Global Version 0.32.1 (2026-08-24)

- **Livesets stonden op naam van het festival in plaats van de artiest.** "Thunderdome 2025 ｜
  Akimbo vs. Barber" kwam in de bibliotheek terecht als artiest "Thunderdome 2025" met titel
  "Akimbo vs. Barber" — de twee omgedraaid. Wist MuMa de artiesten nog niet, dan pakte de laatste
  gok van de tagger het eerste stuk van de titel, en zo werd de editie zelf een artiest. Daarna
  hield hij zichzelf in stand: de naam stond nu in de artiestenlijst, dus elke volgende scan koos
  hem opnieuw, ook nadat Akimbo en Barber allang bekend waren. Een stuk titel dat op een jaartal
  eindigt telt nu nergens meer als artiest, en "festival ｜ artiesten" wordt gelezen zoals het er
  staat: de editie is de titel, de andere kant de artiest. Bestaande bestanden herstellen vanzelf
  zodra de tagger er weer langs komt.

## Global Version 0.32.0 (2026-08-24)

- **De hoezen op je Memories-tegels zijn terug.** Sinds vorige versie zet MuMa labelreleases
  vooraan, en dat pakte voor de plaatjes averechts uit: een SoundCloud-rip draagt bijna altijd een
  ingesloten hoes, een echte labelrelease in deze bibliotheek meestal niet. Vier van de zes jaren
  toonden daardoor een grijs vlak. De hoezen worden nu uit het hele jaar verzameld in plaats van
  uit de handvol nummers die op de tegel staan.
- **Zeven kanalen waren stilletjes samengevoegd met een ander.** De database vergeleek kanaalnamen
  met een collatie die elk teken buiten het gewone alfabet even zwaar weegt, dus twee namen die
  volledig uit stijl-unicode bestaan golden als identiek zodra ze even lang waren — en juist
  SoundCloud-accounts schrijven zo. De tracks van de verliezer belandden bij het winnende kanaal.
  Niets crashte; de telling was zeven te laag. Na deze update moeten de meegeleverde migratie en
  de twee opruimscripts nog gedraaid worden.
- **Een afgebroken diepe download-ronde rekent geen tracks meer aan die hij nooit geprobeerd
  heeft.** Werd de bron geparkeerd of het proces gestopt, dan telde de hele resterende batch als
  mislukte poging; na drie van die afbrekingen verdween zo'n track dertig dagen uit beeld.
- **Het zoeken naar artiestafbeeldingen legde de boel plat.** Twee fouten tegelijk: de verbinding
  met MusicBrainz kreeg vijf seconden om tot stand te komen waar die er onder belasting ruim meer
  nodig heeft, en bij elke herstart begon MuMa opnieuw bij élke artiest zonder afbeelding — ook de
  tienduizenden namen die al eerder niets opleverden. Nu is er ruimte om te verbinden, en een
  mislukte poging wacht dertig dagen voor hij herhaald wordt.
- **De app kan nu vragen wat twee artiesten samen gemaakt hebben.** `getSongs` accepteert
  meerdere artiesten tegelijk en geeft alleen nummers terug waar ze allemaal aan meewerkten, met
  daarbij hoeveel treffers er in totaal zijn, zodat een lijst kan doorbladeren zonder tot het
  einde te lopen. Nummers dragen voortaan ook hun labels mee.


## Global Version 0.31.0 (2026-08-23)

- **Memories zet labelreleases vooraan.** De volgorde binnen een jaar keek naar sterren en
  luisterbeurten, en die zeggen bij memories bijna nooit iets: op 23 augustus had geen van de 3.600
  nummers in het venster er een. Zonder die signalen besliste de datum, wat tegels vol
  SoundCloud-materiaal opleverde. Nu telt ook hoe bewust de release is — een echt label eerst, dan
  releases zonder label, dan gratis releases, dan SoundCloud, YouTube en Telegram, en de importmap
  onderaan. Een nummer dat je wél draait blijft bovenaan staan.

## Global Version 0.30.0 (2026-08-23)

- **Het autoscherm in de app is opnieuw ingedeeld.** Bovenin vier snelkoppelingen, in het midden één
  grote microfoonknop die er nu ook uitziet als een knop, en onderin compact wat er speelt: hoes,
  titel, bediening en de sterren. De snelkoppelingen werden afgesneden en onderin stond een balk die
  er niet hoorde; allebei weg.
- **Het spraakscherm luistert zodra je het opent** en laat daarna in woorden zien wat het begreep —
  `genre Hardstyle`, `jaar 2021` — waar eerst een regel technische code stond. Zodra de muziek
  speelt ga je na tien seconden vanzelf terug; raak je het scherm aan, dan blijft het staan.
- **Een nummer dat je wegklikt telt weer mee** als luisterbeurt, inclusief hoe lang je het draaide en
  of je in de auto zat.

## Global Version 0.29.0 (2026-08-23)

- **Het aantal op een Memories-tegel klopt.** Er stond "200 tracks" op elke drukke tegel, want dat
  was de limiet waarmee de pagina het jaar ophaalde: 2025 heeft er in werkelijkheid 450. De server
  sorteert een jaar nu zelf op vijf sterren en beluisteringen voordat hij afkapt, en meldt het echte
  totaal, dus zowel het aantal als de top-3 op een tegel gaan over het hele jaar. De pagina haalt
  daardoor een paar honderd kilobyte op in plaats van 2,4 megabyte.
- **De verhuizing zit nu in één script** dat je op de prod-host draait: containers stoppen,
  hernoemen, paden bijwerken, instellingen aanpassen en alles weer starten. Eerst `--dry-run`, en
  `--revert` draait het terug.

## Global Version 0.28.0 (2026-08-23)

- **De voortgangsbalk op de tv loopt weer mee.** In de browser van de LG-tv bewoog hij alleen als je
  op play of pause drukte, en de tijd rechts bleef op `0:00` staan. De speler klokt de positie nu
  zelf en leunt niet meer op een melding die die tv nauwelijks stuurt; hij valt voor de lengte terug
  op wat de server bij de track meestuurt. Datzelfde euvel hield op de tv ook bij dat een halve set
  meetelde in je luistergeschiedenis.
- **De nieuwe mapindeling staat klaar** (`labels/`, `songs/`, `import/`, `channels/<platform>/`),
  maar is nog niet uitgevoerd: dat vraagt eerst een aanpassing in de `.env` op productie en het
  opnieuw starten van de workers. Het is een omkeerbare operatie van vijf mapnamen, geen verplaatsing
  van 326.480 bestanden, en je ratings hangen er niet aan.
- **Je toplabels kloppen weer.** SoundCloud, YouTube en Telegram stonden bovenaan je labellijst
  terwijl het geen labels zijn maar kanalen waar muziek doorheen binnenkomt; `__TODO` en
  `__Free&none` stonden er ook tussen. Die zijn nu kanalen of helemaal niets, en het eerste echte
  label staat weer bovenaan. Er wordt geen bestand verplaatst.
- **Je luistergeschiedenis wordt eerlijker bijgehouden.** MuMa legt nu vast hoe lang je een track
  echt gedraaid hebt en waar je zat: webspeler, telefoon of auto. Een set die je halverwege wegklikt
  telt voortaan mee — dat gebeurde op de telefoon helemaal niet. Voorwerk voor een MuMa Wrapped over
  2026: wat vanaf nu gebeurt kan straks geteld worden, wat eerder gebeurde niet meer.

## Global Version 0.27.1 (2026-08-23)

Zie `CHANGELOG.md` voor de volledige lijst. Deze release repareert de Memories-pagina op web, die
leeg bleef terwijl de server wel degelijk negentien jaargroepen teruggaf: de hoezenmozaïek op een
jaartegel werd op het hoes-id geïdentificeerd, en zodra twee toptracks van hetzelfde album kwamen
was dat een dubbele sleutel — voor Svelte een harde fout die het hele scherm blanco maakte.

## Global Version 0.27.0 (2026-08-23)

Zie `CHANGELOG.md` voor de volledige lijst. Deze release is een herhaling van 0.26.0: die versie is
wel naar master gegaan maar nooit naar productie, doordat de release-branch werd opgeruimd terwijl
`muma:deploy` nog in de wachtrij stond. Inhoudelijk dus dezelfde wijziging — de downloaders halen de
staart van een account weer op via een diepe ronde die het account plat uitleest en alleen de echt
ontbrekende tracks binnenhaalt.

## Global Version 0.26.0 (2026-08-23)

Zie `CHANGELOG.md` voor de volledige lijst. De kern van deze release: de downloaders halen de staart
van een account weer op. Ze stopten bij de eerste track die al binnen was, waardoor elk gat blijvend
werd — een ronde die halverwege op een 429 geparkeerd werd liet de rest van dat kanaal voorgoed
staan. Er is nu een diepe ronde die het account plat uitleest, alleen ids en 200 per verzoek, daar
het archief van aftrekt en alleen de echt ontbrekende tracks binnenhaalt. Een account van 5000 tracks
kost zo 25 verzoeken in plaats van 5000. Tracks die bewust worden overgeslagen krijgen een reden
opgeschreven, want zonder dat kan een account nooit als klaar gelden.

## Global Version 0.25.0 (2026-08-23)

Zie `CHANGELOG.md` voor de volledige lijst. De kern van deze release: Memories op web is een tegel
per jaar geworden, met per jaar een eigen pagina op `/memories/2025` die de tracklijst in stappen van
vijftig toont. Op een tegel staan de drie nummers die je er het meest mee hebt — vijf sterren gaat
voor, daarna beslist het aantal beluisteringen. Daarnaast telt de label-backfill nu hardop hoeveel
bestanden de schijf geweigerd heeft.

## Global Version 0.24.0 (2026-08-22)

Zie `CHANGELOG.md` voor de volledige lijst. De kern van deze release: een release die een kopie van
zijn eigen map meelevert kreeg die map als platenlabel, en de tagger leest het label nu vanaf de
EPs-map naar beneden in plaats van twee mappen omhoog vanaf het bestand. Er hoort een script bij dat
de nummers herstelt die al fout getagd op schijf staan.

## Global Version 0.23.1 (2026-08-22)

### Fixed
- **De app ging uit zodra je in de auto stapte.** MuMa openen terwijl de auto verbonden was sloot
  hem meteen weer af, terwijl dezelfde versie zonder autoverbinding gewoon opende en het scherm in
  de auto ondertussen bleef werken. De autostand vroeg aan de speler of er iets speelde — dat
  bepaalt of hij zelf naar voren komt of alleen een melding achterlaat — en stelde die vraag vanaf
  een plek in de app waar de speler niet bestaat: die hoort bij het hoofdscherm, niet bij de app als
  geheel. De vraag valt alleen op het moment dat de auto voor het eerst wordt gezien, en daarom was
  er niets aan de hand tot je instapte, en bleef het scherm in de auto — dat langs een heel andere
  weg bediend wordt — ongemoeid. Het hoofdscherm levert het antwoord nu zelf aan, dus er valt niets
  meer op te zoeken.

## Global Version 0.23.0 (2026-08-21)

### Added
- **Er is een eerste echte keten-test.** Alle bestaande tests bewijzen één onderdeel: dat LMS
  antwoordt in de vorm die de server verwacht, dat de database de query slikt, dat een functie doet
  wat hij belooft. Geen ervan bewijst dat een bestand dat op schijf verschijnt uiteindelijk een
  beluisterd nummer wordt. `e2e:golden-path` doet dat wel: hij zet de teststack op, legt er een
  nummer in, laat het scannen, zoekt het op via dezelfde Subsonic-route die de telefoon gebruikt,
  registreert een luisterbeurt en leest die weer terug. Handmatig te starten en dat blijft zo — hij
  bouwt images en houdt een stack minutenlang bezig, en niets wacht op zijn uitkomst.
- **De zoekbalk in de Android-app begrijpt nu ook een verzoek.** Wat je hardop kunt vragen —
  "speel willekeurig uptempo hardcore uit 2021 af" — leverde getypt een letterlijke zoektocht naar
  die hele zin op, en dus niets. Dezelfde ontleding die de auto en de microfoon gebruiken staat nu
  ook achter de zoekbalk, met dezelfde uitkomst. Eén woord wordt nooit ontleed: dat is verreweg de
  meeste zoekopdrachten en het minst waarschijnlijk een verzoek, en een zoektocht naar de band
  Editors hoort geen "alles met edit" op te leveren. Wordt er wél iets als verzoek gelezen, dan zegt
  de app dat, met een knop ernaast om alsnog op tekst te zoeken. En er is een tegel voor de snelle
  instellingen die het spraakscherm opent: twee vegen vanaf waar je ook bent, in plaats van
  ontgrendelen, app zoeken en wachten. Vanaf een vergrendeld scherm vraagt hij eerst om ontgrendelen.

### Changed
- **De statische analyse van de Android-code draaide nergens.** detekt zat al in de build, maar
  alleen achter een vlag die geen enkele taak meezond — dus faalde er nooit iets en merkte niemand
  het. Hij draait nu mee in de Android-controle. De vierenzeventig bevindingen die er al stonden
  zijn per module vastgelegd in een baseline in plaats van in één ruk gerepareerd: een controle die
  rood is op de dag dat je hem aanzet leert iedereen hem te negeren. Nieuwe bevindingen laten de
  taak wel vallen. De enige bevinding in code van vandaag is verholpen in plaats van vastgelegd.
- **De API accepteert niet langer verzoeken vanaf elke website.** Hij stond open voor iedere
  herkomst, met elke methode en elke header. Dat is op zichzelf geen manier om langs de
  authenticatie te komen — een browser stuurt niets mee en een aanroeper heeft de sleutel al nodig
  — maar het liet wel elke pagina die je opent de onbeveiligde eindpunten binnen dit netwerk
  uitlezen. Voortaan geldt een lijst, in te stellen met `MUMA_CORS_ORIGINS`; staat die niet
  ingesteld, dan blijven alleen de ontwikkelaanroepen over. De webinterface wordt door de
  LMS-server uitgeserveerd en praat dus met dezelfde herkomst, en de Android-app is geen browser,
  dus die merken er niets van. Blijkt er tóch een browserclient te zijn die het nodig heeft, dan
  zet `MUMA_CORS_ORIGINS=*` het oude gedrag terug zonder nieuwe uitrol.
- **Containers kunnen zichzelf geen extra rechten meer geven.** Alle zesenveertig services in de
  compose-bestanden draaien nu met `no-new-privileges`, wat een proces binnen een container belet
  via een setuid-programma meer te mogen dan het kreeg. Het kan niets breken dat nu werkt. Dat de
  containers als root en met een schrijfbaar bestandssysteem draaien blijft staan als vastgelegd
  openstaand punt: dat valt pas bij een uitrol om, en niet te testen zonder productie.
- **Afhankelijkheden wachten voortaan drie dagen voor ze worden voorgesteld.** Een versie die
  minuten geleden is gepubliceerd kan alsnog worden ingetrokken of besmet blijken, en dit project
  voegt een aantal ervan automatisch samen. Beveiligingswaarschuwingen wachten niet, en `yt-dlp`
  ook niet: achterlopen op dat pakket is precies wat downloaden stukmaakt. Tegelijk zijn de
  GitHub-workflows van de Android-app verwijderd — die kwamen mee uit het Ultrasonic-verleden,
  draaiden nergens, want dit is een GitLab-repo zonder GitHub-remote.
- **De pijplijn scant de code nu ook op bekende kwetsbare patronen.** `security:sast` draait
  semgrep over de hele boom. De tweehonderdtweeëndertig meldingen die er vandaag al staan zijn
  stuk voor stuk beoordeeld en vastgelegd in `security/accepted-sast-findings.txt`, met per regel
  de reden waarom ze blijven staan — de taak is daardoor groen vandaag en wordt alleen rood van
  iets nieuws, wat de enige manier is waarop een scanner gelezen blijft worden. Een tweede
  identieke regel op dezelfde plek telt als nieuw: "dat doen we elders ook al" dekt geen nieuwe
  code. Onder de beoordeelde meldingen zitten geen gelekte sleutels; wel drie punten die blijven
  staan als openstaand werk, namelijk dat de API elke herkomst toelaat (`allow_origins=['*']`),
  dat de containers als root en met een schrijfbaar bestandssysteem draaien, en dat de
  Android-app nog dode GitHub-CI-bestanden uit het Ultrasonic-verleden meedraagt.
- **De pijplijn controleert nu ook de shellscripts.** Drieënzestig scripts sturen het uitrollen,
  het taggen en elke testronde aan, en geen enkele taak keek er ooit naar — een fout erin bleek pas
  op het moment dat een uitrol hem uitvoerde. `muma:shellcheck` draait er shellcheck overheen bij
  elke wijziging aan een `.sh`-bestand. De lat ligt voorlopig op fouten, niet op waarschuwingen: er
  staan er tweeëndertig van de tweede soort open, en een controle die rood is op de dag dat je hem
  toevoegt leert iedereen hem te negeren. De ene echte fout die er stond is meteen verholpen — het
  installatiescript van de Android-app vergeleek een lijst met apps als één samengeplakte tekst,
  waardoor een naam die toevallig in een andere naam zat als geldig doorging.

## Global Version 0.22.1 (2026-08-21)

### Fixed
- **De Android-app startte niet meer op.** Versie 6.21.0 crashte meteen bij het openen, zodra het
  startscherm de eerste bewaarde kaart wilde tekenen. De nieuwe opslag van die kaarten liet de
  omzetter het type van de lijst uit de veldbeschrijving afleiden, en juist die beschrijving haalt
  de verkleiner uit een uitgavebouw weg — waardoor er losse gegevensbrokken terugkwamen in plaats
  van kaarten. In een ontwikkelbouw en in alle tests gebeurde dat niet, want daar wordt niet
  verkleind. De opslag geeft het type nu expliciet mee, precies zoals de al jaren werkende
  snelkoppelingenlijst dat doet, en een bewaarde regel die niet als kaart te lezen is telt als
  ontbrekend. Wie 6.21.0 draaide hoeft niets te wissen: de oude regels worden vanzelf overschreven.
- **Twee derde van je luistergeschiedenis was onvindbaar voor de rest van MuMa.** Een beluisterd
  nummer werd aan een track gekoppeld door de artiestnaam en de titel letterlijk te vergelijken.
  Op 16.830 gekoppelde luisterbeurten stonden er 35.761 in een tabel die niemand meer las, en het
  verlies zit vrijwel helemaal in geïmporteerde geschiedenis: wat live uit LMS binnenkomt verliest
  zes procent, de ListenBrainz-import drieënzeventig. Dezelfde muziek, andere spelling. Er is nu
  een ladder van vier stappen — letterlijk, genormaliseerd, zonder remix-achtervoegsel, en als
  laatste een gelijkenisdrempel — en per koppeling wordt vastgelegd welke stap hem maakte en hoe
  zeker die was. Elke stap is los uit te zetten en wat een stap koppelde is met één opdracht terug
  te draaien, want de laatste twee kunnen een luisterbeurt aan de verkeerde track hangen. Een
  achtergrondtaak probeert de overgebleven rijen periodiek opnieuw, met een oplopend wachtvenster,
  zodat een nieuwe download een luisterbeurt uit 2019 alsnog kan koppelen zonder dat de taak elke
  ronde dezelfde kansloze rijen doorploegt.
- **De geanalyseerde audiokenmerken hoorden bij niets wat je ooit gedraaid hebt.** Er staan
  90.107 rijen met tempo en klankkenmerken in de database, en elke functie die erop leunt las nul
  procent dekking — het zag eruit alsof de analyzer nooit gelopen had. De sleutel bleek iets anders
  te zijn dan waarvoor hij werd aangezien: de kenmerkentabel is gesleuteld op een hash van het
  bestandspad, terwijl de lezers hem vergeleken met de track-identificatie van de scanner. Dat matcht
  vrijwel nooit. Dat sommige rijen tóch aansloten hield het verborgen: de analyzer maakt zelf
  tracks aan waarvan de identificatie wél die pad-hash is, en juist díe tracks speelt niemand af.
  De lezers gebruiken nu de echte verwijzing, en een migratie herstelt die verwijzing voor de
  bestaande rijen langs beide routes die nog oplossen — ook waar er een verkeerde waarde stond, wat
  het oude migratiescript liet liggen omdat het alleen lege waarden vulde.



## Global Version 0.22.0 (2026-08-21)

### Added
- **De Android-app heeft een rijstand.** Alles wat de telefoon in een houder moet kunnen — wat er
  speelt, spoelen, waarderen, drie plekken waar je vaak heen gaat, en de microfoon — staat op één
  scherm met knoppen op armlengte. De app merkt de auto zelf op: een head unit, een
  bluetooth-apparaat dat jij als auto hebt aangevinkt, of een schakelaar in de instellingen.
  Speelt er al muziek, dan komt het scherm naar voren; anders krijg je een melding die je aantikt.
  Dat onderscheid is er omdat Android sinds versie 14 alleen bel- en wekker-apps ongevraagd een
  scherm laat openen — waar dat recht ontbreekt wordt het vanzelf een melding, en één regel in de
  instellingen brengt je naar de systeempagina als je het toch wilt. Wegdrukken is definitief
  zolang de auto verbonden blijft, en zodra die verbinding wegvalt sluit de rijstand zichzelf.
  Oordopjes tellen nooit mee: welke apparaten je auto zijn kies je zelf, want de apparaatklasse
  liegt beide kanten op.
- **De Android-app opent meteen op wat er de vorige keer stond.** Het startscherm en de
  bladerschermen — genres, jaren, labels, festivals, line-ups — lieten bij elke start pulserende
  vakjes zien terwijl ze de server opnieuw bevroegen om lijsten die sinds de vorige keer bijna
  nooit veranderd waren. De caches die er al waren leefden alleen in het geheugen en gingen met
  het proces mee dood. De kaarten worden nu op schijf bewaard en direct weer neergezet, met een
  dunne voortgangsbalk onder de kop zolang de verse kopie onderweg is; aantikken kan meteen.
  Mislukt het verversen, dan blijven de kaarten staan en stopt de balk.

### Fixed
- **Een dynamische afspeellijst kwam bijna leeg terug.** Een lijst als "Hardstyle" die om 500
  nummers vroeg leverde er een handvol, wat eruitzag alsof de bibliotheek gewoon weinig hardstyle
  bevatte. De waarderingsfilter stond echter altijd in de query, ook op zijn standaardwaarde 0 tot
  100 — bedoeld als "geen filter". Waarderingen komen binnen via een LEFT JOIN, dus een nummer
  zonder waardering heeft er geen, en niets is nooit groter dan nul: daarmee viel elk ongewaardeerd
  nummer af. Dat zijn er 301.340 van de 302.561. Een bereik dat de hele schaal beslaat bouwt nu geen
  filter meer op; vraag je wel om vier sterren en hoger, dan blijven ongewaardeerde nummers er
  gewoon buiten.
- **Sterren geven in de auto werkt weer.** Bij een nummer dat al sterren had deed de knop na een
  paar minuten niets meer: de app las de sterren dan terug uit een kopie die niet meebewoog, kwam op
  hetzelfde getal uit als bij de vorige tik en stuurde niets meer door. Stond een nummer op vijf
  sterren, dan sprong het daardoor terug naar geen.
- **Een gegeven waardering blijft nu overal staan.** Wat je in de auto of in een lijst waardeerde
  ging wel naar de server, maar werd in de app zelf nergens bijgewerkt. Kwam je later terug bij het
  nummer, dan stond de oude waardering er weer, alsof hij was gewist.

## Global Version 0.21.1 (2026-08-21)

### Changed
- **Android-builds worden gepubliceerd onder de eigen naam van de app.** Elke APK ging omhoog naar
  apk-hoster als `ultrasonic-*`. Die dienst groepeert builds op het voorvoegsel van de bestandsnaam,
  en precies dat voorvoegsel vraagt een geïnstalleerde app op bij het controleren op updates — het
  hernoemen op zichzelf zou elke telefoon voorgoed "je bent bij de tijd" hebben verteld, wat eerder
  al een keer gebeurd is. Uploads heten nu `muma-mobile-*`, de updatecontrole vraagt om die reeks,
  en oudere installaties die nog om de oude naam vragen worden er door apk-hoster naartoe gewezen
  via de nieuwe instelling `APK_ALIASES`. Ook het account waarmee een build bij apk-hoster inlogt is
  meeverhuisd; het oude account blijft staan zolang er builds zijn die ermee inloggen.
- Apk-hoster zelf draagt de naam van de app die het toevallig hostte niet langer: het inlogscherm
  heet nu APK Hoster in plaats van ultrasonic.

## Global Version 0.21.0 (2026-08-21)

### 🧭 Een instelwizard die na een update laat zien wat er veranderd is
- Tweeënzestig instellingen stonden op één doorlopend scherm, en niets daarop zei welke er vorige
  week bij kwamen. De wizard loopt er negen één voor één langs — server, stijl, app-icoon,
  interfacegrootte, herinneringen op het startscherm, offline opslag, alleen downloaden op wifi, de
  balk met wat er speelt, en MuMa-synchronisatie — elk met uitleg én de knop zelf, zodat je een
  instelling wijzigt op de plek waar hij wordt uitgelegd.
- Instellingen die nieuw zijn sinds de versie waar je vandaan komt krijgen het label Nieuw en komen
  vooraan, waardoor een update-ronde kort blijft. De wizard staat ook altijd in het overloopmenu, en
  een update die geen instellingen toevoegt toont gewoon de changelog zoals voorheen.
- Stijl, app-icoon en interfacegrootte werken nu ook echt vanuit de wizard. Die drie hadden hun
  werking in het instellingenscherm zitten, dat niet meeloopt als de wizard open staat: een gekozen
  stijl deed tot de volgende koude start niets, en een gekozen app-icoon liet het opgeslagen
  antwoord en het werkelijke pictogram blijvend uit elkaar lopen.

### 📖 Een handleiding aan boord, onder Help in het overloopmenu
- Alles wat MuMa kan was tot nu toe alleen te ontdekken door overal op te drukken. Help is twaalf
  hoofdstukken in leesvolgorde, dichtgeklapt tot je er één opent, elk met een schermafbeelding en,
  waar lezen de langzaamste manier is om het te leren, een knop rechtstreeks naar het scherm dat
  beschreven wordt.

### 🧹 Het Over-scherm wijst niet meer naar vreemde sites
- "Website openen" en "Bug melden" stuurden je naar adressen die niets met deze installatie te
  maken hebben. Beide knoppen zijn weg; bijwerken, de wijzigingslijst en het logboek blijven.
- De vertaalde Over-tekst beschreef in negen talen nog het oude Ultrasonic-product en de
  Subsonic-servers waarvoor dat gemaakt was. Die vertalingen vallen nu terug op de MuMa-tekst.
- Waar de oude productnaam nog in een vertaling opdook — welkomstscherm, crashmelding,
  versiewaarschuwing — staat nu MuMa, en in het beheerscherm heet de app MuMa Mobile.

## Global Version 0.20.0 (2026-08-21)

### 📻 Het nieuws van het uur, ook onderweg
- Geen enkele feed publiceert het NOS-radiobulletin op afroep, dus MuMa neemt het nu zelf op van de
  live stream van NPO Radio 1. Elk heel uur wordt tien minuten getapt en de laatste twaalf opnames
  blijven staan; een opname korter dan een minuut gaat weg in plaats van bewaard te worden, want een
  afgekapt bulletin in de auto is erger dan geen bulletin.
- In Android Auto staat er een Nieuws-map naast Radio en een nieuwsknop bij de bediening: één tik legt
  de wachtrij vast, speelt het bulletin, en zet daarna de muziek terug op de seconde waar je was.
  Radio is de uitzondering, want die tijdlijn is van de server: dat kanaal wordt na het nieuws
  opnieuw afgestemd.
- De webspeler doet hetzelfde, en het beheerscherm kreeg een Nieuws-tab met bron, schema,
  bewaartermijn en een knop om meteen op te nemen.

### ⚡ De Android-app bouwt in seconden in plaats van soms een uur
- De pijplijn gaf elke gelijktijdige taak zijn eigen Gradle-map, dus de eerste bouw op een verse plek
  haalde alle afhankelijkheden opnieuw op: dezelfde controle die warm drie minuten duurde liep dan
  vijftig tot negentig minuten en sloeg tegen de tijdslimiet aan.
- De mobiele taken draaien nu gegarandeerd één voor één en delen daardoor veilig één warme Gradle-map.
- Daarbovenop verdwenen twee dingen die de app nooit gebruikte maar wel elke bouw betaalde: de
  kapt-annotatieverwerker, waarvoor geen verwerker meer bestond sinds Room op KSP overging, en
  DataBinding, dat in geen van de 78 layouts voorkwam. Zonder DataBinding kon ook de
  configuratiecache aan.
- Precies deze tijdslimiet blokkeerde de uitrol van 0.19.0: `mobile:unit` viel om, waardoor het
  bouwen van de images en de productie-uitrol werden overgeslagen. 0.19.0 staat daardoor wel getagd
  op master maar heeft productie nooit bereikt; deze release brengt beide alsnog naar buiten.

- MuMa Mobile gaat naar 6.19.0.

## Global Version 0.19.0 (2026-08-20)

### 🎤 Een genre hardop vragen werkt nu ook als de telefoon je verkeerd verstaat
- "Uptempo hardcore" leverde het brede genre Hardcore op, of helemaal niets. Er waren drie dingen
  tegelijk mis, en één ervan repareren had het probleem laten staan.
- De spraakherkenning had nooit te horen gekregen welke genres deze bibliotheek bevat, dus die
  antwoordde met het gewone Nederlands dat er het dichtst bij lag. Ze krijgt nu de genres met de
  meeste muziek mee voordat ze begint te luisteren.
- Een naam die net verkeerd terugkwam was daarna niet te redden. Hij kwam nergens exact overeen en
  viel dan terug op het genre dat er toevallig in zát: "temple hardcore" bevat "hardcore", dus een
  verzoek om het ene genre antwoordde met alles wat onder het andere valt. Zo'n naam wordt nu
  gelezen als het genre waar hij op lijkt — maar alleen als alle woorden op één na exact kloppen,
  dat ene woord minstens vier letters heeft, en het om een van de grote genres gaat.
- En waar de bibliotheek één genre op meerdere manieren spelt wint nu de spelling waar de muziek in
  zit, in plaats van degene die de server toevallig het eerst noemde.
- De drempels zijn beredeneerd, niet gemeten tegen de echte genreverdeling. Of de herkenning zelf
  merkbaar beter wordt blijkt pas na een rit; het diagnosescherm laat zien wat er binnenkomt.

### 🔍 Android Auto toont een zoekknop binnen MuMa
- De app gaf nooit aan dat er gezocht kon worden, dus verborg de auto zijn eigen zoekknop en was de
  globale zoekbalk van de auto de enige ingang.
- Zoeken vanuit MuMa loopt door dezelfde spraakparser als de microfoon en het tekstveld.

- MuMa Mobile gaat naar 6.18.0.

## Global Version 0.18.2 (2026-08-20)

### 🎤 Een gesproken genre vindt nu al zijn muziek
- Om hardstyle vragen leverde helemaal niets op, terwijl de zin goed begrepen werd en er
  twintigduizend hardstyle-nummers in de bibliotheek staan.
- De bibliotheek bewaart een genre onder elke schrijfwijze die ooit in een tag stond: "Hardstyle",
  "HARDSTYLE" en "hardstyle" zijn drie losse ingangen. MuMa hield degene die als eerste terugkwam —
  een restant met vier lange mixen — dus een verzoek om nummers vond er geen één van.
- Een uitgesproken genre draagt nu élke schrijfwijze die de bibliotheek ervan heeft. Een genre dat
  het uitgesproken genre alleen maar bevat, zoals "Mainstream Hardstyle", blijft er buiten.
- Dit lost het zoeken op, niet de dubbele genres zelf. Die verdwijnen pas als de bestanden opnieuw
  getagd worden; van de 1651 genreregels wachten er nog 728 op een beslissing en die laat de tagger
  bewust met rust.
- MuMa Mobile gaat naar 6.17.2.

## Global Version 0.18.1 (2026-08-20)

### 🎤 MuMa Voice start nu ook echt de muziek
- Een gesproken of getypte opdracht las de zin goed, doorzocht de bibliotheek goed, en sloot dan de
  app af op het moment dat er iets gevonden was. Dat is opgelost.
- Het viel juist niet op als een fout: precies de opdrachten die *wel* iets vonden klapten eruit,
  dus het leek alsof MuMa Voice niets kon vinden.
- MuMa Mobile gaat naar 6.17.1. Er is verder niets veranderd — de rest van 0.18.0 blijft zoals het
  was.

## Global Version 0.18.0 (2026-08-20)

### 🎤 MuMa Voice: praat tegen de app, niet alleen tegen de auto
- Er staat een microfoonknop in de werkbalk. Tik erop en zeg wat er moet spelen.
- Het gaat door precies dezelfde parser en zoekmachine als Android Auto, dus een zin die in de auto
  werkt werkt hier ook — en andersom.
- De spraakherkenning geeft meerdere lezingen van dezelfde zin terug en MuMa probeert ze op
  volgorde. Dat is wat "hard style" alsnog op "hardstyle" laat uitkomen zonder dat je iets merkt.
- Op hetzelfde scherm staat een tekstveld, zodat je een formulering kunt uitproberen zonder te
  praten.

### 🤔 MuMa vraagt het na als een naam meer dan één ding kan zijn
- "Speel Thunderdome" kan het label zijn, het album, of de playlist. MuMa Voice laat de
  mogelijkheden zien en vraagt welke je bedoelde; je tikt het aan of je zegt "het label".
- In de auto kan dat niet — een mediasessie heeft geen weg terug om iets te vragen — dus daar kiest
  hij de sterkste lezing en legt hij de afgewezen lezingen vast.

### 🗣️ Meer soorten opdrachten
- Albums, playlists en losse titels: "speel album thunderdome af", "speel de afspeellijst zomer af",
  "speel het nummer dragonborn af".
- Sterren: "speel hardstyle met minstens 4 sterren af".
- Twee waarden tegelijk: "speel hardstyle en hardcore af" is één zoekopdracht. "Drum and bass"
  blijft gewoon één genre.

### 🔍 Voice diagnostics, onder Over
- Elke spraakopdracht laat nu een volledig spoor achter: via welke callback hij binnenkwam, de
  zoekopdracht precies zoals ontvangen, élke extra die Android meestuurde, welke parserregel welk
  woord opeiste, wat de bibliotheek over elke term zei, en het verzoek dat er uitging.
- De laatste vijftig blijven bewaard en zijn als tekst te delen.
- Hiermee is eindelijk te zien wat Google van een gesproken zin maakt vóór MuMa hem krijgt —
  vermoedens daarover waren tot nu toe afgeleid, niet afgelezen.

### 🩹 Twee dingen die hierbij rechtgezet zijn
- Vond geen enkel filter iets, dan werd er gezocht op de hele zin. "Speel het nummer dragonborn af"
  zocht dus letterlijk daarnaar en vond niets. Nu wordt er op "dragonborn" gezocht.
- Een gesproken sterrenfilter sleepte elke ongewaardeerde track mee, omdat de server een losse
  ondergrens oprekt tot alles wat niemand ooit beoordeeld heeft. Er gaat nu altijd een bovengrens
  mee.

## Global Version 0.17.1 (2026-08-20)

### 🩹 De hele site gaf 504, en dat lag niet aan het scherm waar je op stond
- LMS heeft net zoveel HTTP-threads als de machine cores heeft. Elke aanvraag die een
  artiestafbeelding bij MuMa ophaalde, hield er daar één van bezet zolang hij op antwoord wachtte.
- Stonden er genoeg tegels tegelijk op het scherm, dan was er geen thread meer vrij. De server bleef
  draaien en zijn poort open houden, maar beantwoordde niets meer — een scrobble niet, een gewone
  ping ook niet — tot iemand hem herstartte.
- Die afbeeldingen wachten nu naast de threads in plaats van erop. Voor de overige MuMa-calls geldt
  een harde limiet: hooguit de helft van de threads mag tegelijk staan wachten.
- Loopt LMS toch ooit vast, dan herstart hij nu zichzelf in plaats van te wachten tot iemand merkt
  dat de site eruit ligt.

### 🔑 Sleutels overleven voortaan een herstart
- Subsonic-sleutels stonden in een database die alleen in het geheugen bestond. Elke herstart van
  LMS gooide ze weg, en voor een client is dat niet te onderscheiden van een verkeerde sleutel: die
  blijft eindeloos proberen met iets dat nooit meer gaat werken.
- **Eenmalig na deze update:** zet het Subsonic-token voor muma-radio opnieuw onder Beheer →
  Gebruikers. Daarna blijft hij staan. Verder hoeft niets opnieuw in te loggen — de webspeler en de
  mobiele app gebruiken gewoon je gebruikersnaam en wachtwoord en raken dit niet.

### 🧹 Kleiner spul dat hieruit voortkwam
- Eén mislukte call naar MuMa legde dertig seconden lang al het uitgaande verkeer stil, scrobbles en
  ratings incluis. Dat gebeurt nu pas als MuMa meerdere keren achter elkaar niet reageert.
- Een ongeldige API-sleutel greep bij elke poging de exclusieve databaselock, ook al bestond die
  sleutel niet. Tijdens een scan stond zo'n aanvraag daarmee achter de scanner in de rij.
- "Geen afbeelding voor deze artiest" werd in het log gemeld als een gateway-fout in plaats van als
  de 404 die het is. Dat is waarom het log vol stond met fouten die geen fout waren.


## Global Version 0.17.0 (2026-08-20)

### 🏷️ Vastgelopen releases staan nu als voorstel in het beheerscherm

- De importer sloeg een release over zodra het catalogusnummer niet in de labeltabel stond, of
  zodra er helemaal geen catalogusnummer in de mapnaam zat. Die bleef liggen in de importmap en
  werd elke ronde opnieuw als waarschuwing gelogd. Op de productiemap gaat dat om 1.197
  verschillende onbekende catalogusnummers en 7.625 mappen zonder bruikbaar nummer.
- Het label blijkt in de meeste gevallen al in de bestanden zelf te staan: in een steekproef van
  25 vastgelopen mappen droegen er 16 een bruikbaar labelveld. De importer leest dat nu uit — de
  labelvelden van een FLAC, het publisher-frame van een MP3 — en valt anders terug op de `.nfo`.
- De voorstellen staan onder **Labelvoorstellen**, gegroepeerd op voorgesteld label. Eén
  bevestiging handelt alle releases van datzelfde label af.
- Bevestig je een voorstel met catalogusnummer, dan wordt die koppeling onthouden en lopen alle
  volgende releases van dat label vanzelf door. Zonder catalogusnummer valt er niets te onthouden
  en wordt alleen die ene map weggezet.
- Het labelveld kiest uit labels die de bibliotheek al kent, zodat een afwijkende schrijfwijze
  geen tweede labelmap aanmaakt. Een afgewezen voorstel komt niet meer terug.

De tabel `rules_label_proposals` wordt bij het opstarten aangemaakt; `migrate_v7_label_proposals.sql`
ligt ernaast voor een handmatige migratie. De lijst vult zich bij de eerstvolgende importronde.

## Global Version 0.16.0 (2026-08-19)

### 🎨 De app heeft nu twee stijlen: Spotify en MuMa
- De instelling onder Uiterlijk bood Groen en Blauw. Dat verwisselde één accentkleur en liet
  verder alles hetzelfde, dus je kon er weinig mee.
- Er staat nu **Spotify** en **MuMa**. Spotify is de app precies zoals hij was. MuMa houdt hetzelfde
  groen voor nummers en blauw voor sets, maar staat op een warmere en diepere achtergrond, scheidt
  lijstregels met een haarlijn in plaats van ze als kaartjes te laten zweven, dimt de minder
  belangrijke tekst echt in plaats van alles hetzelfde grijs te geven, rondt hoeken strakker af en
  kleurt een ingevulde ster goud.
- Spotify blijft de standaard, dus er verandert niets tot je zelf wisselt. Wisselen werkt meteen,
  zonder de app opnieuw te starten.
- Het blauwe accent vervalt. Het blauwe app-icoon is een aparte instelling en blijft gewoon staan.
- Twee dingen die onderweg zijn rechtgezet: een geselecteerde regel versprong van vorm, en het
  uitklapvak was nog een witte balk met zwarte tekst uit een lichte modus die de app niet meer heeft.

## Global Version 0.15.0 (2026-08-19)

### 📦 Weekpakketten worden uitgepakt tot op de release
- Zet je een weekpakket zoals `HHC-2026-WEEK-33.rar` in de importmap, dan bleef na het uitpakken de
  map van het pakket zelf staan, met alle releases daarin.
- De importer keek alleen naar de bovenste laag, vond daar geen catalogusnummer, logde "No valid
  CAT ID found" en keek er nooit in. Geen enkele release uit zo'n pakket is ooit geïmporteerd.
- Er zit nu een stap tussen die de releases uit de pakketmap omhoog haalt, zodat ze precies zo
  verwerkt worden als een losse download. De pakketmap verdwijnt daarna, met de losse `.nfo`- en
  `.sfv`-bestanden erin.
- Een pakketmap wordt herkend aan de inhoud, niet aan de naam: een release bevat zijn audio direct,
  een pakketmap bevat alleen mappen. Een album waarvan de nummers in één submap staan, zoals `CD1`,
  wordt daarom met rust gelaten.
- Bestaat een release al in de importmap, dan blijft die staan en wordt er niets overschreven.

## Global Version 0.14.0 (2026-08-19)

### 🎙️ De stemzoekopdracht begrijpt een heel verzoek
- "Speel willekeurige favorieten uit 2023 af" kwam vroeger bij de vrije-tekstzoekopdracht terecht.
  Die kent alleen artiest-, album- en titelnamen, dus op zo'n zin bleef het stil.
- De zin wordt nu uit elkaar gehaald in de onderdelen waar de bibliotheek op kan filteren: een
  genre, een artiest ("van headhunterz"), een label ("label art of creation"), een jaar ("uit
  2021"), je favorieten, en nummers of livesets. Daarbovenop een volgorde: "willekeurig" schudt,
  "recent" speelt op releasedatum, "recent toegevoegd" op de datum dat de bibliotheek bijkwam.
- Alles is combineerbaar en alles is optioneel, in het Nederlands en in het Engels. "Speel recent
  af" speelt je hele bibliotheek op releasedatum.
- Een naam die de bibliotheek niet kan plaatsen valt weg en de rest speelt gewoon door, dus "speel
  zwabberkore uit 2021 af" speelt 2021. Kan er niets geplaatst worden, dan neemt de gewone
  zoekfunctie het over.
- Nieuw onder Over: een pagina met alle spraakcommando's, want bovenstaande formulering vind je
  niet door tegen de auto te praten en te hopen.

### 🔀 Een tracklijst in de app is zelf te sorteren
- Open je een genre, een label, een festival, een jaar, een podcast, een line-up of een
  sterrenfilter, dan kwam die lijst altijd terug op releasedatum, zonder manier om dat te wijzigen.
- Boven de lijst staat nu dezelfde keuzelijst als in de webinterface: recent uitgebracht, recent
  toegevoegd, meest gespeeld, recent gespeeld, op waardering, op naam en willekeurig.
- De lijst opent op de sortering waarmee je binnenkwam, dus zonder een keuze te maken verandert er
  niets, en je keuze blijft staan als je het scherm draait.
- Albums, afspeellijsten en podcastafleveringen houden hun eigen volgorde en krijgen de keuzelijst
  niet. In offlinemodus blijft hij verborgen, omdat de sortering daar bij de server vandaan zou
  moeten komen.

### ⭐ De Android Auto-bibliotheek toont "Favorieten" nog maar één keer
- De nummers met een ster en de map met favoriete genres en tegels heetten in het Nederlands
  allebei "Favorieten", dus in de auto was niet te zien welke welke was.
- Er is nu één map Favorieten, met daarin "Favoriete nummers" naast de favoriete genres en
  playlists.

## Global Version 0.13.3 (2026-08-19)

### 🎙️ Een genre dat je met je stem opvraagt speelt nu op releasedatum
- "Speel genre hardstyle af" gaf je de nummers die het laatst in je bibliotheek waren beland. Bij
  een importronde is dat honderd nummers uit twintig jaargangen die op één middag binnenkwamen, en
  die verslaan allemaal een release van vorige week.
- De stemzoekopdracht gebruikt nu dezelfde sortering als het blok "Recent uitgebracht" op de
  startpagina: nieuwste release eerst.
- Een nummer zonder releasedatum valt terug op zijn bestandsdatum en sluit de rij, dus er verdwijnt
  niets uit het resultaat zolang de releasedatums nog niet compleet zijn.
- De bladerboom onder Genres is niet veranderd en sorteert nog op datum toegevoegd.

## Global Version 0.13.2 (2026-08-19)

### 🔑 De beheerpagina herkent je weer als beheerder
- De pagina zag niet dat je beheerder bent en laadde vaak helemaal niet. De gedeelde systeemsleutel
  staat in de productie-instellingen onder een andere naam dan de servers doorkregen, en die tweede
  naam was leeg -- dus draaide productie zonder sleutel.
- Dat trof meer dan de beheerpagina: ook de scrobbles en waarderingen die LMS terugstuurt werden
  stilzwijgend geweigerd. Beide schrijfwijzen worden nu doorgegeven, en een release kan niet meer
  uitgerold worden als geen van beide is ingevuld.
- Een sleutel die de server niet meer accepteert blokkeert de pagina ook niet langer. Die bleef
  eeuwig in je browser hangen: elk bezoek "kan niet verbinden", en je beheerstatus leek willekeurig
  te verdwijnen. Hij wordt nu weggegooid en je logt opnieuw in met je spelerwachtwoord. Bij een
  haperend netwerk gebeurt dat expres niet -- dat is geen bewijs dat je sleutel fout is.

### ☁️ SoundCloud kijkt slimmer welke accounts aandacht nodig hebben
- Accounts worden nu gecontroleerd op een ritme dat volgt hoe recent ze iets plaatsten: zesuurlijks
  voor wie deze week postte, en verder dagelijks, driedaags, wekelijks en maandelijks voor accounts
  die al meer dan een jaar stilliggen. De vier nieuwe wachttijden staan onder Systeembeheer →
  Downloaders → Timing.
- Een controle begint met één enkel verzoek om het nieuwste nummer, en slaat het account over zodra
  dat nummer al binnen is. Voorheen werd de hele catalogus doorgebladerd voordat er iets gebeurde --
  een groot account kostte 28 verzoeken per controle, of er nu nieuw werk was of niet.
- Een ronde begint bij de accounts die het verst over hun eigen wachttijd heen zijn, in plaats van
  alfabetisch.

### 🏷️ "File saved" betekent voortaan dat het bestand ook echt geschreven is
- De tagger meldde de opslag één stap vóór het schrijven, dus een bestand dat het bestandssysteem
  weigerde kwam er alsnog als succes uit. Bij de backfill over de bibliotheek waren dat 17356
  meldingen voor 8885 werkelijk geschreven bestanden.


## Global Version 0.13.1 (2026-08-18)

### 🎙️ "Speel mainstream hardstyle af" speelt nu dat genre
- Het woord "genre" was het enige signaal waar de spraakzoekactie op afging, en juist dat woord
  haalt Google Assistent uit je zin zodra hij begrijpt dat je een genre bedoelt. Wat overbleef ging
  naar de gewone zoekactie -- die kent alleen artiest, album en titel -- en landde op een album.
- Een zin zonder het woord "genre" wordt nu ook als genrenaam geprobeerd, en speelt dat genre zodra
  hij precies overeenkomt met een genre uit je bibliotheek.
- Komt hij niet precies overeen, dan verandert er niets: een titel die alleen maar op een genre
  lijkt blijft gewoon door de zoekactie gaan.
- Bij een precieze treffer wint het genre wel van een artiest of album met dezelfde naam. Dat is de
  prijs van de bewoording die de rit overleeft.
- "... af op MuMa" wordt voortaan van de zin afgehaald. Dat gebeurde eerder niet, en de zoekterm
  bevatte dus letterlijk "af op muma".

## Global Version 0.13.0 (2026-08-18)

### 🎙️ Een genre vragen in de auto werkt nu
- De spraakzoekopdracht draaide altijd de vrije-tekstzoekactie, en die kijkt naar artiest, album en
  titel. Een genre komt daar niet in voor, dus "speel genre hardstyle af" liet de auto stil of
  landde op een willekeurig album dat toevallig een woord deelde.
- Een uitgesproken genre draait nu dezelfde lijst als het bladermenu: de laatst toegevoegde nummers
  van dat genre, tot het maximum uit de instellingen, ongeacht waardering.
- "Speel hardstyle sets" of "livesets" geeft de lange opnames in plaats van de nummers.
- Spraakherkenning knipt en plakt namen, dus "hard style" en "tech house music" vinden hun genre
  alsnog. Een genre dat de bibliotheek niet kent valt terug op de oude zoekactie.

### ⏭️ "Speel X hierna af op MuMa"
- Google Assistent kent geen wachtrij-werkwoord voor externe muziekapps: "voeg X toe aan MuMa" wordt
  binnen Assistent zelf geweigerd en bereikt MuMa nooit.
- De instructie reist daarom mee in het speelverzoek zelf, als markeerwoord aan het eind van de zin:
  "speel X hierna af op MuMa", "play X next on MuMa".
- Het gevonden nummer schuift achter wat er speelt; de rest van de wachtrij blijft staan.
- Markeerwoorden tellen alleen aan het eind, dus een titel als "The Next Level" blijft heel.

### 🛠️ Onder de motorkap
- `LmsScanTrigger` kan na een download-, import- of tagronde meteen een incrementele LMS-scan
  aanzetten, zodat LMS' eigen schema van uurlijks naar dagelijks kan zonder dat de bibliotheek
  achterloopt. De helper is er wel, maar draait nog nergens mee -- die aansluiting hoort bij het
  retag-invalidatie- en BPM-plan dat in deze release is vastgelegd.
- Het ontwerp voor twee kiesbare stijlen in MuMa Mobile (Spotify en MuMa) is vastgelegd.
- De backfill-scripts voor releasedatums laden de `.env` van de repository voordat ze de database
  aanspreken. Vanuit een checkout liep het seeding-script eerst de hele bibliotheek af en faalde het
  pas daarna op het wegschrijven.

## Global Version 0.12.2 (2026-08-18)

### 🚗 "Speel alles" in de auto speelt op volgorde
- Shuffle bleef aan staan tussen luisterbeurten door: zette je hem ooit aan op de telefoon, dan bleef
  hij aan tot je hem zelf uitzette. Het bladermenu van Android Auto raakte die stand niet aan, dus
  een wachtrij die je in de auto startte erfde hem -- alleen op de ritten na een geshuffelde
  luisterbeurt, waardoor het willekeurig leek.
- Een wachtrij die in de auto begint, of dat nu via bladeren of via een spraakopdracht is, zet
  shuffle nu uit en speelt in de volgorde die je voor je zag.
- De shuffle-knop in de auto verandert niet: die hutselt de wachtrij zelf door elkaar.

## Global Version 0.12.1 (2026-08-18)

### 📱 "Onlangs beluisterd" doet weer wat het belooft
- Het raster bewoog niet meer. De lijst waar een wachtrij vandaan kwam werd blijvend onthouden in
  plaats van per wachtrij, dus het laatste bladerscherm waaruit je speelde bleef de bron van alles
  daarna — van het beginscherm, uit zoeken, uit de notificatie, uit de auto. Een bron hoort nu bij
  precies één wachtrij.
- Een snelkoppeling verschijnt zodra je op play drukt. Hij werd pas weggeschreven als een nummer
  scrobbelde, en dat gebeurt alleen als het uitspeelt — een lijst starten en doorskippen liet het
  raster onaangeroerd.
- Een genre-, label-, festival-, podcast- of jaarlijst wordt eindelijk als zichzelf herkend. Elk
  bladerscherm draagt zijn tag in de filters in plaats van in een eigen argument, en de historie las
  alleen die argumenten. Spelen uit Raw Hardstyle legde daardoor de compilatie vast waarop het
  nummer stond — Dirty Workz in plaats van het genre. Nu staat Raw Hardstyle er.
- "Speel nu" op één nummer onthoudt de lijst waaruit je het speelde. "Speel hierna" en "Achteraan"
  laten de bron van de lopende wachtrij met rust.

### 🖼 De hoezen zijn terug
- Een album of afspeellijst werd opgeslagen zonder het id waarop de hoes hangt, dus het raster
  tekende een placeholder waar eerst de hoes stond.
- Een genre, festival, label of podcast heeft zelf geen hoes en leent er nu één van een nummer met
  die tag, net zoals een artiest zijn foto al leende — één keer opzoeken per snelkoppeling, daarna
  bewaard.

### Nog niet
- Een sessie die volledig vanuit Android Auto of de notificatie start heeft geen bladerscherm
  erachter en laat dus geen spoor na op het beginscherm. Het album van wat er speelde vastleggen is
  bewust weggehaald: dat is niet de plek waar je heen ging.

## Global Version 0.12.0 (2026-08-17)

### ⭐ Livesets zijn eindelijk per festival te vinden
- De Festivals-tab liet vijftien namen zien, terwijl je bibliotheek sets bevat van Qlimax, Reverze,
  Ground Zero, Q-BASE, X-Qlusive, Thunderdome, Masters of Hardcore en Pussy Lounge. Die staan er nu
  allemaal in: 63 festivals, elk met de schrijfwijzen waaronder ze in titels en mapnamen voorkomen.
- De herkenning hing alleen aan YouTube-downloads. Juist de map met je livesets kwam er dus nooit
  langs. Hij draait nu ook op Livesets, Warm Up Mixes, de generieke mappen en SoundCloud.
- Naast de titel wordt nu ook naar de map gekeken. Bij scene-releases noemt de titel de artiest en
  de map het evenement, dus `Livesets/Qlimax 2022/` is daar de betere bron.

### 🛠 Waarom er zo weinig in stond
- Een festival moest per editie ingevoerd worden voordat het überhaupt herkend werd. Eén rij is nu
  genoeg om te labelen; een editie voegt alleen de datum toe.
- Bestanden die los in Warm Up Mixes stonden werden helemaal overgeslagen — ook voor genre en
  artiest. De tagger liep alleen over de submappen.
- Herkenning gaat op genormaliseerde tekst, dus accenten, leestekens en een spatie te veel maken
  niet meer uit. En "Rise" matcht niet langer op "Sunrise".

### 🎙 Radioshows en podcasts zijn een eigen categorie geworden
- Isaac's Hardstyle Sessions, Hard With Style en The Uptempo Tribe Podcast waren niet te
  onderscheiden van welke andere lange mix dan ook. Ze hebben nu een eigen label, een eigen
  overzichtspagina en een afleveringenlijst per show.
- Gemeten over de bibliotheek: 14.222 bestanden passen op een show- of afleveringspatroon, en
  daaruit komen 208 series met acht of meer afleveringen. De grootste zijn KTRA (818), Twisted's
  Darkside Podcast (313), B2S TV (308), Hardcore Italia (308) en Monstercat Podcast (301).
- De map `Podcasts` had helemaal geen serieregel, dus daar stond bijvoorbeeld een aflevering van
  The Magic Show als uren naamloze mix in je bibliotheek.
- Welke shows meedoen bepaal je zelf onder Beheer > Podcasts, met dezelfde goedkeuren-, afwijzen- en
  samenvoegenknoppen als bij genres. Eén show heeft vaak meerdere schrijfwijzen, dus die kun je vanaf
  het begin aan elkaar knopen in plaats van ze los te laten staan.
- De showlijst wordt voorgesteld door de bibliotheek zelf te meten, niet met de hand geschreven.

### 🛠 Waar een showtitel juist géén show is
- De regel draait bewust niet op de map `EPs`. "Hard With Style" (200 bestanden) en "Hardcore
  Blasters" (720) zijn daar platenlabels, en dat is precies de plek waar een shownaam en een
  labelnaam op elkaar lijken.
- Herkennen gebeurt op titel én pad, dus een show die zichzelf alleen in de mapnaam noemt telt ook
  mee. Een afleveringsnummer wordt meegenomen als het er staat, maar is niet verplicht.
- `ALBUM` en het tracknummer worden met rust gelaten. Die overschrijven is niet terug te draaien.

### 📻 Sneller zichtbaar
- Na een tagronde vraagt MuMa de muziekserver zelf om te scannen, in plaats van te wachten tot die
  er uit zichzelf aan toe is.

### 📱 MuMa Mobile
- Het beginscherm is opnieuw ingedeeld. Memories staat nu als één balk bovenaan in plaats van een
  carrousel van jaren, en verdwijnt op een dag waar niets in zit.
- De snelkoppelingen gaan niet meer over welke schermen je opent, maar over wat je echt geluisterd
  hebt: "Onlangs afgespeeld" wordt geschreven als je op afspelen drukt, en onthoudt de lijst waar de
  wachtrij uit kwam.
- "Onlangs bijgewerkt" is vervangen door twee echte nummerlijsten — "Onlangs uitgebracht" en
  "Onlangs toegevoegd" — allebei met een knop om verder te kijken.
- Hoeveel je te zien krijgt stel je zelf in: het aantal snelkoppelingen (2 tot 10) en het aantal
  regels per lijst (1 tot 10).
- Er is een Podcasts-pagina bijgekomen, met dezelfde shows als in de webspeler.

### 🧭 Wat nog niet kan
- Radio is nog geen bron voor een snelkoppeling. Het bestaat alleen in de Android Auto-verkenner en
  heeft nog geen eigen plek in de telefoon-app.
- Een snelkoppeling naar een genre onthoudt het genre, niet de sortering die op dat moment op het
  scherm stond. Je krijgt hem dus terug in de standaardvolgorde.

### 🧰 Na het uitrollen
- Deze uitgave verandert wat de tagger zou schrijven, maar niet wanneer hij het schrijft: bestanden
  die hij al eens verwerkt heeft blijft hij overslaan zolang hun wijzigingsdatum gelijk blijft. Om de
  nieuwe labels op bestaande bestanden te krijgen zijn `migrate_v7_festivals.sql` en
  `migrate_v9_podcasts.sql` nodig, moet `PODCAST` bij de extra tags van de muziekserver, en moet
  `needs_rescan` gezet worden. Zonder die stappen verandert er aan je bestaande bibliotheek niets.

## Global Version 0.11.0 (2026-08-17)

### ⭐ Labelnummers hebben nu een releasedatum op de dag
- Een import las alleen het jaartal uit de tags. Daardoor stond alles van 2026 als één blok door elkaar,
  kwam er niets van dit jaar bovenaan bij "recent uitgebracht", en kon Memories er nooit een verjaardag
  op vinden.
- De exacte datum blijkt meestal al mee te komen: de scene-NFO in de releasemap noemt hem letterlijk
  (`Str.date : 16-01-2026`). Gemeten over 150 releases staat daar voor 63 een datum in, tegen 17 in de
  audiotags zelf.
- Die datum wordt nu als originele releasedatum in de bestanden geschreven, en de bibliotheek, LMS en de
  telefoon-app lezen allemaal diezelfde waarde. Sorteren op releasedatum werkt daarmee overal hetzelfde.
- Staat er alleen een dubbelzinnige datum (`05.06.2026` kan 5 juni of 6 mei zijn), dan wordt de volgorde
  bepaald door waar het jaartal staat. Voor de 30 scene-groepen die het Amerikaans opschrijven is dat
  uitgemeten en vastgelegd, in plaats van gegokt.

### 🛠 Oude muziek blijft oud
- Een NFO noemt vaak de ripdatum in plaats van de releasedatum. Die wordt alleen geaccepteerd als het
  jaar klopt met het jaartal van de release, dus een vinylrip uit 1995 die in 2024 gerippt is blijft
  netjes uit 1995 staan.

### 📱 MuMa Mobile
- De app gebruikt de originele releasedatum als de server die stuurt, en valt terug op de datum van deze
  uitgave als die preciezer is.

## Global Version 0.10.0 (2026-08-17)

### ⭐ Je ratings komen weer aan in music-management
- De koppeling die een rating doorgeeft zoekt het nummer op via het bestandspad, maar kende alleen de
  schrijfwijze `/mnt/music/...`. Sinds de muziekbibliotheek onder `/music` hangt vond die zoekopdracht
  niets meer, en werden 202 van de 336 doorgegeven ratings weggeschreven onder een nummer-id dat niet
  meer bestaat. Beide schrijfwijzen worden nu herkend, in allebei de richtingen.
- Er is een herstelscript bijgekomen dat de sterren terugzet die verdwenen toen de bibliotheek opnieuw
  werd toegevoegd. Het leest de twee kopieën die dat overleefden — de RATING-tags in de bestanden zelf
  en de doorgegeven ratings in music-management — en raakt een rating die er al staat nooit aan.

### 🔗 De adresbalk klopt nu overal
- Schermen die geen eigen adres hadden — luistergeschiedenis, favorieten, een geopende afspeellijst,
  en elk tabblad in Instellingen en Beheer — hebben er nu wel een. `/management/scanner` en
  `/playlist/1234` kun je dus bookmarken, verversen en doorsturen.
- `/settings` of `/management` zonder tabblad opent nog steeds het tabblad dat je het laatst gebruikte.
  Een adres met een tabblad dat niet meer bestaat opent het eerste tabblad in plaats van een leeg scherm.
- Terug en vooruit lopen door de schermen die je bezocht, tabbladwissels meegerekend.
- Genres en labels houden hun naam in het adres, dus eerder gedeelde links blijven werken.

### 🐛 Verversen op een genre met een punt erin
- Een genre als `nu.jazz` gaf bij verversen "File not found": LMS zag de punt aan voor een
  bestandsnaam. Alleen echte bestandsextensies worden nu nog zo behandeld.

### 🔒 LMS serveert geen bestanden meer van buiten de webmap
- Een adres met `..` erin kwam uit op een echt bestand op schijf en werd gewoon teruggegeven. Zulke
  verzoeken krijgen nu een 404.

## Global Version 0.9.3 (2026-08-15)

### 🛠️ Opgelost

- **Bij elk genre stond "0 nummers".** De genrepagina telde nergens meer iets op, terwijl er
  bijvoorbeeld 67.653 Hardstyle-nummers in de bibliotheek zitten. De server bewaart die aantallen
  apart van de nummers zelf, en werkte ze alleen bij als een scan iets nieuws vond. Een scan die
  halverwege afbrak liet ze daardoor op nul staan, en elke volgende scan sloeg het bijwerken over
  omdat er niets te doen was. De scan controleert nu of die aantallen nog kloppen en herstelt ze
  vanzelf.
- **Op de telefoon kwam je niet meer uit het beheerscherm.** De tabbladen binnen beheer en
  instellingen stonden in een zijbalk die op een klein scherm verborgen is, dus het scherm opende op
  het laatst gebruikte tabblad zonder uitweg. Er zit nu een menuknop in de bovenbalk die de zijbalk
  als uitschuifpaneel opent.

## Global Version 0.9.2 (2026-08-15)

### 🛠️ Productiefouten uit de logs

- **De muziekscan legde LMS plat.** Elke scan (elk uur) liet het proces crashen op een
  databasefout, goed voor 835 herstarts per dag. Geen enkele scan kwam ooit af, dus afspeellijsten
  uit m3u-bestanden verschenen nooit in de speler. Oorzaak: een afspeellijst heeft geen eigenaar,
  en dat werd verkeerd opgeslagen — als een ongeldig gebruikersnummer in plaats van "leeg".
- **De workers lieten databaseverbindingen openstaan.** Tien plekken openden een verbinding zonder
  hem te sluiten. De importer alleen al was goed voor 841.000 waarschuwingen per dag in de
  database. Dat is opgelost bij de bron.
- **De radio kreeg letterlijk de tekst van een instelling doorgestuurd** in plaats van de sleutel
  zelf, door een schrijfwijze in het configuratiebestand die de versie van docker-compose op de
  server niet ondersteunt. Let op: hiermee werkt de radio nog niet volledig — LMS bewaart deze
  sleutels alleen in het geheugen, dus ze overleven geen herstart. Dat punt staat nog open.
- **SoundCloud-downloads werkten weer tegen de 403-blokkade aan** doordat een benodigd onderdeel
  ontbrak in het downloader-image.
- **MusicBrainz-fouten vulden het log** met zo'n 2.300 regels per dag. De wachttijd is verruimd, er
  wordt één keer opnieuw geprobeerd, en een tijdslimiet telt niet langer als fout.

## Global Version 0.9.1 (2026-08-14)

### 📄 Alleen ontwerpdocumenten
- Twee ontwerpen die al geschreven waren maar nog niet gemerged: origin-metadata sidecars voor de
  downloaders en de importer, en navigatie uit het track-info-scherm in MuMa Mobile.
- Er is geen enkele regel uitvoerende code gewijzigd. De images zijn inhoudelijk gelijk aan 0.9.0;
  deze release verandert het versienummer en verder niets.

## Global Version 0.9.0 (2026-08-14)

### 🔔 De webspeler vertelt het nu als er iets misgaat
- Een scrobble die de server nooit haalde, een rating die geweigerd werd, muziek die niet wilde
  starten, een stream die niet laadde — dat verdween allemaal in de browserconsole, waar niemand
  kijkt. Het verschijnt nu rechtsboven als melding.
- Fouten blijven staan tot je ze wegklikt of de pagina ververst; waarschuwingen en bevestigingen
  verdwijnen vanzelf. Dezelfde melding twee keer telt op in plaats van te stapelen.
- Alleen speler-fouten en dingen die jij zelf deed worden gemeld. Achtergrondwerk blijft stil, en
  de beheertabbladen houden hun eigen statuspanelen.

### 🚫 Geen blokkerende alert-popups meer
- Een nummer verversen en de wachtrij als afspeellijst opslaan gebruikten nog `alert()`-popups.
  Die zetten de pagina stil en pasten nergens bij. Beide melden nu via de meldingen.

### ⭐ Geweigerde ratings en verloren scrobbles
- In 0.8.3 stopten de sterren met doen alsof een geweigerde rating was opgeslagen. Nu krijg je er
  ook een melding van, en dezelfde controle geldt voortaan voor scrobbles — die gingen tot nu toe
  op precies dezelfde manier stilletjes verloren.

## Global Version 0.8.3 (2026-08-14)

### 🎬 YouTube-downloads worden nu getagd zoals SoundCloud-downloads
- De artiesten bleven in de titel staan. De YouTube-tak had helemaal geen artiest-herkenning; er zat
  één handgeschreven split in die alleen werkte zolang de artiest-tag nog gelijk was aan de
  kanaalmap. Zodra YouTube z'n eigen muziek-credits meegaf, klopte dat niet meer en gebeurde er
  niets. `Deadly Guns & The Dark Horror - In The Pit (Official Videoclip)` bleef dus zo staan.
- Ook plakte hij de gevonden artiest ernaast in plaats van erover, waardoor de kanaalnaam als
  tweede artiest bleef hangen.
- YouTube draait nu dezelfde regels als SoundCloud: streepje, `@`, `by`, `presents`, `feat.` en
  losse artiesten, gecontroleerd tegen je artiestenlijst. Het album, de uitgever, de festival-
  herkenning en de kanaal-naar-genre-lookup blijven YouTube-eigen.

### 🏷️ Geen genre `Music` meer op YouTube-nummers
- yt-dlp valt voor het genre terug op de YouTube-categorie van de video als er geen echt genre is,
  en die is bij muziek altijd `Music`. Bij video's zonder categorie kwamen zelfs de YouTube-
  trefwoorden als genre binnen. Allemaal belandden ze in je genre-wachtrij.
- Nieuwe downloads krijgen dit niet meer. Voor wat al binnen is zet de migratie de YouTube-
  categorieën op de zwarte lijst en vraagt hij de tagger de YouTube-map opnieuw te bekijken, zodat
  bestaande nummers ook opgeschoond worden.

### 🔐 De systeem-API-sleutel staat niet meer in de broncode
- De sleutel zat als fallback in tien routers. Dat is eruit; er is nu één plek die hem uitleest en
  die weigert te werken als er geen sleutel is ingesteld.
- **De sleutel zelf is hiermee niet vervangen.** Hij staat nog in de git-geschiedenis en blijft
  geldig tot je hem overal roteert.

### 🗂️ De browse-weergaven zitten onder één inklapbare Library
- Scheelt ruimte in de navigatie.

## Global Version 0.8.2 (2026-08-12)

### 🏷️ Genres worden nu herkend ongeacht hoofdletters
- SoundCloud levert het genre precies zoals de uploader het typte. `uptempo` werd geaccepteerd,
  maar `Uptempo`, `UPTEMPO`, `techno`, `hardcore` en `frenchcore` gingen de prullenbak in als
  "onbekend genre", terwijl het genre wél in je regels stond — alleen met andere hoofdletters.
- Dat matcht nu hoofdletter-ongevoelig, en er wordt weggeschreven zoals jij het genre hebt
  opgeslagen. Je krijgt dus geen `uptempo` meer náást `Uptempo Hardcore` bij hetzelfde nummer.

### ⏱️ De genre-fetcher verspilt geen minuut meer aan verdwenen nummers
- Na elke bevraging wachtte hij een volle minuut, ook na een verwijderd nummer (404) of een nummer
  dat SoundCloud alleen versleuteld uitlevert. Een weigering (403) werd bovendien genegeerd, waarna
  de volgende duizend nummers tegen dezelfde weigering aanliepen.
- Nu wordt onderscheid gemaakt: verdwenen nummers kosten 5 seconden, een weigering leidt tot een
  oplopende pauze van 5 minuten tot maximaal een uur, en vijf weigeringen op rij stoppen de ronde.
- Het eindoverzicht laat zien hoeveel nummers verdwenen waren, hoeveel weigeringen er waren en wat
  er anders misging.

## Global Version 0.8.1 (2026-08-08)

### 🎵 Elk genre van een nummer is nu een eigen link
- Staan er meerdere genres bij een nummer, dan was de hele reeks één link — klikken op
  `hardstyle, hardcore` zocht naar een genre met precies die naam, dat niet bestaat.
- Nu is elk genre apart aanklikbaar en kom je gewoon bij het genre waar je op klikt.
- De kolom leest verder onveranderd; alleen de links zijn opgesplitst.

## Global Version 0.8.0 (2026-08-07)

### 🎨 Groen of Ultrasonic-blauw, en het icoon kies je los
- De app heeft nu twee accentkleuren: het vertrouwde MuMa-groen, of het indigo van het oude
  Ultrasonic. Je vindt het onder Instellingen → Uiterlijk.
- Het app-icoon is een aparte instelling in dezelfde twee kleuren. Blauw accent met een groen icoon
  mag gewoon; de twee staan los van elkaar.
- De oude thema-instelling bood Dag & Nacht, Donker en Zwart aan, en alle drie leverden precies
  hetzelfde zwarte thema op. Die keuze doet nu eindelijk iets.
- Sets-modus houdt in beide thema's een eigen kleur, zodat je in één oogopslag ziet of je in
  nummers of in sets zit.
- Sommige launchers halen de app van je beginscherm als het icoon verandert; de app zegt dat erbij
  op het moment dat je wisselt.

### 🎧 De laatste koptelefoontjes zijn weg
- De meldingen voor downloads en afspelen tonen het MuMa-merkteken in plaats van het geërfde
  Ultrasonic-koptelefoontje.

## Global Version 0.7.0 (2026-08-07)

### 📜 Een logboek in plaats van een meldingenlijst
- Elke dienst schrijft nu gebeurtenissen met een niveau — `INFO`, `WARNING`, `ERROR`, `CRITICAL` —
  rechtstreeks naar een nieuwe `events`-tabel. Die tabel is de bron van waarheid; ntfy is voortaan
  een afnemer in plaats van de enige plek waar een melding ooit bestond.
- De tab **Meldingen** heet nu **Logboek** en heeft filters die er toe doen: chips per niveau met
  een teller, een filter per dienst, een tijdvenster en zoeken. De tellers blijven staan als je een
  niveau uitzet, want juist dan wil je zien wat er achter schuilgaat.
- Een nieuw ntfy-onderwerp krijgt automatisch alles vanaf `WARNING`, met een eigen prioriteit en tag
  per niveau. Herhalingen binnen vijf minuten worden samengevoegd, zodat één haperende verbinding je
  telefoon niet plat legt.
- `GET /health` rapporteert nu echt de database en de achtergrondlussen en geeft 503 bij problemen,
  in plaats van altijd `ok` te zeggen.

### 🎵 Nummerinfo in de app met één tik
- Tik op de titel van het spelende nummer en er schuift een venster omhoog met alles wat we weten:
  de hoes op een vervaagde versie van zichzelf, de vijf sterren, en artiest en album als regels waar
  je op door kunt klikken.
- Songtekst, delen, bookmark en verversen staan er als knoppen. Daaronder genre, tracknummer,
  uitgiftedatum en duur, met de technische details dichtgeklapt. Lang indrukken op het pad kopieert
  het.
- Het overloopmenu rechtsboven raakt daarmee zeven regels kwijt en gaat weer over de wachtrij en de
  speler. Velden die het nummer niet heeft verdwijnen nu, in plaats van als `Jaar: ` te blijven staan.

### 🔎 Sorteren en filteren op genres, labels en afspeellijsten
- De drie overzichten hadden geen enkele knop: genres alfabetisch met alles onder tien tracks
  stilzwijgend weggelaten, labels alfabetisch zonder aantallen, afspeellijsten in willekeurige
  volgorde. Ze delen nu een zoekveld, een sorteersleutel met richting, een favorietenchip en een
  live "getoond van totaal".
- Genres en labels krijgen chips voor **minimaal 10/50/100** in plaats van de vaste drempel, dus de
  lange staart is verborgen maar bereikbaar. Afspeellijsten sorteren op lengte en laatste wijziging
  en krijgen een chip voor van mij / openbaar / privé.
- Labels en afspeellijsten kun je nu favoriet maken, net als genres al kon, en die lijsten volgen je
  account.

### 🐛 Opgelost
- Op een label klikken filterde op het verkeerde: `label:Kompakt: Total` werd op elke dubbele punt
  gesplitst. Namen worden nu heel genomen. Een genre of zoekterm van een ander scherm versmalde
  bovendien stilletjes het label dat je net had aangetikt; die filters worden nu gewist.
- Het beheerscherm bleef na sluiten doorvragen naar de voortgang van artiestafbeeldingen.

## Global Version 0.6.0 (2026-08-06)

### 📻 Radiokanalen die ergens over gaan
- Een kanaal was voorheen "de hele bibliotheek" of hooguit één genre. Nu is een kanaal een
  **opgeslagen filter**: label, genre, artiest, lengte, jaar of waardering, in elke combinatie.
  Q-dance Records en Dirty Workz zijn daarmee twee kanalen in plaats van allebei "hardstyle".
- Kanalen beheer je op de **beheerderspagina**: aanmaken, bewerken, in en uit de lucht halen. Met
  **proefdraaien** zie je vóór het opslaan hoeveel tracks een filter oplevert, met een voorproefje.
  Dat is meteen de plek waar een labelnaam die de server niet kent boven water komt.
- De speler laat je **kiezen** zodra er meer dan één kanaal in de lucht is, met per kanaal een
  regeltje over wat het draait. Is er maar één kanaal, dan begint die gewoon meteen.

## Global Version 0.5.5 (2026-08-06)

### 🎨 MuMa stond er twee keer
- Het logo met de naam **MuMa** stond zowel links in de zijbalk als rechtsboven naast je profielknop.
  Die rechterbovenhoek is nu leeg op de profielknop na.

## Global Version 0.5.4 (2026-08-06)

### 🐛 Drie foutjes die bij het testwerk boven water kwamen
- **"Zie meer" in de zoekresultaten werkt weer.** Klikken op die link deed niets — de volledige
  resultatenlijst ging niet open.
- **Een kapot m4a-bestand op een alleen-lezen schijf** liet de tagger struikelen met een
  onbegrijpelijke foutmelding in plaats van het bestand netjes over te slaan.
- Een interne hulpklasse (`BoundedTreeSet`) leverde een lege lijst op als je hem met bestaande
  inhoud aanmaakte. Niets in de app gebruikte dat, maar de valkuil is nu weg.

### 🧹 Opgeruimd
- Twee schermen in het beheergedeelte die nergens meer werden gebruikt zijn verwijderd.

## Global Version 0.5.3 (2026-08-05)

### 🧪 Veel meer van MuMa wordt nu automatisch getest
- De webinterface ging van 25% naar 80% getest, de Python-diensten van 78% naar 88%. Concreet: het
  inlogscherm inclusief de Google-toegangsaanvraag, het startscherm, de speler, artiest- en
  albumpagina's, dynamische afspeellijsten, tagger-regels, genre-curatie, de ListenBrainz-import en
  de bibliotheekbrowser worden nu bij elke wijziging nagelopen.
- De ml-analyzer had helemaal geen tests. Die zijn er nu voor de analyzer zelf, de
  onderhoudsscripts en de voorspeller.

### 🔧 Het dekkingscijfer van de muziekserver klopte niet
- Het rapport voor de server keek naar 18 bestanden van de 818, oftewel 453 van de 76 000 regels.
  De "36,9%" ging dus over minder dan 1% van de code. Oorzaak: een bouwoptie die veel bronbestanden
  samenvoegt, waardoor de meting niet meer bij de echte bestanden kon komen. Die staat nu uit tijdens
  het meten en blijft aan voor wat er wordt uitgerold. Het rapport dekt nu 686 bestanden en 44 034
  regels.
- Voor de Android-app telt de meting niet langer automatisch gegenereerde databasecode mee — dat was
  bijna een vijfde van de app, en daar hoort niemand tests voor te schrijven.

## Global Version 0.5.2 (2026-08-05)

### 🎨 MuMa heeft eindelijk een eigen naam en een eigen logo
- De app op je telefoon heette "MuMa Mobile" en het tabblad in je browser "MuMa Spotify". Dat is nu
  overal gewoon **MuMa** — Spotify noemt zijn app tenslotte ook geen "Spotify Mobile".
- Er is een eigen beeldmerk: vijf staafjes in een groene schijf, waarvan de bovenrand een M vormt.
  Van een afstand een equalizer, van dichtbij de M van MuMa. Je ziet hem op je startscherm, in het
  tabblad van je browser, op het inlogscherm, in de zijbalk en rechtsboven in de webpagina.
- Tot vandaag stond er in de zijbalk letterlijk het logo van Spotify. Dat is vervangen.
- De app installeert gewoon over de vorige heen; je hoeft niets opnieuw in te stellen.

### ⏮️ "Onlangs afgespeeld" onthoudt weer wat je hebt geluisterd
- Het raster op de startpagina bewaarde alleen wat je zelf aantikte in een lijst. Wie via Android
  Auto, de melding of de wachtrij luisterde, liet dus niets achter: een avond muziek in de auto
  veranderde er niets aan.
- Ook "Laatst gespeelde genres" werd nergens meer bijgewerkt, terwijl Android Auto die lijsten wél
  bleef tonen — ze waren daardoor altijd leeg.
- Allebei worden ze weer bijgehouden: elk nummer dat je uitluistert zet zijn album in het raster en
  zijn genres in de genrelijst.

## Global Version 0.5.1 (2026-08-05)

### 📲 "Controleer op updates" ziet nieuwe versies weer
- Sinds de naamswijziging heette het geüploade installatiebestand `muma-mobile-...` in plaats van
  `ultrasonic-...`, en de downloadsite gebruikt precies dat stukje naam om bij te houden welke
  versies bij elkaar horen. De app vroeg nog naar de oude naam en kreeg daardoor niets terug:
  versie 6.9.0 was onzichtbaar en je telefoon meldde netjes dat je bij was.
- De bestandsnaam staat weer op het oude, en de app vindt zijn updates weer. Verder verandert er
  niets — de app blijft MuMa Mobile heten.

## Global Version 0.5.0 (2026-08-05)

### 🎬 Muziekvideo's worden nu echt als video binnengehaald
- In de database stond al jaren per kanaal of het audio of video moest zijn, en acht kanalen —
  Q-dance, Intents, Bass Events, Art of Dance, Da Tweekaz, Elektrum, Supremacy en B2S — stonden op
  video. Daar werd nooit iets mee gedaan: ze werden gewoon als audio opgehaald. Vanaf nu niet meer.
- Video komt binnen in de hoogste kwaliteit die YouTube aanbiedt. Geen limiet: waar er 4K is, krijg
  je 4K.
- De video's landen in `/mnt/music/Youtube_Video`, netjes per kanaal, buiten je muziekbibliotheek.
  Je speler en de scanner zien er dus niets van, en er komt geen mkv tussen je nummers te staan.
- Audio gaat voor. Een ronde haalt eerst alle muziekkanalen op en pas daarna de videokanalen, dus
  als YouTube ons onderweg afknijpt kost dat de video's en niet je muziek.
- **De 360p-bestanden waren geen keuze maar een storing.** Zonder ffmpeg kan yt-dlp beeld en geluid
  niet samenvoegen en pakt het het enige kant-en-klare bestand dat YouTube nog geeft: 640x360. De
  downloader weigert nu te draaien als ffmpeg ontbreekt, in plaats van daar stilletjes nog meer van
  te maken.
- Wat er al aan losse videobestanden in je muziekmap rondslingert kun je opvragen met
  `tools/list_youtube_video_residue.py`. Die laat zien welke het zijn en hoe groot; weggooien doe je
  zelf.

**Let op:** zet `youtube_video_folder` op `/mnt/music/Youtube_Video` in je `.env` of in het
instellingenscherm, anders slaat de downloader de videokanalen over.

## Global Version 0.4.0 (2026-08-05)

### ⭐ Favoriet bestaat niet meer los: 5 sterren *is* favoriet
- Je had twee manieren om te zeggen dat je iets goed vindt, en die konden elkaar tegenspreken: een
  nummer op vier sterren dat ook een hartje had, of een hartje zonder waardering. Vanaf nu is er
  één schaal, van 0 tot 5, en het hoogste cijfer is je favoriet.
- Je favorietenlijsten blijven staan waar ze stonden. Ze tonen voortaan wat vijf sterren heeft.
- De hartjes en losse sterknoppen zijn weg: in de app uit de nummerlijsten, uit de speler en uit
  het menu daarachter, en in de webinterface van de server. De vijf sterren blijven over.
- **Albums kun je nu ook waarderen.** De ster op een albumregel zet vijf sterren in plaats van een
  vlaggetje dat nergens heen ging — en die waardering belandt wél in je bestandstags.
- Waardeer je vanuit een andere Subsonic-app? Die knop blijft werken en zet vanaf nu vijf sterren.
  Voorheen ging zo'n hartje onderweg naar je tags verloren.
- Alles wat je eerder als favoriet had gemarkeerd wordt omgezet naar vijf sterren. Had je al een
  eigen waardering op iets staan, dan blijft die staan — een echte beoordeling wint altijd.

### 📱 De app heet nu MuMa Mobile
- De Android-app heet niet langer Ultrasonic maar **MuMa Mobile**, in lijn met de rest van MuMa.
  Je ziet de nieuwe naam op je startscherm, in de meldingen en in de app zelf.
- Je servers, instellingen en downloads gaan gewoon mee — de update installeert er overheen, je
  hoeft niets opnieuw in te stellen en niet opnieuw in te loggen.
- **Heb je een widget op je startscherm staan? Haal die er na het bijwerken één keer af en zet hem
  er opnieuw op.** Je startscherm onthoudt de oude naam van de widget, dus tot je dat doet meldt hij
  "kan widget niet laden". Dit is eenmalig.
- De vaste server in de app heet nu "MuMa" in plaats van "LMS".

## Global Version 0.3.0 (2026-08-05)

### ⭐ In Android Auto kon je alleen 1 ster geven
- Stond een nummer op 5 sterren, dan werd het 1. Stond het op 1, dan bleef het 1. En een nummer
  zonder waardering kreeg er ook 1 — een andere waardering was in de auto niet te geven.
- De knop geeft de waardering die erop staat mee aan de auto, maar Android Auto stuurt die
  informatie niet terug. De app begon daardoor elke tik weer bij nul en kwam altijd op 1 uit.
- De knop kijkt nu naar het nummer dat speelt en loopt weer netjes door 0, 1, 2, 3, 4, 5 en terug
  naar 0. Een waardering die je op de telefoon geeft, staat nu ook meteen goed op de knop in de auto.

### 🎚️ Zelf kiezen hoeveel nummers een genre oplevert
- Op het genre-scherm in de Android-app staat nu een keuzelijst: 10, 25, 50, 100 of 500 nummers.
- Het genre dat je daarna aantikt, laadt precies dat aantal.
- De instelling onder Instellingen deed tot nu toe niets — die werd onder een andere naam
  opgeslagen dan de app uitlas, dus je kreeg altijd 100 nummers. Beide gebruiken nu dezelfde
  waarde.

## Global Version 0.2.1 (2026-08-03)

### 🔑 Uitgelogd worden na een deploy is voorbij
- Na elke deploy werd iedereen er binnen enkele seconden weer uitgegooid: "verkeerde
  gebruikersnaam of wachtwoord", terwijl er niets mis was met het wachtwoord.
- De muziekserver stuurde zijn wachtwoordcontroles door dezelfde verbinding die bedoeld is voor
  beleefde aanvragen aan diensten als ListenBrainz: één tegelijk, opnieuw proberen bij een fout, en
  bij elke storing dertig seconden lang helemaal niets meer versturen. Eén verbindingsfout — en die
  levert elke deploy op, want music-manager wordt opnieuw opgebouwd — legde dus *alle* aanmeldingen
  dertig seconden stil. Alles wat stond te wachten liep in zijn eigen time-out van tien seconden, en
  zo'n time-out werd naar buiten gemeld als een fout wachtwoord. Apps gooiden daarop hun opgeslagen
  inloggegevens weg en probeerden opnieuw, wat de rij weer vol hield: het herstelde nooit uit
  zichzelf, alleen een herstart van de server hielp.
- Wachtwoordcontroles gaan nu rechtstreeks en los van elkaar, met een time-out van twee seconden in
  plaats van tien. Een gezonde controle is in minder dan een tiende seconde klaar.
- En als de inlogdienst echt even onbereikbaar is, krijg je dat nu ook te horen in plaats van
  "verkeerd wachtwoord". Je app houdt je gegevens gewoon vast en probeert het opnieuw.

## Global Version 0.2.0 (2026-08-03)

### 📱 Tracklijst met drie regels
- In de Android-app staan album en artiest samengeperst op één regel, waardoor beide afkappen
  zodra een titel wat langer is.
- Onder Instellingen > Appearance kies je nu tussen 2 regels (zoals het was) en 3 regels: titel,
  album en artiest onder elkaar, met rechts de sterren, de releasedatum en de speelduur.
- De compacte weergave blijft de standaard en ziet er onveranderd uit.

### 🛠️ Beheer-tabblad was voor iedereen verborgen
- Ook beheerders zagen het Beheer-tabblad niet meer.
- De controle op beheerdersrechten gaat naar `api/auth/verify`, en dat adres viel onder het
  `/api/auth/`-voorvoegsel dat de app behandelt als "hier hoeft geen sleutel bij". Het verzoek
  vertrok dus zonder sleutel: 401, leeg antwoord, geen beheerder.
- De app noemt nu de vier inlogadressen apart in plaats van een heel voorvoegsel, en de controle
  wordt opnieuw gedaan zodra de app terugkomt uit de achtergrond en zodra het automatisch inloggen
  een sleutel heeft opgehaald.

### 🔁 Scherm draaien verdubbelde de afspeellijst
- Honderd nummers werden er tweehonderd, tweehonderd werden er vierhonderd.
- Bij het draaien wordt het scherm opnieuw opgebouwd en zet de app de opgeslagen sessie terug —
  maar de speler zelf blijft gewoon draaien met de lijst er nog in, en terugzetten betekent
  toevoegen.
- De opgeslagen sessie wordt nu alleen nog teruggezet in een lege speler. Draait de speler al, dan
  is die de bron van waarheid en blijft de lijst zoals hij was.

## Global Version 0.1.3 (2026-08-02)

### 🔐 Inloggen hield het maar een paar seconden vol
- Wie inlogde, stond er even later weer buiten: op Android verscheen "The server rejected the stored
  credentials" en daarna "Logging out", in de webinterface kwam het inlogscherm terug.
- De snelheidsbegrenzer op de inlogpunten, deze cyclus toegevoegd, ging ervan uit dat
  `/api/auth/login` een inlogformulier is. Het is óók het punt waar de muziekserver bij *elk*
  Subsonic-verzoek het wachtwoord laat controleren, over een interne verbinding die geen
  clientadres meedraagt. Alle gebruikers deelden daardoor één tegoed van tien aanroepen per minuut,
  en een beginscherm dat zijn secties tegelijk ophaalt was er in een paar tellen doorheen.
- Daarna las de muziekserver de weigering als "verkeerd wachtwoord" en logde elke client zichzelf
  netjes uit. Opnieuw proberen maakte het erger: die afwijzingen voedden ook de eigen begrenzer van
  de muziekserver, die vervolgens het IP-adres van de gebruiker begon te weren.
- Alleen afgewezen pogingen tellen nu nog mee, en een login telt per account in plaats van per
  beller. Bladeren door de bibliotheek kost dus niets meer, en één account waarop wordt gegokt sluit
  niemand anders meer buiten. Een wachtwoord raden blijft begrensd, en spraying blijft afgevangen
  door de begrenzer van de muziekserver zelf, die wel het echte clientadres ziet.

## Global Version 0.1.2 (2026-08-02)

### 🎧 Eén ontoegankelijke track legde de hele SoundCloud-downloader stil
- yt-dlp meldt een abonnee-only, geoblokkeerde of verwijderde track als een 403. De downloader las elke
  403 als "SoundCloud duwt ons weg", parkeerde daarop de hele bron, brak de resterende accounts van een
  ronde langs 1110 accounts af, en noteerde het account niet als gecontroleerd — waardoor de volgende
  ronde dezelfde track raakte en dezelfde 403 kreeg.
- De teller daarachter ging alleen terug naar nul na een ronde langs álle accounts zonder ook maar één
  403, wat met één permanent ontoegankelijke track nooit gebeurt. De wachttijd klom zo naar het plafond
  van 24 uur en bleef daar. Downloads lagen twee dagen stil terwijl SoundCloud zelf gewoon antwoordde.
- Een 403 wordt nu gelezen voor wat het is. Losse tracks worden onthouden en bij volgende rondes
  overgeslagen, en de bron wordt alleen nog geparkeerd bij een expliciete 429 of wanneer meerdere
  accounts op rij niets opleveren. De wachttijd zakt vanzelf terug met de tijd en het plafond gaat van
  een dag naar een uur.

### 🦊 De downloader presenteert zich consistent
- Er ging een Chrome 120 user-agent uit terwijl de meegestuurde cookies van Firefox kwamen; precies de
  ongerijmdheid waar de botdetectie vóór SoundCloud op let. Dat is nu Firefox, passend bij de container
  waar de cookies vandaan komen, en het is een instelling geworden in plaats van een vaste waarde.
- Cookies worden bovendien volledig gelezen. yt-dlp kopieert alleen de cookiedatabase, terwijl Firefox
  via een logbestand schrijft waar de nieuwste cookies nog in kunnen staan — juist de cookie die de
  botdetectie steeds ververst. Het profiel wordt nu eerst samengevoegd en dan pas gelezen.

### ⏱️ yt-dlp veroudert niet meer tussen releases
- yt-dlp levert reparaties voor wijzigingen bij SoundCloud en YouTube binnen dagen, maar de images
  werden alleen tijdens een release gebouwd. De downloader kon dus een yt-dlp draaien die ouder was dan
  het probleem waar hij op stuitte. Een wekelijkse geplande pijplijn bouwt en publiceert de
  downloader-image nu opnieuw vanaf master.

## Global Version 0.1.1 (2026-08-02)

### 🔧 De scanner liep op elk bestand stuk
- Het indexeren van genres uit tags las de genres via een methode die niet op `BaseSong` bestaat.
  Elk bestand gaf daardoor een fout die de scanner opving, logde en verder negeerde: op productie
  waren 1427 van de 1429 scannerregels deze ene fout.
- De schade reikte verder dan alleen ontbrekende genres. De fout viel vóór het wegschrijven van de
  bestandsgegevens, en de databaseverbinding bevestigt elke stap meteen. Nummers en artiesten
  werden dus wel opgeslagen, wijzigingsdatums van bestanden niet — waardoor elke scan de hele
  bibliotheek opnieuw doorliep en de genretabel leeg bleef.
- De tests zagen dit niet, omdat ze een nummer beschreven met een dubbel dat elke denkbare
  methodenaam accepteert. Ze gebruiken nu een dubbel dat alleen de echte methodes kent, zodat een
  verzonnen aanroep voortaan in de testsuite sneuvelt in plaats van op productie.

### 🔁 Een downloadcontainer startte zichzelf elke minuut opnieuw
- De volledige SoundCloud-sweep is bedoeld om één ronde te doen en te stoppen, maar stond ingesteld
  om bij elke afsluiting herstart te worden — precies wat hij per ontwerp doet. Hij was 21 keer
  opnieuw gestart toen dit gevonden werd. Hij wordt nu met rust gelaten zodra zijn ronde klaar is.

### ▶️ YouTube kon de JavaScript-controles van de site niet oplossen
- De downloader-image had geen JavaScript-runtime, waardoor elke video meldde dat het oplossen van
  de handtekening mislukte en alleen formaten zonder controle bereikbaar bleven. De image bevat nu
  de oplosscripts en Deno om ze uit te voeren.
- Dit haalt de waarschuwingen weg, maar heft de snelheidsbeperking die YouTube op dit moment
  oplegt niet op.

## Global Version 0.1.0 (2026-08-02)

### 🕰️ Memories: wat er op deze dag werd uitgebracht
- De bibliotheek bevat releasedatums waar tot nu toe niets mee gebeurde. De webinterface en de
  Android-app openen nu met een korte rij "Vandaag, 8 jaar geleden", met daarachter een volledig
  scherm met per jaar een sectie die je in één tik afspeelt.
- Alleen tags met een volledige datum kunnen zeggen wat er op een bepaalde dag gebeurde; een tag
  met alleen een jaar, of alleen een jaar en een maand, verschijnt dus niet.
- Levert een dag geen enkele treffer op, dan wordt er drie dagen naar beide kanten gekeken. In dat
  geval staat er "deze week" in plaats van "vandaag", zodat de kop nooit meer precisie claimt dan
  de tags hebben.
- De rij op de startpagina kun je uitzetten in de instellingen. Memories zelf blijft staan waar het
  staat: in de zijbalk op het web, en in het Bibliotheek-tabblad op Android.
- Je apparaat stuurt zijn eigen datum mee, dus een telefoon in een andere tijdzone krijgt zijn
  eigen "vandaag".
- Het aanvullen van ontbrekende releasedatums via MusicBrainz of Discogs is apart werk en zit hier
  nog niet in.

### 🩺 Diagnostiek versturen zonder op een crash te wachten
- **Diagnostiek versturen zonder op een crash te wachten.** Crashrapportage kwam pas bij de
  volgende start op gang, en alleen als de app echt was gestopt. Bij een mislukte call of een leeg
  scherm blijft de app draaien, dus dat bereikte de server nooit. In Instellingen staat nu "Send
  diagnostics now" onder Muma: die stuurt het log van de huidige sessie op en zet een kopie in
  Downloads/UltrasonicLogs. De knop staat bewust buiten de debug-categorie, want die is verborgen
  in release builds. Anders dan het automatische rapport trekt hij zich niets aan van de
  "Crash detection"-schakelaar — op de knop drukken is toestemming genoeg — en hij gooit nooit een
  crashbestand weg dat nog niet gerapporteerd is.

### 🖼️ Artiestenplaatjes op de startpagina
- Een artiest-snelkoppeling die je bewaarde toen de server nog geen foto had, bleef grijs. Zo'n
  kaart zoekt de afbeelding nu alsnog op en repareert de bewaarde kopie: één keer opzoeken per
  artiest.
- Artiesten zonder afbeelding kostten bij elk terugscrollen opnieuw een mislukte aanvraag. Die
  worden nu twaalf uur onthouden, en alleen als de server echt "niet gevonden" zei — een time-out
  of een storing zegt niets over of de foto bestaat.

### 🔎 Minder zoekvelden waar ze niets toevoegen
- Het tabblad Ratings is vijf vaste kaarten die allemaal tegelijk in beeld staan, en Jaren is een
  korte lijst getallen in een vaste volgorde. Op allebei is het zoekveld weg; de tabbladen die wél
  met je bibliotheek meegroeien houden het.
- Jaren staat nu met het nieuwste jaar bovenaan.

### 🧹 "MuMa Sync"-scherm verdwenen
- Het scherm met zes knoppen (inloggen, tegels laden/schrijven, tegels wissen, instellingen
  laden/schrijven) is weg. Tegels synchroniseren zichzelf via de tegelbewerker en het inloggen
  gebeurt al bij het opslaan van een server. De back-up/herstel-knoppen dumpten elke voorkeur en
  konden een werkende installatie overschrijven met de staat van een ander apparaat. Je MuMa-ID en
  API-sleutel blijven gewoon in de instellingen staan.

## Global Version 0.0.61 (2026-08-02)

### ⭐ De sterknop in Android Auto zet nu een cijfer
- De knop zette voorheen alleen de favoriet-vlag aan of uit. De waardering van 1 tot 5 sterren —
  waar de rest van de app op sorteert en filtert — was vanuit de auto niet te bereiken.
- De knop loopt nu door zes standen: een lege ster voor geen waardering, daarna een ster met het
  cijfer 1 tot en met 5 erin, en vanaf 5 weer terug naar leeg.
- Favorieten blijven op de telefoon gewoon werken; alleen hun knop in de auto vervalt. Zo blijven
  shuffle en herhalen op de hoofdbalk staan in plaats van in het overloopmenu.

## Global Version 0.0.60 (2026-08-02)

### 👤 De artiestenpagina begint nu bij de artiest
- Op een artiest tikken bracht je meteen bij de albumlijst; alleen de naam in de balk bovenaan
  verschilde per artiest. Bovenaan staat nu een kop met de foto van de artiest, de naam,
  "12 albums · 143 nummers", de jaren waarin de discografie loopt en de genres.
- De "alles afspelen"-knop zit in die kop en zet de nummers van de artiest in de wachtrij, net
  zoals "nu afspelen" in het ingedrukt-houden-menu al deed.
- Kom je via zoeken of via het beginscherm bij een artiest, dan werden de aantallen nergens
  bewaard; die worden nu uit de albums op het scherm zelf afgeleid in plaats van weggelaten.

### 🏷️ Labels doorbladeren op Android
- Je kon nummers al filteren op platenlabel, maar nergens zien welke labels je bibliotheek
  bevat — je moest de naam dus al kennen. Labels staan nu als tabblad in Library, naast Genres,
  en een tik opent de nummers van dat label.

### 🗣️ De app praat Sallaands en Brabants, en het Nederlands is af
- Dezelfde twee dialecten die de webinterface in 0.0.59 kreeg, kies je nu ook in de app via het
  taalmenu in Instellingen.
- Het Nederlands was 163 teksten korter dan het Engels, en 28 teksten van deze fork stonden in
  het Nederlands in de Engelse bestanden — een Engelstalige telefoon liet dus "Artiesten",
  "Jaren" en "Goedkeuren" zien. Beide zijn nu compleet.

### 🖼️ Artiesten zonder opgehaalde foto zijn niet langer grijs
- Van de 51378 artiesten in de bibliotheek heeft de fotodienst er pas 11762; voor de rest liet
  elke client een grijs vlak zien. De server antwoordt nu met wat de artiest al heeft: de
  ingescande artiestfoto, of anders de hoes van zijn oudste release. Zodra er alsnog een echte
  artiestfoto binnenkomt, neemt die het over.

## Global Version 0.0.59 (2026-08-02)

### 🌍 De webinterface is vertaald — en praat Sallands en Brabants
- De hele interface is nu beschikbaar in het Nederlands en het Engels, van de speler tot de
  beheerpagina's. Voorheen stond de tekst vast in de schermen zelf, in een mengelmoes van beide
  talen: de knoppenbalk op je telefoon zei "Home", "Nummers", "Sets", "Bieb" en "Beheer" door elkaar
  heen. Je kiest je taal in Instellingen; de keuze gaat mee naar je andere apparaten.
- Voor de lol zitten er twee dialecten bij: **Sallands** en **Brabants**. Die dekken de speler-kant
  en de knoppen die je overal tegenkomt; de diepere beheerschermen blijven gewoon Nederlands, want
  daar valt weinig aan te lachen. Kies "Sallaands" of "Brabants" in Instellingen.
- Aantallen kloppen nu grammaticaal: "1 nummer" in plaats van "1 nummers".

## Global Version 0.0.58 (2026-08-01)

### 🔎 Zoeken en sorteren in de Library-tabbladen (Android)
- Boven Artiesten en Albums staat nu een zoekveld. Zoeken kijkt door je hele bibliotheek, niet
  alleen door wat er toevallig geladen is, dus "angerfist" vindt die artiest ook als je nog
  bovenaan de A's staat.
- Sorteren kan op naam, aantal nummers, aantal albums, recent toegevoegd en willekeurig; bij albums
  ook op artiest en jaar. Bij elke artiest staat nu hoeveel albums en nummers je van hem hebt.
- De tabbladen Genres, Jaren, Festivals, Lineups en Ratings hebben hetzelfde zoekveld.
- Op een artiest tikken opende voorheen een leeg scherm; je komt nu op het album-overzicht van die
  artiest.

### ⚙️ Serverbeheer zit nu in de beheerpagina, niet meer in de instellingen van de speler
- Scanner en mediabibliotheken zijn eigen tabbladen in het beheerscherm geworden, zodat alles
  waarvoor je beheerder moet zijn op één plek staat. In de speler blijven alleen je persoonlijke
  instellingen over.
- Subsonic-tokens worden voortaan door een beheerder uitgegeven vanuit het gebruikersscherm.

### 🔎 Zoeken en sorteren in de Library-tabbladen (Android)
- Boven Artiesten en Albums staat nu een zoekveld. Zoeken kijkt door je hele bibliotheek, niet
  alleen door wat er toevallig geladen is, dus "angerfist" vindt die artiest ook als je nog
  bovenaan de A's staat.
- Sorteren kan op naam, aantal nummers, aantal albums, recent toegevoegd en willekeurig; bij albums
  ook op artiest en jaar. Bij elke artiest staat nu hoeveel albums en nummers je van hem hebt.
- De tabbladen Genres, Jaren, Festivals, Lineups en Ratings hebben hetzelfde zoekveld.
- Op een artiest tikken opende voorheen een leeg scherm; je komt nu op het album-overzicht van die
  artiest.

### ⚙️ Serverbeheer zit nu in de beheerpagina, niet meer in de instellingen van de speler
- Scanner en mediabibliotheken zijn eigen tabbladen in het beheerscherm geworden, zodat alles
  waarvoor je beheerder moet zijn op één plek staat. In de speler blijven alleen je persoonlijke
  instellingen over.
- Subsonic-tokens worden voortaan door een beheerder uitgegeven vanuit het gebruikersscherm.

### 🌍 Taal instellen in de webinterface
- Onder Instellingen → Algemeen kun je nu kiezen tussen Nederlands en Engels. Je keuze wordt bij je
  account opgeslagen, dus hij gaat mee naar je andere apparaten en browsers. Ben je niet ingelogd, dan
  start de interface in de taal van je browser.
- Dit is de eerste stap: de techniek eronder is er nu, maar alleen de taalkeuze zelf is al vertaald.
  De rest van de schermen volgt stap voor stap.


## Global Version 0.0.57 (2026-08-01)

### 🔗 Knoppen op "Over" wezen naar de verkeerde site
- "Website openen" en "Bug melden" openden nog de pagina's van het originele Ultrasonic-project.
  Ze gaan nu naar muma.example.com en naar de issue-tracker van dit project zelf.

## Global Version 0.0.56 (2026-08-01)

### 🐛 Instellingen crashte de app
- Sinds 0.0.55 sloot de app meteen af zodra je Instellingen opende. Dat kwam door de nieuwe
  "Interface size"-optie: de percentages erin (100%, 75%, ...) werden per ongeluk als opmaakcode
  gelezen in plaats van als gewone tekst, waardoor het misging op het moment dat die regel getekend
  werd. Opgelost — Instellingen opent weer gewoon.

## Global Version 0.0.55 (2026-08-01)

### 📻 Radiomodus (beta): één uitzending, iedereen tegelijk
- De server bepaalt wat er speelt en houdt zelf de tijdlijn bij. Stem je later af, dan val je
  midden in het nummer binnen — precies waar de rest ook zit — in plaats van weer bij seconde nul
  te beginnen.
- Werkt in de webspeler en in Android Auto. Loopt je speler iets uit de pas, dan wordt dat met een
  onhoorbare snelheidscorrectie rechtgetrokken; alleen bij een groot verschil wordt er gesprongen.
- Hiermee is ook het oude "jam"-probleem weg, waarbij een meeluisteraar de positie van de host
  terugzette naar het begin.

### 📚 Library Browser: één overzicht over je collectie
- De tabbladen Library, Advanced Library en Statistieken zijn vervangen door één scherm.
- Zoeken op genre werkte hier nooit: de genres uit je bestandstags werden helemaal niet
  opgeslagen, en het scherm gaf bij elke serverfout een lege lijst zonder melding. Beide zijn
  verholpen — de scanner leest genres nu mee, en een fout laat zich zien als een fout.

### 📱 Android-app
- **De interface is kleiner**, standaard 75% van het oude formaat, ongeveer even compact als
  Spotify. Terug te zetten via Instellingen > Weergave > "Interface size".
- **Favoriete genres**: houd een genre ingedrukt in Library → Genres. Favorieten staan bovenaan met
  een sterretje, en het is dezelfde lijst als in de webspeler.
- **Een Favorieten-map in Android Auto**, met favoriete genres en playlists. Een favoriet genre
  begint direct met spelen, zonder eerst een jaar of sortering te kiezen.
- **Geen crashmelding meer bij het opstarten.** De app zag elke normale afsluiting door Android als
  een crash. Crashdetectie staat nu uit, en is aan te zetten onder Instellingen > Debug-opties.
- **Tijdvak-tegels** op Nummers/Livesets in plaats van tegels die alleen op één genre filterden.

### 🧰 Reparatiegereedschap voor dubbel geneste EP-mappen
- EP's die twee keer zijn gedownload belandden een map te diep, waardoor ze een verkeerd label
  kregen en de labellijsten vervuilden. `tools/fix_nested_ep_dirs.py` spoort die mappen op en vraagt
  per geval wat ermee moet gebeuren.

### 🖼️ Artist Images is nu een echte beheerpagina
- Zoeken werkt weer. Je krijgt nu álle artiesten die op je zoekterm passen te zien — mét én zonder
  afbeelding — in één lijst, met een filter voor "alle", "met afbeelding" en "zonder afbeelding".
- Per artiest kun je nu zelf ingrijpen: automatisch laten zoeken, een bestand uploaden, een
  afbeelding-URL plakken, de huidige afbeelding weghalen, of een eerder gevonden afbeelding alsnog
  als hoofdafbeelding instellen.
- Gaat er iets mis, dan zie je nu de foutmelding met een knop om het opnieuw te proberen, in plaats
  van een lege pagina zonder uitleg.

## Global Version 0.0.54 (2026-08-01)

### 🔀 Genres met een schuine streep worden nu gesplitst
- `Hardstyle/Hardcore` telde tot nu toe als één genre. Dat wordt nu netjes twee losse genres, die elk
  hun eigen status krijgen. Combinaties komen daardoor niet meer in je beoordeellijst terecht — die
  kwamen daar toch nooit een tweede keer voorbij.
- Artiesten blijven ongemoeid, dus een naam als **AC/DC** blijft heel.
- Bestaat er ooit toch een genre dat de streep echt nodig heeft? Keur het één keer goed en het wordt
  nooit meer gesplitst.
- Slash-genres die alleen door de vorige migratie waren goedgekeurd, worden bij het bijwerken meteen
  automatisch uit elkaar getrokken. Genres waar jij zelf een beslissing over nam blijven zoals je ze
  liet.

### 🧬 Samentrekkingen naar meerdere genres
- Een genre kan nu naar **meerdere** genres tegelijk gecorrigeerd worden: **Upterror** wordt
  `Uptempo Hardcore` én `Terror`, in plaats van dat je moet kiezen of het weggooien.
- In het Genre Curatie-scherm vink je bij "Corrigeren naar" gewoon meerdere genres aan.

## Global Version 0.0.53 (2026-08-01)

### 🔧 Genre Curatie werkt nu ook echt in productie
- De databasewijziging die bij 0.0.52 hoorde, is nooit meegeleverd: een regel in `.gitignore` hield
  alle `.sql`-bestanden tegen, dus de migratie stond wel lokaal maar nooit in de repository.
  Productie draaide daardoor nieuwe code op de oude databasestructuur, waardoor het
  Genre Curatie-scherm een foutmelding gaf en de tagger stilletjes geen genres meer wegschreef.
- De migratie wordt nu meegeleverd en bij de eerstvolgende deploy automatisch uitgevoerd. Je
  bestaande witte lijst, negeerlijst en backlog krijgen daarbij alsnog hun status.

## Global Version 0.0.52 (2026-08-01)

### 🎵 Genres: goedgekeurd, geweigerd of nog te beoordelen
- Elk genre heeft nu een duidelijke status. **Goedgekeurde** genres worden toegepast, **geweigerde**
  genres (`Entertainment`, `Arts`) verdwijnen van je tracks, en een genre kan ook **gecorrigeerd**
  worden in plaats van weggegooid: `uptempo` wordt `Uptempo Hardcore`.
- Genres die je nog niet beoordeeld hebt, blijven voortaan met rust gelaten. Ze worden geteld en op
  een lijst gezet, gesorteerd op hoe vaak ze voorkomen, zodat een handvol beslissingen het grootste
  deel van je bibliotheek opruimt.
- Hiermee is een fout verholpen waardoor élk genre dat de tagger ooit tegenkwam automatisch geldig
  werd. Je bestaande witte lijst, negeerlijst en backlog blijven behouden en krijgen de bijbehorende
  status.

### 🧹 Genres beoordelen in het beheer
- Nieuw tabblad **Genre Curatie** in het beheerscherm. Je begint bij de lijst die nog beoordeeld moet
  worden, met de genres die het vaakst voorkomen bovenaan.
- Per genre: goedkeuren, afkeuren, of corrigeren naar een genre dat je al hebt goedgekeurd. Bij elk
  genre staat in gewone taal wat er met je tags gebeurt, dus je hoeft de statussen niet te kennen.
- Een beslissing kun je altijd terugdraaien of veranderen. Wijzigingen gelden vanaf de volgende
  tagger-run.

## Global Version 0.0.51 (2026-07-31)
### 📱 Android-app: uitloggen, sneller opstarten en niet meer vastlopen op een fout wachtwoord
- Er zit nu een **uitlogknop** in het menu rechtsboven. Hij vraagt om bevestiging, stopt het
  afspelen en brengt je terug naar het inlogscherm; gedownloade muziek blijft staan.
- De **startpagina toont grijze plaatshouders** zolang hij laadt, en elke sectie verschijnt zodra
  die klaar is in plaats van pas als alles klaar is. De onderdelen worden bovendien tegelijk
  opgehaald, dus opstarten gaat merkbaar sneller.
- **Wordt je wachtwoord door de server geweigerd terwijl je al ingelogd was**, dan kom je nu terug
  op het inlogscherm met uitleg, in plaats van een app waarin elk scherm een foutmelding geeft.

## Global Version 0.0.50 (2026-07-31)
### 🚑 De Android-app crashte bijna elke keer dat je iets afspeelde
- In de uitgebrachte versie konden de **genres van een nummer** niet teruggelezen worden, waardoor
  de app onderuit ging zodra er een nummer in de speler geladen werd. Dit zat achter 15 van de 16
  crashmeldingen van 6.5.14 tot en met 6.5.18. Afspelen, "alles afspelen" en teruggaan naar het
  spelerscherm werken weer.
- **Een foutmelding die verscheen terwijl de app op de achtergrond stond, kon de app afsluiten** in
  plaats van de fout te tonen. Zo'n fout komt nu als gewone melding, of als korte toast wanneer er
  geen scherm beschikbaar is.

### 🚗 Android Auto liet weer lijsten zien
- Auto hield de serververbinding vast die het bij het starten had opgepakt. Wisselde je van server,
  paste je inloggegevens aan, of was de server even onbereikbaar, dan bleef Auto met de dode
  verbinding zitten: de mappen waren er nog, maar elke lijst kwam leeg terug — ook nadat het op de
  telefoon allang weer werkte. Auto haalt de verbinding nu bij elke aanroep opnieuw op.

### 🐌 Downloaders gaan zichzelf afremmen
- Een nieuw tabblad **Timing** onder Systeembeheer → Downloaders stelt de sweep-interval,
  wachttijden per account, batchgrootte en de backoff-ladders van SoundCloud, YouTube en Telegram
  in. Voorheen stonden die vast in de code.
- Krijgt een bron een **429**, dan verdubbelt de app zelf alle wachttijden voor die bron en parkeert
  hem tot de cooldown voorbij is. Dat overleeft nu een herstart, en halveert weer na genoeg schone
  rondes. Het tabblad toont de huidige factor, wanneer de bron weer wakker wordt, en wanneer de
  laatste 429 was.
- **SoundCloud wordt standaard veel rustiger bevraagd**: elke vijf minuten alle accounts is nu elk
  kwartier, met daarbovenop zes uur cooldown per account — ruwweg 72 keer minder verkeer.

### 🔑 Duidelijkere foutmeldingen bij inloggen (Ultrasonic)
- Een verkeerd wachtwoord zei voorheen **"Kon geen verbinding maken met LMS"**, ook als de server
  gewoon antwoordde. Dat leidde tot zoeken naar een storing die er niet was. Nu staat er
  "Verkeerde gebruikersnaam of wachtwoord ... of vraag de beheerder om een account".
- Mislukt inloggen met Google noemt nu **de concrete oorzaak** in beeld (foutcode of HTTP-status)
  in plaats van alleen in het logboek van het toestel, zodat een screenshot genoeg is om te zien
  wat er misging.
- Debug-APK's uit de pijplijn worden voortaan met de echte keystore ondertekend. Daarvoor kregen ze
  bij elke build een ander wegwerpcertificaat, waardoor "Inloggen met Google" in een debugbuild
  nooit kón werken.

## Global Version 0.0.49 (2026-07-31)
### 📚 Meer manieren om te bladeren in Ultrasonic
- De Library-tab heeft er vier tabbladen bij: **Jaren**, **Festivals**, **Lineups** en **Ratings**,
  naast Playlists, Genres, Artiesten, Albums en Opgeslagen. Zoeken op lineup kan daarmee weer.
- **In sets-modus tonen de carrousels op de startpagina festivals in plaats van labels.** Livesets
  zijn festivalopnames, dus een platenlabel zegt er weinig over.

### 🛠 Beheer vanaf je telefoon
- Onderin is er een **Beheer**-tab bijgekomen die de beheerpagina's van de webui spiegelt. Voor nu:
  Downloaders (SoundCloud-accounts en YouTube-kanalen), Gebruikers (bekijken, in- en uitschakelen)
  en Verzoeken (goedkeuren, terugdraaien, afwijzen).
- De tab is alleen zichtbaar als je beheerder bent. De server bewaakt die grens sowieso zelf.

## Global Version 0.0.48 (2026-07-31)
### 🐞 Drie dingen op de Ultrasonic-startpagina werkten niet
- **Een artiest aantikken leverde niets op.** De carrousels bevatten ook remixers en gastartiesten
  zonder eigen albums; die hebben nu eenmaal een leeg detailscherm. Er staan nu alleen nog artiesten
  met eigen releases in.
- **Een label aantikken leverde niets op.** De labels kwamen uit een andere tabel dan waarop
  gefilterd wordt, dus zoeken op zo'n naam gaf nul resultaten. Beide gebruiken nu dezelfde bron.
- **Artiestafbeeldingen** worden weer onder de juiste sleutel en op groot formaat opgehaald, zodat
  ze gedeeld worden met de rest van de app in plaats van bij elke weergave opnieuw geladen.

## Global Version 0.0.47 (2026-07-31)
### 📚 Bladeren kan weer: nieuwe Library-tab in Ultrasonic
- In 0.0.46 verdween met de filterknoppen op de startpagina ook de enige ingang naar filter-
  afspeellijsten, genres, de albumlijst en de artiestenlijst. Een filter-afspeellijst maken kon
  daardoor helemaal niet meer. Dat is hersteld.
- Onderin staat nu een **Library**-tab met vijf schuifbare pagina's: Playlists (je filter-
  afspeellijsten, inclusief nieuwe maken), Genres, Artiesten, Opgeslagen afspeellijsten en Albums.
- De onderbalk bestaat nog uit drie knoppen: Home, Library en Favorieten. Zoeken is eruit omdat het
  zoekveld al bovenin de balk zit; je opgeslagen afspeellijsten zitten nu in Library.

### ⭐ De Favorieten-tab toont weer echte favorieten
- Die tab liet sinds 0.0.46 gewoon een kopie van de startpagina zien, omdat hij werkte door een
  filterknop aan te vinken die niet meer bestond.
- Nu staan er je albums en artiesten met een ster, plus alles wat je vier sterren of hoger gaf.
  Tik je op zo'n nummer, dan speelt het meteen.

## Global Version 0.0.46 (2026-07-31)
### 🏠 De Ultrasonic-startpagina is opnieuw opgebouwd
- Bovenaan staat nu een raster met de acht dingen die je het laatst geopend hebt: albums, artiesten,
  labels, gewone afspeellijsten en filter-afspeellijsten door elkaar. Open je iets opnieuw, dan
  schuift het vooraan; dubbel verschijnen doet niets meer.
- Daaronder staan twee schuifrijen: "Recent bijgewerkt" laat zien waarvan de gegevens onlangs zijn
  aangepast, "Recent toegevoegd" laat zien wat er nieuw in de bibliotheek is. Beide tonen artiesten,
  labels en albums.
- Het raster wordt lokaal bewaard, dus het staat er meteen — ook zonder verbinding. Voorheen moest de
  app bij elk bezoek elk item apart bij de server opvragen.
- De filterknoppen bovenaan (Recent, Favorieten, Nieuw, Genres, Afspeellijsten) zijn verdwenen.
  Genres blijven gewoon elders in de app te doorzoeken.
- Nieuwe instelling **"Geschiedenis per modus scheiden"**: bepaalt of losse nummers en livesets een
  eigen lijstje recent geopende items houden. Staat standaard aan.

## Global Version 0.0.45 (2026-07-30)
### 🏷️ Labels zijn nu een eigen manier om je bibliotheek te doorzoeken
- Er is een Label-tab bijgekomen, naast artiesten en genres. Je vindt hem in de zijbalk en op het
  dashboard.
- De zoekbalk zoekt voortaan ook op labels, en labeltreffers verschijnen gewoon tussen je
  zoekresultaten.
- De mobiele apps kunnen dezelfde labelgegevens opvragen, dus dit blijft niet beperkt tot de webUI.

### 📱 Ultrasonic stuurt voortaan een crashrapport na een crash tijdens achtergrondafspelen
- Crashte de app terwijl hij op de achtergrond muziek speelde, dan was er tot nu toe niets terug te
  vinden — de app was simpelweg weg. Dat maakte zulke crashes vrijwel niet te onderzoeken.
- De app houdt nu doorlopend een klein logboek bij en onthoudt of hij netjes is afgesloten. Wordt hij
  door het systeem stilletjes afgeschoten, dan merkt hij dat bij de volgende start en stuurt hij het
  logboek plus de foutmelding als één rapport door.

### 🧭 Eenvoudiger navigatie in de Ultrasonic-app
- Het uitschuifmenu aan de zijkant is verdwenen. Alles wat erin stond zit nu in het menu rechtsboven
  in de balk.
- Onderin staat nu een Favorieten-tab. Downloads is daar weggehaald.
- Bladwijzers zijn voortaan bereikbaar vanaf het Afspeellijsten-scherm.

### 🔧 Testpijplijn liet releases ten onrechte falen
- Draaiden er twee pijplijnen tegelijk, dan sloopten hun browsertests elkaar omdat ze dezelfde
  netwerkpoort claimden. Dat liet werk stranden dat inhoudelijk prima in orde was, waaronder de
  labelfunctie en de crashrapportage hierboven.
- Elke testrun kiest nu zijn eigen vrije poort, dus gelijktijdige pijplijnen storen elkaar niet meer.

## Global Version 0.0.44 (2026-07-30)
### 🔧 Officiële Ultrasonic-release werd soms ongemerkt overgeslagen in het releaseproces
- Een release-branch die geen bestanden binnen de Ultrasonic-app zelf wijzigde, sloeg de officiële,
  ondertekende Ultrasonic-build+upload stilzwijgend over — terwijl een release altijd de officiële
  build hoort te bouwen en uit te rollen.
- Dit is nu gecorrigeerd: elke release bouwt en publiceert voortaan altijd de officiële Ultrasonic-app.
  Het optioneel, handmatig bouwen van een test(debug)-versie vanuit een merge request blijft
  ongewijzigd mogelijk.

## Global Version 0.0.43 (2026-07-30)
### 🔓 Inloggen in de Ultrasonic-app kan nu nooit meer helemaal vastlopen
- Als inloggen (met Google of met gebruikersnaam/wachtwoord) niet lukte, kon je eerder nergens
  anders heen: het inlogscherm liet zich niet sluiten zonder geslaagde login.
- Het inlogscherm is nu een volledig scherm geworden, laat onderin meteen zien of de server
  bereikbaar is, en heeft nu een klein "overslaan"-knopje rechtsboven waarmee je (na een
  bevestiging) verder kunt in een beperkte offline modus - met eerder gedownloade muziek. De
  volgende keer dat je de app opent, wordt gewoon weer gevraagd om in te loggen.
- Zit je in offline modus, dan zie je dat nu altijd duidelijk bovenin de app, met een knop om
  direct weer in te loggen.
- We hebben ook uitgezocht waarom inloggen met Google recent weer misging: in de code zelf is geen
  fout gevonden (alles wat eerder al gerepareerd was, werkt nog steeds correct) - de oorzaak lijkt
  buiten de app te liggen (bijvoorbeeld bij Google zelf). De app legt bij een volgende mislukking nu
  wel veel specifiekere details vast, zodat dit sneller te achterhalen is.

### ⭐ Sterren-rating was onzichtbaar op Android
- Op het "nu afspelen"-scherm van de Ultrasonic-app zat de 5-sterren beoordeling er wel, maar zat
  hij verstopt achter de albumhoes - je kon er dus niet bij.
- De albumhoes en de sterren streden om dezelfde plek op het scherm; de albumhoes won altijd. Dat
  is nu omgedraaid, dus de sterren zijn weer gewoon zichtbaar en aan te tikken.
- Ook in de webspeler (mobiel) stond de sterren-rating er nog helemaal niet bij; die is nu ook
  toegevoegd naast titel/artiest.

## Global Version 0.0.42 (2026-07-30)
### 🔁 Vorige fix (0.0.41) werd niet daadwerkelijk uitgerold naar productie
- Door een race condition in het releaseproces zelf werd de vorige versie (met de fix voor zwarte
  artiestenfoto's) wel samengevoegd en getagd, maar niet daadwerkelijk naar productie gedeployed.
- Geen functionele wijziging in deze versie — dit rolt puur de al samengevoegde fix opnieuw uit.

## Global Version 0.0.41 (2026-07-30)
### 🖼️ Artiestenfoto's waren zwart
- De grote profielfoto op een artiestenpagina, en foto's van gerelateerde artiesten, toonden een
  zwart vlak in plaats van de echte foto — terwijl de foto's zelf wel gewoon aanwezig en op te
  vragen waren.
- Oorzaak: een adres-verwerkingsfout in de server, waardoor het verzoek om de foto op te halen
  intern naar een verkeerd samengesteld adres ging en nooit aankwam.
- Dit is nu gerepareerd; artiestenfoto's die eerder zwart waren, laden nu weer gewoon.

## Global Version 0.0.40 (2026-07-30)
### ⭐ Favorite genres are now saved to your account
- Genres you mark as favorite in the web player used to only be remembered in your browser, so they
  were gone as soon as you used a different browser or device, or cleared your browser data.
- Your favorite genres are now saved to your account, and loaded automatically as soon as you log in
  to the web interface — on any device.
- Already had favorite genres set before this change? Those are automatically carried over to your
  account the next time you log in, so nothing gets lost.

### 📶 Ultrasonic: duidelijkere foutmelding bij inloggen, plus een verborgen bug gevonden
- Bij een mislukte login in de Ultrasonic-app kreeg je altijd dezelfde vage "netwerkfout"-melding,
  ongeacht of de server écht onbereikbaar was of dat er iets anders mis ging. De app laat nu apart
  zien of de server niet bereikbaar was, of dat het inloggen zelf niet lukte.
- Daarnaast gevonden en gefixt: als de instelling "Automatisch schakelen tussen online/offline" nog
  aan stond (de standaardinstelling van vóór versie 0.0.34), kon de allereerste login-controle in
  de welkomstpop-up stilletjes "geslaagd" melden zonder ooit echt contact met de server te maken.
- App-versie opgehoogd naar 6.5.12 (242).

## Global Version 0.0.39 (2026-07-29)
### 🛠️ Kleine interne verbetering aan het releaseproces
- Een van de automatische opruimstappen na een release faalde af en toe met een technische
  foutmelding, terwijl er in werkelijkheid niets mis was — GitLab had alleen nog even tijd nodig
  om te controleren of de wijziging kon worden samengevoegd.
- Het script wacht nu even en probeert het opnieuw voordat het opgeeft, zodat deze stap
  betrouwbaar slaagt. Geen zichtbare wijziging voor gebruikers.

## Global Version 0.0.38 (2026-07-29)
### 🔁 De vorige fix werd per ongeluk teruggedraaid door een oude, vergeten release
- Na het uitrollen van de vorige fix (versie 0.0.37) stond er even later toch weer de oude,
  kapotte versie op de server, alsof de fix niet had gewerkt.
- Oorzaak: er stond nog een héél oude, al lang niet meer gebruikte tussenversie klaar op de
  server om verwerkt te worden, en die kwam toevallig precies ná de nieuwe fix aan de beurt,
  waardoor hij de oude code er per ongeluk weer overheen zette.
- Alle van dat soort oude, al verwerkte tussenversies zijn nu opgeruimd, en het proces zorgt er
  vanaf nu automatisch voor dat zo'n tussenversie meteen wordt opgeruimd zodra hij is verwerkt,
  zodat dit niet meer kan gebeuren.
- Er is geen zichtbare functionele wijziging in de app zelf in deze versie — dit is puur het
  opnieuw correct uitrollen van de vorige fix, plus deze structurele bescherming.

## Global Version 0.0.37 (2026-07-29)
### 🛠️ Twee achtergrondtools op de server crashten steeds bij het opstarten
- Bij een controle van de productieomgeving bleken de `genre-processor`- en
  `muma-soundcloud-fetcher`-containers steeds direct af te breken met een foutmelding, terwijl al
  het andere (afspelen, downloaden, importeren, taggen) gewoon goed draaide.
- Oorzaak: een eerdere opschoning van de code had een instellingenbestand verplaatst/hernoemd, maar
  deze twee losstaande hulpscripts waren daarbij per ongeluk niet meegenomen, waardoor ze naar een
  bestand verwezen dat niet meer bestond.
- Beide scripts zijn hersteld zodat ze weer normaal opstarten; er is ook een automatische test
  toegevoegd zodat een soortgelijke fout voortaan meteen bij het bouwen wordt opgemerkt in plaats
  van pas op de server.

## Global Version 0.0.36 (2026-07-29)
### 🖥️ Beheer: Overzicht-tabblad crashte
- Het "Overview"-tabblad in het beheerpaneel gaf een foutmelding zodra er meerdere recente
  activiteiten waren om te tonen, in plaats van gewoon de lijst te laten zien.
- Dit is nu verholpen; het tabblad laadt weer gewoon.

## Global Version 0.0.34 (2026-07-29)
### 🎨 Ultrasonic-app: inlogschermen in nieuwe stijl
- Het welkomstscherm, het scherm om een server te bewerken, en het scherm voor toegang aanvragen
  zien er nu hetzelfde uit als de webversie: afgeronde invulvelden, een echte "Inloggen met
  Google"-knop met het Google-logo, en duidelijke gekleurde meldingen bij een openstaande,
  afgewezen of goedgekeurde toegangsaanvraag.
- De app schakelt niet langer automatisch over naar offline-modus; dit kan nog steeds handmatig
  aangezet worden in de instellingen.
- De app-versie is opgehoogd naar 6.5.11 (241).

## Global Version 0.0.33 (2026-07-29)
### 📱 Google Sign-In: choosing an account led back to the login screen
- After choosing an account in the Google account picker, you ended up back on the login screen,
  which could only be left by manually entering a username and password anyway — with no error
  message at all.
- Cause: the app didn't recognize the account data returned by Android, due to a subtle bug in how
  that data is read. This silently aborted the Google sign-in right after you picked an account,
  before the server was even contacted.
- This has now been fixed, and an unexpected error now also shows a clear error message instead of
  nothing.
- App version bumped to 6.5.10 (240).

## Global Version 0.0.32 (2026-07-29)
### 🖼️ Artist photos in the web player
- In the web interface, the bottom playback bar only showed the album art and the artist name(s)
  as text — no photo of the artist itself anywhere, even though that already worked elsewhere in
  the app (artist page, dashboard, search results).
- The playback bar (both mobile and desktop) now also shows a small round artist photo next to the
  name, via the same existing integration with the manager that fetches and caches the photos.

## Global Version 0.0.30 (2026-07-29)
### 📱 Google Sign-In on the welcome screen kept the dialog stuck open
- After choosing a Google account on the very first welcome screen, the dialog didn't close and
  the app kept asking you to log in, even though the sign-in itself had actually already succeeded.
- Cause: there was an extra connectivity check behind the Google sign-in that had nothing to do
  with the Google sign-in itself, and that sometimes failed for unrelated reasons — causing a
  successful Google sign-in to be rejected anyway.
- This unnecessary check has been removed; the welcome screen now closes immediately after a
  successful Google sign-in, exactly as it already worked on the existing-server login screen and
  in the web version.
- App version bumped to 6.5.9 (239).

## Global Version 0.0.29 (2026-07-29)
### 📱 Google Sign-In still didn't work on a real device
- Even with a correctly configured Google sign-in key (`GOOGLE_WEB_CLIENT_ID`) and a real
  Google account on the device, "Sign in with Google" still showed "No Google accounts found on
  this device."
- The cause was twofold: the app used a sign-in option that only reliably works for accounts that
  had already authorized the app before (now fixed), and Google also requires a separate
  registration of the app itself (package name + signing key) in the Google Cloud project, in
  addition to the existing sign-in key.
- ⚠️ Note: the code fix alone isn't enough — a one-time manual step is also needed in Google Cloud
  Console (registering two Android OAuth clients, one for the official build and one for debug
  builds) before Google Sign-In actually works. See
  `docs/bug-reports/011-google-signin-no-credential-real-device.md` for the exact steps.
- App version bumped to 6.5.8 (238).

## Global Version 0.0.28 (2026-07-29)
### 📱 "No Google account found" instead of a confusing network error
- When testing in a simulator without a Google account, the "Sign in with Google" button always
  showed the same network error as a real server outage, making it look like the server was
  unreachable.
- The app now specifically recognizes the case where there's no Google account on the device, and
  shows the clear message "No Google accounts found on this device." instead of the network error.
  Cancelling the Google sign-in screen is now also just handled silently (no more error message).
- The app now also logs a clear warning if the Google sign-in key (`GOOGLE_WEB_CLIENT_ID`) isn't
  correctly configured in the build, so a misconfiguration is now visible directly in the logs
  instead of only showing up as a failed sign-in attempt - see
  `docs/bug-reports/010-google-signin-no-account-generic-error.md`.
- ⚠️ Note: if there's still no Google account on the test device/simulator, or
  `GOOGLE_WEB_CLIENT_ID` isn't configured, signing in with Google itself remains impossible —
  those are environment/device settings outside the scope of this code fix.
- App version bumped to 6.5.7 (237).

## Global Version 0.0.27 (2026-07-29)
### 📱 "Sign in with Google" on the very first login screen gave a network error
- The Google sign-in button on the very first welcome screen of a new install always showed
  "A network error occurred. Check the server address and try again later.", while the same
  button further into the app (after setting up a server) worked fine.
- Cause: on that very first screen there was no server configured yet, causing the request to
  accidentally be sent to a local test address instead of the real server.
- This screen now always sends the Google sign-in request to the correct, fixed production
  server, so signing in with Google works right away the very first time.
- App version bumped to 6.5.6 (236).

## Global Version 0.0.25 (2026-07-28)
### 📱 Default server changed + Google button now shown on the very first sign-in
- The fixed server in the phone app is now `music.example.com`; the separate "alpha" test
  server (which no longer existed on the production environment anyway) has been removed from the
  app.
- "Sign in with Google" is now also shown on the very first login screen you see on a new install,
  instead of only further into the app - exactly as requested, so you can make that choice right
  away.
- App version bumped to 6.5.5 (235).

## Global Version 0.0.23 (2026-07-28)
### 📱 Signing in with Google now actually works in the phone app
A button to sign in with Google already existed in the phone app, but two small bugs meant it
never really worked properly.
- After signing in with Google on your phone, your music (playback, library) now actually works,
  exactly like on the website - previously this incorrectly stayed on "not logged in".
- The build pipeline now automatically passes the correct Google setting to the phone app, so this
  also works in the versions built automatically from now on.
- App version bumped to 6.5.4 (234).

## Global Version 0.0.21 (2026-07-28)
### 📱 Official Ultrasonic release APK is now fully automatically built and published
The automation to build a signed Ultrasonic APK and upload it to apk-hoster already existed in
the code, but had never actually produced a release: the original signing key could no longer be
found anywhere.
- Generated a brand-new signing key and securely configured it, together with the apk-hoster
  credentials, as CI/CD variables (never in the code).
- `ultrasonic:build-release` now runs automatically on every release pipeline and immediately
  publishes the signed APK online at https://apk.example.com.
- Bugfix: the key was passed to the build script in the wrong way (raw bytes instead of text),
  which would have always made the build fail; this is now fixed.
- Bugfix: a reference to a folder on Teun's laptop had accidentally ended up in the source code,
  causing the publish step to always fail in every other environment (including CI); removed.
- All old, manually uploaded APKs have been removed from apk-hoster (clean slate), and the app
  version has been bumped to 6.5.3 (233) as the first official, automatically built release.
- ⚠️ Note: because of the new key, anyone who had installed an earlier, manually signed version
  (e.g. v6.5.2-214) needs to uninstall and reinstall the app once.

## Global Version 0.0.20 (2026-07-28)
### 📦 Importer kept repeating duplicate-folder errors forever
While further digging through production logs, it turned out the import service kept repeating
the same ~15 misleading "disk space/filesystem" error messages on every check, for releases that
had actually already been imported successfully long ago.
- **Cause**: specific handling for "this release was already imported before" already existed,
  but it wasn't invoked for this particular type of conflict, so the folder was never cleaned up
  and kept reappearing as an error in the logs on every pass.
- **Fix**: this type of conflict is now handled the same way as the existing case — the duplicate
  folder is now automatically cleaned up so it doesn't keep coming back as an error. A genuine
  disk space problem is still reported as an error as before — see
  `docs/bug-reports/008-importer-duplicate-folder-stuck-forever.md`.

## Global Version 0.0.19 (2026-07-28)
### 📡 Telegram background service crashed on startup (session-file version mismatch)
While digging through production logs, it turned out the Telegram background service was crashing
while loading its session file, instead of just connecting.
- **Cause**: when building this particular service, alongside the pinned version of the library
  used, a second, unpinned install was accidentally also run. This meant every new build could
  install a different version of that library, and that library stores the session file in a
  format that can differ between versions — so an older build could no longer read the file
  produced by a newer build.
- **Fix**: the pinned library version has been updated to a version compatible with the existing
  session file, and the redundant, unpinned install has been removed so every build now always
  uses exactly the same, tested version — see
  `docs/bug-reports/007-telegram-session-schema-mismatch.md`.
- **Extra discovery**: after a fully successful rollout, this fix turned out to still not be live
  in production. It turned out the automatic deploy so far only refreshed the two main components
  and never automatically rebuilt and published any of the other background services (including
  Telegram). This has now been fixed: all these components are now automatically included in
  every release from now on.

## Global Version 0.0.18 (2026-07-28)
### 🖼️ Artist Images tab was permanently stuck at "0 / 0 artists"
The "Artist Images" admin screen always showed "0 / 0 artists", search never returned results, and
the RESCAN button showed no progress — even though the artist and image data itself was actually
correctly stored in the database.
- **Cause**: a piece of middleware code in the player intercepted every request starting with
  `/api/artists/`, before it could even reach the normal forwarding layer to `music-manager`. That
  middleware only handled two specific cases (an image request, or a bare numeric artist ID for
  the player itself) — all other calls such as statistics, search, and scan progress were
  therefore always rejected with an error before they reached the admin tool.
- **Fix**: the middleware now only intercepts those two specific cases; all other artist-related
  calls are forwarded normally again — see
  `docs/bug-reports/006-artist-images-tab-zero-stats.md`.

## Global Version 0.0.17 (2026-07-28)
### 🚨 Login was broken in production (`no such column: u.password_salt`)
Every login attempt — with username/password and via Google — crashed with a database error.
- **Cause**: a background task in `music-manager` accidentally deleted the player's real,
  permanent user table directly from the live database (based on an incorrect assumption that,
  like session data, that table only existed temporarily in memory). This happened right at the
  moment the player itself was also initializing its own database, causing an incomplete fallback
  in the player to recreate the table without several required columns.
- **Fix**: the destructive cleanup in `music-manager` has been completely removed (it no longer
  served any functional purpose anyway), and the fallback in the player has been updated so it can
  never again create an incomplete table schema.
- **Production**: an immediate manual recovery was applied (missing columns restored, player
  restarted) as soon as the problem was confirmed, well before this release was rolled out — see
  `docs/bug-reports/005-lms-user-table-corruption.md`.

## Global Version 0.0.16 (2026-07-28)
### 🐛 Artist images work again in the admin screen and the player
- **Admin screen (`bug 004`)**: artist image requests were missing authentication and therefore
  always got a `401 Unauthorized`; the API key is now passed as an `apiKey` query parameter.
- **Production sync path (`bug 004`)**: the path `music-manager` uses to access the `lms`/
  `alpha-lms` stacks' own database (for users/playlists and artist images) pointed to a folder
  that never existed in production; this now defaults to the actual data folders of the
  `lms`/`alpha-lms` stacks.

## Global Version 0.0.15 (2026-07-28)
### 🔗 "Show all" buttons on the homepage now link to the correct tabs and views
- **Release Radar**: the "Show all" button now opens the Release Radar tab directly.
- **Songs**: the "Show all" button switches the view mode to songs and opens the songs tab.
- **Sets**: the "Show all" button switches the view mode to sets and opens the sets tab.

## Global Version 0.0.14 (2026-07-28)
### 🎨 "MuMa Admin" button removed from profile menu
- **Profile menu (`ProfileButton.svelte`)**: the "MuMa Admin" button in the profile dropdown menu
  has been removed, since system administration is already fully accessible via the Player/Admin
  switch in the main sidebar.

## Global Version 0.0.13 (2026-07-28)
### 🐛 Fixed popular-genres semicolon delimiter & missing artist images
- **Popular genres (`bug 002`)**: top-genre statistics (`stats.py`) now splits compound genre
  strings separated by semicolons (`;` / `,`), trims whitespace, and counts individual subgenres
  correctly.
- **Artist images (`bug 003`)**: background and manual tasks for missing artist images
  (`run_fetch_missing` in `artist_images.py`) now process all artists where
  `primary_image_id IS NULL`, regardless of their previous `image_status`.

## Global Version 0.0.12 (2026-07-28)
### 🐛 Structured bug reports & fetch-progress fix
- **Structured bug reports**: introduced a 2-step workflow under
  `docs/bug-reports/00#-<title>.md` with fields for status, problem, cause, and solution
  (`AGENTS.md` updated).
- **Artist fetch-progress fix**: prevents polling for fetch progress from incorrectly showing an
  error after completion.

## Global Version 0.0.9 (2026-07-28)
### 🎨 Minor UI cleanup in sidebar and profile menu
- **Legacy UI button removed**: the "Old UI (Legacy)" button in the profile menu has been
  permanently removed.
- **Integrated library**: all library sections (playlists, artists, albums, genres, history,
  favorites) are now directly in the main sidebar with clear icons; the "YOUR LIBRARY" heading has
  been dropped.
- **Redundant System Admin item removed**: the "System Admin" menu item in the sidebar has been
  removed since the Player/Admin switch in the header already covers this.

## Global Version 0.0.8 (2026-07-28)
### 🚪 Logging out after Google Auth left session data behind ("User")
When you were logged in via Google Auth and logged out, the webapp kept holding on to session data
(`mumaSessionActive`, `mumaApiKey`, `mumaRefreshToken`, `userPermissions`, `mumaUser`) and
localStorage values. This left you stuck as 'User' with no music permissions.
- **Fix**: the logout function (`handleLogout` in `ProfileButton.svelte`) now thoroughly clears
  all session stores and associated localStorage items (`muma_api_key`, `muma_refresh_token`,
  `muma_session_active`), so logging out now actually cleans up the entire session.

## Global Version 0.0.7 (2026-07-28)
### 🔐 Dedicated login page instead of a login modal
The login modal has been decoupled from the main view and turned into a dedicated, full-fledged
login page.
- **Dedicated login page**: when you're not logged in, the webapp now always shows a dedicated
  full-screen login page (`LoginPage.svelte`) instead of an overlay on top of the app.
- **Automatic redirect**: if you visit the app without a valid session, you're now automatically
  redirected to `/login`.

## Global Version 0.0.6 (2026-07-27)
### 🎵 Signing in with Google showed you as "User" with no music
Signing in with Google worked, and your permissions/role were correct, but you didn't see your
name and no songs, albums, or genres appeared at all — `getGenres` even returned an error about a
missing parameter.
- **Cause**: after a Google login, your username/password were never stored anywhere in the
  webapp — and the webapp uses exactly those two fields for every call to the music library (and
  to show your name), because a Google login never learns your real password.
- **Fix**: on a successful Google login, the webapp now uses a special, already-existing key from
  your account as a substitute password for these calls. You now see your own username again, and
  your music library (albums, genres, playback) works again — exactly as with username/password
  login.

## Global Version 0.0.5 (2026-07-27)
### 🔐 The Google sign-in button had disappeared again — and the server no longer actually verified who was signing in
After the previous rollout, only username/password showed on the login screen; the Google button
was gone. Cause: the setting containing the Google Client ID wasn't present anywhere in the
configuration automatically used during build and deploy — it only existed (manually) on the
server itself, and was overwritten with an empty value on the first automatic redeploy.
- **Fix**: the Google Client ID is now part of the central configuration used on every automatic
  build and deploy, so the button reappears and keeps appearing on subsequent releases.
- **Extra security**: as long as this setting was missing, the server silently accepted a Google
  login from *any* Google app, not just ours. Signing in with Google now gives a clear error if
  this setting is ever missing again, instead of letting this happen unnoticed.
- Signing in with username/password and signing in with Google already use the same underlying
  account once linked (see 0.0.3) — this fix only ensures both sign-in methods are actually
  available again.
- **Bonus fix**: if the web interface forwarded an error message from the admin server (e.g.
  "wrong password" or "song not found"), that error message was replaced along the way with a
  vague generic failure message. The real error message now comes through correctly.
- **To prevent recurrence**: an extra, mandatory check has been added that automatically verifies,
  on every deploy from a release branch, that this Google setting is actually present, and blocks
  the deploy immediately and clearly if it isn't — instead of the button silently disappearing on
  the next build.

## Global Version 0.0.4 (2026-07-27)
### 🔐 A successful Google login still showed an error message
A valid, linked Google login sometimes came back from the server cleanly with status `200 OK`,
but the webapp still showed "Could not connect to the Google login API" and you stayed on the
login screen.
- **Fix**: `/api/auth/google` (and `/api/auth/login`, `/api/auth/refresh`) now always return user
  data nested under a `user` field, as the webapp already expected everywhere and as
  `/api/auth/verify` already did — instead of placing it loose at the top level of the response.

### 🔐 Google Sign-In popup sometimes blocked itself
Some browsers showed the console message "Cross-Origin-Opener-Policy policy would block the
window.postMessage call." while signing in with Google — this sometimes prevented the ID token
from correctly making it back to the webapp.
- **Fix**: the reverse proxy for the webapp now explicitly sends
  `Cross-Origin-Opener-Policy: same-origin-allow-popups`, so the Google sign-in popup can always
  keep communicating with the page.

## Global Version 0.0.3 (2026-07-26)
### 🔐 Google Sign-In now really works, end-to-end
The "Sign in with Google" flow already existed, but the button didn't appear in production (the
Client ID was never built in), and once that was fixed, signing in still gave `401 Unauthorized`
and admins were missing their admin buttons. On top of that, you could no longer merge two
accounts belonging to the same person.
- **Google button now really appears**: every place that builds the `lms` image (locally, the LMS
  build script, and CI) now passes the Client ID as a build arg, so it actually ends up in the
  built bundle. Documented in a new "Google Sign-In setup" section in `docs/deployment.md`.
- **Google/access-request logins are no longer blocked**: the proxy between the webapp and the
  admin backend now actually lets a new Google login through instead of blocking it before it's
  even checked.
- **Your own login is no longer swapped for a generic one**: every request through that proxy now
  retains your own identity, so the backend correctly shows your real role and permissions.
- **Admin buttons are back**: the Admin tab now correctly recognizes admins again (via Subsonic or
  Google) and shows the user-management buttons that had previously been hidden.
- **Merging accounts**: duplicate accounts (e.g. from a Google access request for someone who
  already had a local account) can now be merged into a single account; an access request can also
  now be linked directly to an existing account instead of always creating a new one.
- **Deleting users is more robust**: failed deletions now show a clear error message, and the last
  remaining admin can no longer be accidentally deleted.

## Global Version 0.0.2 (2026-07-26)
### 🛠 Fix: Production Now Actually Deploys What You Released
Right after `0.0.1`, production kept looking like it was running old code even after a successful
deploy. The cause: the release pipeline never built and published fresh Docker images — it only
told the server to "pull", which just re-fetched whatever image had last been pushed by hand.
- **Automated image build + publish**: every `release/*` branch now automatically builds and
  publishes fresh `music-manager` and `lms` images to Docker Hub as part of the pipeline, before
  production ever gets told to pull. No more manual `docker push` step, and no more risk of
  deploying stale code.
- **Deploy now depends on a successful build**: if the image build/publish step fails or is
  misconfigured, the production deploy step no longer runs at all — it can never silently deploy
  an old image again.

## Global Version 0.0.1 (2026-07-26)
### 🚀 A New Beginning: Single Monorepo & Official Release Process
This release intentionally restarts the overarching version number at `0.0.1` — it is the first
**official** release cut under the new `develop` → `release/*` → `master` branching and deployment
model, and marks the point where this project became one single, unified monorepo.
- **One Repository, One History**: `music-management-server` (LMS) and the `ultrasonic` Android app were
  merged directly into this repository (full commit history preserved via `git subtree`), alongside the
  `frontend`. There are no more submodules or separate remotes for these projects — everything that
  touches the ecosystem (backend, player/manager frontend, mobile client) is now developed and released
  from one place.
- **Ultrasonic Fully Coupled**: the Android client connects to `music-management-server`'s Subsonic API
  through the same `music.example.com` reverse proxy used by the web player/manager, with settings
  backup/sync and star-rating/scrobble feedback already wired end-to-end to Music Manager.
- **Official, Automated Production Deploys**: production is now deployed exclusively from `release/*`
  branches, using dedicated CI-managed SSH credentials — no manual steps or handmade `.env` copying are
  required, and the deploy is idempotent (safe to re-run, and safe to redeploy from scratch without
  losing the database).
- **Release Governance**: a release can no longer reach production without an updated `CHANGELOG.md`,
  these release notes, and a bumped `VERSION` — enforced automatically by a new pipeline check. Every
  release that reaches `master` is now also automatically tagged (`release-vX.Y.Z`), giving a permanent,
  unambiguous record of what has actually shipped.
- **Automated Ultrasonic Distribution**: debug builds are now uploaded to `apk-hoster` automatically on
  every `develop` merge (for day-to-day testing on your own device), with official signed builds
  reserved for `release/*` branches going forward.

See the operator's release runbook for the full branching/release model.

## Global Version 2.5.0 (2026-07-11)
### 🚀 Structural Modernization & Path Migration
- **Major Path Migration**: The entire system has been migrated from `/music` to `/mnt/music`. This ensures consistency with host mounts and simplifies path resolution across all services.
- **API Architecture Consolidation**: We've removed the redundant `common/api` layer. All workers now push their status and progress directly to the `music-manager` hub, resulting in a cleaner, more robust architecture.
- **Streamlined Project Layout**: The confusing `music-management/` intermediate folder is gone. By moving `services/` to the root, we've simplified the project structure, `PYTHONPATH` management, and Docker builds.
- **Enhanced Test Reliability**: A new unified testing configuration (`conftest.py`) allows the full test suite to run in isolated environments by automatically mocking heavy system dependencies.
- **Worker Hub Integration**: YouTube and SoundCloud downloaders are now fully integrated with the centralized Job Manager, providing real-time progress bars in the dashboard.
- **Codebase Optimization**: Removed over 80 redundant proxy methods and standardized all internal API routing under the `/api` prefix for better maintainability.

## Global Version 2.3.0 (2026-07-05)
### 🚀 The Cloud Sync & Security Update
- **MuMa Cloud Sync**: Introduced a new server-side backup system for application settings. Clients like Ultrasonic can now securely store and restore their full configuration in the MuMa database.
- **Unified Authentication**: Streamlined the API authentication flow. The API key returned during login is now universally valid for all user-specific actions, including settings management and playlist control.
- **ListenBrainz Reliability**: Overhauled the scrobble import engine with robust pagination support, allowing imports of up to 10,000 tracks per session with improved matching logic.
- **Library Intelligence**: Restored and expanded library statistics, providing deep insights into genre distribution, match rates, and artist coverage across both stable and alpha instances.
- **UI Hardening**: Removed sensitive API keys from the frontend interface in favor of secure session-based tokens, improving overall security for administrators.
- **Multi-Instance Enrichment**: Enhanced the artist image fetcher to automatically synchronize high-quality artwork across all connected LMS databases.

## Global Version 2.2.0 (2026-07-05)
### 🚀 Music Manager Core Consolidation
- **Service Consolidation**: Merged six microservices (`user-service`, `scrobble-service`, `rating-system`, `stats-service`, `management-api`, and `artist-image-fetcher`) into a single, high-performance FastAPI service: **Music Manager**.
- **Performance Optimization**: Implemented database connection pooling and asynchronous thread offloading to eliminate bottlenecks and connection errors.
- **Enhanced Artist Enrichment**: Fixed artist image synchronization to support multiple LMS instances (Stable & Alpha) with proper version tracking.
- **Improved UI/UX**: Updated the Control Center dashboard with better session handling and integrated all management features into a unified interface.
- **Infrastructure Simplification**: Streamlined `docker-compose.yml` and deployment scripts, reducing resource overhead and build complexity.
- **LMS Integration Fixes**: Updated the entire ecosystem to use a unified API port (8000) and optimized internal Docker networking for more reliable communication.
- **Side Scroll Wheel Support**: Added horizontal scroll (deltaX) support for volume control in the LMS music player, optimized for Logitech MX Master 3.

## Global Version 2.1.31 (2026-07-05)
### 🛡️ Health & Activity Dashboard
- **System Monitoring**: The Control Center now has a dedicated "Health & Activity" tab for a complete overview of the system.
- **Container Health**: Real-time status overview of all Docker containers (Running/Stopped).
- **In-App Logs**: View the last 200 lines of logs from each container directly without using SSH.
- **Activity Stream**: Instantly see which tracks have recently been added by the downloaders or processed by the tagger.

## Global Version 2.1.30 (2026-07-05)
### 🔑 LMS Subsonic API Key Integration
- **Configurable Subsonic Key**: LMS now supports the `LMS_SUBSONIC_API_KEY` environment variable. This allows the Subsonic API key to be set directly without manual database changes, ensuring a seamless connection with apps like Ultrasonic.

## Global Version 2.1.29 (2026-07-05)
### 🔐 Centralized Auth & Network Hardening
- **User Service Identity Provider**: Repurposed the User Service to act as a central auth authority. It now exposes an `/auth/verify` endpoint that validates tokens for other services.
- **Enhanced Verification**: Services can now offload API key verification to the User Service, which supports both global and user-specific keys from the database.
- **Port Minimization**: Removed public port exposures for internal microservices (`Rating`, `Scrobble`, `User`). They are now only accessible within the secure Docker network.
- **Internal DNS Integration**: Optimized service communication by utilizing Docker's internal networking, improving both security and performance.

## Global Version 2.1.28 (2026-07-04)
### 🛠 Infrastructure Fix
- **Configuration Persistence**: Ensured that the newly introduced `LMS_SUBSONIC_API_KEY` is correctly propagated through the main Docker Compose configuration, finalizing the fix for LMS user synchronization.

## Global Version 2.1.27 (2026-07-04)
### 🔒 Security & Multi-Service Authentication
- **LMS API Key Separation**: Resolved a key mismatch where LMS required an older UUID token while muma services were updated to a new key. Introduced `LMS_SUBSONIC_API_KEY` to handle this.
- **Improved Diagnostics**: The User Service now provides detailed feedback on Subsonic API responses, helping to identify "Unknown API method" errors on older LMS versions.

## Global Version 2.1.26 (2026-07-04)
### 🐛 Bugfixes & LMS Connectivity
- **Subsonic API Auth**: Fixed an authentication failure when syncing users with LMS. The system now correctly passes the `apiKey` as a query parameter, satisfying LMS security requirements.

## Global Version 2.1.25 (2026-07-04)
### 🔒 Security & LMS Integration
- **API Key Alignment**: Fixed a configuration issue where microservices were receiving inconsistent API keys. Now, `user-service`, `rating-system`, and `scrobble-service` correctly use their dedicated keys.
- **Verified LMS Sync**: Confirmed that the User Service properly includes the `X-API-Key` header when communicating with LMS/Subsonic endpoints.

## Global Version 2.1.24 (2026-07-04)
### 📺 YouTube & Cookie Integration
- **YouTube Control**: A new dedicated "YouTube Accounts" tab in the Control Center allows for easy management of channels to be scanned.
- **Shared Firefox Cookies**: Integrated support for using cookies from a running Firefox container. This enables the downloaders to access restricted content and reduces the likelihood of being flagged as a bot.
- **Improved UI**: Streamlined the downloader management interfaces, adding delete functionality for both SoundCloud and YouTube accounts.

## Global Version 2.1.23 (2026-07-04)
### 🛠 User Service & Sync Fixes
- **LMS Sync Reliability**: Fixed critical bugs in the LMS user synchronization task, including incorrect variable usage and indentation errors.
- **Multi-Host LMS Support**: Introduced the `LMS_HOSTS` environment variable, allowing the User Service to synchronize from multiple LMS instances simultaneously.
- **Environment Cleanup**: Corrected network configuration typos in the `.env` file to ensure stable connectivity.

## Global Version 2.1.22 (2026-07-04)
### 🔐 System-wide API Security
- **Unified API Authentication**: Implemented a mandatory `X-API-Key` validation across all backend services (`Management API`, `User Service`, `Scrobble Service`, and `Rating System`). This ensures that only authorized interactions from the Control Center are accepted.
- **Improved Token Handling**: The Control Center now includes a dedicated "API Security" section, allowing you to securely set and store your API key in the browser.
- **Service Alignment**: Synchronized the `API_KEY` configuration across all modular components to ensure seamless internal communication and proxying.
- **Infrastructure Hardening**: Integrated the `User Service` into the consolidated `full` Docker Compose configuration for better out-of-the-box deployment.

## Global Version 2.1.20 (2026-07-04)
### 🌐 Production Connectivity Fixes
- **LMS Host Alignment**: Updated default SlimServer/LMS host to `lms.example.com` to match the actual production environment.
- **CORS Policy Update**: Expanded trusted origins to include the correct production IP and new LMS domains, ensuring seamless UI interaction across all endpoints.

## Global Version 2.1.19 (2026-07-04)
### 🔐 Unified Password Management
- **LMS Password Sync**: You can now set user passwords directly from the Muma Control Center. These passwords are automatically hashed and synchronized with your Logitech Media Server instance.
- **Enhanced Security**: Switched to industry-standard Bcrypt hashing for all user accounts, ensuring consistent security across the modular ecosystem.
- **Improved User UI**: The Users dashboard now features a dedicated security section for quick account management.

## Global Version 2.1.18 (2026-07-04)
### 🔄 Advanced LMS Integration
- **Direct Database Sync**: Added the ability to sync users directly from the LMS `lms.db` SQLite database, providing more complete account information than the API.
- **ListenBrainz Token Migration**: Automatically migrates ListenBrainz tokens found in LMS accounts to the Muma User Service.
- **Volume Mounting**: Updated infrastructure to support direct access to LMS data files for seamless background synchronization.
- **Enhanced UI**: Added new synchronization triggers to the Users dashboard to easily maintain parity with LMS.

## Global Version 2.1.17 (2026-07-04)
### 👥 Centralized User Management
- **User Service**: Introduced a dedicated service to manage Muma users and their external account credentials.
- **ListenBrainz Integration**: Users can now securely store their ListenBrainz API tokens.
- **LMS Synchronization**: One-click synchronization of players/users from Logitech Media Server.
- **Enhanced Dashboard**: New dedicated Users tab in the Control Center for streamlined administration.

## Global Version 2.1.16 (2026-07-04)
### 🐛 Scrobble Service Fixes
- **Import Stability**: Fixed a critical crash in the ListenBrainz import background task.
- **API Compliance**: Added proper User-Agent headers to external API calls.
- **Data Integrity**: Ensured ListenBrainz raw data is correctly serialized as JSON before storage.

## Global Version 2.1.15 (2026-07-04)
### 📊 Enhanced Scrobble Monitoring
- **Import Dashboard**: Added a new dedicated tab in the Control Center for the Scrobble Service.
- **Progress Tracking**: You can now monitor ListenBrainz imports in real-time with progress bars and status updates.
- **Import History**: View a log of recent imports, including total tracks found and processed.
- **API Improvements**: Enhanced the Scrobble Service with task tracking and background processing status endpoints.

## Global Version 2.1.14 (2026-07-04)
### 🎧 Introducing Scrobble Service
- **Listening History**: You can now track your listens directly in MuMa.
- **ListenBrainz Import**: Sync your existing history from ListenBrainz with a single click.
- **Unmatched Listens**: If a song isn't in your library yet, it's stored separately so you can match it later once it's imported.
- **Smart Matching**: Automated matching using MusicBrainz IDs with a robust artist/title fallback.

## Global Version 2.1.13 (2026-07-04)
### 🍏 UI Polish & Database Consistency
- **Rating System**: Renamed internal table to `rating_tracks` to align with the module's naming convention.
- **Goodbye Blue**: Fixed remaining browser default focus rings that were still showing up as blue. Everything now glows in Spotify Green.
- **Theme Consistency**: Reinforced the dark theme across all interactive components.

## Global Version 2.1.12 (2026-07-04)
### 🎨 UI Refinement & Debugging
- **Spotify Theme Finalized**: The design system is now formalized in `styleguide.md`, ensuring a consistent Spotify-inspired look across the entire Control Center.
- **Enhanced Debugging**: Added a new `--debug` flag to the build and publish scripts for easier troubleshooting of the deployment pipeline.
- **Visual Polish**: Improved color consistency and interactive states (focus/selection) for a smoother user experience.

## Global Version 2.1.11 (2026-07-04)
### 🚀 System-wide Release Notes
- **Unified Documentation**: You can now view release notes for all sub-programs directly from the Control Center home page.
- **Service Integration**: The Rating System now fully supports the versioning and monitoring API.

## Global Version 2.1.10 (2026-07-04)
### 🛠️ Final Infrastructure Hardening
- **ML Analyzer Fully Resolved**: Integrated `pymysql` and other missing core libraries into the ML Analyzer's specialized environment.
- **Cleaner Logs**: Silenced redundant database warnings in worker services, ensuring clearer and more relevant logs.

---

## Global Version 2.1.9 (2026-07-04)
### 🚀 Final Polish & Service Stability
- **ML Analyzer Active**: Fixed the ML Analyzer configuration to ensure it runs as a persistent service, enabling its version tracking and API features.
- **Telegram Reliability**: Implemented advanced asyncio loop handling for the Telegram worker, resolving persistent "Event loop is closed" errors.
- **Optimized Startup**: Removed unnecessary `yt-dlp` update checks from service startup to ensure containers boot faster.

---

## Global Version 2.1.8 (2026-07-04)
### ⚡ Performance & Reliability
- **Telegram Worker Fix**: Resolved a critical "Event loop is closed" error that caused the Telegram worker to crash repeatedly. It now uses a much more stable asynchronous initialization process.

---

## Global Version 2.1.7 (2026-07-04)
### 🛠️ Final Polishing
- **YouTube Fix**: Resolved a configuration mismatch that caused the YouTube worker to crash on startup.
- **Rating System Integration**: Officially included the new Rating System service in the build and deployment pipeline.

---

## Global Version 2.1.6 (2026-07-04)
### 🔄 Massive Dependency Fix
- **Unified Base Image**: To prevent further "ModuleNotFound" errors, all worker service code is now bundled into the base image. This ensures that any cross-service imports (like the Downloader using the Tagger's logic) work seamlessly in all containers.
- **Dependency Consolidation**: All common Python libraries are now pre-installed in the base image, reducing the chance of runtime failures in specialized workers.

---

## Global Version 2.1.5 (2026-07-04)
### 🐛 Bug Fixes
- **API Stability**: Fixed a crash in worker APIs by ensuring all necessary dependencies like `markdown` and `pydantic` are available in the base image.
- **Improved Logging**: Fixed an error masking bug that made it difficult to diagnose startup failures.
- **Service Integration**: Ensured core music management classes are correctly discoverable by all worker services.

---

## Global Version 2.1.4 (2026-07-04)
### 🛠️ Bug Fixes & Stability
- **Dependency Resolution**: Fixed a critical issue where specialized worker containers were missing core music management logic.
- **Base Image Enhancement**: Moved shared `Song` classes and `mutagen` to the base image for better consistency across workers.
- **Management API Fixes**: Resolved a crash in the Control Center caused by missing `requests` library and properly integrated it into the base image ecosystem.

---

## Global Version 2.1.3 (2026-07-04)
### 🚀 Deployment Optimization
- **Consolidated Deployment**: Merged all deployment logic into a single, unified `scripts/deploy.sh` script.
- **Improved Automation**: Streamlined the `install.sh` workflow to ensure all modular applications are processed correctly in one go.

---

## Global Version 2.1.2 (2026-07-04)
### 🏗️ Modular Architecture
- **Specialized Containers**: Each service now runs in its own lightweight, optimized Docker container.
- **Improved Performance**: Reduced image sizes by excluding unnecessary dependencies and frontend builds from background workers.
- **Module-Specific Documentation**: Introduced separate release notes and changelogs for each module to improve clarity.

---

## Version 2.1.1 (2026-07-04)
### 🏗️ Infrastructure Update
- Unified Docker deployment configuration with the new `scanner_service` name.
- Added a consolidated `docker-compose.full.yml` for easier Portainer integration.

## Version 2.1.0 (2026-07-04)

### 🎨 Artist-Genre Editor
We've introduced a powerful new editor in the Control Center! You can now easily map your favorite artists and labels to specific genres using a modern, Spotify-inspired interface. Search through your library, find the right genre, and set the rules for future imports.

### 🔍 Library Scanner
The new Library Scanner automatically indexes your music collection into the database. It finds your tracks, extracts metadata, and organizes your artists and labels without ever touching your original files.

### 🛠️ Backend Enhancements
- Expanded the Management API with dedicated endpoints for library and rule management.
- Improved database indexing for faster library lookups.

---

## Version 2.0.0 (2026-07-04)

This major release introduces a redesigned database core and significantly enhanced machine learning analysis capabilities.

### Features
- **Advanced Audio Analysis**: The ML analyzer now extracts deeper audio features including MFCC, Zero Crossing Rate, Spectral Rolloff, and Chroma features. This enables more accurate similarity matching and automated tagging.
- **Database Schema v2**: A fully refactored database engine providing significantly improved performance and data consistency for large music collections.

### Improvements
- **Analysis Stability**: Enhanced robustness for high-load analysis jobs, ensuring reliable background processing of large libraries.
- **Metadata Handling**: Improved accuracy in path mapping and configuration storage across the system.
