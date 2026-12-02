"""The Jam group of the config store, read on every request so a change applies at once."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from services.common.config_store import ConfigStore


@dataclass(frozen=True)
class JamSettings:
    """The six limits of docs/designs/jam/technical.md, Settings."""

    guest_queue_limit: int = 5
    refuse_duplicates: bool = True
    guest_playback_default: bool = True
    max_guests: int = 20
    max_hours: int = 8
    host_timeout_minutes: int = 5


def _int(value: Any, default: int, minimum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return number if number >= minimum else default


def _bool(value: Any, default: bool) -> bool:
    return value if isinstance(value, bool) else default


def current(store: Any = None) -> JamSettings:
    """The settings now; a missing or broken value falls back to its default."""
    base = JamSettings()
    try:
        source = store if store is not None else ConfigStore()
        values = {key: source.get(key) for key in (
            'jam_guest_queue_limit', 'jam_refuse_duplicates', 'jam_guest_playback_default',
            'jam_max_guests', 'jam_max_hours', 'jam_host_timeout_minutes',
        )}  # fmt: skip
    except Exception:  # pylint: disable=broad-except  # a jam must work without the store
        return base
    return JamSettings(
        guest_queue_limit=_int(values['jam_guest_queue_limit'], base.guest_queue_limit, 0),
        refuse_duplicates=_bool(values['jam_refuse_duplicates'], base.refuse_duplicates),
        guest_playback_default=_bool(values['jam_guest_playback_default'], base.guest_playback_default),
        max_guests=_int(values['jam_max_guests'], base.max_guests, 1),
        max_hours=_int(values['jam_max_hours'], base.max_hours, 1),
        host_timeout_minutes=_int(values['jam_host_timeout_minutes'], base.host_timeout_minutes, 1),
    )
