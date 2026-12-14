# Simulation

Rigid-body simulation of the dispenser module in [MuJoCo](https://mujoco.readthedocs.io). It tests one question: does each cycle release exactly one capsule?

The current design is the **single dispenser** ([`../06_cad/01_single`](../06_cad/01_single)): one column of capsules held by their rims in two rails and released by a rocker. It is what every script runs by default. The two-tube module ([`../06_cad/02_dual`](../06_cad/02_dual)) is an earlier design, kept for history behind `--scenario dual`.

| Single dispenser (the default) | Two tubes (`--scenario dual`, earlier design) |
|---|---|
| ![The simulated single dispenser on its stand](preview_rail.png) | ![The simulated two-tube module on its stand](preview.png) |

| File | Purpose |
|---|---|
| `rail.py` | The single dispenser, built from [`../06_cad/01_single/params.py`](../06_cad/01_single/params.py): one fill and its release cycles, the tolerance sweep, the viewer |
| `run.py` | Runs dispense cycles: interactive viewer, or `--headless` to print the result. Runs `rail.py` unless `--scenario dual` |
| `sweep.py` | Varies one dimension at a time and counts how the cycles end. Runs `rail.py`'s sweep unless `--scenario dual` |
| `scene.py` | Builds the MuJoCo model of the earlier modules from [`../06_cad/02_dual/params.py`](../06_cad/02_dual/params.py) |
| `loading.py` | Hand loading of the earlier one-tube module; no longer runs |

## Run

```
pip install -r requirements.txt
python run.py
python run.py --headless --loading dropped
python run.py --render shot.png
python sweep.py --seeds 10
```

These run the single dispenser. `--loading` sets how the rails are filled: `stacked` (capsules placed in the rails) or `dropped` (let fall in from the top, one after another); `--seed` picks the random fill. In the viewer, Space pauses and R restarts. `python rail.py` and `python rail.py --view` do the same directly. The results for the current geometry are in [`../06_cad/01_single/README.md`](../06_cad/01_single/README.md), under Checks.

What is modelled: the rails, the rocker's shelf and horns and the guard collide as boxes and convex pieces generated from the same dimensions as the CAD; the STL files from `06_cad/01_single/export` are only the picture. The back wall is flat and has no openings, one rim cannot pass another, and the capsules have a flat base. See the text at the top of `rail.py`.

## Earlier designs

Everything below describes the earlier modules: the two-tube module, which still runs, and the one-tube modules that the single dispenser replaced, which do not.

```
python run.py --scenario dual
python run.py --scenario dual --headless --loading dropped
python sweep.py --scenario dual --seeds 10
python sweep.py --scenario dual --only loading --seeds 20
```

> **Out of date.** The results below were obtained with an earlier capsule model that had a 23 mm wide flat top. With the capsule as measured (36.7 mm rim, 29.4 mm tall, 10 mm flat top) the capsules lean on each other in the tube and the one-tube module released exactly one capsule in only 43% to 68% of cycles. The tables have not been redone. Commands shown as `sweep.py --scenario single` or plain `sweep.py` in the results below were run on those earlier modules; today they run the rail dispenser.

- **One tube:** the pocket of a sliding plate rests under the tube, holding the next capsule on the weighing pad. A cycle slides the plate 52 mm forward to the exit hole and back. After each cycle the dispensed capsule is taken away and the pad is read.
- **Two tubes:** the pocket rests empty over the exit hole. A cycle fetches a capsule from one tube, brings it to the exit hole, backs off 8° and returns.

The scene shows the whole module on its stand, standing on the table. The servo is a position actuator limited to the MG90S's rated torque and to a quarter of its rated speed (`disc_speed_fraction` or `plate_speed_fraction`). A capsule counts as dispensed once it is below the floor plate.

For these modules `--loading` sets how the tube is filled; `--seed` picks the random fill.

| loading | meaning |
|---|---|
| `stacked` | every capsule upright and rim down |
| `mixed` | upright, each one randomly rim up or rim down |
| `dropped` | randomly rim up or down and tilted by up to 18°, then left to fall in |

A capsule cannot lie on its side: it is 33 mm tall and 37 mm wide, and the tube is 40 mm across, so about 20° is the most it can lean.

## What is modelled

- The tube, floor and disc (or plate) collide as convex wedges generated from the same dimensions as the CAD. The STL files from `06_cad/<variant>/export` are only the picture.
- Two tubes: the housing and the stand are pictured but take no part. A dispensed capsule falls straight through the exit channel onto the table.
- One tube: the weighing pad and the stand's base also collide, so the stack stands on the pad and a dispensed capsule lands on the base. The servo turns the horn, and a link joins the horn's crank pin to the pin under the plate. The plate is free to move forward, sideways and to turn; the two rails keep it straight, with 0.6 mm of play each side, so the sideways pull of the link rubs it against them. Both pins are rigid joints without play. The pad reading is the contact force on the pad, averaged over 0.1 s.
- Capsules are rigid: a thin rim and a tapered body, 6 g each.
- Not modelled: the exit channel's walls, the load cell's deflection, capsule denting, layer lines and print tolerances.

## Results: one tube

`sweep.py --scenario single --only loading --seeds 20`: twenty random fills of each loading, six capsules each.

| loading | cycles | released exactly one | released two | released none | jammed |
|---|---|---|---|---|---|
| stacked | 120 | 120 (100%) | 0 | 0 | 0 |
| mixed | 120 | 118 (98%) | 0 | 2 | 2 |
| dropped | 120 | 120 (100%) | 0 | 0 | 0 |

No cycle released two capsules. Both failures were jams: the servo stalled before the plate reached the exit hole, with an upside-down capsule in the pocket.

### Crank, link and rails

- **Torque:** with neatly stacked capsules the servo needs at most 0.026 N·m, 13% of its rated 0.196 N·m. Pushing a tilted capsule upright takes up to 0.19 N·m, close to the limit.
- **Racking:** the link pulls at an angle, so the plate turns up to 1.4° in the play between the rails and rubs along one of them. It does not bind.
- **Position:** the plate stays within 0.3 mm of where the crank geometry puts it.

### What the pad reads

After every cycle the pad reading was compared with the weight of the capsules left in the tube (6 g each).

| loading | largest error |
|---|---|
| stacked | 0.6 g |
| mixed | 3.6 g |
| dropped | 2.6 g |

The errors for mixed and dropped leave out the two jammed cycles.

- The pad carries the whole stack, so the count of capsules left is the reading divided by 6 g.
- Capsules that lean on the tube wall take up to 3.6 g off the reading. That is more than half a capsule, so one reading can round to the wrong count. Firmware should count dispensed capsules and use the pad to confirm.
- In a jammed cycle the plate pressed the capsule onto the pad and the reading jumped to about 250 g. A jam therefore shows on the load cell.

### Stroke

The plate travels the tube bore plus the pocket plus `stroke_margin`. Mixed and dropped loadings, ten fills each (120 cycles per row):

| `stroke_margin` (mm) | stroke (mm) | released exactly one |
|---|---|---|
| 3 | 47 | 78 (65%) |
| 5 | 49 | 89 (74%) |
| 7 | 51 | 106 (88%) |
| **8** (nominal) | 52 | 118 (98%) |
| 9 | 53 | 120 (100%) |

With a short stroke an upside-down capsule fails. It rides to the exit hole hanging back over the pocket's edge by its rim, the next capsule in the tube lands on that rim, and the pinned capsule does not drop. The rotating-disc modules never showed this because the pocket ended up 57 mm from the tube.

### Tolerance

`sweep.py --scenario single --seeds 10`: one value changes per row, tubes filled `mixed`, 60 cycles per value.

| setting | values | released exactly one |
|---|---|---|
| Plate thickness minus capsule height (mm) | -2.5 / -2.0 / -1.5 / **-1.0** / -0.5 / 0.0 / 0.5 | 13% / 100% / 98% / 96% / 100% / 100% / 100% |
| Air gap between plate and tube end (mm) | 1.0 / 1.5 / **2.0** / 2.5 / 3.5 | 100% / 100% / 96% / 100% / 96% |
| Pocket radius minus tube inner radius (mm) | 0.0 / 2.0 / **4.0** / 6.0 | 35% / 100% / 96% / 100% |
| Rim clearance in the tube (mm) | 0.75 / **1.5** / 2.5 | 100% / 100% / 75% |
| Chamfer on the pocket's top edge (mm) | 0 / **1.5** / 3.0 | 100% / 96% / 98% |
| Plate speed, fraction of rated | 0.1 / **0.25** / 0.5 / 1.0 | 100% / 96% / 95% / 100% |
| Friction coefficient | 0.15 / **0.3** / 0.5 | 100% / 96% / 65% |

The nominal value scores 58 of 60 in every row: the same two jams out of these ten fills. Differences of one or two cycles between neighbouring values are therefore noise.

The weak points are the same as for the disc: high friction, a loose tube, a pocket no wider than the tube, and a plate more than 2 mm thinner than the capsule.

## Results: the earlier one-tube modules

Before the sliding plate, the one-tube module turned a disc like the two-tube one. Its last version (track radius 40 mm, a quarter turn from tube to exit hole, the whole module weighed) released exactly one capsule in 359 of 360 cycles.

The results below are from the first version (track radius 38 mm, 120° of travel; its parameters are in the git history). The pocket, disc and tube dimensions they tuned are the ones both current modules still use.

Twenty random fills of each loading, six capsules per tube:

| loading | cycles | released exactly one | tubes emptied without a fault |
|---|---|---|---|
| stacked | 120 | 120 | 20 of 20 |
| mixed | 120 | 120 | 20 of 20 |
| dropped | 120 | 119 | 19 of 20 |

No cycle in any run released two capsules. The one failure was a jammed cycle with a rim-up capsule under another rim-up capsule.

### Tolerance

`sweep.py --seeds 10`: one value changes per table, tubes filled `mixed`, 60 cycles per row. "jam" counts cycles in which the disc did not reach its target angle.

**Disc thickness minus capsule height (`disc_extra_t`, mm)**

| value | single | none | jam |
|---|---|---|---|
| -2.5 | 4 (6%) | 56 | 57 |
| -2.0 | 59 (98%) | 1 | 1 |
| -1.5 | 60 (100%) | 0 | 0 |
| **-1.0** (nominal) | 60 (100%) | 0 | 0 |
| -0.5 | 60 (100%) | 0 | 0 |
| 0.0 | 60 (100%) | 0 | 0 |
| 0.5 | 60 (100%) | 0 | 0 |

**Air gap between disc and tube end (`tube_gap`, mm)**

| value | single | none | jam |
|---|---|---|---|
| 1.0 | 58 (96%) | 2 | 2 |
| 1.5 | 60 (100%) | 0 | 0 |
| **2.0** (nominal) | 60 (100%) | 0 | 0 |
| 2.5 | 60 (100%) | 0 | 0 |
| 3.5 | 59 (98%) | 1 | 1 |

**Pocket radius minus tube inner radius (`pocket_extra`, mm)**

| value | single | none | jam |
|---|---|---|---|
| 0.0 | 21 (35%) | 39 | 0 |
| 2.0 | 59 (98%) | 1 | 3 |
| **4.0** (nominal) | 60 (100%) | 0 | 0 |
| 6.0 | 60 (100%) | 0 | 0 |

**Other settings**

| setting | values | single |
|---|---|---|
| Disc speed, fraction of rated | 0.1 / **0.25** / 0.5 / 1.0 | 100% / 100% / 100% / 78% |
| Friction coefficient | 0.15 / **0.3** / 0.5 | 100% / 100% / 86% |
| Rim clearance in the tube (mm) | 0.75 / **1.5** / 2.5 | 100% / 100% / 75% |
| Chamfer on the pocket's top edge (mm) | 0 / **1.5** / 3.0 | 100% / 100% / 95% |

What still fails:

- **Full servo speed.** A capsule with little or nothing resting on it tips over in the pocket and wedges against the tube end. Keep the disc at half speed or below.
- **High friction** (0.5) and **a loose tube** (2.5 mm clearance) both bring jams back.
- **A pocket no wider than the tube.** The waiting capsule gets pushed off-centre and then rests on the pocket edge instead of dropping in.
- **A disc more than 2 mm thinner than the capsule.** The capsule in the pocket then hits the tube end.

## Results: two tubes

`sweep.py --only loading --seeds 20`: twenty random fills of each loading, twelve capsules per module, taken alternately from tube A and tube B.

| loading | cycles | released exactly one | released two | released none | from the wrong tube |
|---|---|---|---|---|---|
| stacked | 240 | 240 (100%) | 0 | 0 | 0 |
| mixed | 240 | 237 (98%) | 1 | 2 | 1 |
| dropped | 240 | 212 (88%) | 13 | 15 | 17 |

- **Neatly stacked and mixed-way-up tubes work.** The pocket never passes under the other tube, and no capsule left a tube it was not asked from directly.
- **Tilted capsules are the weak point.** Here the lowest capsule of each stack stands on the flat disc instead of in the pocket, and a tilted one does not always drop cleanly into the pocket when it arrives. Changing the back-off angle (8° or 12°) or the disc thickness (0.5 to 1.5 mm thinner than the capsule) did not improve this.
- **A missed capsule shows up one cycle late.** "From the wrong tube" and "released two" are the same event: a capsule that stayed in the pocket and dropped during the next cycle, which was for the other tube. The IR sensor sees this as nothing, then two. Firmware should retry a cycle that released nothing before moving to the other tube.
- **The back-off matters.** Without it only 69% of mixed cycles released exactly one capsule, because an upside-down capsule hangs by its rim on the pocket edge at the exit hole.

The tolerance tables above were made for one tube; `sweep.py` produces the same tables for two.

### Why not a pocket per tube

A disc with two pockets, one resting under each tube, was also simulated and then dropped. It matched the one-pocket disc with neatly stacked capsules (240 of 240 cycles) but released a capsule in only 43% of cycles with capsules loaded either way up, at every disc thickness tried. The pocket that is not dispensing carries its capsule away and back, and on its return that capsule collides with the one that has meanwhile stepped down onto the disc.

## How the design got here

The first version followed the usual rule for this mechanism: disc as thick as the capsule, tube ending 0.4 mm above it, pocket the same size as the tube. In simulation it worked only for neatly stacked, rim-down capsules, and only inside a 0.5 mm window of disc thickness:

| loading | first design | current design |
|---|---|---|
| stacked | 119 of 120 | 120 of 120 |
| mixed | 86 of 120 | 120 of 120 |
| dropped | 75 of 120 | 119 of 120 |

The cause was the capsule's thin rim. Whenever the disc top stood above the capsule in the pocket, the next capsule sank into the pocket and had to be lifted back onto the disc; its 1 mm rim was then dragged under the tube wall and clamped. An upside-down capsule put its rim exactly at that height and jammed in about half of its cycles.

The current design removes the lift. The disc is 1 mm thinner than the capsule and the tube ends 2 mm above it, so the next capsule steps down onto the disc. Because nothing holds that capsule centred any more, the pocket is 4 mm larger in radius than the tube, so it still drops in when it is off-centre.

## Limits

The result is qualitative. It shows which geometry cannot work and which dimensions matter; it does not show that the printed module will be reliable. Real capsules dent, real prints have layer lines, and the capsule, servo and friction figures are nominal values, not measurements. Firmware should still treat "the disc moved but the IR sensor saw no capsule" as a fault to retry and then report.
