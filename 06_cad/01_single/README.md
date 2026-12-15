# Single dispenser

One column of capsules lying on their side, held by their rims in two rails. A rocker on the servo releases the lowest one. The rails, the rocker and the servo all hang from the load cell, so the whole column is weighed.

![The module from the front, from the back and from the side, and the mechanism up close](preview.png)

| Source | Tool | Output |
|---|---|---|
| `params.py` | none | every dimension of the module, in millimetres, and the rules they must satisfy |
| `build.py` | [FreeCAD](https://www.freecad.org) 1.1 | `dispenser.FCStd` for the FreeCAD GUI, and one STL per part in `export/` |
| `preview.py` | MuJoCo, numpy | `preview.png`, from the files in `export/` |

This folder shares no code with [`../02_dual`](../02_dual). The simulation in [`../../../controllers/simulation`](../../../controllers/simulation) reads the same `params.py` (`rail.py`).

This model replaces the earlier one in this folder (a tube over a sliding plate). With the capsule as measured, capsules standing in a tube lean on each other and that design released one capsule in only 43% to 68% of simulated cycles.

## How it works

0. **Loading:** capsules are dropped in at the top of the rails, body to the front, rim in the grooves.
1. **Rest:** the lowest capsule's rim stands on the rocker's shelf: 26 mm wide, 5.5 mm thick, with a shallow hollow across its top (40 mm radius, the ends 2.2 mm higher than the middle) so the rim stays centred. The others stand on it, rim on rim. The grooves are drawn 2.5 mm wide and print about 0.5 mm narrower; a rim is 1.5 mm thick, so two rims cannot stand side by side. If their rolled edges overlap a little where two capsules meet, the second rim sits slightly lower; the horns pass 3.7 mm under it, so they still find the gap. The rim has 1.0 mm of play front to back in the groove (about 0.5 mm as printed). The lips reach 3.4 mm in from the groove bottoms and cover 2.8 mm of each rim. The foil base bulges about 2 mm out of the rim's face; the front of the back wall is hollow for it: one shallow arc across the whole width, from groove bottom to groove bottom, 2.7 mm deep in the middle, which leaves 0.5 mm behind the belly. No flat strip or edge is left beside it, so a rim touches the wall only at its two outer edges (about 0.2 mm behind the nominal face). The inside follows the capsule with curves: the groove ends are rounded with a 0.75 mm radius, so the curve starts close to the corner, like the rim's rolled edge, and the lips have no tip of their own: their inner face is the start of the guard's wall, so the inside is one smooth surface from the groove to the viewing slot, with only the lip's back edge rounded (1.25 mm) where the rim slides.
2. **Release:** the servo turns the rocker 13° forward. Two horns go in under the second rim and the shelf pulls back: the lowest capsule slides down out of the grooves and the horns hold the rest. Seen from the front each horn fills part of the curved wedge between the lowest two rims, between 12.5 and 17.6 mm from the centre line: its top edge is an arc that follows the second rim, its bottom edge an arc that follows the lowest rim, and the two meet in a thin rounded tip (1.2 mm) pointing to the centre, where the rims touch. The outer end is straight, 11.4 mm tall, with its two corners cut 1 mm flat. On their way in the horns pass at least 1.8 mm from both rims along their whole length, so two rims whose rolled edges overlap a little do not block them; the stack then settles 6 mm onto the top edges, which carry the rim along their length. Their front face leans back, so that swung it stands upright 0.8 mm short of the lips.
3. **Return:** the servo turns back. The shelf returns, the horns withdraw out of the groove, and the stack drops from the horns onto the shelf.

## Parts

| Part | Printed | What it is |
|---|---|---|
| `rails` | yes | Back wall, two grooves with lips, and the guard, as one channel 250 mm tall. On its back: two posts in the middle for the servo, the rocker's two bearings on small ears either side (a block with a hole on the right, a saddle on the left, seen from the front), a block that sits on the free end of the load cell, a holder each side of the exit for the sensor's two LEDs, a gutter up each side for their wires, and a cable eye each side of the load-cell block. Openings in the back wall let the shelf and the horns through. |
| `rocker` | yes | A plate behind the back wall with the shelf at the bottom and two horns at the top. The servo sits in the middle of it: the plate is a frame with an opening round the servo's case, tabs and posts, a slot for the gear boss, and a hub on a web at its left edge (seen from behind), with a pocket for the servo's own plastic arm. It is held on its axis at both sides: a stub on the end of the hub runs in the saddle, and a boss on the other side bar takes the pivot screw. |
| `servo_clamp` | yes | A strap, 10 x 35 x 3 mm, across the back of the servo's case, screwed into the two posts from behind. It holds the servo in the forks. |
| `stand_base` | yes | Base plate, 14 mm thick, with two dovetail grooves at the back and holes for the tray's pegs. |
| `stand_wall` | yes | Back wall, with two dovetail tenons underneath (it slides onto the base from behind) and a dovetail groove down its front, open at the top. On its back, a frame for the breadboard; on its top, the comb the cables cross through. |
| `stand_arm` | yes | Short arm under the fixed end of the load cell, with a dovetail on its back that slides down the wall's groove and rests on its closed bottom end. |
| `tray` | yes | Catches the dispensed capsule on the base. Low front to take it out. Two pegs locate it in the base. |
| `lid` | yes | Cap over the top of the rails, so the top capsule cannot be lifted out. Its plate and skirt follow the rails' outline, tapered guard included. Optional. |
| `rails_test` | yes | A 10 mm piece of the rails, with solid walls. Print it first and slide a capsule through it to check the grooves. |
| `rails_bottom` | yes | The bottom 78 mm of the rails, from the exit up to 2 mm under the load cell: the shelf and horn openings, the servo's posts, the rocker's two bearings, the LED holders and the gutters. Print it to try the rocker, the servo and the LEDs on before printing the whole rails. It holds two capsules. It has no load-cell block, so hold it in the hand or in a vice. |
| `servo` | no | MG90S (MF90) behind the back wall, its case centred on the rails inside the rocker's plate, shaft pointing left (seen from behind). Its single arm, screwed on the shaft, sits in the pocket in the rocker's hub; tabs screwed to the two posts. |
| `ir_sensor` | no | The two LEDs of the HW-201 IR module, taken off its board: one in a holder on each side of the exit, facing each other. |
| `electronics` | no | On the back of the stand's wall: the breadboard, with the ESP32-C3, the HX711 amplifier and the IR module's board on it. Drawn as blocks. |
| `load_cell` | no | 10 kg bar (75 x 12.65 x 12.65), behind the rails. Fixed end on the stand's arm (2 x M4 from below); free end under the block on the rails (2 x M4 from above). |

The breadboard is stuck on the back of the stand's wall, in a printed frame. See Electronics and cables.

## Printing

All parts fit a 256 x 256 x 256 mm bed. PLA, 0.4 mm nozzle, 0.2 mm layers. Use 3 perimeters, 4 top and 4 bottom layers, and 15% gyroid infill.

| Part | Print it | Supports | Volume (cm3) |
|---|---|---|---|
| `rails_test` | standing, as exported; draft settings are fine (0.28 mm layers, 2 walls, 10% infill), but keep the outer walls at normal speed | none | |
| `servo_clamp` | flat on its back | none | |
| `rails_bottom` | standing, as exported, with the settings meant for the rails (the fits are what it tests) | only under the servo posts and the two bearings on the back | 29 |
| `rails` | standing, as exported (250.4 mm tall) | only under the servo posts, the two bearings, the load-cell block and the two cable eyes on the back (paint them on, or use tree supports from the build plate) | 91 |
| `rocker` | lying on the back face of the arm (the face away from the shelf), with a brim | under the hub only, which reaches 4 mm behind the arm | 7 |
| `stand_base` | flat, on its bottom face, grooves facing up (their sides lean in 15°, which prints without supports) | none | 181 |
| `stand_wall` | lying on its front (the flat front face of the wall and tenons on the bed), the breadboard's frame facing up | none | 119 |
| `stand_arm` | standing on its top face (the face the load cell sits on), dovetail pointing up | none | 9 |
| `screw_m4x16`, `screw_m4x14` | 2 of each, standing on the head (slot down), 0.08-0.12 mm layers, 100% infill, slow outer walls; print a few spares | none | |
| `tray` | on its floor, as exported | none | 15 |
| `lid` | upside down, plate on the bed | none | 9 |

The parts are solid: open lattices saved little print time on these thin walls. They are still in `build.py`; set `lighten = True` in `params.py` to cut them again (diamond holes in the lid and tray, trusses in the stand's base and wall; the rails stay solid).

## Hardware

| | Qty | Where |
|---|---|---|
| M4 x 16 screw | 2 | stand arm into the fixed end of the load cell, from below (printed: `screw_m4x16`, or steel) |
| M4 x 14 screw | 2 | rails' block into the free end of the load cell, from above (printed: `screw_m4x14`, or steel) |
| M3 x 8 screw | 2 | the strap behind the servo, into the inserts in the posts |
| M3 heat-set insert | 2 | in the back ends of the servo's posts (holes 4.0 mm wide and 7.2 mm deep, for inserts 4.6 mm over the knurls and 5.7 mm long: check yours and change `servo_clamp_pilot_d` and `servo_insert_depth`) |
| M2 x 8 self-tapping screw | 1 | across the rocker's pocket, behind the blade of the servo's arm |
| servo's single arm and its screw | 1 | supplied with the servo |
| M2 x 12 screw and M2 nut | 1 | the rocker's pivot: through the bearing block on the rails, held by the nut in the block's slot; its end runs 5.7 mm into the boss on the rocker's side bar, which turns on it |
| 2-wire lead, about 35 cm | 2 | from the IR board to each LED |

## Printed screws

`screw_m4x16` and `screw_m4x14` are M4 cheese-head screws with a slot for a 2.5 x 0.4 x 75 mm flat screwdriver. The thread is drawn at 3.9 mm (M4 is 4.0) because printed threads come out fat; the slot is drawn 1.2 mm wide because the printer makes slots narrower. Each goes 6 mm into the load cell. The load cell sits 4 mm clear of the rails' back wall and of the stand's wall, so a screwdriver with a handle up to 18 mm across reaches all four screws straight on (`build.py` checks this).

PLA threads are weak: turn them in by hand until snug and stop; do not torque them. If one strips or the slot chews up, use a steel M4 screw of the same length.

## Assembly

1. Print `rails_test` and slide a capsule (rim in the grooves) through it. It should fall freely. If it sticks, fix the printer's XY dimensional accuracy before printing the rails. Then print `rails_bottom` and try the rocker, the servo, the pivot screw and the LEDs on it (steps 5 to 7 below work on it as on the whole rails).
2. Screw the load cell's fixed end to the stand's arm (2 x M4 x 16 from below), with the arrow on the bar pointing down. The arm is a loose piece, so the screwdriver reaches easily.
3. Slide the arm, with the load cell on it, down the groove in the front of the wall until it rests on the groove's bottom end.
4. Slide the stand's wall onto the base from behind, tenons in the grooves, until it stops against the closed front ends. The dovetails hold it down; the module's weight keeps it from sliding back. If the fit is tight, sand the tenons' sides; if it is loose, a drop of glue holds it.
5. Unsolder the two LEDs from the IR board and solder a 2-wire lead of about 35 cm to each, keeping the polarity. Push each LED into its holder from outside until its flange meets the holder (a drop of glue if it is loose), and press its wires into the gutter on that side.
6. Set the servo to its rest angle. Press its single arm onto the shaft so that it will point straight down when the servo is mounted (the splines only allow steps of about 15°: take the nearest and correct the rest angle in software), and fasten it with the servo's own screw. Then bring the servo into the rocker from behind, through the opening in the plate: the arm's sleeve slides into the slot in the hub and its blade lies against the front wall of the pocket below it. Put the M2 x 8 screw in from the hub's outer end, across the pocket behind the blade.
7. Bring the servo and the rocker in together from behind: the shelf and the horns go into their openings in the back wall, the posts come through the opening in the plate, and each tab slides into the fork of its post (between the post and the cheek beside it) until it stops. No screw goes through the tabs. Lay the `servo_clamp` strap across the back of the case, inside the opening in the plate, and drive the two M3 x 8 screws through it into the inserts in the posts, straight in from behind, until the strap bears on the case. (Melt the two M3 inserts into the back ends of the posts beforehand, flush with the ends, with a soldering iron at about 220 °C for PLA.) The rocker passes 0.6 mm from the posts, the case, the strap and its screw heads. The stub on the hub drops into the saddle as the rocker goes in. Then drop the M2 nut into the slot in the back of the bearing block on the other side, put the M2 x 12 screw through the block and the nut from outside and tighten it: the nut holds it in the block, and its plain end reaches into the hole in the boss on the rocker, which turns on it. The rocker must swing freely.
8. Screw the rails onto the free end of the load cell (2 x M4 x 14 from above), before the lid goes on.
9. Put the tray on the base, pegs in the holes. Load capsules from the top, body to the front, and put the lid on.
10. Stick the breadboard in its frame on the back of the stand's wall and route the cables (see Electronics and cables).


## Guard

The guard follows the capsule's body instead of boxing it in. Seen from above, each wall (2 mm thick) starts at the groove as the lip's inner face, leans in along the side of the body and then along the cone, 0.8 mm from both, and stops level with a point 1.5 mm in front of the nose. There is no flat front: the 7.8 mm gap left between the two walls' rounded ends is the viewing slot, which shows how many capsules are left. It is narrower than a finger and than a capsule's 9.2 mm flat top. The bodies cannot be reached, bent or pulled out, and a capsule only goes in the intended way, rim to the back: the channel is too narrow for it turned round or on end.

The outside is smooth: the four outside corners of the rails, the corner where each wall turns along the cone, and the foot where it stands on the lips are rounded (2 mm radius; 4 mm on the outside of the wall's corner). The lid's outline is rounded the same way.

## Exit sensor

The HW-201 module's emitter and receiver are taken off the board and face each other across the exit, 5.5 mm above the bottom of the rails (14.5 mm below the shelf) and 14 mm in front of the back wall. Each sits in a holder on the outside of the guard and looks through a 5.6 mm hole in the guard's wall. A released capsule's body passes between them and cuts the beam. There are no holes in the back wall any more.

- Each LED goes in from outside until its flange meets the holder. Its tip stops 0.8 mm behind the guard's inner face, so the capsule cannot catch on it.
- The holders reach down to the bottom of the rails, so they print from the build plate without support.
- The beam is 2.5 mm in front of the shelf and 6 mm below it, so neither the shelf nor the waiting capsule cuts it.
- The board was built to see reflected light. Facing each other the receiver gets far more light, so turn the trimmer until the output changes only when something is between the LEDs. The output's sense is now the opposite of the reflective mounting: check which level means "capsule" before wiring the interrupt.
- The pulse lasts about as long as the body takes to fall past, some tens of milliseconds. Read it with an interrupt.

## Electronics and cables

The breadboard is stuck by its adhesive back on the back of the stand's wall, 4 mm below the top. A printed frame locates it: a ledge under it and a rail up each side of its lower half. The ESP32-C3 goes at the bottom of the breadboard with its USB socket down (25 mm of room under it for the plug). The HX711 and the IR module's board go on the breadboard above it.

All cables cross from the weighed parts to the stand at one place, the comb on top of the stand's wall:

| Cable (left and right as seen from the front) | Route on the rails | Comb slot (from behind, left to right) |
|---|---|---|
| right LED | gutter up the right side, right eye | 1 |
| servo | up behind the rocker, right eye | 2 |
| load cell | straight from the cell | 3 |
| left LED | gutter up the left side, left eye | 4 |

- **Gutters:** a channel 2.6 mm wide up each side of the rails, from the bottom to 4 mm below the load cell, open to the front with a narrowed mouth. Press the LED's two wires in from the front.
- **Eyes:** one each side of the load-cell block, 8 x 7 mm, with a 1.6 mm slit at the back to press wires in. The servo's plug (about 8 x 3 mm) goes through the opening.
- **Comb:** four slots 5 mm wide and 6 mm deep on the back half of the wall's top. The teeth have heads that narrow each mouth to 3 mm, so a cable is pressed in from above or slid in from the back and stays. The arm's dovetail still goes in from above, in front of the comb.
- From the comb the cables go down the back of the wall to the breadboard, a few centimetres below.

Between the eyes and the comb the cables hang over the load cell, about 90 mm. Leave them slack there: a taut cable pulls on the weighed side and changes the reading.

The simulation draws the cables along this route (`cables()` in `controllers/simulation/rail.py`), and the USB cable out to the side. They are pictures only: they do not collide and carry no force.

## Weighing

The stand touches only the fixed end of the load cell. Rails, rocker, servo and capsules are all on the free end, so friction between the rims and the grooves is an internal force and does not change the reading.

- The reading is the tare (rails, rocker, lid, servo, the two LEDs: about 67 g at the density in `params.py`) plus 6 g per capsule.
- Read it at rest, after a release has settled.
- The servo's and the LEDs' cables also hang from the weighed side: leave them slack between the eyes and the comb so they do not pull.

## Checks (last build)

`build.py` stops with an error if any of these fails.

- The dimensions are consistent (`Params.check()`).
- No two parts overlap, with the rocker tested at six positions along its swing. It passes 0.8 mm from the edges of its openings.
- The weighed parts touch only the load cell and stay 34 mm clear of the stand. The stand is 145 mm tall, with a base as thick as its wall (14 mm).
- **Nose tilt.** The grooves hold a capsule only by its rim, and the lips cover the rim over a height of 19.5 mm (the rim's chord at the lips' edge). How far the nose can drop is the rim's front-to-back play in the groove over that height. The hollow for the foil bellies in the back wall now stops at the lips' edges (25 mm wide, starting 3 mm inside the lips' edges, and 1.5 mm deep in the middle; the foil's belly is drawn 2.0 mm, so a full belly presses lightly on the wall), so behind the lips the back of the groove is flat. With the hollow across the whole width, as it was, the back of the groove was 0.9 mm deeper at the lips' edges and the nose could drop about 5°. The groove was then also narrowed from 2.5 to 2.2 mm as drawn. Now the nose can drop 0.6° if the groove prints 1.7 mm wide and 2.1° if it prints the full 2.2 mm (`nose_tilt_deg()` in `params.py`). That leaves the 1.5 mm rim 0.2 to 0.7 mm of play: check with `rails_test` that a capsule still falls freely (a 2.2 mm groove printed too tight once before, with an earlier printer setup). It did again: capsules stuck in the printed 2.2 mm groove, so it is back at 2.5 mm, and the nose can drop more than the figures above (`nose_tilt_deg()` gives the current ones).
- The rocker's plate stays 0.6 mm clear of the servo's case and of the posts over the whole swing.
- The servo drives the rocker through its own arm. The weight of the capsules, on the shelf or on the horns, presses the arm's blade against the solid front wall of the pocket, and so does the return stroke. The screw behind the blade only takes the release stroke, which the weight helps.
- The rocker is held on its axis at both sides, so it can only turn about it. On the hub's side the servo's shaft carries it and an 8 mm stub on the end of the hub runs in a saddle on the rails (0.25 mm play, open to the back so the rocker still goes in from behind). On the other side an M3 screw through a bearing block (3.3 mm hole) is screwed into a boss on the rocker and turns with it.
- The centre of mass is 32 mm inside the stand's footprint, full or empty. The module weighs about 330 g full, with the breadboard.

Simulation ([`../../../controllers/simulation`](../../../controllers/simulation)`/rail.py`): with the tighter grooves and the guard that follows the body, 30 fills at twice the nominal servo speed (5 each: dropped, stacked, the stack settling 5 mm onto the horns, friction 0.15 and 0.5, and 0.3 mm between the rim and the groove bottom, as it may print) released exactly one capsule in every cycle, with no jam. The full sweep has not been run again with this geometry. Earlier runs with the same horns jammed the servo when the stack settled only 3.5 mm onto them (the horns clip the second rim on their way in). The simulation assumes that one rim cannot pass another, and has no openings in the back wall, which it takes as flat; its capsules have a flat base, and its shelf is a flat box (the rim stands on the flat middle of the real one).

## Size

| | mm |
|---|---|
| Stand, width × depth × height | 69 × 166 × 146 (with the comb) |
| Top of the rails above the table | 300 |
| Bottom of the rails above the table | 50 |
| Modules side by side | 71 apart |

## Open points

- A finger can reach 20 mm up the exit to the lowest capsule. It cannot be pulled out, but it can be dented.
- The HX711 board is drawn at a nominal size (34 x 21 mm, UNMEASURED), and so are the breadboard's thickness and the controller's length. Nothing printed depends on them except the frame, which uses the breadboard's measured width and length.
- The LEDs' leads must be extended by soldering; this has not been tried, and neither has the board's trimmer range with the LEDs facing each other.
- The breadboard hangs 13.5 mm behind the back edge of the base. The centre of mass stays 32 mm inside the footprint.
- The servo was first screwed to the posts through its tabs; those screws ran sideways, behind the rocker's hub, and could not be driven. Now each post is a fork for a tab (slot 0.4 mm wider than the 2.5 mm tab, which is not measured) and a strap is screwed on from behind. The case has 0.5 mm of play between the posts along its length; the strap's grip holds it there.
- The rocker's bare 4 mm frame snapped at the side bars, at the neck above the hub and beside the cable notch. It now has 3 mm ribs on the back of both side bars and of the top bar (the top rib also stands 2 mm above the plate), and the plate runs out to the hub's end over its whole height above the hub, so the neck beside the housing slot is 6.8 mm wide, not 1.9 mm.
- The servo's gear housing is not round: beside the boss round the shaft there is a bump over the next gear, towards the middle of the case, as high as the boss, and the two together are 14.8 mm long (14.68 and 14.91 measured). The slot in the rocker's plate is that long plus 1.3 mm each end. It was first drawn for a round boss, and the bump pushed the servo 1.7 mm off the hub's axis. The bump's diameter is not measured (drawn 6 mm). The servo's other sizes were measured again and agree with the model: 32.35 mm from the bottom of the case to the tip of the shaft, 28.32 mm to the top of the boss, 34.35 mm to the outer face of the arm.
- The servo's arm is measured (`sarm_*` in `params.py`): sleeve 6.65 mm across and 4.74 mm long, blade 2.08 mm thick and 18.0 mm from the axis to the tip, its outer face 6.05 mm above the gear boss. The blade's width is not measured (5.6 mm at the sleeve and 4.0 mm at the tip, typical values). The pocket is 0.35 mm larger all round; 0.2 mm printed too tight, and so did 0.7 mm at the ends of the servo's case (now 1.0 mm, with a notch for the cable).
- Still nominal (marked UNMEASURED in `params.py`): the servo's tab thickness, the tab hole spacing and the height of the tabs on the case, and the capsule's shoulder height. The slots in the posts allow for them.
- A 10 kg load cell resolves a 6 g capsule less finely than a 1 kg one. Check the reading's noise against half a capsule (3 g) after calibration.

## Regenerate

```
"%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\freecadcmd.exe" build.py
python preview.py
```
