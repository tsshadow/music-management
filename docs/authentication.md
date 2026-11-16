# Authentication & User Model

> **Canonical acceptance criteria**: the functional and technical acceptance criteria for login are now
> maintained in [`docs/designs/authentication/functional.md`](designs/authentication/functional.md) and
> [`docs/designs/authentication/technical.md`](designs/authentication/technical.md), following the
> design-doc process in [`docs/designs/README.md`](designs/README.md). This document remains the deepest
> level of implementation detail those two files link back to; it is not deleted or superseded.

This document is the single source of truth for how login works in `music-manager`
(`services/music_manager/routers/users.py`, `routers/user_requests.py`, `rbac.py`). It exists so the
model and its edge cases don't have to be re-derived from the code every time.

## User model

A row in the `users` table always has:

- **`id`** (auto-increment) — the only field that is *always* guaranteed to exist and never chosen by the
  caller.
- **`username`** — required at the database level (`UNIQUE NOT NULL`), but the *caller* never has to pick
  one: for an account created through Google approval (see below) it is auto-generated from the email
  address (or, if there is no email, from the Google subject: `google-<subject_prefix>`). In that sense the
  username is "optional" from the end user's point of view — it always ends up populated, but never
  something a Google-only user is asked to type in.
- **`password_hash`** — optional. `NULL` for an account that has only ever logged in via Google; set for an
  account created via `/api/auth/setup` (first admin) or `/api/users` (local/Subsonic account).
- **`email`** — optional. Always set for a Google-approved account (it comes from the Google ID token
  claims); may be `NULL` for a purely local/Subsonic account that was never linked to Google.
- **`role_id`** → `roles.name` (`admin` or `user`) — every user has exactly one role, which is the *only*
  source of authorization (see `rbac.py`); the legacy `is_admin` boolean is still present as a read-only,
  derived convenience field (`role_name == 'admin'`), never written to directly and never checked for
  authorization.
- **`enabled`** — defaults to `TRUE`; a disabled account can't log in (`403`) with either method.
  Disabling (or deleting) an account also pokes the music server's user sync, which disables the
  LMS user and revokes every Subsonic key and web session it holds; no LMS credential is accepted
  for it afterwards. The LMS user is kept, with its listens and ratings, and is enabled again with
  the account. After a delete the LMS user is renamed to `deleted-<id>` as well, so a new account
  with the same name gets a new, empty LMS user. See
  [designs/lms-fork-baseline](designs/lms-fork-baseline/technical.md).
- **Delete** — music-manager keys ratings, listens, unmatched listens, ListenBrainz imports and
  feeds by username. A delete moves them to `deleted-<id>` in the same transaction, so the server
  totals keep them and a new account with the same name starts empty. No account can take a
  `deleted-<number>` name. See [designs/user-delete-tombstone](designs/user-delete-tombstone/technical.md).

**Effective invariant**: a user account is only useful if it can actually be authenticated with, i.e. it
must have *at least one* of:
1. `password_hash` set (enables username+password login), **or**
2. a row in `user_identities` (`provider='google'`) linking it to a Google subject (enables Google login).

An account with neither (e.g. created directly via `POST /api/users` without a password and never linked to
Google) exists but is currently unreachable via `/api/auth/login` or `/api/auth/google` — this is flagged
under [Gaps / things to consider](#gaps--things-to-consider) below.

Separate, related tables:
- **`user_identities`** (`user_id`, `provider`, `provider_subject`, unique per `(provider, provider_subject)`)
  — the login-method-to-account mapping. A user can have zero, one, or (in principle) several identities
  (currently only `provider='google'` is implemented).
- **`user_requests`** — a pending/approved/rejected *access request* raised by an unknown Google identity;
  see the [approve/unapprove](#approving--unapproving-an-access-request) section below.
- **`user_refresh_tokens`** — long-lived tokens issued alongside the access token (`api_key`) so a client
  doesn't have to re-authenticate with Google/local credentials every time. Every successful login mints
  one -- LMS's Subsonic password checks included -- so an account keeps only its 10 newest
  (`rbac.REFRESH_TOKENS_PER_USER`), pruned on every issue. The daily `events-retention` pass enforces the
  same cap across all accounts and drops revoked rows older than 30 days.
- **`audit_events`** — append-only log of `user_request.*` / `user.*` actions (who did what, to whom, when).

## Account names are case-insensitive

One account, one identity, whatever case its name is typed in. The rule, and where each part of
it is enforced (bug report [074](bug-reports/074-login-case-forks-user-identity.md)):

- **The one spelling is MuMa's `users.username`.** Everything that stores a username stores that
  spelling, and everything that compares two names compares them case-insensitively
  (`services/music_manager/identity.py`: `same_username`, `canonical_username`,
  `account_spellings`).
- **Login accepts any case and answers with the account's own spelling.** `POST /api/auth/login`
  matches `LOWER(username) = LOWER(%s)` and returns the stored name under `user.username`. Its
  rate-limit bucket is keyed on the casefolded name, so capitalising a name differently does not
  buy a fresh budget of guesses. Clients sign in under the returned name from then on, not the
  typed one: the web (`signIn()` in `login.js` stores it), the phone (`LoginPage` hands it to the
  native side, and the native token fetch adopts LMS's spelling, `SubsonicSigning.adopt`), and so
  every Subsonic `u=` carries it. Google sign-in maps by `user_identities`, not
  by name, and is unaffected.
- **No second account for a case variant.** `POST /api/users` and approving a Google access
  request answer `409` for a name that differs only in case from an existing account. The
  `users.username` unique key refuses it too, through its case-insensitive collation
  (`utf8mb4_general_ci`, pinned by `tests/integration/test_schema.py`), but only as a 500. There
  is no rename endpoint. `UserUpdate.username` is unused.
- **LMS matches login names case-insensitively.** `db::User::find(session, loginName)` uses
  `COLLATE NOCASE` and prefers the MuMa-linked user, then the oldest. Password and token
  authentication, `UserSynchronizer`, the `/muma` target user, Subsonic `createUser` and the
  admin UI all go through it, so LMS never creates a local user that differs only in case, and
  its create paths refuse one. SQLite's `NOCASE` folds ASCII only, which is what login names are
  here. The schema enforces it too: a unique index on `login_name COLLATE NOCASE`
  (`user_login_name_nocase_unique_idx`, LMS schema version 124), the same collation the lookup
  uses so SQLite answers it from the index. A database that still holds two case variants keeps
  starting: the index is skipped with an error naming them, and retried on every start until
  they are merged (`repair-username-case.sh`, in the operator's own repository). See
  `docs/bug-reports/102-lms-login-unique-index.md`.
- **Server-to-server names are resolved, not trusted for spelling.** The scrobble relay and the
  ListenBrainz import store the authenticated account's own spelling for a user key, and the
  canonical spelling of the name the system key or an admin sent. !938's self-only rule still
  applies, compared case-insensitively. The same goes for the LMS rating webhook, the feeds'
  system-key `username`, whose spelling seeds the daily picks, and the listen reconcile, which
  maps both sides to the account spelling before it classifies.

## Login flows

### 1. Username + password (`POST /api/auth/login`)

| Situation | Result |
|---|---|
| No user exists with that `username` (in any case, see [above](#account-names-are-case-insensitive)) | `401 Invalid username or password` (generic — does not reveal whether the username exists) |
| User exists but has no `password_hash` (Google-only account) | `401 Invalid username or password` (same generic message, for the same reason) |
| User exists, wrong password (account enabled or not) | `401 Invalid username or password` |
| User exists, correct password, account `enabled = FALSE` | `403 Account disabled` |
| User exists, correct password | `200` — issues/refreshes an `api_key` (access token) and a new `user_refresh_tokens` row (refresh token), updates `last_login_at` |

Neither the text nor the response time tells the cases in the first three rows apart: a username
without a password hash (unknown, or Google-only) still runs one bcrypt check, against a dummy
hash (`users._equalise_bcrypt_cost`), so it costs what a wrong password costs. "Account disabled" is
only answered to a caller who has just proved the password.

### Signing Subsonic requests: the Subsonic token (`GET /api/auth/subsonic-token`)

LMS checks a salted `t`/`s` pair against the user's *Subsonic API token*, never against the login
password. After a sign-in, clients (the web player, the Android app's native client and its web
shell) fetch their own token with the key the login returned and sign every `/rest` call with
`t=md5(token + salt)&s=salt`; the password is only ever in the login's POST body. music-manager
reads the token from, or issues it into, LMS's own `lms.db` (`services/music_manager/subsonic_token.py`).
There is no password fallback (issue #72): without a token the client fetches one first, and while
none can be had it sends no Subsonic request and shows "sign in again" or "server unreachable". See
[docs/designs/subsonic-token-signing/](designs/subsonic-token-signing/) and bug report 103.

No client keeps the password after the sign-in (issue #101): the session lives on as the MuMa
`api_key` and the Subsonic token. The `api_key` is permanent (a refresh does not rotate it), so when
MuMa answers 401 to a stored key -- the account was disabled, removed or its key reissued -- the
client ends the session and shows its sign-in page (password or Google) instead of logging in again
in the background. The Android app's Android Auto side, which has no sign-in page, answers "Sign in
again in the MuMa app on your phone". A native client that has a key but no account id asks
`GET /api/auth/verify` with the key alone.

On Android both credentials are kept encrypted at rest (issue #115): an AES-256-GCM key in the
Android Keystore, which the app cannot read out and which is in no backup, seals the `api_key` and
the Subsonic token into a file that is also excluded from auto-backup and device transfer. When the
Keystore key is lost or invalidated, or a restore brings the preferences but not the credentials,
the app is simply signed out and shows its sign-in page. See the technical design,
"Credentials at rest".

### 2. Google Sign-In (`POST /api/auth/google`)

| Situation | Result |
|---|---|
| The Google subject (`sub` claim) has **no** `user_identities` row, and no `user_requests` row exists for it either | `200 {"status": "unknown", "google": {...}}` — the frontend then shows an access-request screen |
| Same, but a `user_requests` row already exists (any status) | `200 {"status": "request_<status>", "request": {...}}` — e.g. `request_pending`, so the frontend can show "your request is pending" instead of asking again |
| The subject **is** linked (`user_identities` row exists), but the linked user no longer exists | `404 Linked user no longer exists` |
| The subject is linked, linked user `enabled = FALSE` | `403 Account disabled` |
| The subject is linked, linked user is enabled | `200` — issues/refreshes an `api_key` and refresh token, exactly like a password login |
| The token fails Google's checks (signature, audience, expiry) or comes from another issuer | `401 Invalid Google token` / `401 Invalid Google token issuer` — the library's own reason goes to the log only |
| The token's `email_verified` claim is not true | `401 Google account e-mail address is not verified` |

Every Google endpoint (`/api/auth/google`, `/api/auth/access-request`) runs the same check first. The
`email_verified` requirement matters because the address is what an admin reads when deciding whom to let
in, and it becomes the new account's username: Google signs the address on file whether or not its owner
ever proved it is theirs (bug report [079](bug-reports/079-google-login-unverified-email-and-lms-login-limit.md)).

Submitting an access request (`POST /api/auth/access-request`) is a distinct, explicit step from the above
(the frontend calls it once the user confirms they want to request access): it is idempotent per Google
subject — calling it again just returns the existing (pending/approved/rejected) request instead of creating
a duplicate.

## Approving / unapproving an access request

An admin (`user-requests.read`/`approve`/`reject`/`unapprove` permissions — granted to the `admin` role
only, **never** the default `user` role) reviews pending requests via `/api/user-requests`.

### Approve (`POST /api/user-requests/{id}/approve`)

Only allowed while `status = 'pending'`. Two modes, both of which move the request to `status = 'approved'`:

- **Create a new account** (default): a brand-new `user`-role account is created (**never** `admin`), with a
  `user_identities` row linking it to the Google subject. The account's `display_name` defaults to the
  Google profile's name, but the reviewer can override it by passing `display_name` in the request body
  ("optioneel koppel naam weergeven") — e.g. to fix a name Google reports oddly, or to match the naming
  convention already used for other accounts.
- **Link to an existing account** (`link_user_id` in the request body): used when the requester already has
  an account (e.g. a local/Subsonic login) and is now also requesting Google access for the *same* person.
  Only a `user_identities` row is added to the existing account; no new account is created. `display_name`
  can still be passed to update the existing account's display name.

The request row records which mode was used (`linked_existing`), which the unapprove flow below relies on.

When creating a new account, a username that already exists -- compared without case, the e-mail address
typed differently or a local account that happens to use it -- is `409` with a detail that points at
`link_user_id`. It used to reach the unique index and answer a `500`.

### Unapprove (`POST /api/user-requests/{id}/unapprove`)

Only allowed while `status = 'approved'`. This is the fix for "ik unapprove een user -> verwijderen":

- If the approval had **created a new account** (`linked_existing = false`): that account is fully deleted,
  reusing the exact same cleanup helper as `DELETE /api/users/{id}` (dependent rows: identities, refresh
  tokens, dynamic playlists, per-app settings, ListenBrainz link).
- If the approval had **linked to an existing account** (`linked_existing = true`): only the `user_identities`
  row is removed; the pre-existing account itself is left completely untouched (it existed before the
  request and isn't the request's to delete).

Either way, the request goes back to `status = 'pending'` so it can be reviewed again (approved, rejected,
or linked differently) instead of being stuck in a dead-end "approved" state that can never be revisited.

### Reject (`POST /api/user-requests/{id}/reject`)

Only allowed while `status = 'pending'`. No account exists yet at this point, so this simply marks the
request `rejected` — there is nothing to delete.

## Deleting a user directly (`DELETE /api/users/{id}`)

Admins only: it takes `users.update`, for every account including the caller's own -- a plain account
cannot delete itself (issue #38). Independent of the request flow above (e.g. for an account that was never created via a Google request at
all). Cleans up the same dependent rows as the unapprove flow, refuses (`409`) to delete the **last enabled
admin account**, and returns a clear `Verwijderen mislukt: ...` message instead of a bare `500` on unexpected
failures.

## The last enabled admin

Deleting it, demoting it (`PUT /api/users/{id}/role` with any role but `admin`) and disabling it
(`POST /api/users/{id}/disable`) all answer `409` and change nothing, through one shared check,
`users.ensure_not_last_enabled_admin`. "Last" means no *other* account holds the admin role with
`enabled = TRUE`: a disabled admin cannot log in to repair anything, so it does not count. The check and
the write run under one lock, so two admins cannot remove each other at the same moment. Before
[bug report 052](bug-reports/052-the-last-admin-could-demote-itself.md) only delete checked, and it
counted disabled admins.

## First-time setup (`POST /api/auth/setup`)

Unauthenticated, and only while the `users` table is empty. The emptiness check and the insert run under
a module-level lock, and the `INSERT` itself carries `WHERE NOT EXISTS (SELECT 1 FROM users)`, so two
simultaneous requests -- even in two processes -- create exactly one admin. The other gets
`409 Setup already completed` (it used to be `400`).

## API key checks and outages

Every router resolves `X-API-Key` through `routers.users.verify_api_key`: missing key or a key no account
holds `401` (as `tests/bdd/features/access_control.feature` requires), disabled account `403`, the users
table unreadable `503` (with `Retry-After`). `GET /api/auth/verify`, which LMS asks, keeps its `403` for
an unknown key. Until bug report 052 the
`library` and `scrobbler` routers carried their own copy that caught every exception and answered
`401 Invalid API key`, so a database outage (or a disabled account) told the client its key was wrong.
After it, eleven routers still defined a `verify_api_key` that wrapped the shared one; since bug
report 065 none does -- each imports `routers.users.verify_api_key` itself, and
`services/music_manager/tests/test_router_api_key_dependency.py` fails if a router defines its own
again. A router's own "no database connection" check answers `503` too (`database.require_connection`).

## The LMS `/muma` bridge (`MumaResource`)

LMS answers a handful of `/muma` routes itself -- media libraries, Subsonic tokens
(`/muma/api/admin/...`), the artist image and native artist lookup, track refresh, and
`/muma/users/...` -- and proxies any other `/muma/api/...` call that reaches it to MuMa (nginx sends
most of those to MuMa directly). Its authentication, in
`services/music-management-server/src/libs/muma/Authentication.cpp`:

- A key (`X-API-Key`, else `?apiKey=`) counts only if it equals LMS's own `api-key` or MuMa
  confirms it via `GET /api/auth/verify`. MuMa's positive answers are cached for 60 s;
  `/muma/users/sync` clears the cache. When MuMa cannot be asked the answer is `503`, not `401`.
- Otherwise a Subsonic `u`/`t`/`s` triple is checked against the user's Subsonic API tokens, exactly
  as `/rest` checks it (locally, no call to MuMa), and failing that a `u`/`p` pair through the
  password service. The web player signs its artist-image URLs with the triple since bug report 103.
- The caller is whoever the verified credential names -- the password service's user, or the user in
  MuMa's verify answer. The `u` parameter never names the caller when a key was used.
- Media libraries and Subsonic tokens need a verified admin **user**; a system key (LMS's `api-key`
  or MuMa's) authenticates but is nobody. `/muma/users/sync` takes a system key or an admin.
  `/muma/users/{id}/settings/{app}` takes the user whose MuMa id is `id`, or an admin.
- The proxy forwards the caller's own verified key and nothing else; a `u`/`p` caller reaches MuMa
  without a key. The configured MuMa system key is used only for LMS's own calls on behalf of an
  already-verified caller (artist image, track refresh, settings).
- Track refresh (`/muma/api/tracks/{id}/refresh`) retags the file through MuMa's `rerun-parse-path`,
  which needs `rules.manage` (`trackRefreshKey`). A MuMa user key goes through as itself, so MuMa
  judges that user. A system key gets the system key. A `u`/`p` or `u`/`t`/`s` caller gets the system
  key only as an LMS admin, because LMS knows the admin role and no other MuMa permission; anyone
  else gets `403` and no call reaches MuMa (issue #230). The web player shows the reload button to
  admins only.

Bug report [056](bug-reports/056-lms-any-key-is-admin.md) describes what this replaced: any
non-empty key was accepted and the caller was taken from `u`.

### The web login is MuMa's login

`POST /muma/api/auth/login` is MuMa's own `POST /api/auth/login`: nginx sends it straight to
`music-manager`, and when a login reaches LMS directly (`lms.<domain>`, the test and dev stacks)
LMS proxies it there unauthenticated, like setup and Google sign-in (`isPublicAuthPath`). Every user
therefore gets their own `api_key`, permissions and refresh token. Until September 2026 LMS answered
this route itself and returned its own `api-key` to every user -- on production possibly MuMa's
system key, which the web app then showed as an administrator for whoever held it. A browser still
holding such a key is signed out at startup (`endLeftoverSharedKeySession` in
`services/frontend/src/lib/store.js`: the key verifies as `type: "system"`) and signs in once more.
LMS's `api-key` remains the key MuMa presents when *it* calls LMS.

On the direct route nginx passes MuMa one `X-Forwarded-For` address, the right-most one not written
by a trusted proxy. See `docs/designs/authentication/technical.md`, 2026-09-24.

### The client address MuMa sees

MuMa's login rate limit (`services/music_manager/rate_limit.py`) names the caller by address, and
every login reaches it through a proxy: nginx for spotify.<domain>, LMS for everything on
lms.<domain> -- LMS's password check on each Subsonic request (`MusicManagementPasswordService`) and
its proxied `/muma/api/auth/login` (`MumaResource`). LMS sends the address it resolved itself as the
only `X-Forwarded-For` entry, dropping whatever the client sent. Before September 2026 it sent none,
so every such login came from the LMS container and could only be limited per account
(bug report [079](bug-reports/079-google-login-unverified-email-and-lms-login-limit.md)).

"The address LMS resolved" is the TCP peer unless the peer is a proxy LMS trusts. The lms stack
turns this on (`LMS_BEHIND_REVERSE_PROXY`, default `true`) and trusts loopback, the Docker networks
and `NGINX_TRUSTED_PROXY` (`LMS_TRUSTED_PROXIES`), the same set nginx trusts. From such a peer LMS
reads `X-Forwarded-For` from the right and takes the first address that is not itself a trusted
proxy, so an address a client puts in front of the chain is never taken
([docs/designs/lms-reverse-proxy/](designs/lms-reverse-proxy/technical.md), issue #13). Without
`NGINX_TRUSTED_PROXY`, LMS reports Nginx Proxy Manager's address for lms.<domain>, and MuMa keys on
that.

MuMa believes `X-Forwarded-For` only from a trusted peer: one on `AUTH_TRUSTED_PROXIES` or a
request carrying the system key. The default is loopback plus `connected`, the IPv4 networks the
`music-manager` container reaches without a gateway (read from `/proc/net/route`): its Docker
networks, whatever subnet Docker gave them. It then walks the chain from the right and takes the
first address that is not itself a trusted proxy, as nginx's `real_ip_recursive` does. A caller
outside those networks is keyed on its own address whatever the header says. The trust boundary is
therefore the Docker network that nginx and LMS share with `music-manager`. A LAN host is not
trusted, and port 8000 is published on the host's loopback only (issue #218), so a LAN host reaches
the API through nginx or not at all.

nginx itself takes the client address from `X-Forwarded-For` only when the request comes from
loopback, a Docker network (172.16.0.0/12) or a proxy named in `NGINX_TRUSTED_PROXY`
(`set_real_ip_from` in `reverse-proxy.conf`, issue #234). nginx publishes port 80 on every
interface, so a LAN range is not trusted: production sets the variable to the address of Nginx
Proxy Manager, which sits in front of nginx. Without it, every login through that proxy counts
against the proxy's own address.

A login is counted in two buckets and refused when either is full: per client and account
(`AUTH_RATE_LIMIT_ATTEMPTS`, 10 failures a minute), so one client stuck on a stale password locks
only itself out; and per account from anywhere (`AUTH_RATE_LIMIT_ACCOUNT_ATTEMPTS`, 50), so guessing
spread over many addresses still meets a ceiling.

## Gaps / things to consider

Answering "mis ik hier nog dingen?" (things not covered above and not implemented in this pass):

- **An account with neither a password nor a Google identity is a dead end.** `POST /api/users` (used by
  the "add user" admin UI) can create a user without a password; unless a password is set afterwards
  (`POST /{id}/password`) or a Google identity is linked, that account can never actually log in. Consider
  either requiring one of the two at creation time, or surfacing a warning in the admin UI.
  **Not implemented in this change** (out of scope: touches the "create user" admin form, not the login
  flows themselves).
- **Rate limiting covers the password endpoints, not `/api/auth/google`.** `/api/auth/login`,
  `/api/auth/refresh` and `/api/auth/setup` refuse a caller that keeps being rejected
  (`services/music_manager/rate_limit.py`); repeated ID-token verification failures against
  `/api/auth/google` are still unlimited. Note that `/api/auth/login` is not only a login form: LMS
  calls it to validate the password on *every* Subsonic request, so anything counted there is counted
  per library page view, not per login. Both nginx and LMS now pass the client address on (see "The
  client address MuMa sees" above).
- **No self-service password reset / email verification.** Password changes currently require either an
  admin (the admin role; any admin's password needs one too) or the user's own session plus their current
  password (`POST /{id}/password` with `current_password`); there is no
  "forgot password" email flow. A Google account's `email` is taken from the ID token only when the
  token's `email_verified` claim is true.
- **Auto-generated usernames can theoretically collide** (`google-<subject_prefix>` is only the first 12
  chars of the subject) — extremely unlikely in practice; a collision is a `409` (like a taken e-mail
  address), not a retry with a suffix.
- **Merging duplicate accounts** (e.g. a Google request approved as a *new* account when the person already
  had a local account) is already solved separately by `POST /api/users/{id}/merge` — mentioned here only
  as a cross-reference, since it's the other half of "getting rid of a duplicate account".
