# ifc2ca

ifc2ca converts IFC structural analysis models to finite element models for
[Code_Aster](https://code-aster.org), runs the analysis, and reads its results.

It reads an `IfcStructuralAnalysisModel` (members, connections and their boundary conditions, loads,
load cases and load combinations, materials and profiles) and writes a JSON description of it, a
[Salome](https://www.salome-platform.org) meshing script, and the Code_Aster
command and export files. After each run it checks the load conversion and the solution equilibrium,
and reads displacements, internal forces and support reactions as CSV tables or a JSON document. The results
can also be written into the IFC model, one result group per load case and load combination.

The code is developed in [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src/ifc2ca)
and documented at [docs.ifcopenshell.org](https://docs.ifcopenshell.org/ifc2ca.html). This repository
carries the `ifc2ca` package and its tests, copied from IfcOpenShell unchanged but for the version
string, for installation with pip, together with the files of the paper below. `SYNCED_FROM` names the IfcOpenShell commit they were
copied from and `SYNCED_TESTS` lists the files copied to `tests/`. `tools/sync_from_ifcopenshell.py`
copies them again; with `--check` it reports any file that differs from that commit. The version is
IfcOpenShell's at that commit, as in IfcOpenShell's own release of ifc2ca, and this repository's tags
name it.

## Installation

ifc2ca needs Python 3.11 or later, and git for the command below:

```
pip install git+https://github.com/Jesusbill/ifc2ca
```

pip installs IfcOpenShell from PyPI with it, together with numpy, jinja2, meshlane and h5py. ifc2ca
was tested with IfcOpenShell 0.9.0.post1 on Windows, and its unit tests pass on Linux too. This
repository's CI runs them on Linux, macOS and Windows with Python 3.11 and 3.13.

Meshing needs [Salome](https://www.salome-platform.org); 9.13.0 was used. The analysis needs
Code_Aster, in a Docker image or installed locally and run with `--no-docker`. The `run` command uses
`simvia/code_aster:17.4.22` by default, which Docker pulls on its first run, and its `run_aster`
launcher; `--image` and `--launcher` choose others. Code_Aster 17.4.22 and 17.3.2 were used.

## Usage

```
python -m ifc2ca model.ifc info
python -m ifc2ca model.ifc mesh --mesh-size 0.5 --salome /path/to/salome
python -m ifc2ca model.ifc run --mesh Model_14_v0.5
python -m ifc2ca model.ifc results --mesh Model_14_v0.5 --fields Displacements Reactions
```

A file with several analysis models takes `-m <GlobalId>` before the command. The files are written
to a folder next to the IFC file, named after it with an `_ifc2ca` suffix. The last command writes one
table per field into it, named as the run's files are, for example `Model_14_v0.5_LC_Displacements.csv`
and `Model_14_v0.5_LC_Reactions.csv`; each model has mesh names of its own, so the files of several
models keep apart. Each command has its own
help, for example `python -m ifc2ca model.ifc run -h`. The library is described in the
[documentation](https://docs.ifcopenshell.org/ifc2ca.html).

## Tests

`tests/` holds the tests of ifc2ca as IfcOpenShell has them, with their fixtures, and the tests of
`tools/sync_from_ifcopenshell.py`. They test the `ifc2ca` folder of the clone they are run from:

```
pip install pytest
python -m pytest tests
```

The tests marked `codeaster` mesh models with Salome and solve them with Code_Aster. They run when
`IFC2CA_SALOME` names the Salome launcher and `IFC2CA_IMAGE` a Docker image with Code_Aster, and are
skipped otherwise; `IFC2CA_LAUNCHER` chooses the launcher in the image, `run_aster` (the default) or
`as_run`.

Two tests compare the IFC fixtures with a fresh run of `tests/fixtures/generate.py`. The generator
calls IfcOpenShell API functions that IfcOpenShell 0.9.0.post1 lacks; with such a release the two
tests are skipped and name the functions. The placement tests run through
`ifcopenshell.util.placement.get_placement` and through ifc2ca's own reading of placements, where
each is reached; with 0.9.0.post1, which lacks the function, the first four are skipped.

## The ACCORD paper

ifc2ca links the IFC model and Code_Aster in:

Patlakas P., Christovasilis I., Riparbelli L., Cheung F.K., Vakaj E. (2024), "Semantic web-based automated compliance checking with integration of Finite Element analysis", Advanced Engineering Informatics 61, 102448, [doi:10.1016/j.aei.2024.102448](https://doi.org/10.1016/j.aei.2024.102448).

The `paper` folder holds the IFC model of the ACCORD UK demonstration, the mesh and the Code_Aster
files ifc2ca writes for it, and the model with the results of the analysis written back.
[paper/README.md](paper/README.md) describes the model and gives the commands that produce the files.

This project has received funding from the European Union's Horizon Europe research and innovation programme under grant agreement no. 101056973. UK Participants in Horizon Europe Project ACCORD are supported by UKRI grant numbers 10040207 (Cardiff University), 10038999 (Birmingham City University) and 10049977 (Building Smart International).

## Licence

The code is licensed under the GNU Lesser General Public License, version 3 or any later version, as
in IfcOpenShell: see `COPYING` and `COPYING.LESSER`. The files in `paper` are licensed under CC BY
4.0: see [paper/README.md](paper/README.md).
