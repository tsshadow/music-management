# LMS Behind a Reverse Proxy — Functional Design

## Overview

LMS counts failed logins per client address, and it passes that address to MuMa, whose login rate
limit counts per address too. On production every request to `lms.<domain>` comes through Nginx
Proxy Manager, and every request to `spotify.<domain>` through the stack's own nginx. LMS saw only
the proxy's address. Ten wrong passwords from one stuck phone therefore locked the account for
every device behind the same proxy, and LMS's own throttle answered every client with error 0.

The setting that fixes this lived only in the `lms.conf` inside the image, so an installation could
not change it. The lms stack now sets it at deploy time, from the environment. LMS trusts the same
proxies nginx already trusts and no others.

## User Stories

- As a listener, I want a failed login on another device not to lock me out, so that one stuck
  phone does not stop the whole household.
- As the operator, I want LMS to log the real client address, so that I can see which device
  causes failed logins.
- As the operator, I want no client to be able to choose the address LMS counts, so that the login
  throttle still works against someone who guesses passwords.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| A phone logs in on `lms.<domain>` through Nginx Proxy Manager, which is in `NGINX_TRUSTED_PROXY` | LMS and MuMa count the login against the phone's own address. |
| The same phone logs in on `spotify.<domain>` (Nginx Proxy Manager, then the stack's nginx) | Same: the phone's address. |
| A LAN host connects to the published port directly and sends its own `X-Forwarded-For` | LMS ignores the header and counts the host's own address. |
| A client behind the proxy puts a made-up address in front of `X-Forwarded-For` | LMS ignores the made-up address and counts the address the proxy saw. |
| `NGINX_TRUSTED_PROXY` is empty | LMS counts Nginx Proxy Manager's address for `lms.<domain>`, as before this change. |
| The trusted list has an entry that is not an address or a range, or a range that covers every address | The player does not start and logs which entry is wrong. |

## Acceptance Criteria

1. With the production settings, the LMS log line for a web login shows the client's address, not
   Nginx Proxy Manager's address.
2. A request straight to the published port with a forged `X-Forwarded-For` is counted against the
   real sender.
3. The operator sets no new value: the deploy reads the `NGINX_TRUSTED_PROXY` value it already has.
4. A plain `lms` image started without the compose file behaves as before: it looks behind no
   proxy.

## Open Questions / Not Yet Decided

- None.
