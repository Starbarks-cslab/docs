# CAD

Parametric models of the capsule dispenser, written as FreeCAD scripts. Each variant has its own folder with its own `params.py`, build script and generated files.

| Folder | Module | State |
|---|---|---|
| [`01_single`](01_single) | One column on a bottom-mounted load cell, including the carrier and electronics | **Current:** [bottom-cell](01_single/export/bottom-cell). Earlier STLs: [top-cell](01_single/export/top-cell) |
| [`02_dual`](02_dual) | Two tubes on one rotating disc, on a microscope-style stand; weighs the whole module | Earlier design, kept for history |

The two variants share no code: each folder has its own `build.py` and `preview.py` (and `02_dual` its `stand.py`).

`sketch.jpg` is the hand sketch the design started from. The [single-module simulation](../07_simulation/rail.py) reads the active bottom-cell parameters and STLs.
