# Ifc2CA - IFC Code_Aster utility
# Copyright (C) 2026 Ioannis P. Christovasilis <ipc@aethereng.com>
#
# This file is part of Ifc2CA.
#
# Ifc2CA is free software: you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Ifc2CA is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with Ifc2CA.  If not, see <http://www.gnu.org/licenses/>.

"""How tools/sync_from_ifcopenshell.py compares the copied tests with what it would copy.

The comparison is run on a copy laid out in a temporary folder, so these tests need no IfcOpenShell
checkout.
"""

import importlib.util
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "sync_from_ifcopenshell.py"


@pytest.fixture
def tool(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("sync_from_ifcopenshell", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    return module


@pytest.fixture
def expected(tool, tmp_path):
    """The files a sync would write, written: a package, a copied test and fixture, and the manifest."""
    copied = ["tests/fixtures/model.ifc", "tests/test_model.py"]
    files = {
        "ifc2ca/__init__.py": b"",
        "COPYING": b"licence",
        "tests/test_model.py": b"def test_model(): pass\n",
        "tests/fixtures/model.ifc": b"ISO-10303-21;\n",
        tool.MANIFEST: tool.manifest(copied),
    }
    for name, data in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(data)
    # A test of this repository's own, which the manifest does not list.
    (tmp_path / "tests" / "test_own.py").write_bytes(b"def test_own(): pass\n")
    return files


def test_a_copy_as_written_matches(tool, expected):
    assert tool.listed_tests() == ["tests/fixtures/model.ifc", "tests/test_model.py"]
    assert tool.compare(expected) == []


def test_an_edited_copied_test_differs(tool, expected, tmp_path):
    (tmp_path / "tests" / "test_model.py").write_bytes(b"def test_model(): assert True\n")
    assert tool.compare(expected) == ["differs tests/test_model.py"]


def test_a_removed_fixture_is_missing(tool, expected, tmp_path):
    (tmp_path / "tests" / "fixtures" / "model.ifc").unlink()
    assert tool.compare(expected) == ["missing tests/fixtures/model.ifc"]


def test_a_copied_test_no_longer_in_ifcopenshell_is_extra(tool, expected):
    del expected["tests/test_model.py"]
    expected[tool.MANIFEST] = tool.manifest(["tests/fixtures/model.ifc"])
    assert tool.compare(expected) == ["extra tests/test_model.py", f"differs {tool.MANIFEST}"]


def test_an_own_test_is_not_compared(tool, expected, tmp_path):
    (tmp_path / "tests" / "test_own.py").write_bytes(b"def test_own(): assert True\n")
    assert tool.compare(expected) == []


def sync(tool, files, monkeypatch, tmp_path):
    """Run a sync that would write the given files, with no IfcOpenShell checkout."""
    monkeypatch.setattr(tool, "git", lambda *args: b"0" * 40 + b"\n")
    monkeypatch.setattr(tool, "build", lambda checkout, commit: (files, 0))
    tool.sync(tmp_path)


def test_a_sync_keeps_own_tests_and_removes_tests_no_longer_copied(tool, expected, tmp_path, monkeypatch):
    files = {name: data for name, data in expected.items() if name != "tests/test_model.py"}
    files[tool.MANIFEST] = tool.manifest(["tests/fixtures/model.ifc"])
    sync(tool, files, monkeypatch, tmp_path)
    assert not (tmp_path / "tests" / "test_model.py").exists()
    assert (tmp_path / "tests" / "test_own.py").read_bytes() == b"def test_own(): pass\n"
    assert tool.compare(files) == []


def test_a_test_that_would_replace_an_own_test_is_refused(tool, expected, tmp_path, monkeypatch):
    files = {**expected, "tests/test_own.py": b"def test_own(): assert False\n"}
    files[tool.MANIFEST] = tool.manifest(["tests/fixtures/model.ifc", "tests/test_model.py", "tests/test_own.py"])
    with pytest.raises(SystemExit, match="replace this repository's own file"):
        sync(tool, files, monkeypatch, tmp_path)
    assert (tmp_path / "tests" / "test_own.py").read_bytes() == b"def test_own(): pass\n"
    assert (tmp_path / "ifc2ca" / "__init__.py").exists()


@pytest.mark.parametrize("name", ["ifc2ca/__init__.py", "tests/../ifc2ca/__init__.py", "tests"])
def test_a_manifest_naming_a_file_outside_tests_is_refused(tool, expected, tmp_path, name):
    (tmp_path / tool.MANIFEST).write_bytes(tool.manifest([name]))
    with pytest.raises(SystemExit, match="not a file in tests/"):
        tool.listed_tests()


def test_the_version_placeholder_is_replaced(tool):
    init = b'"""ifc2ca."""\n\n__version__ = version = "0.0.0"\n'
    assert tool.stamp_version(init, "0.9.1") == b'"""ifc2ca."""\n\n__version__ = version = "0.9.1"\n'


@pytest.mark.parametrize("init", [b"", b'version = "0.0.0"\nversion = "0.0.0"\n'], ids=["none", "two"])
def test_an_init_without_exactly_one_placeholder_is_refused(tool, init):
    with pytest.raises(SystemExit, match="version placeholders"):
        tool.stamp_version(init, "0.9.1")


@pytest.mark.parametrize(
    "raw, expected", [("0.9.1\n", "0.9.1"), ("0.8.0post1\n", "0.8.0.post1"), ("0.8.1alpha2\n", "0.8.1a2")]
)
def test_the_version_is_ifcopenshells_as_its_releases_carry_it(tool, raw, expected):
    assert tool.python_version(raw) == expected


def test_pip_installs_the_version_the_package_states():
    """The copy as committed: pyproject.toml takes its version from ifc2ca.version, which a sync has stamped."""
    import tomllib

    root = TOOL.parents[1]
    with open(root / "pyproject.toml", "rb") as f:
        project = tomllib.load(f)
    assert "version" not in project["project"] and "version" in project["project"]["dynamic"]
    assert project["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "ifc2ca.version"}
    init = (root / "ifc2ca" / "__init__.py").read_text(encoding="utf-8")
    assert '__version__ = version = "' in init and 'version = "0.0.0"' not in init
