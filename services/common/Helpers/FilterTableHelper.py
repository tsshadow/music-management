import logging
import time
from contextlib import closing
from threading import RLock

from services.common.Helpers.DatabaseConnector import DatabaseConnector

#: How many hops a redirect chain is followed before it counts as broken. Far more
#: than any real chain (one or two hops); it only has to stop a malformed table.
MAX_CHAIN_DEPTH = 32


def resolve_redirect_chains(
    corrections: dict[str, str],
) -> tuple[dict[str, str], dict[str, list[str]], list[list[str]]]:
    """Follow every correction to the end of its chain, and settle a loop on one name.

    `corrections` maps a name to the spelling it is rewritten to. When that spelling is
    itself rewritten (`Y -> X`, `X -> Z`), a one-hop lookup writes `X` -- a name that
    was rejected -- and only a second tagger pass gets to `Z`. Names are compared
    case-insensitively, the way `FilterTableHelper` matches, and a correction that only
    changes the casing of its own key (`angerfist -> Angerfist`) ends a chain rather
    than looping.

    A loop (`Sinner -> The Sinner`, `The Sinner -> Sinner`) has no end. Answering one hop
    for it, as this once did, made every retag flip the file to the other name (issue
    #237). Every name in a loop, and every name whose chain runs into one, now resolves to
    the loop's anchor: its alphabetically first member, case-insensitively. The anchor
    resolves to itself, so the tagger keeps it and stops there. Which name is right is a
    curator's decision; `GET /api/rules/artists/redirects/issues` lists the loop.

    Returns three things:

    * `resolved` -- every key mapped to its final target, or to its loop's anchor. A key
      whose chain runs past `MAX_CHAIN_DEPTH` keeps its own one-hop correction.
    * `paths` -- every key whose chain is longer than one hop and ends outside a loop, as
      `[key, hop, ..., end]`.
    * `cycles` -- each loop once, as its member names starting at the anchor, so a
      report is the same on every call.

    @param corrections: `{name: corrected_name}`; names without a correction must not be in it.
    """
    by_lower = {name.lower(): (name, target) for name, target in corrections.items()}
    resolved: dict[str, str] = {}
    paths: dict[str, list[str]] = {}
    cycles: dict[tuple[str, ...], list[str]] = {}
    for name, first_target in corrections.items():
        path, target, loop = _walk_chain(name, first_target, by_lower)
        if loop is not None:
            cycles.setdefault(tuple(sorted(member.lower() for member in loop)), loop)
            resolved[name] = loop[0]
        elif target is None:
            resolved[name] = first_target
        else:
            resolved[name] = target
            if len(path) > 1:
                paths[name] = path + [target]
    return resolved, paths, sorted(cycles.values(), key=lambda members: [m.lower() for m in members])


def _walk_chain(
    name: str, target: str, by_lower: dict[str, tuple[str, str]]
) -> tuple[list[str], str | None, list[str] | None]:
    """Follow one name's corrections; see `resolve_redirect_chains`.

    Returns `(path, end, loop)`: the names walked, the final target, and `None` -- or,
    for a loop, its members starting at the anchor. `end` is `None` when the chain runs
    past `MAX_CHAIN_DEPTH`.
    """
    path = [name]
    while True:
        target_key = target.lower()
        if target_key == path[-1].lower():
            return path, target, None  # a casing fix of the name itself: the end of the chain
        entry = by_lower.get(target_key)
        if entry is None:
            return path, target, None
        lowered = [hop.lower() for hop in path]
        if target_key in lowered:
            members = path[lowered.index(target_key) :]
            keys = [member.lower() for member in members]
            start = keys.index(min(keys))
            return path, None, members[start:] + members[:start]
        if len(path) > MAX_CHAIN_DEPTH:
            return path, None, None
        path.append(entry[0])
        target = entry[1]


class FilterTableHelper:
    """Looks a value up in a rules table, case-insensitively.

    The values arrive from outside (SoundCloud genres, uploader tags), so the
    casing is whatever someone typed. Matching on the stored spelling alone
    would reject `Uptempo` while accepting `uptempo`, so every lookup here
    normalises to lowercase and answers with the *stored* spelling -- or with
    the correction, when the table defines one. That keeps one genre from
    entering the library under three different casings.

    The preloaded lookups compare in Python, so they are exact beyond the casing:
    `MadZON 🥵` and `MadZON 🦘` are two names here, where MariaDB's
    utf8mb4_general_ci collation calls them equal (issue #237). The uncached path
    compares in SQL and has that collation's blind spot.

    With `follow_chains`, a correction whose target is itself corrected is followed
    to the end (`resolve_redirect_chains`), so the answer is never a name the table
    rewrites again, and a loop settles on one name. Only the preloaded path does
    this; the uncached one answers one hop, as it always did.

    The cache is replaced, never mutated, and only by a read that succeeded: a
    failed read keeps the previous snapshot. It is re-read once it is older than
    `STALE_AFTER_SECONDS`. Without that, a process whose start-up read failed --
    the downloader, restarted while MariaDB was down on 2026-10-29 -- tagged with
    an empty rejection list until its next restart (issue #237).
    """

    #: How long a cached table is trusted before the next read re-reads it. The same
    #: window as TableHelper: the downloader and importer containers learn of a new
    #: decision only through this, and the rules tables are a few thousand rows.
    STALE_AFTER_SECONDS = 60

    def __init__(
        self,
        table_name: str,
        column_name: str,
        corrected_column_name: str,
        preload: bool = True,
        follow_chains: bool = False,
    ):
        self.table_name = table_name
        self.column_name = column_name
        self.corrected_column_name = corrected_column_name
        self.follow_chains = follow_chains
        self.db_connector = DatabaseConnector()
        self.cache_enabled = preload
        self._lock = RLock()
        self._loaded_at = float('-inf')
        self._exists_cache: set[str] = set()
        self._canonical_map: dict[str, str] = {}
        self._corrected_map: dict[str, str] = {}
        if preload:
            self._preload()

    def _preload(self):
        """Read the table and publish it as one snapshot; keep the old one on failure."""
        query = f'SELECT {self.column_name}, {self.corrected_column_name} FROM {self.table_name}'
        with self._lock:
            # Stamped before the query, as TableHelper does: a database that is down must
            # not turn every lookup into a reconnect attempt.
            self._loaded_at = time.monotonic()
            try:
                with closing(self.db_connector.connect()) as connection, connection.cursor() as cursor:
                    cursor.execute(query)
                    rows = cursor.fetchall()
            except Exception as e:
                logging.error(f'[{self.table_name}] Error preloading table: {e}')
                return
            exists: set[str] = set()
            canonical: dict[str, str] = {}
            # Keyed by the stored spelling, so a loop settles on a name as it is written.
            corrections: dict[str, str] = {}
            for row in rows:
                name = str(row[0]).strip()
                corrected = str(row[1]).strip() if row[1] else ''
                exists.add(name)
                canonical[name.lower()] = name
                if corrected:
                    corrections[name] = corrected
            if self.follow_chains:
                corrections, _paths, cycles = resolve_redirect_chains(corrections)
                if cycles:
                    # INFO, not WARNING: every process that preloads this table would push
                    # the same line. The consistency endpoint is where a cycle is found.
                    logging.info(f'[{self.table_name}] Redirect cycles settled on their first name: {cycles}')
            corrected_map = {name.lower(): target for name, target in corrections.items()}
            self._exists_cache = exists
            self._canonical_map = canonical
            self._corrected_map = corrected_map

    def _refresh_if_stale(self):
        if time.monotonic() - self._loaded_at >= self.STALE_AFTER_SECONDS:
            self._preload()

    def reload(self):
        """Re-read the table. See LookupTableHelper.reload for why."""
        if not self.cache_enabled:
            return
        self._preload()

    def exists(self, key: str) -> bool:
        """Whether `key` is in the table, compared case-insensitively."""
        key = key.strip()
        if self.cache_enabled:
            with self._lock:
                self._refresh_if_stale()
                return key.lower() in self._canonical_map
        query = f'SELECT 1 FROM {self.table_name} WHERE LOWER({self.column_name}) = LOWER(%s) LIMIT 1'
        connection = self.db_connector.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, (key,))
                return cursor.fetchone() is not None
        except Exception as e:
            logging.error(f"[{self.table_name}] Error checking existence for key '{key}': {e}")
            return False
        finally:
            connection.close()

    def get_corrected(self, key: str) -> str:
        """The corrected value stored for `key`, or '' when there is none."""
        key = key.strip()
        if self.cache_enabled:
            with self._lock:
                self._refresh_if_stale()
                return str(self._corrected_map.get(key.lower(), ''))
        query = f'SELECT {self.corrected_column_name} FROM {self.table_name} WHERE LOWER({self.column_name}) = LOWER(%s) LIMIT 1'
        connection = self.db_connector.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, (key,))
                result = cursor.fetchone()
                return result[0].strip() if result and result[0] else ''
        except Exception as e:
            logging.error(f"[{self.table_name}] Error fetching corrected value for '{key}': {e}")
            return ''
        finally:
            connection.close()

    def get_corrected_or_exists(self, key: str) -> str | bool:
        """The correction for `key`, else its stored spelling, else False."""
        key = key.strip()
        normalized = key.lower()
        if self.cache_enabled:
            with self._lock:
                self._refresh_if_stale()
                if normalized in self._corrected_map:
                    return str(self._corrected_map[normalized])
                if normalized in self._canonical_map:
                    return str(self._canonical_map[normalized])
                return False
        query = (
            f'SELECT {self.column_name}, {self.corrected_column_name} FROM {self.table_name} '
            f'WHERE LOWER({self.column_name}) = LOWER(%s) LIMIT 1'
        )
        connection = self.db_connector.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, (key,))
                result = cursor.fetchone()
                if result:
                    stored, corrected = result[0], result[1]
                    return corrected.strip() if corrected else str(stored).strip()
                return False
        except Exception as e:
            logging.error(f"[{self.table_name}] Error fetching corrected/existing for '{key}': {e}")
            return False
        finally:
            connection.close()

    def add(self, key: str, corrected: str | None = None) -> bool:
        """Insert `key`, with its correction when one is given; True when the write succeeded."""
        key = key.strip()
        values = [key]
        columns = [self.column_name]
        if self.corrected_column_name and corrected is not None:
            corrected = corrected.strip()
            columns.append(self.corrected_column_name)
            values.append(corrected)
        placeholders = ', '.join(['%s'] * len(columns))
        column_names = ', '.join(columns)
        query = f'INSERT INTO {self.table_name} ({column_names}) VALUES ({placeholders})'
        connection = self.db_connector.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, values)
                connection.commit()
                return True
        except Exception as e:
            logging.error(f"[{self.table_name}] Error inserting key '{key}': {e}")
            connection.rollback()
            return False
        finally:
            connection.close()

    def get_all(self) -> list[str]:
        """
        Returns all raw (unprocessed) values from the main column.

        Returns:
            list[str]: Sorted list of distinct values.
        """
        query = f'SELECT DISTINCT {self.column_name} FROM {self.table_name}'
        connection = self.db_connector.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(query)
                result = cursor.fetchall()
                return sorted([str(row[0]).strip() for row in result if row and row[0]])
        except Exception as e:
            logging.error(f'[{self.table_name}] Error fetching all values: {e}')
            return []
        finally:
            connection.close()
