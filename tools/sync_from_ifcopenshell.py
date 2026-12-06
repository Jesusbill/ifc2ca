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

"""Copy the ifc2ca package, its tests and its licence, as committed, from an IfcOpenShell checkout.

Usage:
    python tools/sync_from_ifcopenshell.py /path/to/IfcOpenShell [commit]
    python tools/sync_from_ifcopenshell.py --check /path/to/IfcOpenShell

The code is developed in IfcOpenShell (src/ifc2ca). This repository carries a copy for pip
installation. Files are read from the given commit (HEAD by default), not from the working tree,
and SYNCED_FROM records that commit.

The package src/ifc2ca/ifc2ca is copied to ifc2ca/, and its tests src/ifc2ca/test, with their
fixtures, to tests/, byte for byte with one exception: the version placeholder in
ifc2ca/__init__.py, version = "0.0.0", is replaced by IfcOpenShell's version at that commit, read
from its VERSION file, as IfcOpenShell's own build of a release replaces it; pyproject.toml takes
the version from there. SYNCED_TESTS lists the files copied to
tests/. The other files in tests/ are this repository's own: a sync neither changes nor removes
them, and refuses a test of IfcOpenShell that would replace one.

--check rebuilds the copy from the commit in SYNCED_FROM and lists every file that differs from
it, is missing or is extra, among the files in ifc2ca/ (outside __pycache__), COPYING,
COPYING.LESSER, SYNCED_TESTS and the files in tests/ that SYNCED_TESTS lists. It exits with 1 if
there is any.
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "src/ifc2ca/ifc2ca"
TESTS = "src/ifc2ca/test"
COPIED_TESTS = "tests"
MANIFEST = "SYNCED_TESTS"
LICENCES = ("COPYING", "COPYING.LESSER")
INIT = "ifc2ca/__init__.py"
PLACEHOLDER = b'version = "0.0.0"'
NEWLINE = chr(10)


def git(checkout: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(checkout), *args], capture_output=True, check=True).stdout


def python_version(raw: str) -> str:
    """IfcOpenShell's VERSION in the form its released Python packages carry, as VERSION_PYTHON in its
    src/vars.mk: alpha becomes a and post becomes .post, so 0.8.0post1 gives 0.8.0.post1."""
    return raw.strip().replace("alpha", "a", 1).replace("post", ".post", 1)


def version(checkout: Path, commit: str) -> str:
    """IfcOpenShell's version at a commit, from its VERSION file."""
    return python_version(git(checkout, "show", f"{commit}:VERSION").decode("utf-8"))


def stamp_version(init: bytes, value: str) -> bytes:
    """ifc2ca/__init__.py with its version placeholder replaced by value."""
    if init.count(PLACEHOLDER) != 1:
        raise SystemExit(f"{INIT} has {init.count(PLACEHOLDER)} version placeholders {PLACEHOLDER.decode()}, not 1")
    return init.replace(PLACEHOLDER, f'version = "{value}"'.encode())


def tree(checkout: Path, commit: str, folder: str) -> list[str]:
    listing = git(checkout, "ls-tree", "-r", "--name-only", commit, "--", folder).decode()
    return [p for p in listing.split(NEWLINE) if p]


def build(checkout: Path, commit: str) -> tuple[dict[str, bytes], int]:
    """The copy's files, by path relative to this repository, as they follow from an IfcOpenShell commit.

    Returns the files and the number of files copied to tests/.
    """
    paths = tree(checkout, commit, PACKAGE)
    if f"{PACKAGE}/__init__.py" not in paths:
        raise SystemExit(f"No ifc2ca package at {commit}")
    files = {}
    for path in paths:
        files["ifc2ca/" + path[len(PACKAGE) + 1 :]] = git(checkout, "show", f"{commit}:{path}")
    files[INIT] = stamp_version(files[INIT], version(checkout, commit))
    for name in LICENCES:
        files[name] = git(checkout, "show", f"{commit}:src/ifc2ca/{name}")

    tests = tree(checkout, commit, TESTS)
    if not any(p.rsplit("/", 1)[-1].startswith("test_") for p in tests):
        raise SystemExit(f"No ifc2ca tests at {commit}")
    names = []
    for path in tests:
        name = COPIED_TESTS + "/" + path[len(TESTS) + 1 :]
        files[name] = git(checkout, "show", f"{commit}:{path}")
        names.append(name)
    files[MANIFEST] = manifest(sorted(names))
    return files, len(names)


def manifest(names: list[str]) -> bytes:
    header = f"# The files in {COPIED_TESTS}/ copied from IfcOpenShell {TESTS}, at the commit in SYNCED_FROM."
    return NEWLINE.join([header, *names, ""]).encode("utf-8")


def listed_tests() -> list[str]:
    """The files in tests/ that SYNCED_TESTS lists as copied, none if it is absent."""
    path = ROOT / MANIFEST
    if not path.exists():
        return []
    names = [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    for name in names:
        parts = name.split("/")
        if parts[0] != COPIED_TESTS or len(parts) < 2 or ".." in parts:
            raise SystemExit(f"{MANIFEST} lists {name!r}, which is not a file in {COPIED_TESTS}/")
    return names


def on_disk() -> dict[str, bytes]:
    files = {}
    for path in (ROOT / "ifc2ca").rglob("*"):
        if path.is_file() and "__pycache__" not in path.relative_to(ROOT).parts:
            files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    for name in (*LICENCES, MANIFEST):
        if (ROOT / name).exists():
            files[name] = (ROOT / name).read_bytes()
    for name in listed_tests():
        if (ROOT / name).is_file():
            files[name] = (ROOT / name).read_bytes()
    return files


def compare(expected: dict[str, bytes]) -> list[str]:
    actual = on_disk()
    problems = [f"missing {name}" for name in sorted(set(expected) - set(actual))]
    problems += [f"extra {name}" for name in sorted(set(actual) - set(expected))]
    problems += [f"differs {name}" for name in sorted(set(expected) & set(actual)) if expected[name] != actual[name]]
    return problems


def sync(checkout: Path, commit: str = "HEAD") -> None:
    commit = git(checkout, "rev-parse", "--verify", f"{commit}^{{commit}}").decode().strip()
    files, tests = build(checkout, commit)
    copied = listed_tests()
    own = [name for name in files if name.startswith(COPIED_TESTS + "/") and name not in copied]
    own = [name for name in own if (ROOT / name).exists()]
    if own:
        raise SystemExit(
            NEWLINE.join([f"A test of IfcOpenShell would replace this repository's own file in {COPIED_TESTS}/:", *own])
        )
    target = ROOT / "ifc2ca"
    if target.exists():
        shutil.rmtree(target)
    for name in copied:
        (ROOT / name).unlink(missing_ok=True)
    for name, data in files.items():
        (ROOT / name).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / name).write_bytes(data)
    # A folder left empty by a test removed in IfcOpenShell goes too.
    for folder in sorted({(ROOT / name).parent for name in copied}, key=lambda p: len(p.parts), reverse=True):
        if folder.is_dir() and folder != ROOT / COPIED_TESTS and not any(folder.iterdir()):
            folder.rmdir()
    date = git(checkout, "log", "-1", "--format=%cs", commit).decode().strip()
    (ROOT / "SYNCED_FROM").write_bytes(f"IfcOpenShell {commit} {date} src/ifc2ca{NEWLINE}".encode())
    problems = compare(files)
    if problems:
        raise SystemExit(NEWLINE.join(["The written copy does not match the source:", *problems]))
    print(f"Synced {len(files)} files from IfcOpenShell {commit}, {tests} of them tests")


def check(checkout: Path) -> None:
    commit = (ROOT / "SYNCED_FROM").read_text().split()[1]
    files, tests = build(checkout, commit)
    problems = compare(files)
    if problems:
        raise SystemExit(NEWLINE.join([f"The copy differs from IfcOpenShell {commit}:", *problems]))
    print(f"{len(files)} files match IfcOpenShell {commit}, {tests} of them tests")


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        check(Path(sys.argv[2]))
    else:
        sync(Path(sys.argv[1]), *sys.argv[2:3])
