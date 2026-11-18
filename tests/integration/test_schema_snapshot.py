"""A fresh database from the init has the shape production has.

tests/integration/schema/production.tsv is production's schema as
`python -m services.common.schema_reconcile --snapshot` prints it, read on production
(docs/designs/declarative-schema/technical.md). A fresh database built by the init is read
the same way and the two are compared line by line: tables, columns with type, default and
collation, indexes, foreign keys, checks and views.

A change to a declaration in services/common/schema_tables.py that production does not have
yet fails here until the snapshot is refreshed after the deploy that brings it, or the line
is in the lists below with its reason.
"""

from pathlib import Path

import pytest

from services.common import schema_reconcile

pytestmark = pytest.mark.integration

SNAPSHOT = Path(__file__).parent / 'schema' / 'production.tsv'

# Tables production has and the code no longer declares, each with its reason. A script in
# tools/ with a dry run and a backup drops them (such as tools/schema_cleanup_2026_11.py).
DROPPED_TABLES = {
    'schema_migrations': 'the ledger of the migration files, kept on production as a record',
}

# Columns production has and the code no longer declares, for the same reason.
DROPPED_COLUMNS: dict[tuple[str, str], str] = {}

# Other lines production has and a fresh database does not, each with its reason.
ONLY_ON_PRODUCTION: dict[str, str] = {}

# Lines a fresh database has and production does not, each with its reason: a declaration the
# next deploy's reconcile adds, or one a script in tools/ adds.
_NEW_STATIONS_TABLE = 'radio_stations is new (issue #213): the reconcile adds it at the next release'
_NEW_GETSONGBPM = 'the GetSongBPM prior is new (issue #152): the reconcile adds it at the next release'
_NEW_WRAPPED = (
    'the Wrapped snapshots and arrival dates are new (issue #60): the reconcile adds them at the next release'
)
_NEW_USER_MIXES = 'custom daily mixes are new (issue #273): the reconcile adds them at the next release'
ONLY_ON_FRESH: dict[str, str] = {
    "C\tfeeds_user_mixes\tcreated_at\ttimestamp\tYES\tcurrent_timestamp()\t\t<none>": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tid\tint(10) unsigned\tNO\t<none>\tauto_increment\t<none>": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tkind\tenum('band','artist','label','old-hits')\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tname\tvarchar(60)\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tparams\ttext\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tposition\tsmallint(5) unsigned\tNO\t<none>\t\t<none>": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tslug\tvarchar(64)\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tupdated_at\ttimestamp\tYES\tcurrent_timestamp()\ton update current_timestamp()\t<none>": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes\tusername\tvarchar(255)\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes_seeded\tseeded_at\ttimestamp\tYES\tcurrent_timestamp()\t\t<none>": _NEW_USER_MIXES,
    "C\tfeeds_user_mixes_seeded\tusername\tvarchar(255)\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_USER_MIXES,
    "I\tfeeds_user_mixes\tPRIMARY\t1\tid\tBTREE": _NEW_USER_MIXES,
    "I\tfeeds_user_mixes\tidx_user_position\t0\tusername,position\tBTREE": _NEW_USER_MIXES,
    "I\tfeeds_user_mixes\tuq_user_slug\t1\tusername,slug\tBTREE": _NEW_USER_MIXES,
    "I\tfeeds_user_mixes_seeded\tPRIMARY\t1\tusername\tBTREE": _NEW_USER_MIXES,
    "T\tfeeds_user_mixes\tInnoDB\tutf8mb4_general_ci": _NEW_USER_MIXES,
    "T\tfeeds_user_mixes_seeded\tInnoDB\tutf8mb4_general_ci": _NEW_USER_MIXES,
    'C\tlibrary_tracks\tarrived_at\tdatetime\tYES\tNULL\t\t<none>': _NEW_WRAPPED,
    'C\tlibrary_tracks\tarrived_source\tvarchar(16)\tYES\tNULL\t\tutf8mb4_general_ci': _NEW_WRAPPED,
    'I\tlibrary_tracks\tidx_tracks_arrived_at\t0\tarrived_at\tBTREE': _NEW_WRAPPED,
    'C\twrapped_snapshots\tclosed\ttinyint(1)\tNO\t0\t\t<none>': _NEW_WRAPPED,
    'C\twrapped_snapshots\tdata_until\tdatetime\tNO\t<none>\t\t<none>': _NEW_WRAPPED,
    'C\twrapped_snapshots\tformat\tsmallint(6)\tNO\t<none>\t\t<none>': _NEW_WRAPPED,
    'C\twrapped_snapshots\tgenerated_at\tdatetime\tNO\t<none>\t\t<none>': _NEW_WRAPPED,
    'C\twrapped_snapshots\tpayload\tlongtext\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_WRAPPED,
    'C\twrapped_snapshots\tperiod_key\tvarchar(32)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_WRAPPED,
    "C\twrapped_snapshots\tscope\tenum('user','library')\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_WRAPPED,
    'C\twrapped_snapshots\ttz\tvarchar(64)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_WRAPPED,
    'C\twrapped_snapshots\tusername\tvarchar(255)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_WRAPPED,
    'I\twrapped_snapshots\tPRIMARY\t1\tscope,username,period_key,tz\tBTREE': _NEW_WRAPPED,
    'I\twrapped_snapshots\tidx_wrapped_generated\t0\tgenerated_at\tBTREE': _NEW_WRAPPED,
    'T\twrapped_snapshots\tInnoDB\tutf8mb4_general_ci': _NEW_WRAPPED,
    'C\tgetsongbpm_lookups\tartist\tvarchar(255)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_GETSONGBPM,
    'C\tgetsongbpm_lookups\tbpm\tdecimal(5,2)\tYES\tNULL\t\t<none>': _NEW_GETSONGBPM,
    'C\tgetsongbpm_lookups\tfetched_at\tdatetime\tNO\t<none>\t\t<none>': _NEW_GETSONGBPM,
    'C\tgetsongbpm_lookups\tlookup_key\tchar(64)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_GETSONGBPM,
    'C\tgetsongbpm_lookups\tsong_id\tvarchar(64)\tYES\tNULL\t\tutf8mb4_general_ci': _NEW_GETSONGBPM,
    'C\tgetsongbpm_lookups\tsong_url\tvarchar(512)\tYES\tNULL\t\tutf8mb4_general_ci': _NEW_GETSONGBPM,
    "C\tgetsongbpm_lookups\tstatus\tenum('ok','not_found')\tNO\t<none>\t\tutf8mb4_general_ci": _NEW_GETSONGBPM,
    'C\tgetsongbpm_lookups\ttitle\tvarchar(255)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_GETSONGBPM,
    'I\tgetsongbpm_lookups\tPRIMARY\t1\tlookup_key\tBTREE': _NEW_GETSONGBPM,
    'T\tgetsongbpm_lookups\tInnoDB\tutf8mb4_general_ci': _NEW_GETSONGBPM,
    'C\tlibrary_track_bpm\texternal_bpm\tdecimal(5,2)\tYES\tNULL\t\t<none>': _NEW_GETSONGBPM,
    'C\tradio_stations\tcreated_at\ttimestamp\tNO\tcurrent_timestamp()\t\t<none>': _NEW_STATIONS_TABLE,
    'C\tradio_stations\tenabled\ttinyint(1)\tNO\t1\t\t<none>': _NEW_STATIONS_TABLE,
    'C\tradio_stations\tid\tint(11)\tNO\t<none>\tauto_increment\t<none>': _NEW_STATIONS_TABLE,
    'C\tradio_stations\tname\tvarchar(128)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_STATIONS_TABLE,
    'C\tradio_stations\tslug\tvarchar(64)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_STATIONS_TABLE,
    'C\tradio_stations\tsort_order\tint(11)\tNO\t0\t\t<none>': _NEW_STATIONS_TABLE,
    'C\tradio_stations\tstream_url\tvarchar(1024)\tNO\t<none>\t\tutf8mb4_general_ci': _NEW_STATIONS_TABLE,
    'I\tradio_stations\tPRIMARY\t1\tid\tBTREE': _NEW_STATIONS_TABLE,
    'I\tradio_stations\tslug\t1\tslug\tBTREE': _NEW_STATIONS_TABLE,
    'T\tradio_stations\tInnoDB\tutf8mb4_general_ci': _NEW_STATIONS_TABLE,
}


def _production_lines() -> set[str]:
    return {line for line in SNAPSHOT.read_text(encoding='utf-8').splitlines() if line}


def _dropped(line: str) -> bool:
    """True for a line of a table or column the cleanup script drops."""
    kind, table, *rest = line.split('\t')
    return table in DROPPED_TABLES or (kind == 'C' and (table, rest[0]) in DROPPED_COLUMNS)


def test_a_fresh_database_equals_the_production_snapshot(fresh_schema):
    """Every difference is either listed above with its reason, or a fault."""
    fresh = set(schema_reconcile.snapshot_lines(fresh_schema))
    production = _production_lines()
    only_production = sorted(
        line for line in production - fresh if line not in ONLY_ON_PRODUCTION and not _dropped(line)
    )
    only_fresh = sorted(fresh - production - set(ONLY_ON_FRESH))
    assert not only_production and not only_fresh, (
        'schema differs from tests/integration/schema/production.tsv\n'
        + ''.join(f'  only on production: {line}\n' for line in only_production)
        + ''.join(f'  only in a fresh database: {line}\n' for line in only_fresh)
    )


def test_every_listed_difference_still_exists(fresh_schema):
    """A listed item that no longer differs is stale: remove it, so the lists stay a list of work."""
    fresh = set(schema_reconcile.snapshot_lines(fresh_schema))
    production = _production_lines()
    differing = production - fresh
    stale = sorted(set(ONLY_ON_PRODUCTION) - differing) + sorted(set(ONLY_ON_FRESH) - (fresh - production))
    stale += sorted(t for t in DROPPED_TABLES if not any(line.split('\t')[1] == t for line in differing))
    stale += sorted(
        f'{t}.{c}' for t, c in DROPPED_COLUMNS if not any(line.startswith(f'C\t{t}\t{c}\t') for line in differing)
    )
    assert stale == []
