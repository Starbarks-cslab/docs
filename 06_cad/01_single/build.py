"""Build the single capsule dispenser from params.py and check it.

Run with FreeCAD's command-line interpreter:

    freecadcmd build.py

Writes an assembly (`dispenser.FCStd`, open it in the FreeCAD GUI) and one STL per
part in `export/`. Exits with an error, and writes nothing, if:

- the dimensions are inconsistent (`Params.check()`);
- any two solid parts overlap, with the rocker tested along its swing;
- the weighed parts (rails, rocker, servo, capsules) touch anything other than the
  load cell, or come closer than 5 mm to the stand (it would disturb the weighing);
- the module could tip over: full or empty, the centre of mass must be at least
  10 mm inside the stand's footprint.

Every part is an exact solid made of boxes, cylinders and flat-sided wedges.
"""

import math
import os
import sys


def _here():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        for arg in sys.argv:
            if os.path.basename(arg) == "build.py":
                return os.path.dirname(os.path.abspath(arg))
        return os.getcwd()


HERE = _here()
sys.path.insert(0, HERE)

import FreeCAD as App  # noqa: E402
import MeshPart  # noqa: E402
import Part  # noqa: E402
import numpy as np  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402

from params import P  # noqa: E402

Z = V(0, 0, 1)
TIP_MARGIN = 10.0          # mm, centre of mass inside the footprint
STAND_GAP = 5.0            # mm, least distance from the weighed parts to the stand
SWING_STEPS = 5            # the rocker is tested at this many steps of its swing
PRINTED = ("rails", "rocker", "stand")
PICTURED = ("capsule", "servo", "load_cell", "ir_sensor", "breadboard", "mcu")  # exported for pictures only
BOUGHT = ("servo", "load_cell", "ir_sensor", "breadboard", "mcu")
X = V(1, 0, 0)


def cyl(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl_x(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), X)


def cyl_y(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def prism_x(points_yz, x0, x1):
    """Polygon in the yz plane, extruded along x."""
    pts = [V(x0, y, z) for y, z in points_yz]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(V(x1 - x0, 0, 0))


class Module:
    """The parts of the dispenser for parameters `p`. The rocker is drawn at rest."""

    def __init__(self, p):
        self.p = p

    def capsule(self):
        """One capsule with its rim on z = 0 and its axis on the z axis."""
        p = self.p
        s = cyl(p.capsule_rim_d / 2, 0, p.capsule_rim_t)
        pts = p.capsule_profile()
        for (ra, ha), (rb, hb) in zip(pts, pts[1:]):
            s = s.fuse(Part.makeCone(ra, rb, hb - ha, V(0, 0, ha)))
        return s.removeSplitter()

    def capsules(self):
        """The full stack: on their side, rims in the grooves, the lowest on the shelf."""
        p = self.p
        one = self.capsule()
        one.rotate(V(0, 0, 0), X, -90)  # axis to the front
        out = []
        for k in range(p.n_capsules):
            c = one.copy()
            c.translate(V(0, (p.groove_w - p.capsule_rim_t) / 2, p.rim_r + k * p.pitch))
            out.append(c)
        return Part.makeCompound(out)

    def rails(self):
        """Back wall, grooves, guard, the servo posts and the block that sits on the
        load cell, as one piece."""
        p = self.p
        z0, z1, hx, gx = p.rail_z0, p.rail_z1, p.rails_hx, p.groove_hx
        r = box(-hx, hx, -p.back_t, 0, z0, z1)
        for s in (-1, 1):
            for a, b, y0, y1 in ((gx, hx, 0, p.guard_y1),                            # side wall
                                 (p.slot_hx, gx, p.groove_w, p.lip_y1),              # lip
                                 (p.guard_slot_w / 2, hx, p.guard_y0, p.guard_y1)):  # cover
                x0, x1 = sorted((s * a, s * b))
                r = r.fuse(box(x0, x1, y0, y1, z0, z1))
        # Openings in the back wall for the shelf and the pins.
        w = p.window_play
        za, zb = p.shelf_window_z
        r = r.cut(box(-p.shelf_hw - w, p.shelf_hw + w, -p.back_t - 1, 0, za, zb))
        za, zb = p.pin_window_z
        for s in (-1, 1):
            r = r.cut(box(s * p.pin_x - p.pin_r - w, s * p.pin_x + p.pin_r + w, -p.back_t - 1, 0, za, zb))
        # Exit sensor: a cradle on the back of the wall for the board, and two holes
        # through the wall for its LEDs.
        cx, by0, by1 = p.ir_cradle_hx, p.ir_board_y[0] + p.ir_cradle_free, -p.back_t
        zb = p.ir_board_z0
        for s in (-1, 1):
            x0, x1 = sorted((s * (cx - p.ir_cradle_ledge), s * (cx + p.ir_cradle_wall)))
            r = r.fuse(box(x0, x1, by0, p.ir_board_y[1], zb - p.ir_cradle_below, zb))   # ledge, under the board only
            x0, x1 = sorted((s * cx, s * (cx + p.ir_cradle_wall)))
            r = r.fuse(box(x0, x1, by0, by1, zb - p.ir_cradle_below, zb + p.ir_cradle_above))  # wall
        r = r.fuse(box(-cx, cx, by0, by0 + 4.0, zb - p.ir_cradle_below, zb - 1.5))      # tie across the far end
        for s in (-1, 1):
            r = r.cut(cyl_y(p.ir_hole_d / 2, -p.back_t - 1, 0, s * p.ir_led_x, p.ir_z))

        # The back wall carried sideways, and two posts for the servo's tabs.
        px0, px1 = p.servo_post_x
        r = r.fuse(box(hx, px1, -p.back_t, 0, *p.flange_z))
        for za, zb in ((p.servo_tab_z[0], p.servo_body_z[0] - 0.5), (p.servo_body_z[1] + 0.5, p.servo_tab_z[1])):
            r = r.fuse(box(px0, px1, p.servo_body_y[0], -p.back_t, za, zb))
        for z in p.servo_tab_holes_z:
            r = r.cut(cyl_x(0.9, px0 - 1, px1 - 2, p.pivot_y, z))

        # Block that sits on the free end of the load cell; M4 screws from above.
        bx = p.lc_w / 2 + p.lc_block_side
        top = p.lc_top_z + p.lc_block_t
        y0 = p.lc_y1 - p.lc_pad_l
        r = r.fuse(box(-bx, bx, y0, -p.back_t, p.lc_top_z, top))
        reach = -p.back_t - y0
        for s in (-1, 1):  # a gusset each side, clear of the screws
            x0, x1 = sorted((s * (bx - 4.0), s * bx))
            r = r.fuse(prism_x([(-p.back_t, top), (y0, top), (-p.back_t, top + reach)], x0, x1))
        for y in p.lc_free_holes_y:
            r = r.cut(cyl(2.25, p.lc_top_z - 1, top + 1, 0, y))
        return r.removeSplitter()

    def rocker(self, deg=0.0):
        """Arm, shelf, two pins and the hub, turned `deg` forward about the servo shaft."""
        p = self.p
        ya, yb = p.arm_y
        s = box(-p.arm_hx, p.arm_hx, ya, yb, -p.shelf_t, p.arm_z1)
        s = s.fuse(box(-p.shelf_hw, p.shelf_hw, yb, p.shelf_front, -p.shelf_t, 0))
        for side in (-1, 1):
            s = s.fuse(cyl_y(p.pin_r, yb - 0.5, p.pin_tip, side * p.pin_x, p.pin_rest_z))
        s = s.fuse(cyl_x(p.hub_r, p.hub_x[0], p.hub_x[1], p.pivot_y, p.pivot_z))
        s = s.cut(cyl_x(2.5, p.servo_shaft_tip_x - 0.1, p.hub_x[1] + 1, p.pivot_y, p.pivot_z))
        s = s.removeSplitter()
        if deg:
            s.rotate(V(0, p.pivot_y, p.pivot_z), X, -deg)
        return s

    def servo(self):
        """Bought part, as a block: body, tabs and shaft."""
        p = self.p
        s = box(*p.servo_body_x, *p.servo_body_y, *p.servo_body_z)
        s = s.fuse(box(*p.servo_tab_x, *p.servo_body_y, *p.servo_tab_z))
        return s.fuse(cyl_x(2.4, p.servo_shaft_tip_x, p.servo_body_x[0], p.pivot_y, p.pivot_z))

    def ir_sensor(self):
        """Bought part, as a block: the board and its two LEDs."""
        p = self.p
        y0, y1 = p.ir_board_y
        s = box(-p.ir_board_w / 2, p.ir_board_w / 2, y0, y1, p.ir_board_z0, p.ir_board_z0 + p.ir_board_t)
        for side in (-1, 1):
            s = s.fuse(cyl_y(p.ir_led_d / 2, y1, -p.ir_tip, side * p.ir_led_x, p.ir_z))
        return s

    def load_cell(self):
        """Bought part, as a block, along y."""
        p = self.p
        return box(-p.lc_w / 2, p.lc_w / 2, p.lc_y0, p.lc_y1, p.lc_bottom_z, p.lc_top_z)

    def stand(self):
        """Base, back wall and the arm under the fixed end of the load cell, as one piece."""
        p = self.p
        x0, x1 = p.stand_x
        y0 = p.stand_back_y
        s = box(x0, x1, y0, p.stand_base_y, p.ground_z, p.ground_z + p.stand_base_t)
        s = s.fuse(box(x0, x1, y0, y0 + p.stand_wall_t, p.ground_z, p.lc_bottom_z))
        s = s.fuse(box(-p.stand_arm_hx, p.stand_arm_hx, y0, p.stand_arm_y1, p.lc_bottom_z - p.stand_arm_t, p.lc_bottom_z))
        for y in p.lc_fixed_holes_y:  # M5 screws from below
            s = s.cut(cyl(2.75, p.lc_bottom_z - p.stand_arm_t - 1, p.lc_bottom_z + 1, 0, y))
        # Frame on the wall for the breadboard: a ledge under it and a ridge each side.
        f, w = p.bb_fit, p.bb_frame_w
        ya, yb = p.bb_y[0], p.bb_y[0] + p.bb_frame_h
        s = s.fuse(box(p.bb_x[0] - f - w, p.bb_x[1] + f + w, ya, yb, p.bb_z[0] - f - w, p.bb_z[0] - f))
        for x0, x1 in ((p.bb_x[0] - f - w, p.bb_x[0] - f), (p.bb_x[1] + f, p.bb_x[1] + f + w)):
            s = s.fuse(box(x0, x1, ya, yb, p.bb_z[0] - f - w, p.bb_z[1]))
        # Gap in the ledge for the USB plug.
        mid = sum(p.bb_x) / 2
        s = s.cut(box(mid - 8, mid + 8, ya, yb + 1, p.bb_z[0] - f - w - 1, p.bb_z[0] - f + 0.01))
        return s.removeSplitter()

    def breadboard(self):
        """Bought part, as a block, stuck to the wall by its adhesive back."""
        p = self.p
        return box(*p.bb_x, *p.bb_y, *p.bb_z)

    def mcu(self):
        """Bought part, as a block: the controller at the lower end of the breadboard,
        its USB socket just past the end."""
        p = self.p
        mid = sum(p.bb_x) / 2
        z0 = p.bb_z[0] - 1.5
        return box(mid - p.mcu_w / 2, mid + p.mcu_w / 2, p.bb_y[1], p.bb_y[1] + p.mcu_t, z0, z0 + p.mcu_l)


def centre_of_mass(shape):
    """Centre of mass of a shape made of one or more solids."""
    solids = shape.Solids
    total = sum(s.Volume for s in solids)
    return sum((np.array(tuple(s.CenterOfMass)) * s.Volume for s in solids), np.zeros(3)) / total


def gap(a, b):
    return a.distToShape(b)[0]


def build(p):
    """Build, check and write the dispenser. Returns the list of problems found."""
    problems = p.check()
    if problems:
        return problems
    m = Module(p)

    fixed = {"rails": m.rails(), "servo": m.servo(), "load_cell": m.load_cell(), "stand": m.stand(),
             "ir_sensor": m.ir_sensor(), "breadboard": m.breadboard(), "mcu": m.mcu()}
    capsules = m.capsules()
    placed = {**fixed, "rocker": m.rocker(), "capsules": capsules}
    for name in PRINTED:
        if not placed[name].isValid():
            problems.append(f"{name}: geometry is not a valid solid")

    # No two solid parts may share volume: everything at rest, then the rocker
    # against the fixed parts along its swing.
    def overlaps(parts, others, where):
        for a, sa in parts.items():
            for b, sb in others.items():
                if others is not parts or a < b:
                    v = sa.common(sb).Volume
                    if v > 1e-3:
                        problems.append(f"{a} and {b} overlap by {v:.1f} mm3 ({where})")

    overlaps(placed, placed, "at rest")
    rocker_rails = gap(placed["rocker"], fixed["rails"])
    rocker_sensor = gap(placed["rocker"], fixed["ir_sensor"])
    for step in range(1, SWING_STEPS + 1):
        deg = step * p.swing_deg / SWING_STEPS
        rocker = m.rocker(deg)
        overlaps({"rocker": rocker}, fixed, f"servo at {deg:g} degrees")
        rocker_rails = min(rocker_rails, gap(rocker, fixed["rails"]))
        rocker_sensor = min(rocker_sensor, gap(rocker, fixed["ir_sensor"]))

    # The weighing path: everything hangs from the free end of the load cell.
    weighed = ("rails", "rocker", "servo", "ir_sensor", "capsules")
    clearance = {"rails to load cell": gap(fixed["rails"], fixed["load_cell"]),
                 "load cell to stand": gap(fixed["load_cell"], fixed["stand"]),
                 "weighed parts to stand": min(gap(placed[n], fixed[s]) for n in weighed
                                               for s in ("stand", "breadboard", "mcu")),
                 "rocker to rails (whole swing)": rocker_rails,
                 "rocker to load cell": gap(placed["rocker"], fixed["load_cell"]),
                 "servo to rails": gap(fixed["servo"], fixed["rails"]),
                 "rocker to exit sensor (whole swing)": rocker_sensor,
                 "servo to load cell": gap(fixed["servo"], fixed["load_cell"])}
    if clearance["rails to load cell"] > 1e-6:
        problems.append("the rails do not sit on the load cell")
    if clearance["load cell to stand"] > 1e-6:
        problems.append("the load cell does not sit on the stand")
    for name, least in (("weighed parts to stand", STAND_GAP), ("rocker to rails (whole swing)", 0.5),
                        ("rocker to load cell", 5.0), ("servo to load cell", 3.0),
                        ("rocker to exit sensor (whole swing)", 1.0)):
        if clearance[name] < least:
            problems.append(f"{name}: {clearance[name]:.2f} mm, needs {least:.2f} mm")
    if abs(fixed["stand"].BoundBox.ZMin - p.ground_z) > 1e-6:
        problems.append("stand bottom is not on the table")

    # Tipping: centre of mass against the stand's footprint (a rectangle).
    density = p.print_density / 1000.0  # g/mm3
    parts = [(placed[n].Volume * density, centre_of_mass(placed[n])) for n in PRINTED]
    parts.append((p.servo_mass_g, centre_of_mass(placed["servo"])))
    parts.append((p.lc_mass_g, centre_of_mass(placed["load_cell"])))
    parts.append((p.ir_mass_g, centre_of_mass(placed["ir_sensor"])))
    parts.append((p.bb_mass_g, centre_of_mass(placed["breadboard"])))
    tipping = {}
    for label, n in (("full", p.n_capsules), ("empty", 0)):
        loaded = parts + [(p.capsule_mass_g * n, centre_of_mass(capsules))]
        mass = sum(w for w, _ in loaded)
        com = sum(w * c for w, c in loaded) / mass
        margin = min(com[0] - p.stand_x[0], p.stand_x[1] - com[0], com[1] - p.stand_back_y, p.stand_base_y - com[1])
        tipping[label] = (mass, com, margin)
        if margin < TIP_MARGIN:
            problems.append(f"{label}: centre of mass is only {margin:.1f} mm inside the footprint")
    on_cell = sum(placed[n].Volume * density for n in ("rails", "rocker")) + p.servo_mass_g + p.ir_mass_g

    print()
    print(f"{'part':<10} {'x':>7} {'y':>7} {'z':>7}  {'volume cm3':>10}")
    for name in (*PRINTED, *BOUGHT):
        shape = placed[name]
        bb = shape.BoundBox
        print(f"{name:<10} {bb.XLength:7.1f} {bb.YLength:7.1f} {bb.ZLength:7.1f}  {shape.Volume / 1000:10.1f}")
    print()
    print("clearances (mm):")
    for name, value in clearance.items():
        print(f"  {name:<30} {value:6.2f}")
    print(f"on the load cell: {on_cell:.0f} g empty, {on_cell + p.n_capsules * p.capsule_mass_g:.0f} g full "
          f"(at {p.print_density} g/cm3)")
    print("centre of mass inside the footprint:")
    for label, (mass, com, margin) in tipping.items():
        print(f"  {label:<6} {mass:6.0f} g at ({com[0]:6.1f}, {com[1]:6.1f}, {com[2]:6.1f}), {margin:5.1f} mm inside")
    print(f"modules side by side: {p.module_pitch:g} mm apart; top of the rails "
          f"{p.rail_z1 - p.ground_z:g} mm above the table")
    if problems:
        return problems

    doc = App.newDocument("dispenser")
    for name, shape in placed.items():
        doc.addObject("Part::Feature", name).Shape = shape
    doc.recompute()
    assembly = os.path.join(HERE, "dispenser.FCStd")
    if os.path.exists(assembly):
        os.remove(assembly)  # otherwise FreeCAD keeps the old one as a .FCBak next to it
    doc.saveAs(assembly)

    out = os.path.join(HERE, "export")
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):
        os.remove(os.path.join(out, old))  # parts of an earlier design
    to_export = {name: placed[name] for name in (*PRINTED, *BOUGHT)}
    to_export["capsule"] = m.capsule()
    for name, shape in to_export.items():
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2)
        mesh.write(os.path.join(out, name + ".stl"))
    print(f"OK: no overlaps, weighed parts free; wrote dispenser.FCStd and {len(to_export)} STL files "
          f"({len(PRINTED)} to print, {len(PICTURED)} for pictures)")
    return []


def main():
    problems = build(P)
    if problems:
        print("FAILED:")
        for problem in problems:
            print("  -", problem)
        sys.stdout.flush()  # freecadcmd drops buffered output on exit
        sys.exit(1)
    sys.stdout.flush()


main()
