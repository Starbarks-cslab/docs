# Single dispenser

One column of capsules lying on their side, held by their rims in two rails. A rocker on the servo releases the lowest one. The rails, the rocker and the servo all hang from the load cell, so the whole column is weighed.

![The module from the front, from the back and from the side, and the mechanism up close](preview.png)

| Source | Tool | Output |
|---|---|---|
| `params.py` | none | every dimension of the module, in millimetres, and the rules they must satisfy |
| `build.py` | [FreeCAD](https://www.freecad.org) 1.1 | `dispenser.FCStd` for the FreeCAD GUI, and one STL per part in `export/` |
| `preview.py` | MuJoCo, numpy | `preview.png`, from the files in `export/` |

This folder shares no code with [`../02_dual`](../02_dual). The simulation in [`../../07_simulation`](../../07_simulation) reads the same `params.py` (`rail.py`).

This model replaces the earlier one in this folder (a tube over a sliding plate). With the capsule as measured, capsules standing in a tube lean on each other and that design released one capsule in only 43% to 68% of simulated cycles.

## How it works

0. **Loading:** capsules are dropped in at the top of the rails, body to the front, rim in the grooves.
1. **Rest:** the lowest capsule's rim stands on the rocker's shelf. The others stand on it, rim on rim. The grooves are drawn 3.6 mm wide and print about 0.5 mm narrower; a rim is 1.5 mm thick. The printed groove may be a little wider than two rims: where two capsules meet, their rolled edges then overlap slightly, but the pins still find the gap under the second rim. The lips reach 4.4 mm in from the groove bottoms and cover 3.2 mm of each rim. The foil base bulges about 2 mm out of the rim's face; it runs in a shallow arc-shaped recess (2.5 mm deep in the middle) down the front of the back wall, so only the rim touches the wall. The inside follows the capsule with curves: the groove ends are rounded (1.5 mm radius) like the rim's rolled edge, and the lip tips are half round.
2. **Release:** the servo turns the rocker 13° forward. Two pins go in under the second rim and the shelf pulls back: the lowest capsule slides down out of the grooves and the pins hold the rest.
3. **Return:** the servo turns back. The shelf returns, the pins withdraw, and the stack drops 2.5 mm from the pins onto the shelf.

## Parts

| Part | Printed | What it is |
|---|---|---|
| `rails` | yes | Back wall, two grooves with lips, and the guard, as one channel 250 mm tall. On its back: two posts for the servo, a block that sits on the free end of the load cell, and a cradle for the exit sensor. Openings in the back wall let the shelf and the pins through. |
| `rocker` | yes | A plate behind the back wall with the shelf at the bottom, two pins at the top and a hub for the servo spline at one side. |
| `stand_base` | yes | Base plate, 14 mm thick, with two dovetail grooves at the back and holes for the tray's pegs. |
| `stand_wall` | yes | Back wall, with two dovetail tenons underneath (it slides onto the base from behind) and a dovetail groove down its front, open at the top. |
| `stand_arm` | yes | Short arm under the fixed end of the load cell, with a dovetail on its back that slides down the wall's groove and rests on its closed bottom end. |
| `tray` | yes | Catches the dispensed capsule on the base. Low front to take it out. Two pegs locate it in the base. |
| `lid` | yes | Cap over the top of the rails, so the top capsule cannot be lifted out. Optional. |
| `rails_test` | yes | A 15 mm piece of the rails, with solid walls. Print it first and slide a capsule through it to check the grooves. |
| `servo` | no | MG90S (MF90) behind the rails, spline pressed into the rocker's hub, tabs screwed to the two posts. |
| `ir_sensor` | no | HW-201 reflective IR module in the cradle behind the back wall, below the shelf. |
| `load_cell` | no | 10 kg bar (75 x 12.65 x 12.65), behind the rails. Fixed end on the stand's arm (2 x M4 from below); free end under the block on the rails (2 x M4 from above). |

The breadboard and the ESP32-C3 are not mounted on the module. They stand beside it.

## Printing

All parts fit a 256 x 256 x 256 mm bed. PLA, 0.4 mm nozzle, 0.2 mm layers. Use 3 perimeters, 4 top and 4 bottom layers, and 15% gyroid infill.

| Part | Print it | Supports | Volume (cm3) |
|---|---|---|---|
| `rails_test` | standing, as exported; draft settings are fine (0.28 mm layers, 2 walls, 10% infill), but keep the outer walls at normal speed | none | |
| `rails` | standing, as exported (250.4 mm tall) | only under the servo posts, the load-cell block and the sensor cradle on the back (paint them on, or use tree supports from the build plate) | 114 |
| `rocker` | lying on the back face of the arm (the face away from the shelf), with a brim | under the hub only, which reaches 4 mm behind the arm | 8 |
| `stand_base` | flat, on its bottom face, grooves facing up (their sides lean in 15°, which prints without supports) | none | 181 |
| `stand_wall` | lying on its back (the flat back face of the wall and tenons on the bed), groove facing up | none | 143 |
| `stand_arm` | standing on its top face (the face the load cell sits on), dovetail pointing up | none | 9 |
| `screw_m4x16`, `screw_m4x14` | 2 of each, standing on the head (slot down), 0.08-0.12 mm layers, 100% infill, slow outer walls; print a few spares | none | |
| `tray` | on its floor, as exported | none | 15 |
| `lid` | upside down, plate on the bed | none | 9 |

The parts are solid: open lattices saved little print time on these thin walls. They are still in `build.py`; set `lighten = True` in `params.py` to cut them again (diamond holes in the rails, lid and tray, trusses in the stand's base and wall).

## Hardware

| | Qty | Where |
|---|---|---|
| M4 x 16 screw | 2 | stand arm into the fixed end of the load cell, from below (printed: `screw_m4x16`, or steel) |
| M4 x 14 screw | 2 | rails' block into the free end of the load cell, from above (printed: `screw_m4x14`, or steel) |
| M2 x 6 self-tapping screw | 2 | servo tabs to the posts (supplied with the servo) |
| M2 x 6 self-tapping screw | 1 | lock screw across the rocker's hub onto the spline, from above |
| cable tie | 1 | holds the IR board in its cradle |

## Printed screws

`screw_m4x16` and `screw_m4x14` are M4 cheese-head screws with a slot for a 2.5 x 0.4 x 75 mm flat screwdriver. The thread is drawn at 3.9 mm (M4 is 4.0) because printed threads come out fat; the slot is drawn 1.2 mm wide because the printer makes slots narrower. Each goes 6 mm into the load cell. The load cell sits 4 mm clear of the rails' back wall and of the stand's wall, so a screwdriver with a handle up to 18 mm across reaches all four screws straight on (`build.py` checks this).

PLA threads are weak: turn them in by hand until snug and stop; do not torque them. If one strips or the slot chews up, use a steel M4 screw of the same length.

## Assembly

1. Print `rails_test` and slide a capsule (rim in the grooves) through it. It should fall freely. If it sticks, fix the printer's XY dimensional accuracy before printing the rails.
2. Screw the load cell's fixed end to the stand's arm (2 x M4 x 16 from below), with the arrow on the bar pointing down. The arm is a loose piece, so the screwdriver reaches easily.
3. Slide the arm, with the load cell on it, down the groove in the front of the wall until it rests on the groove's bottom end.
4. Slide the stand's wall onto the base from behind, tenons in the grooves, until it stops against the closed front ends. The dovetails hold it down; the module's weight keeps it from sliding back. If the fit is tight, sand the tenons' sides; if it is loose, a drop of glue holds it.
5. Put the IR board in its cradle, LEDs through the two holes, and tie it.
6. Press the rocker's hub onto the servo spline at the servo's rest angle. The spline hole is 4.6 mm, and PLA prints holes small, so the serrations should bite. Lock it with the M2 screw from above. If it is too tight, open it with a 4.5 mm drill; if it is loose, add a drop of glue.
7. Screw the servo tabs to the posts. The holes are slots, so you can slide the servo up or down until the rocker swings without touching the openings.
8. Screw the rails onto the free end of the load cell (2 x M4 x 14 from above), before the lid goes on.
9. Put the tray on the base, pegs in the holes. Load capsules from the top, body to the front, and put the lid on.
10. Route the servo, sensor and load-cell cables with slack (see Weighing).


## Guard

The side walls go on past the capsules' noses and a 2 mm cover closes the front, 2 mm in front of the capsules, so the bodies cannot be reached, bent or pulled out. A 6 mm slot down the middle of the cover shows how many capsules are left; it is narrower than a finger and than a capsule's 10 mm flat top.

## Exit sensor

The HW-201 module has its emitter and receiver side by side and detects IR reflected back at it. It sits in a cradle on the back of the rails, 13.5 mm below the shelf, with its two LEDs in two 5.6 mm holes through the back wall. A released capsule slides down the grooves with its foil facing the back wall, so the bright foil passes within about 1 mm of the LEDs.

- The board lies flat with the trimmer on top. It rests on a 2 mm ledge along each long edge; the solder joints hang between the ledges.
- The LED tips stop 3 mm behind the face of the back wall, 0.5 mm behind the bottom of the belly recess, so neither a rim nor a belly can catch on them.
- The pin end sticks 6 mm out of the cradle for the plug. Nothing clamps the board: hold it with a cable tie around the cradle, or a drop of glue.
- With no capsule, the nearest surface in front of the LEDs is the guard's cover, 33 mm away. Turn the trimmer down until the empty exit reads nothing.
- The output is low while the foil is in front of the sensor, for about 40 ms. Read it with an interrupt.

## Electronics and cables

The breadboard and the controller are not mounted on the module; they stand beside it. The `bb_*` values in `params.py` only place the cables in the simulation's picture.

The simulation draws four cables (`cables()` in `07_simulation/rail.py`): servo, exit sensor and load cell to the breadboard, and USB out to the side. They are pictures only: they do not collide and carry no force. On the real module the servo and sensor cables cross from the weighed side to the stand, so they must hang in a slack loop as drawn.

## Weighing

The stand touches only the fixed end of the load cell. Rails, rocker, servo and capsules are all on the free end, so friction between the rims and the grooves is an internal force and does not change the reading.

- The reading is the tare (rails, rocker, lid, servo, sensor: about 86 g at the density in `params.py`) plus 6 g per capsule.
- Read it at rest, after a release has settled.
- The servo's and the sensor's cables also hang from the weighed side: fix them with slack so they do not pull.

## Checks (last build)

`build.py` stops with an error if any of these fails.

- The dimensions are consistent (`Params.check()`).
- No two parts overlap, with the rocker tested at six positions along its swing. It passes 0.8 mm from the edges of its openings.
- The weighed parts touch only the load cell and stay 34 mm clear of the stand. The stand is 145 mm tall, with a base as thick as its wall (14 mm).
- The centre of mass is 34 mm inside the stand's footprint, full or empty. The module weighs about 330 g full.

Simulation (`python rail.py`, in [`../../07_simulation`](../../07_simulation)): the rocker released exactly one capsule in every cycle with capsules placed in the rails or dropped in from the top, with the 1.5 mm rim: for grooves from 2.6 to 4.0 mm, swings from 12° to 16°, friction from 0.15 to 0.5 and servo speeds from 10% to 100% of rated. It fails with a swing of 10°, with the stack settling less than 2.5 mm onto the pins, or with less than 1.2 mm between the rim's edge and the groove bottom. The simulation assumes that one rim cannot pass another, and has no openings in the back wall; its capsules have a flat base (the real belly runs in the recess and touches nothing).

## Size

| | mm |
|---|---|
| Stand, width × depth × height | 76 × 165 × 130 |
| Top of the rails above the table | 300 |
| Bottom of the rails above the table | 50 |
| Modules side by side | 78 apart |

## Open points

- A finger can reach 20 mm up the exit to the lowest capsule. It cannot be pulled out, but it can be dented.
- The HX711 board for the load cell is not modelled; it goes on the breadboard beside the module.
- The module is not symmetric: the servo sticks out 25 mm on one side of the rails.
- Still nominal (marked UNMEASURED in `params.py`): the servo's tab thickness, the tab hole spacing and the height of the tabs on the case, and the capsule's shoulder height. The slots in the posts allow for them.
- A 10 kg load cell resolves a 6 g capsule less finely than a 1 kg one. Check the reading's noise against half a capsule (3 g) after calibration.

## Regenerate

```
"%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\freecadcmd.exe" build.py
python preview.py
```
