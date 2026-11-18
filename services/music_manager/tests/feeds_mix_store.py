"""An in-memory stand-in for a listener's stored mixes, for router tests whose connections have
no cursor: every listener has the six starting mixes, as a freshly seeded account does."""

from unittest.mock import patch

from services.music_manager.feeds import user_mixes


def seeded_mixes() -> list[user_mixes.UserMix]:
    """The six mixes `ensure_seeded` writes, as `list_mixes` returns them."""
    return [
        user_mixes.UserMix(slug=slug, kind=kind, name=name, position=position, params=dict(params))
        for position, (slug, kind, name, params) in enumerate(user_mixes.SEED)
    ]


def patch_seeded_mixes(test_case) -> None:
    """Answer `list_mixes` and `get_mix` from `seeded_mixes()` for the rest of `test_case`."""

    def get_mix(_conn, _username, slug):
        return next((mix for mix in seeded_mixes() if mix.slug == slug), None)

    for name, fake in (('list_mixes', lambda _conn, _username: seeded_mixes()), ('get_mix', get_mix)):
        patcher = patch.object(user_mixes, name, side_effect=fake)
        patcher.start()
        test_case.addCleanup(patcher.stop)
