# The ACCORD UK demonstration model

This folder holds the model of:

Patlakas P., Christovasilis I., Riparbelli L., Cheung F.K., Vakaj E. (2024), "Semantic web-based automated compliance checking with integration of Finite Element analysis", Advanced Engineering Informatics 61, 102448, [doi:10.1016/j.aei.2024.102448](https://doi.org/10.1016/j.aei.2024.102448).

`accord_uk_demo_pre.ifc` is an updated version of the paper's model in its building information.
The structural analysis model, the finite element model and the results are those of the paper.

This project has received funding from the European Union's Horizon Europe research and innovation programme under grant agreement no. 101056973. UK Participants in Horizon Europe Project ACCORD are supported by UKRI grant numbers 10040207 (Cardiff University), 10038999 (Birmingham City University) and 10049977 (Building Smart International).

## The files

| File | What it is |
| --- | --- |
| `accord_uk_demo_pre.ifc` | The IFC4 model of the ACCORD UK demonstration |
| `Model_16_v500.0.med` | The mesh, with a target element size of 500 mm, written by Salome from the meshing script of ifc2ca |
| `Model_16_v500.0_COMB.comm` | The Code_Aster command file written by ifc2ca for the load combinations |
| `Model_16_v500.0_COMB.export` | The Code_Aster export file written by ifc2ca |
| `accord_uk_demo_post.ifc` | The model with the results of the analysis written back by ifc2ca |

## Running it again

In a copy of this folder, with ifc2ca installed:

```
python -m ifc2ca accord_uk_demo_pre.ifc mesh --mesh-size 500 --salome <Salome launcher>
python -m ifc2ca accord_uk_demo_pre.ifc run --mesh Model_16_v500.0 --target LoadCombination --image <image with Code_Aster> --launcher run_aster
python -m ifc2ca accord_uk_demo_pre.ifc results --mesh Model_16_v500.0 --target LoadCombination --fields InternalForces Displacements --format ifc -o accord_uk_demo_post.ifc
```

The first two commands write the mesh, the command file and the export file into the folder
`accord_uk_demo_pre_ifc2ca`, together with Code_Aster's results (`Model_16_v500.0_COMB.rmed`) and
messages (`Model_16_v500.0_COMB.mess`). The third writes the results into `accord_uk_demo_post.ifc`.

The files here were written with Salome 9.13.0, Code_Aster 17.3.2 in a Docker image that provides
`run_aster`, and IfcOpenShell 0.9.0.post1.

## Licence

The files in this folder are by Ioannis P. Christovasilis and are licensed under the
[Creative Commons Attribution 4.0 International licence (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
The code's licence (`COPYING`, `COPYING.LESSER`) does not cover them.
