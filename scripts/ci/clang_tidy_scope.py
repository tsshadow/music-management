"""Decide which MuMa Server translation units clang-tidy checks on a merge request.

A full clang-tidy run takes 5 to 17 minutes (issue #262). On a merge request
only the files the change touches can add a finding, so scripts/test/muma-server-tidy.sh
asks this helper which translation units to analyse:

- a changed .cpp under the server's src/ is analysed itself;
- a changed header pulls in every .cpp under src/ that includes it by name, so
  the header's own findings are reported through them;
- a change to anything that shapes every result (the build files, .clang-tidy,
  the baseline, the image, the scripts) means a full run.

The baseline check only fails on findings that are not accepted, so a partial
log can never fail for the files it left out. develop and the release branches
keep the full run: there the script never calls this helper.

Usage: git diff --name-only BASE HEAD | python3 clang_tidy_scope.py REPO_ROOT

Prints FULL, or one regex per translation unit for run-clang-tidy (which takes
regexes matched against the paths in the compilation database), or nothing
when no C++ source changed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SERVER = "services/music-management-server"
SRC = f"{SERVER}/src/"
# The paths the container sees: the server directory is mounted at /src.
CONTAINER_PREFIX = "/src/"

FULL_TRIGGERS = {
    f"{SERVER}/CMakeLists.txt",
    f"{SERVER}/.clang-tidy",
    "security/accepted-clang-tidy-findings.txt",
    "docker/Dockerfile-cpp-tidy",
    "scripts/test/muma-server-tidy.sh",
    "scripts/ci/clang_tidy_baseline.py",
    "scripts/ci/clang_tidy_scope.py",
    "scripts/ci/cpp-tidy-image.sh",
}

SOURCE_SUFFIXES = {".cpp", ".cc", ".cxx"}
HEADER_SUFFIXES = {".h", ".hpp", ".hxx"}


def needs_full_run(path: str) -> bool:
    """True when a change to this file can move findings in every unit."""
    if path in FULL_TRIGGERS:
        return True
    return path.startswith(SRC) and (path.endswith("CMakeLists.txt") or path.endswith(".cmake"))


def units_including(header: str, sources: list[Path], repo_root: Path) -> set[str]:
    """Every source file that names the header in an #include."""
    name = re.escape(Path(header).name)
    pattern = re.compile(rf'^\s*#\s*include\s*[<"](?:[^">]*/)?{name}[">]', re.M)
    found = set()
    for source in sources:
        try:
            text = source.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if pattern.search(text):
            found.add(source.relative_to(repo_root).as_posix())
    return found


def scope(changed: list[str], repo_root: Path) -> list[str] | None:
    """The changed translation units, repository-relative; None means a full run."""
    if any(needs_full_run(path) for path in changed):
        return None
    sources = sorted(p for p in (repo_root / SRC).rglob("*") if p.suffix in SOURCE_SUFFIXES and p.is_file())
    units: set[str] = set()
    for path in changed:
        if not path.startswith(SRC):
            continue
        suffix = Path(path).suffix
        if suffix in SOURCE_SUFFIXES and (repo_root / path).is_file():
            units.add(path)
        elif suffix in HEADER_SUFFIXES:
            units |= units_including(path, sources, repo_root)
    return sorted(units)


def as_regex(unit: str) -> str:
    """The run-clang-tidy file regex for one repository-relative unit."""
    return re.escape(CONTAINER_PREFIX + unit[len(SERVER) + 1 :]) + "$"


def main(argv: list[str]) -> int:
    """Read changed paths on stdin and print the scope."""
    repo_root = Path(argv[1]).resolve()
    changed = [line.strip() for line in sys.stdin if line.strip()]
    units = scope(changed, repo_root)
    if units is None:
        print("FULL")
        return 0
    for unit in units:
        print(as_regex(unit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
