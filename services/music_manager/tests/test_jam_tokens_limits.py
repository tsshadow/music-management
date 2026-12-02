"""Jam ids, PINs and guest secrets; the join, search and add limits; the Jam settings."""

import pytest
from fastapi import HTTPException

from services.music_manager.jams import limits, settings, tokens
from services.music_manager.rate_limit import reset_limiters


@pytest.fixture(autouse=True)
def fresh_limits():
    reset_limiters()
    yield
    reset_limiters()


def test_an_id_is_22_base62_characters():
    value = tokens.new_id()
    assert len(value) == 22 and value.isalnum()
    assert tokens.is_id(value)
    assert not tokens.is_id('short')


def test_a_pin_is_six_digits():
    assert all(tokens.is_pin(tokens.new_pin()) for _ in range(50))
    assert not tokens.is_pin('12345')
    assert not tokens.is_pin('12a456')


def test_a_secret_matches_only_its_own_digest():
    secret = tokens.new_secret()
    stored = tokens.digest(secret)
    assert tokens.matches(secret, stored)
    assert not tokens.matches(tokens.new_secret(), stored)
    assert not tokens.matches(secret, None)


@pytest.mark.parametrize('value', [None, '', 'nodot', '.secret', 'bad-id.secret', f'{"a" * 22}.'])
def test_a_malformed_guest_credential_is_refused(value):
    assert tokens.split_guest_credential(value) is None


def test_a_guest_credential_splits_into_id_and_secret():
    guest_id = tokens.new_id()
    assert tokens.split_guest_credential(f'{guest_id}.abc.def') == (guest_id, 'abc.def')


def test_the_sixth_wrong_join_from_one_address_is_429():
    for _ in range(limits.JOIN_PER_ADDRESS):
        limits.check_join('192.0.2.1')
        limits.record_wrong_join('192.0.2.1')
    with pytest.raises(HTTPException) as caught:
        limits.check_join('192.0.2.1')
    assert caught.value.status_code == 429
    assert int(caught.value.headers['Retry-After']) > 0
    limits.check_join('192.0.2.2')


def test_the_eleventh_add_in_a_minute_is_429():
    for _ in range(limits.ADD_PER_GUEST):
        limits.spend(limits.add_limiter, 'g1')
    with pytest.raises(HTTPException) as caught:
        limits.spend(limits.add_limiter, 'g1')
    assert caught.value.status_code == 429
    limits.spend(limits.add_limiter, 'g2')


class FakeStore:
    def __init__(self, values):
        self.values = values

    def get(self, key, default=None):
        return self.values.get(key, default)


def test_the_settings_follow_the_store():
    store = FakeStore({'jam_guest_queue_limit': 0, 'jam_refuse_duplicates': False, 'jam_max_guests': 3})
    current = settings.current(store)
    assert current.guest_queue_limit == 0
    assert current.refuse_duplicates is False
    assert current.max_guests == 3
    assert current.max_hours == 8


def test_a_broken_setting_falls_back_to_its_default():
    current = settings.current(FakeStore({'jam_max_guests': 'many', 'jam_max_hours': 0, 'jam_refuse_duplicates': 'x'}))
    assert current == settings.JamSettings()


def test_a_failing_store_gives_the_defaults():
    class Broken:
        def get(self, key, default=None):
            raise OSError('no config')

    assert settings.current(Broken()) == settings.JamSettings()
