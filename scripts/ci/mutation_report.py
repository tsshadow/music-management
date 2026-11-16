#!/usr/bin/env python3
"""Turn the output of ``mutmut results --all true`` into the mutation job's report.

Reads the mutmut output on stdin and writes three files into the directory
given as the only argument:

- ``report.md``: one row per module with its mutant counts and two scores, and
  a total row. Printed to the job log as well.
- ``survivors.txt``: the name of every mutant no test noticed, one per line,
  for ``mutmut show <name>``.
- ``summary.json``: the same counts as data, for a later ratchet (issue #261).

Two scores, because they answer different questions. "Killed of all" counts a
mutant in code without any test as a miss. "Killed of tested" leaves those out
and says how good the tests are where tests exist.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

# A mutmut result line: "    services.common.x.x_func__mutmut_3: survived".
# Function mutants are "<module>.x_<name>__mutmut_<n>"; method mutants are
# "<module>.xǁ<Class>ǁ<method>__mutmut_<n>". Neither name part holds a dot, so
# the module is everything before the last dot.
RESULT_LINE = re.compile(r'^\s*(?P<mutant>[\w.ǁ]+__mutmut_\d+):\s*(?P<status>[\w ]+?)\s*$')

STATUSES = ('killed', 'survived', 'no tests', 'timeout', 'suspicious', 'skipped')


def parse(lines):
    """Return ``{module: {status: count}}`` and the sorted list of survivors."""
    counts = defaultdict(lambda: dict.fromkeys(STATUSES, 0))
    survivors = []
    for line in lines:
        match = RESULT_LINE.match(line)
        if not match:
            continue
        mutant, status = match['mutant'], match['status']
        module = mutant.rsplit('.', 1)[0]
        counts[module].setdefault(status, 0)
        counts[module][status] += 1
        if status == 'survived':
            survivors.append(mutant)
    return dict(counts), sorted(survivors)


def scores(row):
    """Return the total, "killed of all" and "killed of tested" for one row.

    A timeout counts as killed: the change made a test hang, so a test noticed.
    """
    total = sum(row.values())
    killed = row.get('killed', 0) + row.get('timeout', 0)
    tested = total - row.get('no tests', 0)
    of_all = 100.0 * killed / total if total else 0.0
    of_tested = 100.0 * killed / tested if tested else 0.0
    return total, of_all, of_tested


def render(counts):
    """Return the Markdown table for ``counts``, modules first, then the total."""
    lines = [
        '| Module | Mutants | Killed | Survived | No tests | Timeout | Killed of all | Killed of tested |',
        '|---|---|---|---|---|---|---|---|',
    ]
    total_row = dict.fromkeys(STATUSES, 0)
    for module in sorted(counts):
        row = counts[module]
        for status, n in row.items():
            total_row[status] = total_row.get(status, 0) + n
        lines.append(_row(module, row))
    lines.append(_row('**Total**', total_row))
    return '\n'.join(lines) + '\n'


def _row(name, row):
    total, of_all, of_tested = scores(row)
    return (
        f'| {name} | {total} | {row.get("killed", 0)} | {row.get("survived", 0)} | '
        f'{row.get("no tests", 0)} | {row.get("timeout", 0)} | {of_all:.1f}% | {of_tested:.1f}% |'
    )


def summary(counts):
    """Return the data written to ``summary.json``."""
    total_row = dict.fromkeys(STATUSES, 0)
    modules = {}
    for module, row in sorted(counts.items()):
        for status, n in row.items():
            total_row[status] = total_row.get(status, 0) + n
        total, of_all, of_tested = scores(row)
        modules[module] = {
            **row,
            'total': total,
            'killed_of_all': round(of_all, 2),
            'killed_of_tested': round(of_tested, 2),
        }
    total, of_all, of_tested = scores(total_row)
    return {
        'total': {
            **total_row,
            'total': total,
            'killed_of_all': round(of_all, 2),
            'killed_of_tested': round(of_tested, 2),
        },
        'modules': modules,
    }


def main(argv):
    """Read mutmut results on stdin and write the report into ``argv[1]``."""
    if len(argv) != 2:
        print('usage: mutation_report.py <output dir> < mutmut-results.txt', file=sys.stderr)
        return 2
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    counts, survivors = parse(sys.stdin)
    if not counts:
        print('No mutmut results on stdin; did the run produce any mutants?', file=sys.stderr)
        return 1
    table = render(counts)
    (out / 'report.md').write_text(table, encoding='utf-8')
    (out / 'survivors.txt').write_text(''.join(f'{s}\n' for s in survivors), encoding='utf-8')
    (out / 'summary.json').write_text(json.dumps(summary(counts), indent=2) + '\n', encoding='utf-8')
    print(table)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
