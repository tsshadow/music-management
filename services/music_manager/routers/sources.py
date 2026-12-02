"""Beheer > Bronnen: the download sources, their accounts, and "Nu checken".

One response per source page holds everything its table needs: the accounts (active and
paused), the coverage of every form, the channel each account writes into, the last check and
the latest check request. The timing settings and the backoff reset stay on /api/downloaders.
See docs/designs/sources/technical.md.

Account names travel in the body or the query string, never in the path: a YouTube name such
as `channel/UC...` has a slash in it.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from services.downloader.account_schedule import DatabaseCheckStore
from services.downloader.check_requests import DatabaseCheckRequestStore
from services.music_manager import downloader_coverage
from services.music_manager.database import get_db_connection
from services.music_manager.downloader_coverage import ConfiguredAccount, youtube_key
from services.music_manager.rbac import require_admin
from services.music_manager.routers import downloaders
from services.music_manager.routers.users import verify_api_key
from services.music_manager.sources.accounts import YOUTUBE_MODES, Account, AccountNotFound, AccountStore, parse_input
from services.music_manager.sources.registry import SOURCES, SourceDescriptor

router = APIRouter(tags=['sources'])

require_admin_role = require_admin()

# Module level so tests can swap them for in-memory stores.
account_store = AccountStore()
check_request_store = DatabaseCheckRequestStore()
check_store = DatabaseCheckStore()

# The most accounts one add request may carry: a pasted export, not a scraped list.
MAX_ADD = 200


class AddPayload(BaseModel):
    """POST /{source}/accounts: pasted URLs or names, and for YouTube the forms to follow them in."""

    input: str = Field(max_length=20000)
    modes: list[str] = Field(default_factory=lambda: ['audio'])


class UpdatePayload(BaseModel):
    """PATCH /{source}/accounts: pause or resume, and for YouTube the forms and minimum durations."""

    name: str
    active: bool | None = None
    modes: list[str] | None = None
    min_duration: dict[str, int] | None = None


class CheckPayload(BaseModel):
    """POST /{source}/check: the account to check now."""

    name: str


def _descriptor(source: str) -> SourceDescriptor:
    found = SOURCES.get(source)
    if found is None:
        raise HTTPException(status_code=404, detail=f'Unknown source: {source}')
    return found


def _rate_state(source: str) -> dict[str, Any] | None:
    """The backoff of `source`, or None when it cannot be read: context, never a reason to fail."""
    try:
        return downloaders._state_for(source)  # pylint: disable=protected-access
    except Exception:  # noqa: BLE001
        return None


def _open_proposals(source: str) -> int:
    """Link proposals still waiting for a curator, for the channels of `source`."""
    connection = get_db_connection()
    if connection is None:
        return 0
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT COUNT(*) AS n FROM channel_link_proposals p JOIN channels c ON c.id = p.channel_id '
                "WHERE p.status = 'new' AND c.platform = %s",
                (source,),
            )
            row = cursor.fetchone() or {}
            return int(row.get('n') or 0)
    finally:
        connection.close()


def _forms(source: str, account: Account) -> list[ConfiguredAccount]:
    """The schedule rows behind one account: one per YouTube form, one otherwise."""
    if source == 'youtube':
        return [
            ConfiguredAccount(account.name, youtube_key(account.name, mode), mode) for mode in sorted(account.modes)
        ]
    archive = str(account.soundcloud_id) if account.soundcloud_id is not None else None
    return [ConfiguredAccount(account.name, account.name, archive_key=archive)]


def _latest(values: list[str | None]) -> str | None:
    present = [value for value in values if value]
    return max(present) if present else None


def _sum(forms: list[dict[str, Any]], key: str) -> int | None:
    counted = [form[key] for form in forms if form[key] is not None]
    return sum(int(value) for value in counted) if counted else None


def account_row(descriptor: SourceDescriptor, account: Account, forms: list[dict[str, Any]], request) -> dict[str, Any]:
    """One row of the source table: the account, its forms, and the sums over them."""
    listed = _sum(forms, 'listed')
    held = _sum(forms, 'held')
    excluded = _sum(forms, 'excluded')
    remaining = _sum(forms, 'remaining')
    coverage = None
    if listed:
        coverage = min(1.0, ((held or 0) + (excluded or 0)) / listed)
    return {
        **account.as_dict(),
        'url': descriptor.url_for(account.name),
        'forms': forms,
        'listed': listed,
        'held': held,
        'excluded': excluded,
        'remaining': remaining,
        'coverage': coverage,
        'counted': any(form['listed'] is not None for form in forms),
        'last_checked_at': _latest([form['last_checked_at'] for form in forms]),
        'last_download_at': _latest([form['last_download_at'] for form in forms]),
        'last_deep_sweep_at': _latest([form['last_deep_sweep_at'] for form in forms]),
        'channel': next((form['channel'] for form in forms if form['channel']), None),
        'check': request.as_dict() if request else None,
    }


def source_detail(source: str) -> dict[str, Any]:
    """The whole source page: descriptor, backoff, totals and every account row."""
    descriptor = _descriptor(source)
    try:
        accounts = account_store.accounts(source)
        checks = check_store.load(source)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Could not read the accounts: {exc}') from exc

    last_downloads: dict[str, datetime] = {}
    channels: dict[str, Any] = {}
    week = month = 0
    write_offs: dict[str, int] = {}
    if descriptor.coverage:
        queries = downloaders.coverage_queries
        try:
            last_downloads, samples = queries.archive_summary(source)
            week, month = queries.recent_downloads(source)
            write_offs = queries.write_offs(source)
        except Exception as exc:  # noqa: BLE001 - the accounts still show without the archive
            logging.getLogger('music-manager.sources').warning('Coverage of %s unavailable: %s', source, exc)
            samples = {}
        try:
            known = queries.channels(source)
            channels = {key: downloader_coverage.channel_for(path, known) for key, path in samples.items()}
        except Exception:  # noqa: BLE001 - context, never a reason to fail the page
            channels = {}
    try:
        requests = check_request_store.latest(source)
    except Exception:  # noqa: BLE001 - a missing request table must not take the page down
        requests = {}

    rows = []
    active_forms = []
    for account in accounts:
        forms = []
        for configured in _forms(source, account):
            form = downloader_coverage.account_row(
                configured,
                checks.get(configured.key),
                last_downloads.get(configured.archive),
                channels.get(configured.archive),
            )
            form['mode'] = configured.download_type
            forms.append(form)
            if account.active:
                active_forms.append(form)
        rows.append(account_row(descriptor, account, forms, requests.get(account.name)))

    totals: dict[str, Any] = {
        **downloader_coverage.totals(active_forms),
        'accounts': len(accounts),
        'paused': sum(1 for account in accounts if not account.active),
        'downloads_7d': int(week or 0),
        'downloads_30d': int(month or 0),
        'write_offs': downloader_coverage.write_off_rows(write_offs),
    }
    return {
        'source': descriptor.as_dict(),
        'rate_state': _rate_state(source),
        'totals': totals,
        'accounts': rows,
    }


@router.get('')
def list_sources(_auth: dict = Depends(verify_api_key)):
    """Every source with the numbers its overview card shows."""
    cards = []
    for key, descriptor in SOURCES.items():
        card: dict[str, Any] = {**descriptor.as_dict(), 'rate_state': _rate_state(key)}
        try:
            detail = source_detail(key)
            card['totals'] = {k: v for k, v in detail['totals'].items() if k != 'write_offs'}
            card['error'] = None
        except HTTPException as exc:
            card['totals'] = None
            card['error'] = exc.detail
        try:
            card['open_proposals'] = _open_proposals(key) if descriptor.links else 0
        except Exception:  # noqa: BLE001 - a card without the count is still a card
            card['open_proposals'] = None
        cards.append(card)
    return {'sources': cards}


@router.get('/{source}')
def get_source(source: str, _auth: dict = Depends(verify_api_key)):
    """The source page: descriptor, backoff, totals and every account with its coverage."""
    return source_detail(source)


def _modes(source: str, modes: list[str] | None) -> list[str] | None:
    """Validated YouTube forms; None for a source without forms."""
    if source != 'youtube' or modes is None:
        return None
    unknown = [mode for mode in modes if mode not in YOUTUBE_MODES]
    if unknown:
        raise HTTPException(status_code=400, detail=f'Unknown mode: {", ".join(unknown)}')
    if not modes:
        raise HTTPException(status_code=400, detail='A channel needs audio, video or both; delete it instead')
    return sorted(set(modes))


@router.post('/{source}/accounts')
def add_accounts(source: str, payload: AddPayload, _auth: dict = Depends(require_admin_role)):
    """Follow every URL or name in the pasted text. Says per line what happened."""
    _descriptor(source)
    names, invalid = parse_input(source, payload.input)
    if len(names) > MAX_ADD:
        raise HTTPException(status_code=400, detail=f'At most {MAX_ADD} accounts per request')
    modes = tuple(_modes(source, payload.modes) or ('audio',))
    if not names:
        return {'added': [], 'known': [], 'invalid': invalid}
    try:
        added, known = account_store.add(source, names, modes)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Could not store the accounts: {exc}') from exc
    return {'added': added, 'known': known, 'invalid': invalid}


@router.patch('/{source}/accounts')
def update_account(source: str, payload: UpdatePayload, _auth: dict = Depends(require_admin_role)):
    """Pause or resume an account; for YouTube also its forms and their minimum durations."""
    _descriptor(source)
    modes = _modes(source, payload.modes)
    durations = None
    if payload.min_duration is not None:
        if source != 'youtube':
            raise HTTPException(status_code=400, detail='Only YouTube channels have a minimum duration')
        durations = {}
        for mode, seconds in payload.min_duration.items():
            if mode not in YOUTUBE_MODES or not 0 <= int(seconds) <= 86400:
                raise HTTPException(status_code=400, detail=f'Invalid minimum duration for {mode}')
            durations[mode] = int(seconds)
    try:
        account = account_store.update(source, payload.name, payload.active, modes, durations)
    except AccountNotFound as exc:
        raise HTTPException(status_code=404, detail=f'Not followed: {payload.name}') from exc
    return account.as_dict()


@router.delete('/{source}/accounts')
def delete_account(source: str, name: str, _auth: dict = Depends(require_admin_role)):
    """Stop following an account, in every form. Its schedule, archive and coverage history stay."""
    _descriptor(source)
    if not account_store.delete(source, name):
        raise HTTPException(status_code=404, detail=f'Not followed: {name}')
    return {'status': 'ok'}


@router.post('/{source}/check')
def check_now(source: str, payload: CheckPayload, auth: dict = Depends(require_admin_role)):
    """Ask the worker of `source` to check one account now, outside its schedule.

    Refused with 409 while the source is parked: a check then is exactly the request that
    turns a 429 into a ban. A second click while one is open returns the open request.
    """
    _descriptor(source)
    if payload.name not in {account.name for account in account_store.accounts(source)}:
        raise HTTPException(status_code=404, detail=f'Not followed: {payload.name}')
    state = _rate_state(source)
    if state and int(state.get('cooldown_remaining') or 0) > 0:
        raise HTTPException(
            status_code=409,
            detail={
                'reason': 'parked',
                'cooldown_remaining': state['cooldown_remaining'],
                'cooldown_until': state.get('cooldown_until'),
            },
        )
    requested_by = auth.get('username') or auth.get('type')
    try:
        request = check_request_store.enqueue(source, payload.name, str(requested_by) if requested_by else None)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Could not queue the check: {exc}') from exc
    return request.as_dict()
