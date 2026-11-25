"""R8 must keep every class the app reads with `fromJson(..., X::class.java)`.

Gson creates the class by reflection, which R8 full mode does not see: it drops the constructor and
the fields, and only the release build fails. `TileInfo` was missing, so the presets in the car
were always empty (bug report 164). The JVM unit tests run without R8 and cannot see it.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / 'services/muma-mobile/app'
MODEL = re.compile(r'fromJson(?:<[^>]*>)?\([^\n]*?(?:Array<)?(\w+)>?::class\.java')
KEEP = re.compile(r'^-keep class ([\w.]+?)(\.\*\*)? \{ \*; \}', re.MULTILINE)
PLATFORM = {'String'}


def qualified_name(source: str, name: str) -> str:
    """The full name of a class used in a Kotlin file: its import, else the file's own package."""
    imported = re.search(rf'^import ([\w.]+\.{name})$', source, re.MULTILINE)
    if imported:
        return imported.group(1)
    return re.search(r'^package ([\w.]+)', source, re.MULTILINE).group(1) + '.' + name


def gson_models() -> set[str]:
    """Every project class the main sources pass to Gson as a class literal."""
    models = set()
    for path in (APP / 'src/main/kotlin').rglob('*.kt'):
        source = path.read_text()
        models |= {qualified_name(source, n) for n in MODEL.findall(source) if n not in PLATFORM}
    return models


def test_every_gson_model_is_kept():
    rules = KEEP.findall('\n'.join(p.read_text() for p in sorted((APP / 'minify').glob('*.pro'))))
    models = gson_models()
    assert 'nl.teunschriks.mumamobile.home.TileInfo' in models
    missing = [
        m for m in sorted(models) if not any(m == name or (wild and m.startswith(name + '.')) for name, wild in rules)
    ]
    assert not missing, f'add a -keep rule in minify/proguard-main.pro for {missing}'
