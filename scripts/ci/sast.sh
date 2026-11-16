#!/bin/bash
# scripts/ci/sast.sh
# Static application security testing with semgrep's curated `p/default` rules.
#
# The tree already carries 232 findings, so a job that simply fails on any
# finding would be red on the day it is added and ignored by the day after.
# Instead every current finding is written down in
# security/accepted-sast-findings.txt, grouped by rule with a reason, and this
# script fails only on something that is *not* in that file. A new instance of
# an already-accepted rule still fails: the accepted list is per finding, not
# per rule, so "we already do this elsewhere" never silently covers a new site.
#
# A finding is identified by its rule, its file and the text of the line it sits
# on -- not its line number, which moves whenever anything above it changes.
# Editing the flagged line itself does invalidate the entry, which is intended:
# the code changed, so the acceptance should be re-read.
#
# Regenerate the file after auditing new findings:
#   SAST_WRITE_BASELINE=1 ./scripts/ci/sast.sh
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR" || exit 1

BASELINE="security/accepted-sast-findings.txt"
CONFIG="${SAST_CONFIG:-p/default}"
# A version, not :latest. With :latest each runner kept whatever it pulled
# first, so two runners scanned with two engines. Renovate moves this pin
# (customManagers in renovate.json).
IMAGE="${SAST_IMAGE:-semgrep/semgrep:1.185.0}"
REPORT="$(mktemp)"
trap 'rm -f "$REPORT"' EXIT

# The rule pack, cached on the runner for a day (issue #262). Without the
# cache every run asks semgrep's registry for the pack, so a slow or absent
# registry makes the scan slow or red. When the download fails, a stale copy
# is still used; with no copy at all the scan asks the registry itself, as
# before. The file sits at / in the container on purpose: semgrep puts the
# directory of a local rules file in front of every rule id, and the baseline
# keys on the rule id as the registry gives it.
RULES_CACHE_DIR="${SAST_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/muma-sast}"
RULES_FILE="$RULES_CACHE_DIR/$(echo "$CONFIG" | tr '/' '-').yml"
RULES_MAX_AGE_MINUTES="${SAST_RULES_MAX_AGE_MINUTES:-1440}"

refresh_rules() {
    case "$CONFIG" in
        p/*) ;;
        *) return 1 ;;
    esac
    mkdir -p "$RULES_CACHE_DIR" || return 1
    if [ -s "$RULES_FILE" ] && [ -n "$(find "$RULES_FILE" -mmin "-$RULES_MAX_AGE_MINUTES" 2>/dev/null)" ]; then
        echo "--- Rules: cached copy from $(date -r "$RULES_FILE" '+%Y-%m-%d %H:%M') ---"
        return 0
    fi
    local tmp
    tmp="$(mktemp "$RULES_CACHE_DIR/.download.XXXXXX")" || return 1
    if curl -fsS --max-time 60 -o "$tmp" "https://semgrep.dev/c/$CONFIG" && grep -q '^rules:' "$tmp"; then
        chmod 644 "$tmp"
        mv -f "$tmp" "$RULES_FILE"
        echo "--- Rules: downloaded $CONFIG ---"
        return 0
    fi
    rm -f "$tmp"
    if [ -s "$RULES_FILE" ]; then
        echo "--- Rules: download failed, using the copy from $(date -r "$RULES_FILE" '+%Y-%m-%d %H:%M') ---"
        return 0
    fi
    echo "--- Rules: download failed and no cached copy; semgrep asks the registry ---"
    return 1
}

echo "--- Running semgrep ($CONFIG) ---"
SECONDS=0

if command -v semgrep >/dev/null 2>&1; then
    semgrep scan --config "$CONFIG" --metrics=off --json --quiet \
        --exclude=node_modules --exclude=build > "$REPORT"
elif refresh_rules; then
    docker run --rm -v "$ROOT_DIR:/src" -v "$RULES_FILE:/rules.yml:ro" -w /src "$IMAGE" \
        semgrep scan --config /rules.yml --metrics=off --json --quiet \
        --exclude=node_modules --exclude=build > "$REPORT"
else
    docker run --rm -v "$ROOT_DIR:/src" -w /src "$IMAGE" \
        semgrep scan --config "$CONFIG" --metrics=off --json --quiet \
        --exclude=node_modules --exclude=build > "$REPORT"
fi
echo "--- Scan took ${SECONDS}s ---"

if [ ! -s "$REPORT" ]; then
    echo "Error: semgrep produced no report. Treating that as a failure rather"
    echo "than as a clean run -- an empty report is what a crashed scan and a"
    echo "clean tree look like alike."
    exit 1
fi

if [ "${SAST_WRITE_BASELINE:-0}" = "1" ]; then
    python3 scripts/ci/sast_baseline.py write "$REPORT" "$BASELINE"
    echo "--- Wrote $BASELINE ---"
    exit 0
fi

python3 scripts/ci/sast_baseline.py check "$REPORT" "$BASELINE"
