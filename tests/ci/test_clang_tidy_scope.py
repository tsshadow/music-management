"""Which translation units clang-tidy analyses on a merge request (issue #262).

A unit left out wrongly hides a new finding until develop's full run; a unit
added wrongly only costs time. So the tests lean on what must be included.
"""

import importlib.util
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = REPO_ROOT / "scripts" / "ci" / "clang_tidy_scope.py"

_spec = importlib.util.spec_from_file_location("clang_tidy_scope", MODULE_PATH)
assert _spec and _spec.loader
tidy_scope = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tidy_scope)

SERVER = "services/music-management-server"


def make_tree(root: Path, files: dict[str, str]) -> Path:
    """Write the given repository-relative files under root."""
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def test_a_changed_source_file_is_analysed(tmp_path):
    root = make_tree(tmp_path, {f"{SERVER}/src/lms/a.cpp": "int a;\n", f"{SERVER}/src/lms/b.cpp": "int b;\n"})
    assert tidy_scope.scope([f"{SERVER}/src/lms/a.cpp"], root) == [f"{SERVER}/src/lms/a.cpp"]


def test_a_changed_header_pulls_in_the_sources_that_include_it(tmp_path):
    root = make_tree(
        tmp_path,
        {
            f"{SERVER}/src/libs/core/include/core/Thing.hpp": "struct Thing {};\n",
            f"{SERVER}/src/lms/user.cpp": '#include "core/Thing.hpp"\n',
            f"{SERVER}/src/lms/angle.cpp": "#  include <core/Thing.hpp>\n",
            f"{SERVER}/src/lms/other.cpp": '#include "core/OtherThing.hpp"\n',
        },
    )
    units = tidy_scope.scope([f"{SERVER}/src/libs/core/include/core/Thing.hpp"], root)
    assert units == [f"{SERVER}/src/lms/angle.cpp", f"{SERVER}/src/lms/user.cpp"]


def test_a_deleted_source_file_is_not_analysed(tmp_path):
    root = make_tree(tmp_path, {f"{SERVER}/src/lms/a.cpp": "int a;\n"})
    assert tidy_scope.scope([f"{SERVER}/src/lms/gone.cpp"], root) == []


def test_a_change_outside_the_sources_analyses_nothing(tmp_path):
    root = make_tree(tmp_path, {f"{SERVER}/src/lms/a.cpp": "int a;\n"})
    assert tidy_scope.scope([".gitlab-ci.yml", f"{SERVER}/README.md"], root) == []


def test_build_files_and_the_tidy_tooling_force_a_full_run(tmp_path):
    root = make_tree(tmp_path, {f"{SERVER}/src/lms/a.cpp": "int a;\n"})
    for path in [
        f"{SERVER}/CMakeLists.txt",
        f"{SERVER}/src/lms/CMakeLists.txt",
        f"{SERVER}/.clang-tidy",
        "security/accepted-clang-tidy-findings.txt",
        "docker/Dockerfile-cpp-tidy",
        "scripts/test/muma-server-tidy.sh",
        "scripts/ci/clang_tidy_baseline.py",
        "scripts/ci/clang_tidy_scope.py",
        "scripts/ci/cpp-tidy-image.sh",
    ]:
        assert tidy_scope.scope([f"{SERVER}/src/lms/a.cpp", path], root) is None, path


def test_the_regex_matches_the_path_the_container_sees():
    regex = tidy_scope.as_regex(f"{SERVER}/src/lms/ui/Lms-App.cpp")
    assert re.search(regex, "/src/src/lms/ui/Lms-App.cpp")
    assert not re.search(regex, "/src/src/lms/ui/Lms-AppXcpp")
    assert not re.search(regex, "/src/src/lms/ui/Lms-App.cpp.orig")
    assert " " not in regex


def test_the_tidy_script_scopes_merge_requests_only():
    """develop and the release branches have no diff base and keep the full run."""
    script = (REPO_ROOT / "scripts" / "test" / "muma-server-tidy.sh").read_text(encoding="utf-8")
    assert "CI_MERGE_REQUEST_DIFF_BASE_SHA" in script
    assert "clang_tidy_scope.py" in script
    assert "TIDY_FULL" in script
