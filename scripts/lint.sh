#!/bin/bash
# scripts/lint.sh
# Runs ruff and pylint over the Python sources.
#
# Both are configured in the repository (pyproject.toml, .pylintrc), never on
# the command line, so a laptop and the CI runner report the same findings.
#
# Usage: ./scripts/lint.sh [file_or_dir ...] [pylint-threshold]

# .env values are read the way docker-compose reads them (a `#` inside a
# value is not a comment); see scripts/lib/dotenv.sh and bug report 038.
# shellcheck source=scripts/lib/dotenv.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib/dotenv.sh"
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# shellcheck source=scripts/lib/python-tooling.sh
source "$ROOT_DIR/scripts/lib/python-tooling.sh"

# In CI always inside the tooling container (tooling_container_required),
# elsewhere only when ruff or pylint is missing from this host.
if tooling_container_required || { [ "${PYTHON_TOOLING_CONTAINER:-0}" != "1" ] \
   && { ! have_tool ruff || ! have_tool pylint; }; }; then
    rerun_in_container ./scripts/lint.sh "$@"
fi

# Load .env if it exists to get any environment variables
if [ -f .env ]; then
    dotenv_load .env
fi

TARGET=${1:-services/ tools/ tests/}
# Ratchet, same idea as COVERAGE_MIN in scripts/test/music-management-unit.sh:
# the codebase currently scores well above this. Raise it as the score climbs,
# never lower it to make a red build green.
FAIL_UNDER=${2:-9.87}

# Formatting is NOT checked here. It is its own job (backend:format, running
# ./scripts/format.sh --check), so that a red pipeline says which of the two
# went wrong from the job name alone -- and so that "run the formatter" and
# "fix a lint finding", which are very different amounts of work, are not
# reported as the same failure.
#
# The pre-commit hook still runs both.
echo "--- Running ruff (fast lint) on $TARGET ---"
# shellcheck disable=SC2086
ruff check $TARGET
echo "--- Ruff passed ---"

# One process. Parallel pylint would cut 125 s to 31 s (six jobs, 16-core
# host, same score; issue #262), but it sends its state to the workers with
# dill, and dill fails on the tooling container's Python 3.15
# ("'code' object has no attribute 'co_lnotab'", backend:lint on MR !1449).
# PYLINT_JOBS lets a host on an older Python try it.
PYLINT_JOBS="${PYLINT_JOBS:-1}"
# Docstrings (AGENTS.md rule 5: every function and class says what it is for)
# have no tolerance: one undocumented public function or class outside a test
# file fails the run, whatever the score. .pylintrc enables the two checks, and
# tools/pylint_plugins/muma_test_layout.py turns them off in test files (#42).
DOCSTRING_CHECKS=missing-function-docstring,missing-class-docstring
echo "--- Running pylint on $TARGET (fail-under: $FAIL_UNDER, $PYLINT_JOBS jobs) ---"
# shellcheck disable=SC2086
if ! python3 -m pylint --jobs="$PYLINT_JOBS" $TARGET --fail-under="$FAIL_UNDER" --fail-on="$DOCSTRING_CHECKS"; then
    echo ""
    echo "ERROR: Pylint score too low, or a public function or class outside a test file has no docstring."
    exit 1
fi

echo "--- Pylint passed ---"

exit 0
