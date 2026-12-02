"""Steps for features/jam.feature.

The feature file is the description; this is only what the steps do.

Started by scripts/test/core-e2e.sh, which brings the stack up. Without it these
skip.
"""

from __future__ import annotations

import uuid

import pytest
import requests
from pytest_bdd import given, parsers, scenarios, then, when

from .conftest import TRACK_TITLE, wait_for

pytestmark = pytest.mark.e2e

scenarios('features/jam.feature')

TIMEOUT = 10
DEVICE = 'e2e-phone'
PASSWORD = 'jam-owner-password'


def _owner_headers(context: dict) -> dict:
    return {'x-api-key': context['owner_key']}


def _guest_headers(context: dict) -> dict:
    return {'X-Jam-Guest': context['guest_credential']}


@given(parsers.parse('a listener "{username}" who is signed in'))
def _signed_in_listener(manager, api_key, context, username):
    users = requests.get(f'{manager}/api/users/', headers={'x-api-key': api_key}, timeout=TIMEOUT)
    assert users.status_code == 200, users.text
    if not any(u.get('username') == username for u in users.json()):
        created = requests.post(
            f'{manager}/api/users/',
            headers={'x-api-key': api_key},
            json={'username': username, 'display_name': username, 'password': PASSWORD},
            timeout=TIMEOUT,
        )
        assert created.status_code == 200, created.text
    login = requests.post(
        f'{manager}/api/auth/login', json={'username': username, 'password': PASSWORD}, timeout=TIMEOUT
    )
    assert login.status_code == 200, login.text
    context['owner_key'] = login.json()['api_key']


@when('the listener starts a jam on their phone')
def _start_jam(manager, context):
    # A jam left over from an earlier run of this scenario would answer 409.
    active = requests.get(f'{manager}/api/jams/active', headers=_owner_headers(context), timeout=TIMEOUT)
    if active.status_code == 200:
        requests.post(
            f'{manager}/api/jams/{active.json()["jam_id"]}/end', headers=_owner_headers(context), timeout=TIMEOUT
        )
    response = requests.post(
        f'{manager}/api/jams',
        headers=_owner_headers(context),
        json={
            'device_id': DEVICE,
            'device_name': 'E2E phone',
            'queue': [{'lms_track_id': 'host-1', 'title': 'Already playing', 'artist': 'Host'}],
            'current_index': 0,
        },
        timeout=TIMEOUT,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    context['jam_id'] = body['jam_id']
    context['pin'] = body['pin']
    context['host_queue'] = [{'occurrence': body['occurrences'][0]}]


@when(parsers.parse('a guest joins with the PIN as "{nickname}"'))
def _join(manager, context, nickname):
    response = requests.post(
        f'{manager}/api/jams/join', json={'pin': context['pin'], 'nickname': nickname}, timeout=TIMEOUT
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['jam_id'] == context['jam_id']
    context['guest_credential'] = f'{body["guest_id"]}.{body["secret"]}'


@when('the guest searches for the fixture track and adds it')
def _search_and_add(manager, context):
    jam = context['jam_id']
    search = requests.get(
        f'{manager}/api/jams/{jam}/guest/search',
        params={'q': TRACK_TITLE},
        headers=_guest_headers(context),
        timeout=TIMEOUT,
    )
    assert search.status_code == 200, search.text
    found = next((r for r in search.json()['results'] if r['title'] == TRACK_TITLE), None)
    assert found is not None, f'the guest search did not find the fixture: {search.json()!r}'
    context['track_uid'] = found['track_uid']
    added = requests.post(
        f'{manager}/api/jams/{jam}/guest/commands',
        headers=_guest_headers(context),
        json={'idempotency_key': str(uuid.uuid4()), 'kind': 'add', 'track_uid': found['track_uid']},
        timeout=TIMEOUT,
    )
    assert added.status_code == 202, added.text


@then(parsers.parse('the host device gets the song to play, added by "{nickname}"'))
def _host_gets_add(manager, context, nickname):
    response = requests.get(
        f'{manager}/api/jams/{context["jam_id"]}/host/commands',
        params={'device_id': DEVICE, 'after': 0},
        headers=_owner_headers(context),
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, response.text
    adds = [c for c in response.json()['commands'] if c['kind'] == 'add']
    assert len(adds) == 1, response.json()
    song = adds[0]['song']
    assert song['added_by'] == nickname
    assert song['title'] == TRACK_TITLE
    # The phone plays it by its LMS id, which music-manager read from LMS's own database.
    assert song['lms_track_id'], song
    context['add'] = adds[0]


@when('the host device reports the song in its queue')
def _host_reports(manager, context):
    add = context['add']
    response = requests.post(
        f'{manager}/api/jams/{context["jam_id"]}/host/report',
        headers=_owner_headers(context),
        json={
            'device_id': DEVICE,
            'applied': [{'seq': add['seq'], 'result': 'ok'}],
            'queue': [*context['host_queue'], {'occurrence': add['song']['occurrence']}],
            'status': 'playing',
            'position_ms': 1000,
        },
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, response.text


@then(parsers.parse('the guest sees the song in the queue, added by "{nickname}"'))
def _guest_sees_song(manager, context, nickname):
    def queued():
        response = requests.get(
            f'{manager}/api/jams/{context["jam_id"]}/guest/state', headers=_guest_headers(context), timeout=TIMEOUT
        )
        assert response.status_code == 200, response.text
        queue = response.json()['queue']
        song = next((s for s in queue if s['track_uid'] == context['track_uid']), None)
        return song if song and not song['pending'] else None

    song = wait_for('the guest to see the song in the queue', queued, timeout=30)
    assert song['added_by'] == nickname


@when('the listener ends the jam')
def _end(manager, context):
    response = requests.post(
        f'{manager}/api/jams/{context["jam_id"]}/end', headers=_owner_headers(context), timeout=TIMEOUT
    )
    assert response.status_code == 204, response.text


@then('the guest is told the jam has ended')
def _guest_gets_410(manager, context):
    response = requests.get(
        f'{manager}/api/jams/{context["jam_id"]}/guest/state', headers=_guest_headers(context), timeout=TIMEOUT
    )
    assert response.status_code == 410, response.text
