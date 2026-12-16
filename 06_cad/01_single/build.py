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
`lighten` on in params.py, the panels get open lattices (diamond holes in the lid and
the tray, triangular trusses in the stand); it is off, and the parts are solid.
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
PRINTED = ("rails", "rocker", "servo_clamp", "stand_base", "stand_wall", "stand_arm", "tray", "lid")
PICTURED = ("capsule", "servo", "load_cell", "ir_sensor", "electronics")  # exported for pictures only
BOUGHT = ("servo", "load_cell", "ir_sensor", "electronics")
WEIGHED = ("rails", "rocker", "servo_clamp", "servo", "ir_sensor", "capsules", "lid")
X = V(1, 0, 0)
TEST_Z = (110.0, 120.0)    # the short piece of rails printed first, to try the grooves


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


def grow(points, d):
    """A polygon given anticlockwise, with every side moved out by d (mitred corners)."""
    n = len(points)
    lines = []
    for i in range(n):
        (xa, ya), (xb, yb) = points[i], points[(i + 1) % n]
        dx, dy = xb - xa, yb - ya
        k = d / math.hypot(dx, dy)
        lines.append((xa + dy * k, ya - dx * k, dx, dy))
    out = []
    for i in range(n):
        x1, y1, dx1, dy1 = lines[i - 1]
        x2, y2, dx2, dy2 = lines[i]
        t = ((x2 - x1) * dy2 - (y2 - y1) * dx2) / (dx1 * dy2 - dy1 * dx2)
        out.append((x1 + t * dx1, y1 + t * dy1))
    return out


def rounded(points, radii, n=10):
    """A closed polygon with its corners rounded: `radii` gives each corner's radius
    (0 leaves it sharp). Works for corners that turn either way."""
    out = []
    m = len(points)
    for i, ((x, y), r) in enumerate(zip(points, radii)):
        if not r:
            out.append((x, y))
            continue
        (xa, ya), (xb, yb) = points[i - 1], points[(i + 1) % m]
        ua, ub = math.hypot(xa - x, ya - y), math.hypot(xb - x, yb - y)
        ax, ay, bx, by = (xa - x) / ua, (ya - y) / ua, (xb - x) / ub, (yb - y) / ub
        half = math.acos(max(-1.0, min(1.0, ax * bx + ay * by))) / 2
        t, d = r / math.tan(half), r / math.sin(half)
        mx, my = ax + bx, ay + by
        k = math.hypot(mx, my)
        cx, cy = x + d * mx / k, y + d * my / k
        a0 = math.atan2(y + t * ay - cy, x + t * ax - cx)
        a1 = math.atan2(y + t * by - cy, x + t * bx - cx)
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(cx + r * math.cos(a0 + da * j / n), cy + r * math.sin(a0 + da * j / n)) for j in range(n + 1)]
    return out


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

    def capsule(self, belly=True):
        """One capsule with its rim on z = 0 and its axis on the z axis. `belly` false
        leaves out the foil's belly, which is soft."""
        p = self.p
        s = cyl(p.capsule_rim_d / 2, 0, p.capsule_rim_t)
        pts = p.capsule_profile()
        for (ra, ha), (rb, hb) in zip(pts, pts[1:]):
            s = s.fuse(Part.makeCone(ra, rb, hb - ha, V(0, 0, ha)))
        # The foil's belly: a shallow dome on the rim's face, over the opening.
        a, h = p.capsule_body_d_rim / 2, p.capsule_belly_h
        R = (a * a + h * h) / (2 * h)
        if not belly:
            return s.removeSplitter()
        dome = Part.makeSphere(R, V(0, 0, R - h)).common(cyl(a, -h, 0))
        return s.fuse(dome).removeSplitter()

    def capsules(self, belly=True):
        """The full stack: on their side, rims in the grooves, the lowest on the shelf."""
        p = self.p
        one = self.capsule(belly)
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
        inner, outer = p.guard_outline()
        for s in (-1, 1):
            # Side wall, lip and guard as one outline, so its curves run into each other:
            # the lip's inner face is the start of the guard's wall, which follows the
            # body to the viewing slot. Rounded: the lip's back edge, the wall's corner
            # and end, the foot of the wall on the lip, and the side wall's front corner.
            t, c = p.guard_t, p.corner_r
            wall = rounded(inner + outer[::-1] + [(hx, p.lip_y1), (hx, 0), (gx, 0), (gx, p.groove_w)],
                           [p.lip_tip_r, c, 0.49 * t, 0.49 * t, c + t, c, c, 0, 0, 0])
            r = r.fuse(prism([(s * x, y) for x, y in wall], "xy", z0, z1))
            # Rounded back corner.
            r = r.cut(prism(corner_round(s * hx, -p.back_t, -s, 1, c), "xy", z0 - 1, z1 + 1))
        # Recess down the front face of the back wall for the foil bellies: a shallow
        # arc, like the belly.
        R, bx = p.recess_r, p.belly_hx
        arc = [(x, R - p.belly_recess - math.sqrt(R * R - x * x))
               for x in (bx * (2 * k / 40 - 1) for k in range(41))]
        r = r.cut(prism(arc + [(bx, 0.5), (-bx, 0.5)], "xy", z0 - 1, z1 + 1))
        # Rounded groove ends (filled in). The back one runs out of the hollow of the
        # back wall, which meets the groove bottom at a slant, so it is rounded from
        # the hollow's own direction and leaves no slit between the two.
        g = p.groove_fillet
        xa = gx - 4 * g
        back = rounded([(xa, -p.recess_depth(xa)), (gx, 0.0), (gx, p.groove_w)], [0, g, 0])[1:-1]
        back = [(gx, -0.3), (back[0][0], back[0][1] - 0.3)] + back
        for s in (-1, 1):
            r = r.fuse(prism([(s * x, y) for x, y in back], "xy", z0, z1))
            r = r.fuse(prism(corner_round(s * gx, p.groove_w, -s, -1, g), "xy", z0, z1))
        # Openings in the back wall for the shelf and the horns.
        w = p.window_play
        za, zb = p.shelf_window_z
        r = r.cut(box(-p.shelf_hw - w, p.shelf_hw + w, -p.back_t - 1, 0, za, zb))
        za, zb = p.pin_window_z
        for s in (-1, 1):
            x0, x1 = sorted((s * (p.horn_x[0] - p.horn_tip_t / 2 - w), s * (p.horn_x[1] + w)))  # the tip is rounded
            r = r.cut(box(x0, x1, -p.back_t - 1, 0, za, zb))
        # Exit sensor: a holder on each side of the guard, at the exit. The two LEDs
        # look at each other across the channel, through the guard's walls; their wires
        # leave towards the back. The holders stand on the build plate.
        (x0, x1), (ya, yb), (za, zb) = p.ir_holder_x, p.ir_holder_y, p.ir_holder_z
        reach = min(p.guard_wall_x(ya)[0], p.guard_wall_x(yb)[0]) - 1
        for s in (-1, 1):
            a, b = sorted((s * x0, s * x1))
            r = r.fuse(box(a, b, ya, yb, za, zb))
            a, b = sorted((s * reach, s * (x1 + 1)))
            r = r.cut(cyl_x(p.ir_hole_d / 2, a, b, p.ir_beam_y, p.ir_z))
        # A gutter up each side for the LED's wires, open to the front with a narrowed
        # mouth, from the build plate to just below the load cell.
        (ga, gb), t = p.gutter_x, p.gutter_t
        for s in (-1, 1):
            for xa, xb, ya, yb in ((ga - 0.5, gb + t, 0.0, t), (gb, gb + t, 0.0, p.lip_y1),
                                   (gb - p.gutter_bump, gb + 0.1, p.lip_y1 - 1.2, p.lip_y1)):
                a, b = sorted((s * xa, s * xb))
                r = r.fuse(box(a, b, ya, yb, *p.gutter_z))
        # Two posts on the back of the wall, in the middle, for the servo's tabs. They
        # pass through the opening in the rocker's plate.
        px0, px1 = p.servo_post_x
        # The rocker's two bearings, on the servo's axis, each on an ear of the back
        # wall. Right: a block with a hole for the pivot screw. Left: a saddle for the
        # stub on the hub, open to the back.
        c, hz, y0 = p.corner_r, p.pivot_block_hz, p.pivot_y0
        bx0, bx1 = p.pivot_block_x
        r = r.fuse(box(hx - c, bx1, -p.back_t, 0, p.pivot_z - hz, p.pivot_z + hz))
        r = r.fuse(box(bx0, bx1, y0, -p.back_t, p.pivot_z - hz, p.pivot_z + hz))
        r = r.cut(cyl_x(p.pivot_hole_d / 2, bx0 - 1, bx1 + 1, p.pivot_y, p.pivot_z))
        # A slot for the pivot screw's M2 nut, open to the back: the nut drops in and
        # cannot turn, and the screw is tightened into it.
        nt, nw = (p.pivot_nut_t + p.pivot_nut_play) / 2, (p.pivot_nut_w + p.pivot_nut_play) / 2
        nx = (bx0 + bx1) / 2
        r = r.cut(box(nx - nt, nx + nt, y0 - 1, p.pivot_y + p.pivot_nut_w / 2 / math.cos(math.radians(30)) + 0.2, p.pivot_z - nw, p.pivot_z + nw))
        sx0, sx1 = p.saddle_x
        jr = p.journal_r + p.journal_fit
        r = r.fuse(box(sx0, -hx + c, -p.back_t, 0, p.pivot_z - hz, p.pivot_z + hz))
        r = r.fuse(box(sx0, sx1, y0, -p.back_t, p.pivot_z - hz, p.pivot_z + hz))
        r = r.cut(cyl_x(jr, sx0 - 1, sx1 + 1, p.pivot_y, p.pivot_z))
        r = r.cut(box(sx0 - 1, sx1 + 1, y0 - 1, p.pivot_y, p.pivot_z - jr, p.pivot_z + jr))
        # Each post is a fork: the tab slides in from behind between the post and a
        # cheek, down to the bottom of the slot. No screw goes through the tabs.
        cx0, cx1 = p.servo_cheek_x
        yback, ystop = p.servo_post_y
        for za, zb in p.servo_post_zs:
            r = r.fuse(box(px0, px1, yback, -p.back_t, za, zb))
            r = r.fuse(box(cx0, cx1, p.servo_body_y[0] + 2.0, -p.back_t, za, zb))
            r = r.fuse(box(cx0, px0 + 0.1, ystop, -p.back_t, za, zb))
        for x, z in p.servo_clamp_screws:  # the strap's screws, from behind
            r = r.cut(cyl_y(p.servo_clamp_pilot_d / 2, yback - 1, yback + p.servo_insert_depth, x, z))   # M3 heat-set inserts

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
        # A cable eye on each side of the block, against the back wall, with a slit at
        # the back to press the wires in.
        (ea, eb), et = p.eye_x, p.eye_t
        yb, ye = -p.back_t, -p.back_t - p.eye_d
        for s in (-1, 1):
            a, b = sorted((s * eb, s * (eb + et)))
            eye = box(a, b, ye - et, yb, top - p.eye_h, top)                      # outer bar
            a, b = sorted((s * (ea - 0.5), s * (eb + et)))
            eye = eye.fuse(box(a, b, ye - et, ye, top - p.eye_h, top))            # back bar
            a, b = sorted((s * ((ea + eb - p.eye_slit) / 2), s * ((ea + eb + p.eye_slit) / 2)))
            r = r.fuse(eye.cut(box(a, b, ye - et - 1, ye + 1, top - p.eye_h - 1, top + 1)))

        # (No lattice in the rails: the guard's walls lean, and the rest carries the capsules.)
        return r.removeSplitter()

    def horn(self, side):
        """One horn: its petal outline run along y from inside the arm, with the front
        face leaning back so that it stands upright when the servo is swung."""
        p = self.p
        outline = p.horn_profile(side)
        za, zb = p.horn_z
        y1 = max(p.horn_front_y(z) for _, z in outline) + 1
        h = prism(outline, "xz", p.horn_back_y, y1)
        x0, x1 = sorted((side * (p.horn_x[0] - 2), side * (p.horn_x[1] + 1)))
        za, zb = za - 1, zb + 1
        return h.cut(prism_x([(p.horn_front_y(za), za), (y1 + 1, za), (y1 + 1, zb), (p.horn_front_y(zb), zb)], x0, x1))

    def rocker(self, deg=0.0, journal=True):
        """Arm, shelf, two horns and the hub, turned `deg` forward about the servo shaft.
        `journal` false leaves out the stub that runs in the saddle (to measure the
        clearance of everything else)."""
        p = self.p
        ya, yb = p.arm_y
        s = box(-p.arm_hx, p.arm_hx, ya, yb, -p.shelf_t, p.arm_z1)
        # The plate goes round the servo, which sits in the middle: an opening for the
        # case, its tabs and the posts, a slot for the gear boss, and a web out to the hub.
        (wx0, wx1), (wz0, wz1) = p.servo_window_x, p.servo_window_z
        # Ribs on the back of the side bars and the top bar, and the plate carried out
        # to the hub's end above the hub: the bare bars snapped.
        yr, web_z0 = ya - p.arm_rib_t, p.pivot_z - p.hub_r - 3
        top = p.arm_z1 + p.arm_rib_up
        s = s.fuse(box(p.hub_x[0], -p.arm_hx + 0.1, ya, yb, web_z0, p.arm_z1))
        s = s.fuse(box(p.hub_x[0], wx0, yr, ya + 0.1, web_z0, top))
        s = s.fuse(box(wx1, p.arm_hx, yr, ya + 0.1, -p.shelf_t, top))   # down to the plate's bottom
        s = s.fuse(box(p.hub_x[0], p.arm_hx, yr, ya + 0.1, wz1 + 0.8, p.arm_z1 + p.arm_rib_up))
        s = s.cut(box(wx0, wx1, yr - 1, yb + 0.05, wz0, wz1))
        if p.arm_z1 - wz1 < 1.2:   # no sliver of plate left over the opening: the rib is the top bar
            s = s.cut(box(wx0, wx1, ya, yb + 0.05, wz1 - 0.1, p.arm_z1 + 0.1))
        s = s.cut(box(wx1 - 0.1, wx1 + p.servo_cable_notch, yr - 1, yb + 0.05, wz0, wz0 + 8.0))   # the servo's cable
        cut_later = box(p.servo_body_x[1] - p.servo_cable_w - 1.0, wx1, yr - 1, yb + 0.05, wz0 - p.servo_cable_drop, wz0 + 0.1)
        # (The housing is oblong: the slot reaches up past the bump beside the boss.)
        g = p.servo_boss_gap
        s = s.cut(box(p.hub_x[1], wx0 + 0.1, yr - 1, yb + 1, p.servo_housing_z[0] - g, p.servo_housing_z[1] + g))
        # The shelf, with a shallow hollow across its top. The middle 1.2 mm is flat, so
        # the straight segments of the outline stay under the rim where it stands.
        n = 24
        top = [(x, p.shelf_top(x)) for x in (p.shelf_hw * (1 - 2 * k / n) for k in range(n + 1)) if abs(x) > 0.6]
        top = top[:n // 2] + [(0.6, 0.0), (-0.6, 0.0)] + top[n // 2:]
        s = s.fuse(prism([(-p.shelf_hw, -p.shelf_t), (p.shelf_hw, -p.shelf_t)] + top, "xz", ya + 0.5, p.shelf_front))
        for side in (-1, 1):
            s = s.fuse(self.horn(side))
        s = s.fuse(cyl_x(p.hub_r, p.hub_x[0], p.hub_x[1], p.pivot_y, p.pivot_z))
        # A block under the hub for the blade of the servo's own arm, which points down,
        # and behind it a lug for the screw that keeps the blade in.
        (ya, yb), (za, zb) = p.sarm_block_y, p.sarm_block_z
        s = s.fuse(box(p.hub_x[0], p.hub_x[1], ya, yb, za, zb))
        pin_z = p.pivot_z - p.sarm_pin_r
        s = s.fuse(box(p.hub_x[0], p.sarm_pin_x[1] + 1.0, ya, p.arm_y[0] + 0.1, pin_z - 3.0, pin_z + 3.0))
        # The pivots: a boss on the +x side bar with a hole for the pivot screw, and a
        # stub on the closed end of the hub.
        s = s.fuse(cyl_x(p.pivot_boss_r, *p.pivot_boss_x, p.pivot_y, p.pivot_z))
        s = s.cut(cyl_x(p.pivot_pilot_d / 2, p.pivot_boss_x[1] - p.pivot_pilot_depth, p.pivot_boss_x[1] + 1, p.pivot_y, p.pivot_z))
        if journal:
            s = s.fuse(cyl_x(p.journal_r, *p.journal_x, p.pivot_y, p.pivot_z))
        # The pocket for the servo's arm, open to the back: the arm, already screwed on
        # the shaft, drops in from behind. A slot for its sleeve, a slot for its blade
        # that follows the blade's front edge, and a slot through the hub's end and
        # the stub for the head of its screw.
        py, pz, q = p.pivot_y, p.pivot_z, p.sarm_play
        far = ya - 1
        r = p.sarm_hub_d / 2 + q
        bx0, bx1 = p.sarm_blade_x[0] - q, p.sarm_blade_x[1] + q
        s = s.cut(cyl_x(r, bx0, p.hub_x[1] + 1, py, pz))
        s = s.cut(box(bx0, p.hub_x[1] + 1, far, py, pz - r, pz + r))
        a, b = p.sarm_w_hub / 2 + q, p.sarm_w_tip / 2 + q
        r0, tip = p.sarm_hub_d / 2, pz - p.sarm_l - q
        s = s.cut(prism_x([(far, pz), (py + a, pz), (py + a, pz - r0), (py + b, tip), (far, tip)], bx0, bx1))
        r = p.sarm_screw_head_d / 2
        s = s.cut(cyl_x(r, p.journal_x[0] - 1, bx0 + 0.1, py, pz))
        s = s.cut(box(p.journal_x[0] - 1, bx0 + 0.1, far, py, pz - r, pz + r))
        # The screw behind the blade: clearance through the hub's end, thread beyond.
        s = s.cut(cyl_x(p.sarm_pin_d / 2 + 0.15, p.hub_x[0] - 1, bx0 + 0.1, p.sarm_pin_y, pin_z))
        s = s.cut(cyl_x(p.lock_screw_d / 2, bx1 - 0.1, p.sarm_pin_x[1], p.sarm_pin_y, pin_z))
        # The servo's cable leaves the underside of the case at its bottom end: a notch
        # down into the bottom bar there (cut last, through the back of the shelf too).
        s = s.cut(cut_later)
        s = s.removeSplitter()
        if deg:
            s.rotate(V(0, p.pivot_y, p.pivot_z), X, -deg)
        return s

    def servo_clamp(self):
        """The strap across the back of the servo's case, screwed into the two posts
        from behind with M2 x 16 screws."""
        p = self.p
        y = p.servo_body_y[0]
        s = box(*p.servo_post_x, y - p.servo_clamp_t, y, *p.flange_z)
        for x, z in p.servo_clamp_screws:
            s = s.cut(cyl_y(p.servo_clamp_hole_d / 2, y - p.servo_clamp_t - 1, y + 1, x, z))
        return s

    def servo_clamp_heads(self):
        """The heads of the strap's screws (for the clearance check)."""
        p = self.p
        y = p.servo_body_y[0] - p.servo_clamp_t
        d, h = p.servo_clamp_head
        a, b = (cyl_y(d / 2, y - h, y, x, z) for x, z in p.servo_clamp_screws)
        return a.fuse(b)

    def servo(self, spline=True):
        """Bought part, as a block: body, tabs and shaft (or without the spline, which
        is pressed into the rocker's hub)."""
        p = self.p
        s = box(*p.servo_body_x, *p.servo_body_y, *p.servo_body_z)
        s = s.fuse(box(*p.servo_tab_x, *p.servo_body_y, *p.servo_tab_z))
        s = s.fuse(cyl_x(p.servo_boss_d / 2, p.servo_boss_top_x, p.servo_body_x[0], p.pivot_y, p.pivot_z))
        # The bump over the next gear, beside the boss.
        r = p.servo_bump_d / 2
        s = s.fuse(cyl_x(r, p.servo_body_x[0] - p.servo_bump_h, p.servo_body_x[0], p.pivot_y, p.servo_housing_z[1] - r))
        if not spline:
            return s
        return s.fuse(cyl_x(p.servo_spline_d / 2, p.servo_shaft_tip_x, p.servo_boss_top_x, p.pivot_y, p.pivot_z))

    def ir_sensor(self):
        """Bought part: the sensor's two LEDs, in their holders."""
        p = self.p
        x0, x1 = p.ir_led_tip_x, p.ir_led_tip_x + p.ir_led_l
        s = cyl_x(p.ir_led_d / 2, x0, x1, p.ir_beam_y, p.ir_z)
        return s.fuse(cyl_x(p.ir_led_d / 2, -x1, -x0, p.ir_beam_y, p.ir_z))

    def electronics(self):
        """Bought parts, as blocks, on the back of the stand's wall: the breadboard, and
        on it the controller (at the bottom, USB socket down), the load cell's
        amplifier and the IR sensor's board."""
        p = self.p
        (ya, yb), (z0, z1) = p.bb_y, p.bb_z
        s = box(*p.bb_x, ya, yb, z0, z1)
        s = s.fuse(box(-p.mcu_w / 2, p.mcu_w / 2, ya - p.mcu_t, ya, z0 + 2, z0 + 2 + p.mcu_l))
        z = z0 + p.mcu_l + 8
        s = s.fuse(box(-p.hx_l / 2, p.hx_l / 2, ya - p.hx_t, ya, z, z + p.hx_w))
        z += p.hx_w + 6
        return s.fuse(box(-p.ir_board_l / 2, p.ir_board_l / 2, ya - p.hx_t, ya, z, z + p.ir_board_w))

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
        # On the back: a frame that locates the breadboard (a ledge under it and a rail
        # up each side of its lower half).
        f, w, h = p.bb_fit, p.bb_frame_w, p.bb_frame_h
        (bx0, bx1), bz0 = p.bb_x, p.bb_z[0]
        s = s.fuse(box(bx0 - f - w, bx1 + f + w, y0 - h, y0, bz0 - f - w, bz0 - f))
        for xa, xb in ((bx0 - f - w, bx0 - f), (bx1 + f, bx1 + f + w)):
            s = s.fuse(box(xa, xb, y0 - h, y0, bz0 - f - w, bz0 + p.bb_l / 2))
        # On top: the comb all the cables cross through. Teeth with heads, so each
        # slot has a narrowed mouth.
        ca, cb = p.comb_y
        pitch, tw = p.comb_slot_w + p.comb_tooth_w, p.comb_tooth_w
        zc = p.lc_bottom_z
        for i in range(p.comb_slots + 1):
            cx = pitch * (i - p.comb_slots / 2)
            a, b, o = cx - tw / 2, cx + tw / 2, p.comb_head_over
            tooth = [(a, zc - 0.5), (b, zc - 0.5), (b, zc + p.comb_h), (b + o, zc + p.comb_h),
                     (b + o, zc + p.comb_h + p.comb_head_t), (a - o, zc + p.comb_h + p.comb_head_t),
                     (a - o, zc + p.comb_h), (a, zc + p.comb_h)]
            s = s.fuse(prism(tooth, "xz", ca, cb))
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

    def rails_outline(self, d=0.0):
        """The outside of the rails seen from above, moved out by d, anticlockwise from
        the back left corner, with the viewing slot bridged and the corners rounded as
        on the rails (the corners that turn out grow by d, the two that turn in shrink)."""
        p = self.p
        hx, c = p.rails_hx, p.corner_r
        guard = p.guard_outline()[1]
        end = (guard[2][0], p.guard_y1)
        right = [(hx, -p.back_t), (hx, p.lip_y1), guard[0], guard[1], end]
        radii = [c + d, c + d, max(0.0, c - d), c + p.guard_t + d, 0]
        sharp = right + [(-x, y) for x, y in reversed(right)]
        return rounded(grow(sharp, d) if d else sharp, radii + radii[::-1])

    def lid(self):
        """A cap on the top of the rails: a plate and a skirt down the outside, both
        following the rails' outline."""
        p = self.p
        z1, f, w = p.rail_z1, p.fit, p.lid_wall
        c = prism(self.rails_outline(f + w), "xy", z1 - p.lid_skirt, z1 + p.lid_t)
        c = c.cut(prism(self.rails_outline(f), "xy", z1 - p.lid_skirt - 1, z1))
        if self.lighten:
            holes = diamonds(-p.slot_hx, p.slot_hx, 0, p.lip_y1 + 12, p.diamond_d, p.diamond_pitch)
            c = cut_holes(c, holes, "xy", z1 - 1, z1 + p.lid_t + 1)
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


def _rails_bottom(self):
    """The bottom of the rails, from the exit up to just under the load cell: the shelf
    and horn openings, the servo's posts, the rocker's two bearings, the LED holders
    and the gutters. To try the rocker, the servo and the LEDs on before printing the
    whole rails. It holds the two lowest capsules."""
    p = self.p
    top = p.lc_bottom_z - 2.0
    return self.rails().common(box(-100, 100, -100, 100, p.rail_z0 - 1, top)).removeSplitter()


Module.rails_bottom = _rails_bottom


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

    fixed = {"rails": m.rails(), "servo_clamp": m.servo_clamp(), "servo": m.servo(), "load_cell": m.load_cell(),
             "stand_base": m.stand_base(), "stand_wall": m.stand_wall(), "stand_arm": m.stand_arm(),
             "ir_sensor": m.ir_sensor(), "electronics": m.electronics(), "tray": m.tray(), "lid": m.lid()}
    # The foil's belly is soft and the hollow for it may be shallower than a full
    # belly, so the capsules are checked without it; how far a full belly is pressed
    # in is reported instead.
    capsules = m.capsules(belly=False)
    belly_press = m.capsules().common(fixed["rails"]).Volume > 1e-3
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
    rocker_rails = gap(m.rocker(journal=False), fixed["rails"])
    rocker_sensor = gap(placed["rocker"], fixed["ir_sensor"])
    servo_case = m.servo(spline=False).fuse(m.servo_clamp()).fuse(m.servo_clamp_heads())
    rocker_servo = gap(placed["rocker"], servo_case)
    for step in range(1, SWING_STEPS + 1):
        deg = step * p.swing_deg / SWING_STEPS
        rocker = m.rocker(deg)
        overlaps({"rocker": rocker}, fixed, f"servo at {deg:g} degrees")
        rocker_rails = min(rocker_rails, gap(m.rocker(deg, journal=False), fixed["rails"]))
        rocker_sensor = min(rocker_sensor, gap(rocker, fixed["ir_sensor"]))
        rocker_servo = min(rocker_servo, gap(rocker, servo_case))

    # The weighing path: everything hangs from the free end of the load cell.
    weighed = WEIGHED
    stand = fixed["stand_base"].fuse(fixed["stand_wall"]).fuse(fixed["stand_arm"])
    clearance = {"rails to load cell": gap(fixed["rails"], fixed["load_cell"]),
                 "load cell to stand": gap(fixed["load_cell"], fixed["stand_arm"]),
                 "weighed parts to stand": min(gap(placed[n], s) for n in weighed
                                               for s in (stand, fixed["tray"])),
                 "rocker to rails, bearings apart (whole swing)": rocker_rails,
                 "rocker to load cell": gap(placed["rocker"], fixed["load_cell"]),
                 "servo to rails": gap(fixed["servo"], fixed["rails"]),
                 "rocker to servo case (whole swing)": rocker_servo,
                 "rocker to exit sensor (whole swing)": rocker_sensor,
                 "servo to load cell": gap(fixed["servo"], fixed["load_cell"])}
    if clearance["rails to load cell"] > 1e-6:
        problems.append("the rails do not sit on the load cell")
    if clearance["load cell to stand"] > 1e-6:
        problems.append("the load cell does not sit on the stand")
    for name, least in (("weighed parts to stand", STAND_GAP), ("rocker to rails, bearings apart (whole swing)", 0.5),
                        ("rocker to load cell", 5.0), ("servo to load cell", 3.0),
                        ("rocker to exit sensor (whole swing)", 1.0), ("rocker to servo case (whole swing)", 0.5)):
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
    parts.append((p.bb_mass_g, centre_of_mass(placed["electronics"])))
    tipping = {}
    for label, n in (("full", p.n_capsules), ("empty", 0)):
        loaded = parts + [(p.capsule_mass_g * n, centre_of_mass(capsules))]
        mass = sum(w for w, _ in loaded)
        com = sum(w * c for w, c in loaded) / mass
        margin = min(com[0] - p.stand_x[0], p.stand_x[1] - com[0], com[1] - p.stand_back_y, p.stand_base_y - com[1])
        tipping[label] = (mass, com, margin)
        if margin < TIP_MARGIN:
            problems.append(f"{label}: centre of mass is only {margin:.1f} mm inside the footprint")
    on_cell = sum(placed[n].Volume * density for n in ("rails", "rocker", "servo_clamp", "lid")) + p.servo_mass_g + p.ir_mass_g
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
    if belly_press:
        print(f"foil bellies: a full belly ({p.capsule_belly_h} mm) is pressed in up to {p.belly_press():.2f} mm by the back wall")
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
    to_export["rails_bottom"] = m.rails_bottom()
    to_export[f"screw_m4x{p.screw_fixed_l:g}"] = m.screw(p.screw_fixed_l)
    to_export[f"screw_m4x{p.screw_free_l:g}"] = m.screw(p.screw_free_l)
    for name, shape in to_export.items():
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2)
        mesh.write(os.path.join(out, name + ".stl"))
    print(f"OK: no overlaps, weighed parts free; wrote dispenser.FCStd and {len(to_export)} STL files "
          f"({len(PRINTED)} to print, rails_test, rails_bottom, 2 screws, {len(PICTURED)} for pictures)")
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
