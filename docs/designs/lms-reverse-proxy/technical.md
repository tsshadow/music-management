# LMS Behind a Reverse Proxy — Technical Design

Implements [functional.md](functional.md). Issue #13, follow-up of bug report
[079](../../bug-reports/079-google-login-unverified-email-and-lms-login-limit.md).

## Data Model

None.

## API Contract

No endpoint changes. Two settings of LMS change where they can come from.

| Setting (`lms.conf`) | Environment variable | Image default | lms stack |
|---|---|---|---|
| `behind-reverse-proxy` | `LMS_BEHIND_REVERSE_PROXY` | `false` | `${LMS_BEHIND_REVERSE_PROXY:-true}` |
| `trusted-proxies` | `LMS_TRUSTED_PROXIES`, comma separated | `127.0.0.1`, `::1` | `127.0.0.1,::1,172.16.0.0/12,${NGINX_TRUSTED_PROXY:-}` |
| `original-ip-header` | `LMS_ORIGINAL_IP_HEADER` | `X-Forwarded-For` | not set |

These are upstream LMS 3.76's names (`conf/lms.conf`, `src/lms/main.cpp`). `main.cpp` writes them
into the `trusted-proxy-config` of the Wt configuration it generates (`wt_config.xml` in the
working directory). Wt 4.12 then does the work in `WebRequest::clientAddress`: when the TCP peer is
a trusted proxy, it walks `original-ip-header` from the right and returns the first entry that is
not a trusted proxy. A peer that is not trusted gets its own address, whatever the header says.
`Wt::Http::Request::clientAddress()` (Subsonic, `/muma`) and `WEnvironment::clientAddress()` (the
Wt UI) both go through it.

### What changes in LMS

- `core::Config::getString`, `getBool` and the other scalar getters already read `LMS_<NAME>`
  before the file. `visitStrings`, the list getter, read the file only. It now reads `LMS_<NAME>`
  first, as a comma separated list: each entry is trimmed and empty entries are skipped. An empty
  variable counts as unset, so `${VAR:-}` in a compose file keeps the file's list. Upstream has
  no list from the environment, so no existing variable changes meaning: no installation sets
  `LMS_TRUSTED_PROXIES` or the other list names (`LMS_ARTIST_IMAGE_FILE_NAMES` and so on) today.
- `main.cpp` splits each `trusted-proxies` value on commas and whitespace
  (`core::trustedProxy::splitEntries`), so a value copied from `NGINX_TRUSTED_PROXY`, which allows
  spaces, works. Each entry must be an IPv4 or IPv6 address, or one with a prefix length of 1 or
  more (`core::trustedProxy::isValidEntry`). Anything else, `0.0.0.0/0` and `::/0` included, throws
  at start with the entry in the message: a `/0` would let any client name its own address. LMS
  prints the trusted list once at start.

### Why the lms stack trusts this list

It is the set nginx trusts for `/muma/api/` (`nginx/reverse-proxy.conf`, issue #234), so the two
cannot disagree on who the client is:

- `127.0.0.1`, `::1`: the container's own health check.
- `172.16.0.0/12`: the Docker networks. The stack's nginx reaches LMS from here for
  `spotify.<domain>` and `muma.<domain>`, with `X-Forwarded-For: <client>, <Nginx Proxy Manager>`.
  LMS skips Nginx Proxy Manager because it is trusted too, and takes the client.
- `NGINX_TRUSTED_PROXY`: Nginx Proxy Manager on the LAN, which reaches the published port 8080
  for `lms.<domain>` directly. Docker forwards that port with the sender's address intact.

No LAN range is trusted: port 8080 is published on every interface, and any host in a trusted
range could name its own address. The one remaining hole is the same as nginx's: Docker's
userland proxy (IPv6 to an IPv4-only network, or a connection from the host itself) arrives from
the network's gateway in 172.16.0.0/12, so such a client could name its own address. nginx has
the same exposure on port 80; closing it for both means trusting the stack's own containers by
name instead of by range, which is outside this change.

The interpolation is flat because production runs docker-compose v1, which renders a nested
default (`${A:-${B}}`) as literal text. The list is therefore fixed in the compose file, with no
override variable: to change it, change `NGINX_TRUSTED_PROXY`, or turn the whole thing off with
`LMS_BEHIND_REVERSE_PROXY=false`.

## Cross-App Impact

None in code. music-manager already reads LMS's `X-Forwarded-For` (bug report 079); it now gets
the client instead of the proxy. The production deploy needs no new variable: it already requires
`NGINX_TRUSTED_PROXY` in the player stack's env file.

## Technical Acceptance Criteria

1. `LMS_TRUSTED_PROXIES` replaces the file's list; empty or unset leaves it
   (`src/libs/core/test/TrustedProxy.cpp`).
2. `LMS_BEHIND_REVERSE_PROXY=true` and `false` override the file (same test).
3. `0.0.0.0/0`, `::/0`, a host name, an address out of range and a prefix over 32 are refused;
   addresses, IPv4 and IPv6 ranges are accepted (same test).
4. The lms stack trusts exactly nginx's `set_real_ip_from` list plus `NGINX_TRUSTED_PROXY`, uses no
   nested interpolation, and trusts no LAN range or `/0` (`tests/ci/test_lms_trusted_proxies.py`).
5. The test stack (`docker/compose.test.yml`) runs LMS with the setting on, so `muma:e2e` and the
   contract suites start it with a generated `trusted-proxy-config`.
6. After the release: the LMS log line `User '<name>' logged in from '<address>'` for a web login
   through `lms.<domain>` shows the client, not Nginx Proxy Manager.

## Related Docs

- [docs/authentication.md, "The client address MuMa sees"](../../authentication.md)
- [docs/self-hosting.md, the player stack](../../self-hosting.md)
- [services/music-management-server/FORK.md](../../../services/music-management-server/FORK.md)
