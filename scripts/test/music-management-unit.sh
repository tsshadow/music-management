#!/bin/bash
# scripts/test/music-management-unit.sh  
# Runs the Python unit tests for music_manager, tagger, scanner, importer and downloader.
# Usage: ./scripts/test/music-management-unit.sh [pytest-args...]

# .env values are read the way docker-compose reads them (a `#` inside a
# value is not a comment); see scripts/lib/dotenv.sh and bug report 038.
# shellcheck source=scripts/lib/dotenv.sh
. "$(dirname "${BASH_SOURCE[0]}")/../lib/dotenv.sh"
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

# In CI the suite runs inside the Python the images run (python:3.14-slim, see
# scripts/lib/python-tooling.sh) with requirements.txt installed, cached per
# requirements hash. It used to run on the runner's system python3 -- 3.11 on
# the LXC, which cannot even install the numpy pinned here -- against whatever
# packages that host happened to carry, so a green job said nothing about the
# interpreter or dependencies production uses. Locally the developer's own
# environment is used unless PYTHON_TOOLING_FORCE_CONTAINER=1.
# shellcheck source=scripts/lib/python-tooling.sh
source "$ROOT_DIR/scripts/lib/python-tooling.sh"
if tooling_container_required; then
    TOOLING_REQUIREMENTS="requirements.txt"
    tooling_use_ci_image
    TOOLING_ENV_VARS=(COVERAGE_MIN)
    rerun_in_container ./scripts/test/music-management-unit.sh "$@"
fi

# Load .env if it exists (same convention as build.sh / scripts/lint.sh)
if [ -f .env ]; then
    dotenv_load .env
fi

export PYTHONPATH="$ROOT_DIR:$ROOT_DIR/services:$PYTHONPATH"

# tests/unit/test_downloader_real_ytdlp.py needs the real yt-dlp: how it treats an
# error under ignoreerrors is the whole question there, and the downloader's tests
# under services/ use mock_base's yt_dlp stub. When this interpreter has no yt-dlp of its own,
# the version requirements.txt pins is put in a cache directory of its own (never
# into the interpreter) and added to PYTHONPATH, which the child interpreters that
# test starts inherit. yt-dlp is pure Python with no required dependencies. Only
# the first run after a requirements bump talks to PyPI; if that fails, those
# tests skip with a reason and the run goes on.
if ! python3 -c "import yt_dlp" >/dev/null 2>&1; then
    YTDLP_SPEC="$(grep -E '^yt-dlp[<>=~ ]' requirements.txt | head -n 1 | sed 's/[[:space:]]*#.*$//')"
    YTDLP_SPEC="${YTDLP_SPEC:-yt-dlp}"
    YTDLP_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/muma-unit-yt-dlp/$(echo "$YTDLP_SPEC" | sha256sum | cut -c1-16)"
    if [ ! -d "$YTDLP_DIR/yt_dlp" ]; then
        echo "--- Installing $YTDLP_SPEC for tests/unit into $YTDLP_DIR ---"
        python3 -m pip install --quiet --disable-pip-version-check --no-deps --target "$YTDLP_DIR" "$YTDLP_SPEC" \
            || echo "--- Could not install $YTDLP_SPEC; the tests/unit tests that need it will skip ---"
    fi
    if [ -d "$YTDLP_DIR/yt_dlp" ]; then
        export PYTHONPATH="$PYTHONPATH:$YTDLP_DIR"
    fi
fi

# Everything under services/ and tools/ is collected. This used to be a hand-maintained
# allow-list, which silently left ~half the existing test files out of both the run and
# the coverage figure. Discovery is governed by pytest.ini (python_files/norecursedirs)
# and the root conftest.py; new test files are picked up without editing this script.
TEST_TARGETS=(
    "services/"
    "tools/"
    # Pipeline policy: asserts .gitlab-ci.yml and the release scripts still obey
    # the rules that keep an untested commit from reaching production. Listed
    # explicitly because tests/ holds integration suites that this job must not
    # run, so the whole directory cannot be handed to pytest.
    "tests/ci/"
    # Tests that exercise the real mutagen and yt-dlp, each in a child interpreter.
    # (They date from when services/conftest.py stubbed both for the whole session;
    # the stubs are opt-in per module since bug report 085.)
    "tests/unit/"
)

# The deprecated ml-analyzer (services/ml-analyzer/DEPRECATED.md) is kept but not run
# here: its tests are skipped and [tool.coverage.run] omits its source, so code nobody
# runs neither costs this job time nor moves the coverage figure. The manual CI job
# backend:ml-analyzer-unit runs them through scripts/test/ml-analyzer-unit.sh.
EXCLUDES=(
    "--ignore=services/ml-analyzer"
    "--ignore-glob=services/tests/MlAnalyzer*Test.py"
)

# Ratchet: the suite sits above this, and a change that drops below it fails here
# rather than silently eroding the figure. Raise it when coverage climbs; never
# lower it to make a red build green.
#
# Measured on source only: [tool.coverage.run] in pyproject.toml omits the test and
# fixture files and adds tools/. Until then this read 93 against a figure that counted
# the tests themselves as covered code; the one-off drop to the honest number is the
# only time this floor has gone down (see docs/bug-reports/047).
COVERAGE_MIN="${COVERAGE_MIN:-84}"

# Worker processes (pytest-xdist): 130 s in one process, 64 s with four on a
# 16-core workstation, same tests passed and the same coverage (issue #262).
# services/tests/mock_base_plugin.py switches sys.modules per test, not per
# session, so a worker that runs tests of several modules in any order isolates
# their stubs the way one process does. Four, not one per core: the container
# sees the host's cores, and other jobs share the runner. A run on named paths
# stays in one process, where starting workers costs more than it saves.
# PYTEST_WORKERS=0 turns it off.
if [ $# -eq 0 ]; then
    PYTEST_WORKERS="${PYTEST_WORKERS:-4}"
else
    PYTEST_WORKERS="${PYTEST_WORKERS:-0}"
fi
PARALLEL=()
if [ "$PYTEST_WORKERS" != "0" ]; then
    if python3 -c 'import xdist' 2>/dev/null; then
        PARALLEL=(-n "$PYTEST_WORKERS")
    else
        echo "--- pytest-xdist is not installed; running in one process ---"
    fi
fi

echo "--- Running music-management Python unit tests (min coverage: ${COVERAGE_MIN}%, workers: ${PYTEST_WORKERS}) ---"
# Not under `set -e`: a failing run must still leave a usable coverage report for
# the GitLab widget, so the exit code is captured and re-raised at the very end.
set +e
python3 -m pytest -p no:warnings "${PARALLEL[@]}" \
    --cov=services \
    --cov=tools \
    --cov-report=term \
    --cov-report=xml:coverage-python.xml \
    --cov-fail-under="$COVERAGE_MIN" \
    --junitxml=report-python.xml \
    "${EXCLUDES[@]}" \
    "${TEST_TARGETS[@]}" "$@"
PYTEST_STATUS=$?
set -e

# Make the Cobertura paths relative to the project root for GitLab's diff annotation.
# coverage.py writes each filename relative to the source it came from (services/ or
# tools/, see [tool.coverage.run] in pyproject.toml), so "artist_auto_approve.py" and
# "common/db_init.py" arrive without saying which. This used to be a blanket sed that
# prefixed services/ to everything, which filed every tools/ entry under services/.
# No file path exists under both roots, so the lookup below is unambiguous.
if [ -f coverage-python.xml ]; then
    echo "--- Fixing paths in coverage-python.xml ---"
    python3 - coverage-python.xml <<'PY'
import re
import sys
from pathlib import Path

report = Path(sys.argv[1])
text = report.read_text(encoding='utf-8')


def rooted(match):
    name = match.group(1)
    for root in ('services', 'tools'):
        if (Path(root) / name).exists():
            return f'filename="{root}/{name}"'
    return match.group(0)


text = re.sub(r'filename="([^"]*)"', rooted, text)
text = re.sub(r'<source>.*?</source>', '<source>./</source>', text)
report.write_text(text, encoding='utf-8')
PY
fi

exit "$PYTEST_STATUS"
