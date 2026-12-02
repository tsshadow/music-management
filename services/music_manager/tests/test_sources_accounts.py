import pytest

pytestmark = pytest.mark.mock_base('DatabaseConnector')

from services.music_manager.sources.accounts import (  # noqa: E402
    parse_input,
    parse_soundcloud,
    parse_telegram,
    parse_youtube,
)


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('https://www.youtube.com/@qdance', '@qdance'),
        ('https://www.youtube.com/@qdance/videos', '@qdance'),
        ('youtube.com/@qdance/streams', '@qdance'),
        ('https://m.youtube.com/@qdance', '@qdance'),
        ('@qdance', '@qdance'),
        ('https://www.youtube.com/channel/UCxxxxxxxxxxxxxxxxxxxxxx', 'channel/UCxxxxxxxxxxxxxxxxxxxxxx'),
        ('UCxxxxxxxxxxxxxxxxxxxxxx', 'channel/UCxxxxxxxxxxxxxxxxxxxxxx'),
        ('https://www.youtube.com/c/Defqon1', 'c/Defqon1'),
        ('https://www.youtube.com/user/qdancedotnl', 'user/qdancedotnl'),
        ('channel/UCxxxxxxxxxxxxxxxxxxxxxx', 'channel/UCxxxxxxxxxxxxxxxxxxxxxx'),
        ('https://www.youtube.com/watch?v=abc', None),
        ('https://soundcloud.com/brainimpact', None),
        ('qdance', None),
    ],
)
def test_parse_youtube(text, expected):
    assert parse_youtube(text) == expected


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('https://soundcloud.com/brainimpact', 'brainimpact'),
        ('https://soundcloud.com/brainimpact/tracks', 'brainimpact'),
        ('https://soundcloud.com/brainimpact/some-track?in=x', 'brainimpact'),
        ('soundcloud.com/Brain-Impact', 'brain-impact'),
        ('brainimpact', 'brainimpact'),
        ('https://soundcloud.com/discover', None),
        ('https://www.youtube.com/@qdance', None),
        ('two words', None),
    ],
)
def test_parse_soundcloud(text, expected):
    assert parse_soundcloud(text) == expected


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('https://t.me/somechannel', 'somechannel'),
        ('https://t.me/s/somechannel', 'somechannel'),
        ('t.me/somechannel/123', 'somechannel'),
        ('@somechannel', 'somechannel'),
        ('somechannel', 'somechannel'),
        ('https://example.com/somechannel', None),
        ('ab', None),
    ],
)
def test_parse_telegram(text, expected):
    assert parse_telegram(text) == expected


def test_parse_input_splits_lines_commas_and_spaces_and_drops_duplicates():
    names, invalid = parse_input(
        'soundcloud',
        'https://soundcloud.com/a\nb, https://soundcloud.com/a/tracks  https://example.com/x',
    )
    assert names == ['a', 'b']
    assert invalid == ['https://example.com/x']
