# Single dispenser

Use [bottom-cell](export/bottom-cell) for the current rails, rocker, carrier and plate. The scripts, FreeCAD assembly, preview and simulation use this design. [Top-cell](export/top-cell) preserves the earlier STL set with its own rails, servo clamp, stand and tray. Do not mix the two sets. Rebuilding only writes bottom-cell parts.

The whole dispenser stands on a horizontal load cell at the bottom. Only the small rear-stepped plate touches the table. The cell's front end carries the upright, electronics, rails, servo, rocker, lid and capsules. The exit is open to the table.

![Front, back, side and close-up of the load cell between fixed plate and weighed carrier](preview.png)

| Source | Tool | Output |
|---|---|---|
| `params.py` | none | every dimension of the module, in millimetres, and the rules they must satisfy |
| `build.py` | [FreeCAD](https://www.freecad.org) 1.1 | `dispenser.FCStd` for the FreeCAD GUI, and one STL per part in `export/bottom-cell/` |
| `preview.py` | MuJoCo, numpy | `preview.png`, from the files in `export/bottom-cell/` |

This folder shares no code with [`../02_dual`](../02_dual). The simulation in [`../../07_simulation`](../../07_simulation) reads the same `params.py` (`rail.py`).

This model replaces the earlier one in this folder (a tube over a sliding plate). With the capsule as measured, capsules standing in a tube lean on each other and that design released one capsule in only 43% to 68% of simulated cycles.

## How it works

0. **Loading:** capsules are dropped in at the top of the rails, body to the front, rim in the grooves.
1. **Rest:** the lowest capsule's rim stands on the rocker's shelf: 26 mm wide, 5.5 mm thick, with a shallow hollow across its top (40 mm radius, the ends 2.2 mm higher than the middle) so the rim stays centred. The others stand on it, rim on rim. The grooves are drawn 2.2 mm wide and print about 0.5 mm narrower; a rim is 1.5 mm thick, so two rims cannot stand side by side. If their rolled edges overlap a little where two capsules meet, the second rim sits slightly lower; the horns pass 3.7 mm under it, so they still find the gap. The groove bottoms are 0.6 mm from the rim each side (about 0.35 mm as printed). The lips reach 3.4 mm in from the groove bottoms and cover 2.8 mm of each rim. The foil base bulges about 2 mm out of the rim's face; the front of the back wall is hollow for it: one shallow arc across the whole width, from groove bottom to groove bottom, 2.7 mm deep in the middle, which leaves 0.5 mm behind the belly. No flat strip or edge is left beside it, so a rim touches the wall only at its two outer edges (about 0.2 mm behind the nominal face). The inside follows the capsule with curves: the groove ends are rounded with a 0.75 mm radius, so the curve starts close to the corner, like the rim's rolled edge, and the lips have no tip of their own: their inner face is the start of the guard's wall, so the inside is one smooth surface from the groove to the viewing slot, with only the lip's back edge rounded (1.25 mm) where the rim slides.
2. **Release:** the servo turns the rocker 13° forward. Two horns go in under the second rim and the shelf pulls back: the lowest capsule slides down out of the grooves and the horns hold the rest. Seen from the front each horn fills part of the curved wedge between the lowest two rims, between 12.5 and 17.6 mm from the centre line: its top edge is an arc that follows the second rim, its bottom edge an arc that follows the lowest rim, and the two meet in a thin rounded tip (1.2 mm) pointing to the centre, where the rims touch. The outer end is straight, 11.4 mm tall, with its two corners cut 1 mm flat. On their way in the horns pass at least 1.8 mm from both rims along their whole length, so two rims whose rolled edges overlap a little do not block them; the stack then settles 6 mm onto the top edges, which carry the rim along their length. Their front face leans back, so that swung it stands upright 0.8 mm short of the lips.
3. **Return:** the servo turns back. The shelf returns, the horns withdraw out of the groove, and the stack drops from the horns onto the shelf.

## Parts

| Part | Printed | What it is |
|---|---|---|
| `rails` | yes | Back wall, rim grooves, guard, servo posts, rocker bearings, a sensor tray on each side of the exit, gutters and cable eyes. A 40 mm tall T key slides into the carrier. |
| `servo_clamp` | yes | Removable rear strap across the case. A hook at each end reaches round to the tab's face nearer the shaft and holds it against its post, so the strap alone holds the servo. Use the bottom-cell strap, not the earlier top-cell part. |
| `rocker` | yes | A plate behind the back wall with the shelf at the bottom and two horns at the top. The servo sits in the middle of it: the plate is a frame with an opening round the servo's case, tabs and posts, a slot for the gear boss, and a hub on a web at its left edge (seen from behind), with a pocket for the servo's own plastic arm. Its whole back is one flat face, 8.2 mm behind the plate's front, so it prints lying on it; behind the plate's first 4 mm the bottom edge of the opening slopes down at 45° to clear the lower post and tab when swung. It is held on its axis at both sides: a stub on the end of the hub runs in the saddle, and a boss on the other side bar takes the pivot screw. |
| `stand_base` | yes | Flat 10 mm plate with a 6 mm raised rear seat. Two recessed M4 heads clear the table. |
| `carrier` | yes | Weighed upright with a gusseted shoe on the front end of the cell, closed-bottom T slot, cable comb and flat rear face. |
| `lid` | yes | Cap over the top of the rails, so the top capsule cannot be lifted out. Its plate and skirt follow the rails' outline, tapered guard included. Optional. |
| `rails_test` | yes | A 10 mm piece of the rails, with solid walls. Print it first and slide a capsule through it to check the grooves. |
| `rails_bottom` | yes | Bottom 78 mm of the rails, stopping 2 mm below the key. Hold this two-capsule sample by hand to try the rocker, servo and sensor modules. |
| `servo` | no | Miuzei 9G metal-gear servo behind the back wall, shaft pointing left (seen from behind). Its single arm sits in the rocker's hub; the tabs seat against the posts. |
| `ir_sensor` | no | Two HW-201 IR modules, as bought: one lying in a tray on each side of the exit, facing each other. |
| `electronics` | no | Breadboard on the carrier with the ESP32-C3 and HX711. Drawn as blocks. |
| `load_cell` | no | Horizontal 10 kg bar (75 x 12.65 x 12.65). Rear end bolted from below to the plate; front end bolted from above to the carrier. |

The load cell is the only structural connection between the plate and the carrier.

## Printing

All parts fit a 256 x 256 x 256 mm bed. PLA, 0.4 mm nozzle, 0.2 mm layers. Use 3 perimeters, 4 top and 4 bottom layers, and 15% gyroid infill.

| Part | Print it | Supports | Volume (cm3) |
|---|---|---|---|
| `rails_test` | standing, as exported; draft settings are fine (0.28 mm layers, 2 walls, 10% infill), but keep the outer walls at normal speed | none | |
| `rails_bottom` | standing, as exported, with the settings meant for the rails (the fits are what it tests) | only under the servo posts and the two bearings on the back | 37 |
| `rails` | standing, as exported (250.4 mm tall); use solid infill locally at the two insert posts | under the servo posts, bearings, T key and cable eyes; keep supports out of the insert bores; the sensor trays need none | 124 |
| `rocker` | lying on its flat back, shelf and horns up (23.2 mm tall), with a brim | none from the bed; only a small one under the stub on the hub's end, which starts about 3 mm above the bed. Keep support out of the arm's pocket | 11 |
| `servo_clamp` | flat back on the bed (17.1 x 39.79 mm), hooks up, holes vertical, solid infill | none | 1 |
| `stand_base` | flat bottom on bed, as exported; use reinforced settings below | none; inspect the two counterbore bridges | 68 |
| `carrier` | upright as exported, brim; keep the small contact face on the bed | under the overhanging deck, not in the T slot | 183 |
| `screw_m4x16`, `screw_m4x14` | 2 of each, standing on the head (slot down), 0.08-0.12 mm layers, 100% infill, slow outer walls; print a few spares | none | |
| `lid` | upside down, plate on the bed | none | 9 |

**Structural parts:** start with dry PLA, 8 perimeters and 10 top/bottom layers. Print the small plate solid. Use 40% gyroid for the carrier with a solid modifier through the shoe and gussets. Inspect the web between the 9 mm counterbores and remove any support remnants. Reject rocking, warped or uneven mating faces. Test the T slot and key fit before mounting the cell.

## Hardware

| | Qty | Where |
|---|---|---|
| M4 x 16 screw | 2 | plate into the fixed end of the load cell, from below (printed: `screw_m4x16`) |
| M4 x 14 screw | 2 | carrier into the free end of the load cell, from above (printed: `screw_m4x14`) |
| M3 x 16 screw | 2 | rear strap, 16 mm under head, head up to 6 mm diameter and 3 mm tall |
| M3 heat-set insert | 2 | 5 mm outside diameter, 4 mm long, open through thread; one per post |
| M2 x 8 self-tapping screw | 1 | across the rocker's pocket, behind the blade of the servo's arm |
| servo's single arm and its screw | 1 | supplied with the servo |
| M3 x 12 screw | 1 | the rocker's pivot: through the bearing block on the rails into the boss on the rocker's side bar |
| HW-201 IR module | 2 | one in each tray at the exit, nothing unsoldered |
| 3-wire lead, about 45 cm | 2 | from each module's header to the breadboard |

## Printed screws

`screw_m4x16` and `screw_m4x14` are printed M4 cheese-head screws. Use a 2.5 x 0.4 mm flat blade with a 75 mm shaft (3 mm diameter, handle up to 18 mm). The model allows 6 mm thread engagement. Check the actual threads, hole depth, 10 mm hole spacing and 20 mm lands. Try a printed screw in each end without forcing it.

PLA threads and layer bonds are weak and can creep. Tighten gently by hand only until seated. Replace damaged screws and reject a joint that loosens or rocks. The 10 kg rating is **not** a rating of the printed assembly.

## Servo fit check before printing the full rails

The [Miuzei 9G listing](https://www.amazon.es/dp/B0D7ZW6LSW) identifies the part, but an official dimensioned drawing for this ASIN was not verified. The CAD uses the physical measurements below. Depth is along the shaft, starting at the flat case bottom opposite the arm.

| Dimension (mm) | Previous CAD | Revised CAD |
|---|---:|---:|
| Case width × length × depth | 11.71 × 22.6 × 22.4 | 12.2 × 22.5 × 22.65 |
| Bottom to raised plastic housing | 28.20 | 28.23 |
| Bottom to bare spindle tip | 32.32 | 32.44 |
| Bottom to fitted arm face | 34.25 | 34.40 |
| Tab thickness | 2.5 assumed | 3.0 |
| Bottom to tab face resting on post | 15.6 assumed | **18.0 provisional** |

The 21 mm reading is interpreted as the distance to the far face of the tab, giving 21 minus 3 = 18 mm to the seating face. This moves both post faces 2.4 mm toward the arm. The 27.7 mm hole spacing is still nominal, with ±0.6 mm slots, but the tab screws are no longer used (see [Rear strap](#rear-strap)); the ambiguous 28.28 mm reading was not used for hole spacing.

Print **`rails_bottom`, `rocker` and `servo_clamp` together** as a fit test. With the servo unpowered, seat both tabs flat, check the arm sits naturally in the pocket and check steps 5–7 below without forcing the mechanism. The flat case end should have about 1.1 mm clearance throughout the stroke. If it rubs, measure from that flat end to the **near** wing face, set `servo_tab_from_bottom` in `params.py` to that value and rebuild. Reprint the strap as well: its hooks follow the tabs. The case can move 0.5 mm up or down between the posts, but not along the shaft.

### Rear strap

Use the revised rocker with the taller posts. Its rear crossbar, now level with the rest of the flat back, clears the upper post. The strap is 3 mm thick with two 3.4 mm holes on 31.645 mm centres. At each end an arm runs behind the tab's end to a 2 mm hook, which lies 6 mm forward along the tab's face nearer the shaft, 0.1 mm off it. The posts stop the tabs one way along the shaft, the hooks the other, and the strap holds the case against the posts from behind. The hooks pass 0.65 mm inside the edge of the rocker's opening.

The servo's M2 tab screws are not used. Once the servo is in the rocker, the plate lies 2.75 mm from the tabs and across the line of both screws, and the servo's arm lies across the lower one, so neither screw can be put in or turned. The M2 slots in the posts are left empty; the rails did not change.

Before installing the servo, check your insert maker's pilot specification. The model assumes **4.4 mm diameter x 4.6 mm deep** for the knurled section (`servo_insert_bore` in `params.py`), then a 3.4 mm clearance bore for the remaining screw length. Test on the short print first. Set the inserts flush from behind and let them cool. Check for displaced plastic in the threads and the deeper bore.

After step 7, **before sliding the rails into the carrier**, place the strap across the back of the servo, its hooks forward over the tabs' faces nearer the shaft. Keep the wire outside it. Start both M3 x 16 screws from behind, push the strap towards the flat end of the case so that the hooks bear on the tabs, and tighten alternately just until the case is held. The posts are recessed 0.2 mm from the case; do not bend the strap to close that gap. Check free travel again. The screw tips have 1 mm nominal clearance with the strap against the case.

## Assembly

1. Print `rails_test` and slide a capsule (rim in the grooves) through it. It should fall freely. If it sticks, fix the printer's XY dimensional accuracy before printing the rails. Then print `rails_bottom` and try the rocker, the servo, the pivot screw and the two sensor modules on it (steps 5 to 7 below work on it as on the whole rails).
2. Clear the counterbores. Check that both printed screw heads fit and that the plate lies flat.
3. Place the fixed end on the raised rear seat, arrow down in use. Start both M4 x 16 screws from underneath before seating them alternately. Neither head should touch the table.
4. Rest the carrier shoe on the front land. Fit both M4 x 14 screws from above **before installing the rails**. Check the 6 mm air gaps above and below the middle of the bar.
5. Lay each IR module in its tray, components up, and slide it in until the flanges of its two LEDs meet the block; both modules the same way up. Hold each board down with a small cable tie or a strip of tape round the tray. Plug a 3-wire lead onto each header and press it into the gutter on that side, above the tray.
6. Set the servo to its rest angle. Press its single arm onto the shaft so that it will point straight down when the servo is mounted (the splines only allow steps of about 15°: take the nearest and correct the rest angle in software), and fasten it with the servo's own screw. Then bring the servo into the rocker from behind, through the opening in the plate: the arm's sleeve slides into the slot in the hub and its blade lies against the front wall of the pocket below it. Put the M2 x 8 screw in from the hub's outer end, across the pocket behind the blade.
7. Bring the servo and the rocker in together from behind: the shelf and the horns go into their openings in the back wall, the posts come through the opening in the plate, and the tabs lie against the posts. The case can move 0.5 mm up or down between the posts: hold it where the rocker swings without touching anything (it passes 0.6 mm from the posts and the case) until the strap is on. The stub on the hub drops into the saddle as the rocker goes in. Then put the M3 x 12 pivot screw through the bearing block on the other side and turn it into the boss on the rocker until its head just touches the block, and back it off a quarter turn: the rocker must swing freely. Fit the rear strap now (see [Rear strap](#rear-strap)); it is what holds the servo.
8. Support the carrier by hand. Lower the key into the open top of its track until seated on the stop. Do not force it or lift the unit by the rails; the key is gravity retained.
9. Stick the breadboard to the carrier and route the cables. Leave the drop path open.
10. Fit the lid and tare with empty rails. Remove the lid, load capsules body to the front and replace the lid.


## Guard

The guard follows the capsule's body instead of boxing it in. Seen from above, each wall (2 mm thick) starts at the groove as the lip's inner face, leans in along the side of the body and then along the cone, 0.8 mm from both, and stops level with a point 1.5 mm in front of the nose. There is no flat front: the 7.8 mm gap left between the two walls' rounded ends is the viewing slot, which shows how many capsules are left. It is narrower than a finger and than a capsule's 9.2 mm flat top. The bodies cannot be reached, bent or pulled out, and a capsule only goes in the intended way, rim to the back: the channel is too narrow for it turned round or on end.

The outside is smooth: the four outside corners of the rails, the corner where each wall turns along the cone, and the foot where it stands on the lips are rounded (2 mm radius; 4 mm on the outside of the wall's corner). The lid's outline is rounded the same way.

## Exit sensor

Two whole HW-201 modules, as bought, one on each side of the exit. Each lies flat in a tray that sticks out sideways from the guard, with its two LEDs side by side through two 5.6 mm holes in the guard's wall, 5.5 mm above the bottom of the rails (14.5 mm below the shelf) and 10.7 and 19.7 mm in front of the back wall. A released capsule's body passes between the two modules.

- Both modules go in the same way up. Facing each other, each one's emitter then looks into the other one's receiver, so there are two beams across the exit, one each way, and a capsule cuts both. Each module gives its own output; one is enough, the second is a spare or a cross-check. This arrangement has not been tried: a receiver also sees its own emitter reflected by the capsule, 9 mm beside it, which may weaken the pulse.
- If one module is turned over instead, emitter faces emitter and each module works on reflection only, at 2 to 3 mm from the body, which is closer than these modules are meant for.
- The board rests on 1.5 mm of each long edge, between two walls, with 3 mm free under it for the solder joints. The tray carries 26 mm of the board; the header end sticks out 9.6 mm for the plug. The trays reach 49.8 mm from the centre line and the boards 59.4 mm, beyond the base (34.4 mm): the rails are 99.6 mm wide and the module 118.9 mm over the boards.
- The LED tips stop at least 0.8 mm behind the guard's inner face, so the capsule cannot catch on them.
- The blocks and trays stand on the bottom of the rails, so they print from the build plate without support. The blocks are joined to the lips as well as to the guard's wall.
- The beams are at least 2 mm in front of the shelf and 6 mm below it, so neither the shelf nor the waiting capsule cuts them.
- Turn each trimmer until its output changes only when something is between the modules, and check which level means "capsule" before wiring the interrupt.
- The pulse lasts about as long as the body takes to fall past, some tens of milliseconds. Read it with an interrupt.

## Electronics and cables

Centre the breadboard on the flat rear face of the weighed carrier, 4 mm below the top of the wall, and attach it with double-sided tape. Mount the ESP32-C3 at the bottom with its USB socket down and the HX711 above.

Route the servo and sensor leads over the key to the carrier comb:

| Cable (left and right as seen from the front) | Route on the rails | Comb slot (from behind, left to right) |
|---|---|---|
| right sensor | gutter up the right side, right eye | 1 |
| servo | up behind the rocker, right eye | 2 |
| load cell | slack loop from fixed rear end directly to HX711 | unused (3) |
| left sensor | gutter up the left side, left eye | 4 |

- **Gutters:** 2.6 mm wide, ending 4 mm below the key. Press the sensor leads in from the front, above the trays (three wires, one behind the other).
- **Eyes:** one each side of the key, 8 x 7 mm, with a 1.6 mm slit at the back. The servo plug fits through the opening.
- **Comb:** four slots 5 mm wide and 6 mm deep on the carrier, with 3 mm mouths.
- From the comb the cables go down the back of the wall to the breadboard, a few centimetres below.

Leave flexible loops in the cell lead and external USB lead. A taut cable or a wire trapped against the fixed plate can change the reading. Check that moving each lead slightly does not shift the settled tare.

The simulation draws the cables along this route (`cables()` in `07_simulation/rail.py`), and the USB cable out to the side. They are pictures only: they do not collide and carry no force.

## Weighing

The plate supports the rear 20 mm of the bar. The front 20 mm carries the entire upper assembly. A released capsule leaves the weighed assembly immediately.

- Nominal tare including electronics and carrier: 228 g at the model density, plus 6 g per capsule. Re-tare the finished print; actual infill, hardware and wiring change these estimates.
- Read it at rest, after a release has settled.

## Checks (last build)

`build.py` stops with an error if any of these fails.

- The dimensions are consistent (`Params.check()`).
- No two parts overlap, with the rocker tested at six positions along its swing. It passes 0.8 mm from the edges of its openings.
- The upper assembly clears the plate by 18.65 mm. The cell has 6 mm relief above and below its central span.
- **Nose tilt.** The grooves hold a capsule only by its rim, and the lips cover the rim over a height of 19.5 mm (the rim's chord at the lips' edge). How far the nose can drop is the rim's front-to-back play in the groove over that height. The hollow for the foil bellies in the back wall now stops at the lips' edges (25 mm wide, starting 3 mm inside the lips' edges, and 1.5 mm deep in the middle; the foil's belly is drawn 2.0 mm, so a full belly presses lightly on the wall), so behind the lips the back of the groove is flat. With the hollow across the whole width, as it was, the back of the groove was 0.9 mm deeper at the lips' edges and the nose could drop about 5°. The groove was then also narrowed from 2.5 to 2.2 mm as drawn. Now the nose can drop 0.6° if the groove prints 1.7 mm wide and 2.1° if it prints the full 2.2 mm (`nose_tilt_deg()` in `params.py`). That leaves the 1.5 mm rim 0.2 to 0.7 mm of play: check with `rails_test` that a capsule still falls freely (a 2.2 mm groove printed too tight once before, with an earlier printer setup).
- The sampled rocker swing clears the servo housing and posts by 0.6 mm and the strap and rear screws by 0.65 mm (at the strap's hooks, beside the edge of the plate's opening).
- The servo drives the rocker through its own arm. The weight of the capsules, on the shelf or on the horns, presses the arm's blade against the solid front wall of the pocket, and so does the return stroke. The screw behind the blade only takes the release stroke, which the weight helps.
- The rocker is held on its axis at both sides, so it can only turn about it. On the hub's side the servo's shaft carries it and an 8 mm stub on the end of the hub runs in a saddle on the rails (0.25 mm play, open to the back so the rocker still goes in from behind). On the other side an M3 screw through a bearing block (3.3 mm hole) is screwed into a boss on the rocker and turns with it.
- The estimated centre of mass is 24.1 mm inside the footprint full and 29.1 mm empty. Total estimated mass is 333 g full, excluding fasteners. These are static estimates, not a push or impact test.

Simulation ([`../../07_simulation`](../../07_simulation)`/rail.py`): with the tighter grooves and the guard that follows the body, 30 fills at twice the nominal servo speed (5 each: dropped, stacked, the stack settling 5 mm onto the horns, friction 0.15 and 0.5, and 0.3 mm between the rim and the groove bottom, as it may print) released exactly one capsule in every cycle, with no jam. The full sweep has not been run again with this geometry. Earlier runs with the same horns jammed the servo when the stack settled only 3.5 mm onto them (the horns clip the second rim on their way in). The simulation assumes that one rim cannot pass another, and has no openings in the back wall, which it takes as flat; its capsules have a flat base, and its shelf is a flat box (the rim stands on the flat middle of the real one).

## Size

| | mm |
|---|---|
| Fixed plate, width × depth × height | 68.8 × 85.03 × 16 |
| Top of the rails above the table | 315.44 |
| Bottom of the rails above the table | 65 |
| Width over the sensor boards | 118.9 |
| Modules side by side | 121 apart |

## Open points

- A finger can reach 20 mm up the exit to the lowest capsule. It cannot be pulled out, but it can be dented.
- The HX711 board is drawn at a nominal size (34 x 21 mm, UNMEASURED), and so are the breadboard's thickness and the controller's length. Tape thickness is not modelled.
- Two whole modules facing each other have not been tried: whether a passing capsule changes the outputs cleanly, and the trimmers' range in that arrangement. The modules' mass (6 g for both) is an estimate, and nothing but a tie or tape holds the boards down in their trays.
- The strap's hooks are placed from the tab's seating depth and thickness, which are still provisional. After measuring them, rebuild and reprint the strap.
- The oblong gear housing is 14.8 mm long, with 1.3 mm clearance at each end. The secondary bump diameter remains an estimate (6 mm).
- The arm has a 6.65 mm sleeve, 4.74 mm long, and a 2.08 mm thick blade reaching 18 mm from the axis. The arm face is 6.17 mm above the housing. Blade widths are estimated at 5.6 and 4.0 mm. The pocket has 0.35 mm play; 0.2 mm printed too tight.
- The tab seating depth and thickness need physical confirmation as described above. The capsule shoulder height is also nominal.
- A 10 kg load cell resolves a 6 g capsule less finely than a 1 kg one. Check the reading's noise against half a capsule (3 g) after calibration.

## Regenerate

```
"%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\freecadcmd.exe" build.py
python preview.py
"%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\python.exe" stress.py
```

## How to verify the printed support

Run `stress.py` after rebuilding. It meshes the saved bottom plate with Gmsh and solves linear static elasticity with CalculiX (both bundled with this FreeCAD installation). The underside is fully fixed, not resting loosely. The fixed land receives an equivalent vertical force and bending moment. The nominal case uses the suspended assembly's estimated longitudinal centre of mass. A second case moves all that weight to the front guard. The fitted displacement plane of the seat is projected to two locations; neither number includes bending of the cell or carrier.

| Applied mass | Support motion at free screw pair | At load line |
|---|---:|---:|
| 6 g capsule increment | 0.26 µm | 0.41 µm |
| 255.6 g estimated full | 6.45 µm | 5.79 µm |
| 255.6 g at front guard, numerical sensitivity case | 13.94 µm | 27.15 µm |

Assumed homogeneous effective modulus 1 GPa, Poisson ratio 0.35. Motion scales inversely with modulus and linearly with mass at a given position. The 1.5 and 1 mm seat meshes differed by at most 2.4%. This checks discretisation, not material accuracy. The model omits screw compliance, real contact, infill, layer direction, rocking, temperature, creep and servo impulses. It cannot certify strength or a cell-to-support stiffness ratio. Weigh the actual suspended parts; the CAD mass uses an estimated density.

**Printer-only functional test:** leave the wiring slack, warm up the electronics, calibrate once with known masses, then disable auto-tare. Record settled readings for ten cycles from empty to six capsules and back, one at a time. Compare with independently known masses, not an assumed 6 g each. Repeat with the servo operating, after a one-hour full hold and after 24 hours. Inspect screw seating, clearance and rocking each time. Aim for less than 1 g absolute error including drift and return-to-zero error; reject any settled error reaching half the smallest capsule step. Do not proof-load the print to 10 kg.

**To isolate flexure:** a reliable reading alone cannot establish which part bends. With independent non-contact metrology referenced to the table, measure vertical changes at two points on the fixed end and one at the free mount under the same load step. Extrapolate the fixed-end line to the free mount: `support = d1 + (d2 - d1) * (yFree - y1) / (y2 - y1)`. Cell bend is `dFree - support`. Suggested acceptance: `abs(support) <= 0.1 * abs(cell bend)` including measurement uncertainty. Use the largest available fixed-land spacing; projection magnifies noise. If the instrument cannot resolve that limit or the cell deflection is unknown, report the ratio as unverified.
