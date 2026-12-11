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

Every part is an exact solid made of boxes, cylinders and flat-sided wedges. With
`lighten` on in params.py, the panels get open lattices (diamond holes in the rails,
the lid and the tray, triangular trusses in the stand); it is off, and the parts are
solid.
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
PRINTED = ("rails", "rocker", "stand_base", "stand_wall", "stand_arm", "tray", "lid")
PICTURED = ("capsule", "servo", "load_cell", "ir_sensor")  # exported for pictures only
BOUGHT = ("servo", "load_cell", "ir_sensor")
WEIGHED = ("rails", "rocker", "servo", "ir_sensor", "capsules", "lid")
X = V(1, 0, 0)
TEST_Z = (110.0, 125.0)    # the short piece of rails printed first, to try the grooves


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


def _point(plane, u, v, w):
    """A point given in the coordinates of a plane: (u, v) in the plane, w across it."""
    return {"xz": V(u, w, v), "yz": V(w, u, v), "xy": V(u, v, w)}[plane]


def prism(points_uv, plane, w0, w1):
    """Polygon in a plane ('xz', 'yz' or 'xy'), extruded across it from w0 to w1."""
    pts = [_point(plane, u, v, w0) for u, v in points_uv]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(_point(plane, 0, 0, w1 - w0))


def diamonds(u0, u1, v0, v1, d, pitch):
    """Diamond holes, corner to corner `d`, in a centred grid that fills the rectangle:
    a list of polygons."""
    cu, cv, h = (u0 + u1) / 2, (v0 + v1) / 2, d / 2
    nu, nv = int((u1 - u0) / pitch) + 2, int((v1 - v0) / pitch) + 2
    out = []
    for i in range(-2 * nu, 2 * nu + 1):
        for j in range(-2 * nv, 2 * nv + 1):
            if (i + j) % 2:
                continue
            u, v = cu + i * pitch / 2, cv + j * pitch / 2
            if u0 + h <= u <= u1 - h and v0 + h <= v <= v1 - h:
                out.append([(u - h, v), (u, v - h), (u + h, v), (u, v + h)])
    return out


def truss(u0, u1, v0, v1, cols, rows, rib, keep=()):
    """Triangular holes that leave a truss of ribs `rib` wide in the rectangle: a list of
    polygons. Each row is cut into triangles pointing up and down, with a half triangle
    at each end. Triangles that come near a circle in `keep` ((u, v, r) each) are left
    solid."""
    w, h = (u1 - u0) / cols, (v1 - v0) / rows
    out = []
    for r in range(rows):
        lo, hi = v0 + r * h, v0 + (r + 1) * h
        if r % 2:
            lo, hi = hi, lo  # alternate rows point the other way, so the ribs line up
        xs = [u0 + i * w for i in range(cols + 1)]
        mids = [x + w / 2 for x in xs[:-1]]
        tris = [[(xs[i], lo), (xs[i + 1], lo), (mids[i], hi)] for i in range(cols)]
        tris += [[(mids[i], hi), (mids[i + 1], hi), (xs[i + 1], lo)] for i in range(cols - 1)]
        tris += [[(u0, lo), (mids[0], hi), (u0, hi)], [(u1, lo), (u1, hi), (mids[-1], hi)]]
        for tri in tris:
            t = inset(tri, rib / 2)
            if t is None:
                continue
            if any(min(math.hypot(px - ku, py - kv) for px, py in t) < kr + rib
                   or (min(p[0] for p in t) < ku < max(p[0] for p in t)
                       and min(p[1] for p in t) < kv < max(p[1] for p in t)) for ku, kv, kr in keep):
                continue
            out.append(t)
    return out


def inset(tri, d):
    """A triangle shrunk by `d` on every side (about its incentre), or None if too small."""
    (ax, ay), (bx, by), (cx, cy) = tri
    a, b, c = math.dist(tri[1], tri[2]), math.dist(tri[0], tri[2]), math.dist(tri[0], tri[1])
    s = (a + b + c) / 2
    area = abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2
    r = area / s
    if r - d < 1.5:
        return None
    ix, iy = (a * ax + b * bx + c * cx) / (2 * s), (a * ay + b * by + c * cy) / (2 * s)
    k = (r - d) / r
    return [(ix + (x - ix) * k, iy + (y - iy) * k) for x, y in tri]


def corner_round(cx, cy, dx, dy, r, n=12):
    """The sliver between a square corner at (cx, cy) and a quarter circle of radius r
    that rounds it, as a polygon in the plane. (dx, dy), each +1 or -1, point from the
    corner along its two sides."""
    qx, qy = cx + dx * r, cy + dy * r
    a0 = math.atan2(-dy, 0.0)        # from the centre to the point on the first side
    a1 = math.atan2(0.0, -dx)        # from the centre to the point on the second side
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    arc = [(qx + r * math.cos(a0 + d * k / n), qy + r * math.sin(a0 + d * k / n)) for k in range(n + 1)]
    return [(cx, cy)] + arc


def cut_holes(shape, polys, plane, w0, w1):
    """Cut the polygons, extruded across the plane from w0 to w1, out of the shape."""
    if not polys:
        return shape
    return shape.cut(Part.makeCompound([prism(q, plane, w0, w1) for q in polys]))


class Module:
    """The parts of the dispenser for parameters `p`. The rocker is drawn at rest.
    With `lighten` false the panels are left solid (to compare the volumes)."""

    def __init__(self, p, lighten=None):
        self.p = p
        self.lighten = p.lighten if lighten is None else lighten

    def _diamonds(self, shape, u0, u1, v0, v1, plane, w0, w1):
        p = self.p
        if not self.lighten:
            return shape
        m = p.diamond_margin
        return cut_holes(shape, diamonds(u0 + m, u1 - m, v0 + m, v1 - m, p.diamond_d, p.diamond_pitch), plane, w0, w1)

    def capsule(self):
        """One capsule with its rim on z = 0 and its axis on the z axis."""
        p = self.p
        s = cyl(p.capsule_rim_d / 2, 0, p.capsule_rim_t)
        pts = p.capsule_profile()
        for (ra, ha), (rb, hb) in zip(pts, pts[1:]):
            s = s.fuse(Part.makeCone(ra, rb, hb - ha, V(0, 0, ha)))
        # The foil's belly: a shallow dome on the rim's face, over the opening.
        a, h = p.capsule_body_d_rim / 2, p.capsule_belly_h
        R = (a * a + h * h) / (2 * h)
        dome = Part.makeSphere(R, V(0, 0, R - h)).common(cyl(a, -h, 0))
        return s.fuse(dome).removeSplitter()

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
        # Recess down the front face of the back wall for the foil bellies: a shallow
        # arc, like the belly.
        R, bx = p.recess_r, p.belly_hx
        arc = [(x, R - p.belly_recess - math.sqrt(R * R - x * x))
               for x in (bx * (2 * k / 40 - 1) for k in range(41))]
        r = r.cut(prism(arc + [(bx, 0.5), (-bx, 0.5)], "xy", z0 - 1, z1 + 1))
        # Rounded groove ends (filled in) and half-round lip tips (cut away).
        g, t = p.groove_fillet, p.lip_tip_r
        for s in (-1, 1):
            for cy, dy in ((0.0, 1), (p.groove_w, -1)):
                r = r.fuse(prism(corner_round(s * gx, cy, -s, dy, g), "xy", z0, z1))
            for cy, dy in ((p.groove_w, 1), (p.lip_y1, -1)):
                r = r.cut(prism(corner_round(s * p.slot_hx, cy, s, dy, t), "xy", z0 - 1, z1 + 1))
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
        for za, zb in ((p.flange_z[0], p.servo_body_z[0] - 0.5), (p.servo_body_z[1] + 0.5, p.flange_z[1])):
            r = r.fuse(box(px0, px1, p.servo_body_y[0], -p.back_t, za, zb))
        for z in p.servo_tab_holes_z:  # slots for M2 self-tapping screws
            t = p.servo_tab_slot
            r = r.cut(cyl_x(0.9, px0 - 1, px1 - 2, p.pivot_y, z - t))
            r = r.cut(cyl_x(0.9, px0 - 1, px1 - 2, p.pivot_y, z + t))
            r = r.cut(box(px0 - 1, px1 - 2, p.pivot_y - 0.9, p.pivot_y + 0.9, z - t, z + t))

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
            r = r.cut(cyl(p.lc_screw_clear_d / 2, p.lc_top_z - 1, top + 1, 0, y))

        # Lattices: diamond holes in the side walls (between the lips and the cover) and
        # in the cover. The back wall, the grooves and the lips stay solid: the capsules
        # slide on them. The top is left solid where the lid's skirt goes.
        za, zb = z0, z1 - p.lid_skirt
        r = self._diamonds(r, p.lip_y1, p.guard_y0, za, zb, "yz", -hx - 1, hx + 1)
        for s in (-1, 1):
            u0, u1 = sorted((s * p.guard_slot_w / 2, s * gx))
            r = self._diamonds(r, u0, u1, za, zb, "xz", p.guard_y0 - 1, p.guard_y1 + 1)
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
        s = s.cut(cyl_x(p.spline_hole_d / 2, p.servo_shaft_tip_x - 0.1, p.hub_x[1] + 1, p.pivot_y, p.pivot_z))
        # Lock screw: M2 self-tapping, from above, onto the spline.
        xm = (p.servo_shaft_tip_x + p.hub_x[1]) / 2
        s = s.cut(cyl(p.lock_screw_d / 2, p.pivot_z, p.pivot_z + p.hub_r + 1, xm, p.pivot_y))
        s = s.removeSplitter()
        if deg:
            s.rotate(V(0, p.pivot_y, p.pivot_z), X, -deg)
        return s

    def servo(self):
        """Bought part, as a block: body, tabs and shaft."""
        p = self.p
        s = box(*p.servo_body_x, *p.servo_body_y, *p.servo_body_z)
        s = s.fuse(box(*p.servo_tab_x, *p.servo_body_y, *p.servo_tab_z))
        s = s.fuse(cyl_x(p.servo_boss_d / 2, p.servo_boss_top_x, p.servo_body_x[0], p.pivot_y, p.pivot_z))
        return s.fuse(cyl_x(p.servo_spline_d / 2, p.servo_shaft_tip_x, p.servo_boss_top_x, p.pivot_y, p.pivot_z))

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
        """The stand as it stands assembled: base and wall together."""
        return self.stand_base().fuse(self.stand_wall()).fuse(self.stand_arm()).removeSplitter()

    def dovetail(self, cx, play):
        """A dovetail along y under the wall, centred at x = cx, with `play` added on the
        flanks and under the tip (0 for the tenon, dovetail_play for the groove)."""
        p = self.p
        zt = p.ground_z + p.stand_base_t
        a, b, d = p.dovetail_w / 2 + play, p.dovetail_tip_hw + play, p.dovetail_depth + play
        return [(cx - a, zt + (0.01 if play else 0)), (cx + a, zt + (0.01 if play else 0)),
                (cx + b, zt - d), (cx - b, zt - d)]

    def stand_base(self):
        """The base: a flat plate with the two dovetail grooves at the back, open at the
        back edge and closed at the front of the wall, and holes for the tray's pegs."""
        p = self.p
        x0, x1 = p.stand_x
        y0 = p.stand_back_y
        s = box(x0, x1, y0, p.stand_base_y, p.ground_z, p.ground_z + p.stand_base_t)
        for cx in p.dovetail_x:
            groove = self.dovetail(cx, p.dovetail_play)
            # The groove's top edge is widened a little past the top face so the slicer
            # keeps a clean edge.
            s = s.cut(prism(groove, "xz", y0 - 1, y0 + p.stand_wall_t + p.dovetail_play))
        for x, y in self.peg_xy():
            s = s.cut(cyl(p.peg_d / 2 + p.fit / 2, p.ground_z - 1, p.ground_z + p.stand_base_t + 1, x, y))
        if self.lighten:
            m, base_top = p.truss_margin, p.ground_z + p.stand_base_t
            keep = [(x, y, p.peg_d / 2 + 3.0) for x, y in self.peg_xy()]
            holes = truss(x0 + m, x1 - m, y0 + p.stand_wall_t + m, p.stand_base_y - m, 3, 6, p.truss_rib, keep)
            s = cut_holes(s, holes, "xy", p.ground_z - 1, base_top + 1)
        return s.removeSplitter()

    def arm_dovetail(self, play):
        """The arm's dovetail as a polygon in the xy plane (it runs along z): narrow at the
        wall's front face, wide inside the wall. `play` as for `dovetail`."""
        p = self.p
        yf = p.stand_back_y + p.stand_wall_t
        a = p.arm_tenon_w / 2 + play
        b = p.arm_tenon_w / 2 + p.arm_tenon_depth * math.tan(math.radians(p.dovetail_deg)) + play
        d = p.arm_tenon_depth + play
        e = 0.01 if play else 0.0
        return [(-a, yf + e), (a, yf + e), (b, yf - d), (-b, yf - d)]

    def arm_z0(self):
        """Bottom of the arm's dovetail, where it rests on the end of its groove."""
        p = self.p
        return p.lc_bottom_z - p.stand_arm_t - p.arm_tenon_below

    def stand_wall(self):
        """The back wall, standing on the base, with the two dovetail tenons under it and
        the groove for the arm down its front. Prints lying on its back."""
        p = self.p
        x0, x1 = p.stand_x
        y0 = p.stand_back_y
        zt = p.ground_z + p.stand_base_t
        s = box(x0, x1, y0, y0 + p.stand_wall_t, zt, p.lc_bottom_z)
        for cx in p.dovetail_x:
            s = s.fuse(prism(self.dovetail(cx, 0.0), "xz", y0, y0 + p.stand_wall_t))
        s = s.cut(prism(self.arm_dovetail(p.dovetail_play), "xy", self.arm_z0() - p.dovetail_play, p.lc_bottom_z + 1))
        if self.lighten:
            m = p.truss_margin
            holes = truss(x0 + m, x1 - m, zt + m, self.arm_z0() - m, 3, 4, p.truss_rib)
            s = cut_holes(s, holes, "xz", y0 - 1, y0 + p.stand_wall_t + 1)
        return s.removeSplitter()

    def stand_arm(self):
        """The arm under the fixed end of the load cell, with its dovetail. Prints standing
        on its top face (the face the load cell sits on)."""
        p = self.p
        yf = p.stand_back_y + p.stand_wall_t
        s = box(-p.stand_arm_hx, p.stand_arm_hx, yf, p.stand_arm_y1, p.lc_bottom_z - p.stand_arm_t, p.lc_bottom_z)
        s = s.fuse(prism(self.arm_dovetail(0.0), "xy", self.arm_z0(), p.lc_bottom_z))
        for y in p.lc_fixed_holes_y:  # M4 screws from below
            s = s.cut(cyl(p.lc_screw_clear_d / 2, p.lc_bottom_z - p.stand_arm_t - 1, p.lc_bottom_z + 1, 0, y))
        return s.removeSplitter()

    # --- Lid and tray ---------------------------------------------------------------
    def tray_box(self):
        """Outer x0, x1, y0, y1 of the tray."""
        p = self.p
        hx = p.rails_hx + 3.0
        return (-hx, hx, -p.back_t - p.tray_back, p.stand_base_y - p.tray_front_room)

    def peg_xy(self):
        x0, x1, y0, y1 = self.tray_box()
        return [(0.0, y0 + 8.0), (0.0, y1 - 8.0)]

    def tray(self):
        """A tray on the base under the exit, with a low front, located by two pegs."""
        p = self.p
        x0, x1, y0, y1 = self.tray_box()
        zf = p.ground_z + p.stand_base_t
        w = p.tray_wall
        t = box(x0, x1, y0, y1, zf, zf + p.tray_floor + p.tray_h)
        t = t.cut(box(x0 + w, x1 - w, y0 + w, y1 - w, zf + p.tray_floor, zf + p.tray_floor + p.tray_h + 1))
        t = t.cut(box(x0 - 1, x1 + 1, y1 - w - 1, y1 + 1, zf + p.tray_floor + p.tray_front_h, zf + p.tray_h + 10))
        for x, y in self.peg_xy():
            t = t.fuse(cyl(p.peg_d / 2, zf - p.stand_base_t + 0.5, zf, x, y))
        if self.lighten:
            pegs = [(x, y, p.peg_d / 2 + 2.0) for x, y in self.peg_xy()]
            holes = [q for q in diamonds(x0 + w + p.diamond_margin, x1 - w - p.diamond_margin,
                                         y0 + w + p.diamond_margin, y1 - w - p.diamond_margin,
                                         p.diamond_d, p.diamond_pitch)
                     if all(math.hypot(sum(c[0] for c in q) / 4 - x, sum(c[1] for c in q) / 4 - y)
                            > r + p.diamond_d / 2 for x, y, r in pegs)]
            t = cut_holes(t, holes, "xy", zf - 1, zf + p.tray_floor + 1)
        return t.removeSplitter()

    def lid(self):
        """A cap on the top of the rails: a plate and a skirt down the outside."""
        p = self.p
        z1, hx, f, w = p.rail_z1, p.rails_hx, p.fit, p.lid_wall
        ya, yb = -p.back_t, p.guard_y1
        c = box(-hx - f - w, hx + f + w, ya - f - w, yb + f + w, z1 - p.lid_skirt, z1 + p.lid_t)
        c = c.cut(box(-hx - f, hx + f, ya - f, yb + f, z1 - p.lid_skirt - 1, z1))
        c = self._diamonds(c, -hx, hx, ya, yb, "xy", z1 - 1, z1 + p.lid_t + 1)
        return c.removeSplitter()

    def screw(self, length):
        """A printed M4 cheese-head screw, `length` under the head, standing on its head
        at the origin (as it prints): slot in the bottom face, thread up the z axis."""
        p = self.p
        k, pitch, big = p.screw_head_h, p.screw_pitch, p.screw_major_d / 2
        small = big - p.screw_thread_depth
        a = p.screw_thread_depth * math.tan(math.radians(30)) + pitch / 16  # half width at the root
        b = pitch / 16                                                       # half width of the crest
        helix = Part.makeHelix(pitch, length + 2 * pitch, small - 0.05)
        profile = Part.makePolygon([V(small - 0.1, 0, -a), V(big, 0, -b), V(big, 0, b),
                                    V(small - 0.1, 0, a), V(small - 0.1, 0, -a)])
        pipe = Part.BRepOffsetAPI.MakePipeShell(Part.Wire(helix))
        pipe.setBiNormalMode(V(0, 0, 1))  # keep the profile in a plane through the axis
        pipe.add(profile)
        pipe.build()
        pipe.makeSolid()
        thread = Part.makeCylinder(small, length + 2 * pitch).fuse(pipe.shape())
        thread.translate(V(0, 0, k - pitch))
        # Trim to length, with a chamfer at the tip so it starts in the hole.
        c = big + 0.5 - (small - 0.3)
        keep = cyl(big + 0.5, k, k + length - c).fuse(
            Part.makeCone(big + 0.5, small - 0.3, c, V(0, 0, k + length - c)))
        s = thread.common(keep).fuse(cyl(p.screw_head_d / 2, 0, k + 0.01))
        s = s.cut(box(-p.screw_head_d, p.screw_head_d, -p.screw_slot_w / 2, p.screw_slot_w / 2, -1, p.screw_slot_depth))
        return s.removeSplitter()

    def drivers(self):
        """The screwdriver in each of the four screws: shaft then handle, out along the
        screw's axis from its head. Returns (end, shape) pairs."""
        p = self.p
        out = []
        for end, ys, z, d in (("free", p.lc_free_holes_y, p.lc_top_z + p.lc_block_t, 1),
                              ("fixed", p.lc_fixed_holes_y, p.lc_bottom_z - p.stand_arm_t, -1)):
            for y in ys:
                z0 = z + d * p.screw_head_h
                z1 = z0 + d * p.driver_l
                z2 = z1 + d * p.driver_handle_l
                shape = cyl(p.driver_shaft_d / 2, min(z0, z1), max(z0, z1), 0, y).fuse(
                    cyl(p.driver_handle_d / 2, min(z1, z2), max(z1, z2), 0, y))
                out.append((end, shape))
        return out

    def rails_test(self):
        """A short piece of the rails, without the lattice (it prints faster solid), to
        try a capsule in the grooves before printing the whole."""
        p = self.p
        hx = p.rails_hx
        return Module(p, lighten=False).rails().common(box(-hx - 5, hx + 5, -p.back_t - 5, p.guard_y1 + 5, *TEST_Z)).removeSplitter()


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

    fixed = {"rails": m.rails(), "servo": m.servo(), "load_cell": m.load_cell(),
             "stand_base": m.stand_base(), "stand_wall": m.stand_wall(), "stand_arm": m.stand_arm(),
             "ir_sensor": m.ir_sensor(), "tray": m.tray(), "lid": m.lid()}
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
    weighed = WEIGHED
    stand = fixed["stand_base"].fuse(fixed["stand_wall"]).fuse(fixed["stand_arm"])
    clearance = {"rails to load cell": gap(fixed["rails"], fixed["load_cell"]),
                 "load cell to stand": gap(fixed["load_cell"], fixed["stand_arm"]),
                 "weighed parts to stand": min(gap(placed[n], s) for n in weighed
                                               for s in (stand, fixed["tray"])),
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
    # The screwdriver must reach the load-cell screws. The fixed end is screwed to the
    # stand's wall before the wall goes onto the base; the free end once the module
    # stands, before the lid goes on.
    for end, driver in m.drivers():
        against = ("stand_arm",) if end == "fixed" else ("rails", "servo", "ir_sensor", "stand_base", "stand_wall", "stand_arm", "tray")
        for name in against:
            v = driver.common(placed[name]).Volume
            if v > 1e-3:
                problems.append(f"the screwdriver for the {end} end of the load cell hits the {name}")
    if abs(fixed["stand_base"].BoundBox.ZMin - p.ground_z) > 1e-6:
        problems.append("stand bottom is not on the table")

    # Tipping: centre of mass against the stand's footprint (a rectangle).
    density = p.print_density / 1000.0  # g/mm3
    parts = [(placed[n].Volume * density, centre_of_mass(placed[n])) for n in PRINTED]
    parts.append((p.servo_mass_g, centre_of_mass(placed["servo"])))
    parts.append((p.lc_mass_g, centre_of_mass(placed["load_cell"])))
    parts.append((p.ir_mass_g, centre_of_mass(placed["ir_sensor"])))
    tipping = {}
    for label, n in (("full", p.n_capsules), ("empty", 0)):
        loaded = parts + [(p.capsule_mass_g * n, centre_of_mass(capsules))]
        mass = sum(w for w, _ in loaded)
        com = sum(w * c for w, c in loaded) / mass
        margin = min(com[0] - p.stand_x[0], p.stand_x[1] - com[0], com[1] - p.stand_back_y, p.stand_base_y - com[1])
        tipping[label] = (mass, com, margin)
        if margin < TIP_MARGIN:
            problems.append(f"{label}: centre of mass is only {margin:.1f} mm inside the footprint")
    on_cell = sum(placed[n].Volume * density for n in ("rails", "rocker", "lid")) + p.servo_mass_g + p.ir_mass_g
    solid = Module(p, lighten=False)
    solid_volume = {n: getattr(solid, n)().Volume for n in PRINTED}

    print()
    print(f"{'part':<10} {'x':>7} {'y':>7} {'z':>7}  {'volume cm3':>10}  {'solid cm3':>9}")
    for name in (*PRINTED, *BOUGHT):
        shape = placed[name]
        bb = shape.BoundBox
        was = f"{solid_volume[name] / 1000:9.1f}" if name in solid_volume else ""
        print(f"{name:<10} {bb.XLength:7.1f} {bb.YLength:7.1f} {bb.ZLength:7.1f}  {shape.Volume / 1000:10.1f}  {was}")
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
    to_export["rails_test"] = m.rails_test()
    to_export[f"screw_m4x{p.screw_fixed_l:g}"] = m.screw(p.screw_fixed_l)
    to_export[f"screw_m4x{p.screw_free_l:g}"] = m.screw(p.screw_free_l)
    for name, shape in to_export.items():
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2)
        mesh.write(os.path.join(out, name + ".stl"))
    print(f"OK: no overlaps, weighed parts free; wrote dispenser.FCStd and {len(to_export)} STL files "
          f"({len(PRINTED)} to print, rails_test, 2 screws, {len(PICTURED)} for pictures)")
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
