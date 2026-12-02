"""The download sources Beheer > Bronnen knows, and what each one can do.

One descriptor per source. The frontend builds its overview cards and source pages from this
list, so a capability the source lacks (coverage for Telegram, audio/video modes outside YouTube)
is a flag here, not a special case in the page. See docs/designs/sources/technical.md.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class SourceDescriptor:
    """One download source as Beheer > Bronnen shows it."""

    key: str
    label: str
    # Where an account lives on the platform; `{name}` is the stored account name.
    url_template: str
    # What the add field accepts, shown as its placeholder.
    add_example: str
    # The deep sweep counts this source's accounts (docs/designs/channel-coverage/).
    coverage: bool
    # The forms an account can be followed in, or empty when there is one form only.
    modes: tuple[str, ...] = ()
    # Downloads of this source become channels that can be linked to a label or artist.
    links: bool = True

    def url_for(self, name: str) -> str:
        """The account's page on the platform."""
        return self.url_template.format(name=name)

    def as_dict(self) -> dict[str, Any]:
        """The JSON shape of GET /api/sources."""
        body = asdict(self)
        body['modes'] = list(self.modes)
        return body


SOURCES: dict[str, SourceDescriptor] = {
    descriptor.key: descriptor
    for descriptor in (
        SourceDescriptor(
            key='youtube',
            label='YouTube',
            url_template='https://www.youtube.com/{name}',
            add_example='https://www.youtube.com/@qdance',
            coverage=True,
            modes=('audio', 'video'),
        ),
        SourceDescriptor(
            key='soundcloud',
            label='SoundCloud',
            url_template='https://soundcloud.com/{name}',
            add_example='https://soundcloud.com/brainimpact',
            coverage=True,
        ),
        SourceDescriptor(
            key='telegram',
            label='Telegram',
            url_template='https://t.me/{name}',
            add_example='https://t.me/channelname',
            coverage=False,
            links=False,
        ),
    )
}


def descriptor(source: str) -> SourceDescriptor | None:
    """The descriptor of `source`, or None for a source that does not exist."""
    return SOURCES.get(source)
