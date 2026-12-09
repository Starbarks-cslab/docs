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
1. **Rest:** the lowest capsule's rim stands on the rocker's shelf. The others stand on it, rim on rim. The grooves are 1.6 mm wide and a rim is 1.25 mm thick, so the capsules cannot tilt and one rim cannot slip beside the next.
2. **Release:** the servo turns the rocker 10° forward. Two pins go in under the second rim and the shelf pulls back: the lowest capsule slides down out of the grooves and the pins hold the rest.
3. **Return:** the servo turns back. The shelf returns, the pins withdraw, and the stack drops 2.5 mm from the pins onto the shelf.

## Parts

| Part | Printed | What it is |
|---|---|---|
| `rails` | yes | Back wall, two grooves with lips, and the guard, as one channel 255 mm tall. On its back: two posts for the servo, a block that sits on the free end of the load cell, and a cradle for the exit sensor. Openings in the back wall let the shelf and the pins through. |
| `rocker` | yes | A plate behind the back wall with the shelf at the bottom, two pins at the top and a hub for the servo shaft at one side. |
| `stand` | yes | Base, back wall and a short arm under the fixed end of the load cell, in one piece. |
| `servo` | no | MG90S behind the rails, shaft sideways into the rocker's hub, tabs screwed to the two posts. |
| `ir_sensor` | no | HW-201 reflective IR module in the cradle behind the back wall, below the shelf. |
| `breadboard` | no | Half-size breadboard (54 x 84 mm) on the front face of the stand's back wall, under the arm. |
| `mcu` | no | ESP32-C3 board at the lower end of the breadboard, USB socket down. |
| `load_cell` | no | 1 kg bar, behind the rails. Fixed end on the stand's arm (M5 from below); free end under the block on the rails (M4 from above). |

## Guard

The side walls go on past the capsules' noses and a 2 mm cover closes the front, 2 mm in front of the capsules, so the bodies cannot be reached, bent or pulled out. A 6 mm slot down the middle of the cover shows how many capsules are left; it is narrower than a finger and than a capsule's 10 mm flat top.

## Exit sensor

The HW-201 module has its emitter and receiver side by side and detects IR reflected back at it. It sits in a cradle on the back of the rails, 13.5 mm below the shelf, with its two LEDs in two 5.6 mm holes through the back wall. A released capsule slides down the grooves with its foil facing the back wall, so the bright foil passes within 2 mm of the LEDs.

- The board lies flat with the trimmer on top. It rests on a 2 mm ledge along each long edge; the solder joints hang between the ledges.
- The LED tips stop 0.5 mm behind the groove, so a rim cannot catch on them.
- The pin end sticks 6 mm out of the cradle for the plug. Nothing clamps the board: hold it with a cable tie around the cradle, or a drop of glue.
- With no capsule, the nearest surface in front of the LEDs is the guard's cover, 33 mm away. Turn the trimmer down until the empty exit reads nothing.
- The output is low while the foil is in front of the sensor, for about 40 ms. Read it with an interrupt.

## Electronics and cables

The breadboard stands on the front face of the stand's back wall, under the arm, so it is not weighed. A frame on the wall (a ledge under it and a ridge each side) locates it; its adhesive back holds it. The controller is plugged in at the lower end with its USB socket pointing down; the ledge has a gap for the plug and there are 25 mm under it for the cable.

The simulation draws four cables (`cables()` in `07_simulation/rail.py`): servo, exit sensor and load cell to the breadboard, and USB out to the side. They are pictures only: they do not collide and carry no force. On the real module the servo and sensor cables cross from the weighed side to the stand, so they must hang in a slack loop as drawn.

## Weighing

The stand touches only the fixed end of the load cell. Rails, rocker, servo and capsules are all on the free end, so friction between the rims and the grooves is an internal force and does not change the reading.

- The reading is the tare (rails, rocker, servo, sensor: about 60 g at the density in `params.py`) plus 6 g per capsule.
- Read it at rest, after a release has settled.
- The servo's and the sensor's cables also hang from the weighed side: fix them with slack so they do not pull.

## Checks (last build)

`build.py` stops with an error if any of these fails.

- The dimensions are consistent (`Params.check()`).
- No two parts overlap, with the rocker tested at six positions along its swing. It passes 0.8 mm from the edges of its openings.
- The weighed parts touch only the load cell and stay 33 mm clear of the stand.
- The centre of mass is 33 mm inside the stand's footprint, full or empty. The module weighs about 200 g full.

Simulation (`python rail.py`, in [`../../07_simulation`](../../07_simulation)): the rocker released exactly one capsule in every cycle with capsules placed in the rails or dropped in from the top, for grooves from 1.4 to 2.4 mm, friction from 0.15 to 0.5 and servo speeds from 10% to 100% of rated. It fails with a swing of 6° or with the pins less than 2 mm below the second rim. The simulation assumes that one rim cannot pass another, and has no openings in the back wall.

## Size

| | mm |
|---|---|
| Stand, width × depth × height | 76 × 165 × 130 |
| Top of the rails above the table | 305 |
| Bottom of the rails above the table | 50 |
| Modules side by side | 78 apart |

## Open points

- The top of the rails is open, so the top capsule can be lifted out. A lid would close it.
- A finger can reach 20 mm up the exit to the lowest capsule. It cannot be pulled out, but it can be dented.
- The dispensed capsule falls 50 mm onto the base and may roll off it.
- The rails are printed standing; the servo posts, the load-cell block and the sensor cradle on the back need support.
- The breadboard's thickness and the controller's length are not measured (`bb_t`, `mcu_l`). The HX711 board for the load cell is not modelled; it goes on the breadboard.
- The module is not symmetric: the servo sticks out 25 mm on one side of the rails.
- The rocker's hub is a plain 5 mm hole. It needs the servo's spline or a glued horn.
- Capsule body, servo and load-cell dimensions are nominal (marked UNMEASURED in `params.py`). Measure the real parts before printing.

## Regenerate

```
"%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\freecadcmd.exe" build.py
python preview.py
```
