# CAD

Parametric models of the capsule dispenser, written as FreeCAD scripts. Each variant has its own folder with its own `params.py`, build script and generated files.

| Folder | Module | State |
|---|---|---|
| [`01_single`](01_single) | One column of capsules held by their rims in two rails, released by a rocker; weighs rails and capsules together | Built and checked |
| [`02_dual`](02_dual) | Two tubes on one rotating disc, on a microscope-style stand; weighs the whole module | Built and checked |

The two variants share no code: each folder has its own `build.py` and `preview.py` (and `02_dual` its `stand.py`).

`sketch.jpg` is the hand sketch the design started from. The simulation in [`../07_simulation`](../07_simulation) reads the same `params.py` files (`rail.py` for the single module, `--scenario dual` for the other).
