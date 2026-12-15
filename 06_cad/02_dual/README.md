# CAD

Parametric model of the capsule dispenser module, written as a FreeCAD script. The generated files are committed, so FreeCAD is only needed to change the design.

![The dispenser from the front, back, side and below](preview.png)

| Source | Tool | Output |
|---|---|---|
| `params.py` | none | every dimension of the module, in millimetres, and the rules they must satisfy |
| `stand.py` | numpy | the stand, as a signed distance field turned into a mesh |
| `build.py` | [FreeCAD](https://www.freecad.org) 1.1 | `dispenser.FCStd` for the FreeCAD GUI, and the printed parts in `export/` |
| `preview.py` | MuJoCo, numpy | `preview.png`, from the files in `export/` |

[`../sketch.jpg`](../sketch.jpg) is the hand sketch the design started from. The simulation in [`../../../controllers/simulation`](../../../controllers/simulation) reads the same `params.py` (`--scenario dual`).

## How it works

Two tubes hold stacks of capsules above one disc. The disc is 1 mm thinner than a capsule, lies on the lid of a round housing and has one pocket, 8 mm wider than a tube. The tubes stand 64° either side of the exit hole, so the disc travels 128° in total, inside the range of a 180° servo.

1. **Rest:** the empty pocket is over the exit hole. Both stacks stand on the solid top of the disc.
2. **Fetch:** the disc turns until the pocket is under the chosen tube, and waits for a capsule to drop in.
3. **Release:** the disc turns back to the exit hole and the capsule drops through the housing. It then backs off 8° and returns, because a capsule can hang by its rim on the pocket edge until the pocket wall moves away from it.

The pocket never passes under the other tube. The tube ends 2 mm above the disc, so the next capsule steps down onto the disc instead of having to be lifted onto it; this is what lets the module work with capsules loaded either way up.

There are always two tubes. When one is empty, the firmware stops fetching from it (a per-tube enable flag, not implemented yet) and the module keeps dispensing from the other.

## Parts

| Part | File | Printed | Notes |
|---|---|---|---|
| `tube` | `export/tube.stl` | yes, twice | Tube with the foot that screws it to the lid |
| `disc` | `export/disc.stl` | yes | One wide pocket; recess underneath for the servo horn |
| `floor` | `export/floor.stl` | yes | The housing's lid: exit hole, servo posts, boss for the free end of the load cell, countersunk holes for the 4 lid screws |
| `housing` | `export/housing.stl` | yes | Round shell with a rounded belly; exit channel with a flared lip, two holes for the IR break-beam, hole for the stand's post |
| `stand` | `export/stand.3mf` | yes | Crescent foot, C-shaped arm and crescent cradle in one piece, with the post that carries the load cell |
| `servo`, `load_cell` | none | no | Bought parts, drawn as blocks to check that they fit |
| `capsule` | `export/capsule.stl` | no | For reference; full stacks are drawn in the assembly |

The housing is 184 mm across and 52 mm tall, the lid 177 mm across, the stand 208 × 211 × 161 mm.

## The stand

The stand is shaped like a microscope stand: a crescent foot on the table, a C-shaped arm rising at the back, symmetric about its mid-height, and a second crescent at the top, the cradle, that hugs the housing's belly. The crescent tips thin out gradually and every edge is rounded. The housing sinks into the cradle, rising above it as much as its belly hangs below it.

Those blends are much easier to write as a signed distance field than as FreeCAD solids, so `stand.py` builds the stand as one: crescents with a stadium cross-section, the arm as a Bezier curve, joined with smooth unions and cut by the housing's own shape plus the clearance. Marching tetrahedra turns the field into a closed mesh at 1 mm resolution. `export/stand.3mf` is that full mesh (about 800,000 triangles); `dispenser.FCStd` shows a lighter copy that is only for display, and `export/stand_picture.stl`, lighter still, is the stand's picture in the simulation.

## Weighing

One load cell weighs both stacks together. Its fixed end is screwed (2 × M5, from below) onto a post that rises from the stand's arm through a hole in the housing's belly. The lid rests on its free end. The lid carries the tubes, the disc and the servo, and the housing hangs from the lid, so everything above the stand reaches the stand only through the load cell. The stand keeps at least 1.5 mm of air from the housing and the lid everywhere.

The weight gives the combined stock; the firmware counts dispenses to know the stock of each tube.

## Regenerate

```
"%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\freecadcmd.exe" build.py
python preview.py
```

`build.py` stops with an error, and writes nothing, if any check fails:

- **Dimensions:** the rules in `Params.check()`.
- **Overlap:** no two parts intersect, with the disc tested at every stop of its travel.
- **Clearance:** the stand is at least 1.5 mm from the housing and the lid, both on the exact shape and on the mesh, and it touches the load cell.
- **Mesh:** the stand is a closed, consistently oriented mesh with no self-intersections, and stands on the table.
- **Tipping:** the centre of mass of the full module, with both tubes full, one full or both empty, lies at least 10 mm inside the foot's outline.

Last run: 2.0 mm from the stand to the housing on the exact shape, 1.78 mm on the mesh; centre of mass 73 to 77 mm inside the foot's outline; about 620 to 690 g in total.

## Before printing

- **Measure the bought parts.** The capsule, servo, servo horn, load cell and IR sensor dimensions in `params.py` are nominal values marked `UNMEASURED`. Measure the real parts with calipers and correct them first.
- **Disc thickness has about 2 mm of margin.** In the simulation the module works with the disc from 2 mm thinner to 0.5 mm thicker than the capsule, and with the tube 1.5 to 2.5 mm above the disc. See the results in [`../../../controllers/simulation`](../../../controllers/simulation).
- **Size.** The stand, 208 × 211 × 161 mm, needs a bed of at least 210 mm, and supports under the arm and the cradle. The tube is the tallest part for six capsules; lower `n_capsules` if the printer is shorter.
- **Screws:** 4 × M3 join the lid to the housing, 2 × M5 fix the load cell to the stand's post, M4 countersunk screws from above join the lid to the load cell's free end.
- **Not designed yet:** cable routing, a lid for the tubes, and the fit of the servo horn in its recess.
