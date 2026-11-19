# Where A Screen Lives — Functional Design

Status: agreed 2026-11-19 (issue #274).

## Overview

Every screen has one home, and one question picks it: who notices when you change something here?

- **A normal page**: you listen, browse or keep your own things (mixes, smart playlists, favorites).
- **Settings**: the change affects only you, or only this device.
- **Beheer**: the change affects every listener, because it changes the collection or the server.

A curator action on a normal page stays where it is: the pencil on an artist, a genre or a label,
and a "Beheren" link on a page whose content a curator defines. It is a shortcut into Beheer and
only a person with the matching permission sees it.

Most screens were already in the right place. The confusion came from names: a listener screen and
a Beheer screen with almost the same name, and one object with three names.

## User Stories

- As a listener, I want "Offline" on the phone to mean the files on my phone, so I never confuse it
  with the server's downloaders.
- As a curator, I want "Radiokanalen" and "Bronnen" in Beheer, so I know I define something for
  everyone and do not listen to it.
- As a listener, I want one name for a saved search that fills itself: "slimme afspeellijst".
- As a listener, I want my account (password, external apps, my listen history) in one place.
- As a curator, I want a link from the Radio page and the daily mixes page to the Beheer screen that
  defines them.
- As a curator, I want to see at a glance that I am in Beheer.

## Functional Flows

### Names

| Before | After (nl) | After (en) |
| --- | --- | --- |
| Bladeren > Downloads | Offline | Offline |
| Beheer > Downloaders | Bronnen | Sources |
| Beheer > Kanalen > Radio | Radiokanalen | Radio channels |
| Snelkoppeling (saved search), preset, Dynamic Playlist | Slimme afspeellijst | Smart playlist |
| Beheer > Collectie > Afspeellijsten | Slimme afspeellijsten | Smart playlists |
| Beheer > Systeem > Scrobble Import | Luistergeschiedenis importeren | Import listen history |
| Daily mix setting "Standaard" | Serverstandaard | Server default |

The URL paths stay (`/downloads`, `/preset/<id>`, `/management/downloaders`): a bookmark, a shell
route and a crash report keep pointing at the same screen.

### Settings tabs

In this order:

1. **Account**: change password, external apps (Subsonic defaults), external services (feedback
   system, ListenBrainz token), import my listen history from ListenBrainz.
2. **Weergave** (was Algemeen): language, interface, Home, display, sort options.
3. **Dit apparaat**: everything that lives on this phone, plus demo mode for an admin. In a browser
   the tab is there only for an admin (or while demo mode is on) and has only demo mode.
4. **Over en hulp**, a group with two tabs: **Over** (versions, source code, release notes) and
   **Handleiding** (the manual, now also with "how car mode turns on").

"Geavanceerd" is gone. `/settings/advanced` opens Account. "Alleen via wifi downloaden" is only on
Dit apparaat.

### Import my listen history

Account has a form: ListenBrainz user name (defaults to the MuMa user name) and a start button. It
lists the last imports of this account with their state. Beheer keeps its form, for another user.

### Links into Beheer

- Radio page: a curator with `radio.manage` sees "Beheren", which opens Beheer > Radiokanalen.
- Dagelijkse mixen: a person with `config.manage` sees "Serverstandaard instellen", which opens
  Beheer > Configuratie.

### Beheer marker

In Beheer, the top bar shows a "Beheer" badge and the page has an amber line at the top. It is
always visible, on the phone and on the desktop.

## Acceptance Criteria

1. No listener label and no Beheer label share a word for different things (Downloads/Downloaders,
   Radio/Radio).
2. The UI uses "slimme afspeellijst" for a saved search in every place: the builder, the manual and
   Beheer.
3. The settings sidebar shows Account, Weergave, (Dit apparaat), and the group Over en hulp.
4. `/settings/advanced` lands on Account; an unknown tab still lands on Weergave.
5. A listener starts an import of their own ListenBrainz history from Account and sees its state.
6. The "Beheren" links show only with the permission.
7. In Beheer the badge and the amber line are visible.

## Open Questions / Not Yet Decided

None. Teun tests the release and reports how it feels.
