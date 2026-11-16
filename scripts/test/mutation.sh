#!/bin/bash
# scripts/test/mutation.sh
# Mutation testing with mutmut: changes the code one small edit at a time and
# checks that a test notices. Run weekly by the CI job backend:mutation (issue #261).
#
# What is mutated, which tests run and what is left out is in [tool.mutmut] in
# pyproject.toml. The report goes to mutation-report/ (report.md, survivors.txt,
# summary.json; see scripts/ci/mutation_report.py).
#
# Report only. Survivors never fail this script. It fails when mutmut itself
# fails, for example when a test fails before any mutation ("failed to collect
# stats"): a run like that has no score to report.
#
# Usage: ./scripts/test/mutation.sh
#   MUTATION_MAX_CHILDREN  parallel mutants (default 6; the runner keeps the rest)
#
# Look at one survivor afterwards with `python3 -m mutmut show <name>`.

set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

# Same interpreter and dependencies as backend:unit, plus mutmut.
# shellcheck source=scripts/lib/python-tooling.sh
source "$ROOT_DIR/scripts/lib/python-tooling.sh"
if tooling_container_required; then
    TOOLING_REQUIREMENTS="requirements.txt requirements-mutation.txt"
    tooling_use_ci_image
    TOOLING_ENV_VARS=(MUTATION_MAX_CHILDREN)
    rerun_in_container ./scripts/test/mutation.sh "$@"
fi

MAX_CHILDREN="${MUTATION_MAX_CHILDREN:-6}"
REPORT_DIR="$ROOT_DIR/mutation-report"
export PYTHONPATH="$ROOT_DIR:$ROOT_DIR/services:$PYTHONPATH"

# mutmut keeps its results in mutants/ and skips mutants it already tested.
# Every run starts clean, so a score is always about this commit.
rm -rf mutants "$REPORT_DIR"
mkdir -p "$REPORT_DIR"

echo "--- Running mutmut ($MAX_CHILDREN parallel mutants) ---"
set +e
# mutmut redraws a progress line with carriage returns; the log keeps one line
# per redraw, so only its last lines go to the job log.
python3 -m mutmut run --max-children "$MAX_CHILDREN" > "$REPORT_DIR/run.log" 2>&1
RUN_STATUS=$?
set -e
tr '\r' '\n' < "$REPORT_DIR/run.log" | grep -v '^\s*$' | tail -n 20

if [ "$RUN_STATUS" -ne 0 ]; then
    echo "ERROR: mutmut exited with $RUN_STATUS; no score for this run. The full log is in mutation-report/run.log."
    exit "$RUN_STATUS"
fi

echo "--- Mutation score per module ---"
python3 -m mutmut results --all true 2>/dev/null | python3 scripts/ci/mutation_report.py "$REPORT_DIR"
