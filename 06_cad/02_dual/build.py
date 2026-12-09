"""Build the capsule dispenser from params.py and check it.

Run with FreeCAD's command-line interpreter:

    freecadcmd build.py

Writes an assembly (`dispenser.FCStd`, open it in the FreeCAD GUI) and, in `export/`,
one STL per printed part, the stand as `stand.3mf`, and a light `stand_picture.stl`
for the simulation. Exits with an error, and writes nothing, if:

- the dimensions are inconsistent (`Params.check()`);
- any two solid parts overlap, with the disc tested at every angle where it stops;
- the stand comes closer than `stand_gap` to the housing, or touches anything
  other than the fixed end of the load cell (it is the only unweighed part);
- the stand mesh is not a closed solid;
- the module could tip over: full, empty and (with two tubes) each tube alone, the
  centre of mass must be at least 10 mm inside the stand's footprint.

The stand is a smooth blended shape, meshed by stand.py; every other part is an
exact solid made here.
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
import Mesh  # noqa: E402
import MeshPart  # noqa: E402
import Part  # noqa: E402
import numpy as np  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402

from params import P  # noqa: E402
from stand import Stand, write_stl  # noqa: E402

Z = V(0, 0, 1)
STAND_SHOWN_TRIANGLES = 120000  # lighter copy of the stand kept in the assembly
STAND_PICTURE_TRIANGLES = 30000  # lighter still, as the stand's picture in the simulation
TIP_MARGIN = 10.0          # mm, centre of mass inside the footprint


def cyl(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rounded_box(cx, cy, hx, hy, r, z0, z1):
    """Box with its four vertical edges rounded to radius r."""
    b = box(cx - hx, cx + hx, cy - hy, cy + hy, z0, z1)
    vertical = [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
    return b.makeFillet(r, vertical)


def rotated(shape, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), Z, deg)
    return s


def rotated_xy(x, y, deg):
    a = math.radians(deg)
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))


def revolve(segments):
    """Solid of revolution about the z axis from a closed (r, z) profile.

    `segments` starts with a point; each next item is a point (straight line) or
    ("arc", through, end).
    """
    edges, cur = [], segments[0]
    for s in segments[1:] + [segments[0]]:
        if s[0] == "arc":
            _, mid, end = s
            edges.append(Part.Arc(V(cur[0], 0, cur[1]), V(mid[0], 0, mid[1]), V(end[0], 0, end[1])).toShape())
            cur = end
        else:
            if (s[0] - cur[0]) ** 2 + (s[1] - cur[1]) ** 2 > 1e-12:
                edges.append(Part.LineSegment(V(cur[0], 0, cur[1]), V(s[0], 0, s[1])).toShape())
            cur = s
    face = Part.Face(Part.Wire(edges))
    return face.revolve(V(0, 0, 0), Z, 360)


def quarter(cx, cz, r, a0, a1):
    """Point on a circle at the middle angle, for an arc from a0 to a1 (degrees)."""
    a = math.radians((a0 + a1) / 2)
    return (cx + r * math.cos(a), cz + r * math.sin(a))


class Module:
    """The parts of the dispenser for parameters `p`."""

    def __init__(self, p):
        self.p = p
        self.ex, self.ey = p.exit_xy
        # The tube is drawn at angle 0 and then turned to where each tube stands.
        self.post_x0 = p.disc_r + 2.0
        self.post_x1 = self.post_x0 + p.tube_post_t
        self.foot_x1 = self.post_x1 + 2.0
        self.foot_holes = [((self.post_x0 + self.foot_x1) / 2, s * (p.tube_foot_w / 2 - 5.0))
                           for s in (-1, 1)]
        self.servo_xc = p.servo_xc  # body centre, servo drawn along x; shaft at x = 0
        self.lid_screws = [(p.lid_screw_r * math.cos(math.radians(a)), p.lid_screw_r * math.sin(math.radians(a)))
                           for a in p.lid_screw_angles_deg]
        self.post_hole_top = -40.0

    def capsule(self):
        """One capsule with its lower end on z = 0 and its axis on the z axis."""
        p = self.p
        s = cyl(p.capsule_rim_d / 2, 0, p.capsule_rim_t)
        pts = p.capsule_profile()
        for (ra, ha), (rb, hb) in zip(pts, pts[1:]):
            s = s.fuse(Part.makeCone(ra, rb, hb - ha, V(0, 0, ha)))
        s = s.removeSplitter()
        if p.capsule_rim_up:
            s.rotate(V(0, 0, p.capsule_h / 2), V(1, 0, 0), 180)
        return s

    def disc(self):
        """The rotating disc, drawn with its pocket at angle 0."""
        p = self.p
        d = cyl(p.disc_r, p.disc_z0, p.disc_z1)
        d = d.cut(cyl(p.pocket_r, p.disc_z0 - 1, p.disc_z1 + 1, p.track_r, 0))
        c = p.pocket_chamfer
        if c > 0:
            e = 0.1  # run the cutter slightly past the top face
            d = d.cut(Part.makeCone(p.pocket_r, p.pocket_r + c + e, c + e,
                                    V(p.track_r, 0, p.disc_z1 - c)))
        d = d.cut(cyl(p.disc_bore_d / 2, p.disc_z0 - 1, p.disc_z1 + 1))
        # Horn recess, along y so that it stays clear of the pocket.
        d = d.cut(box(-p.horn_slot_w / 2, p.horn_slot_w / 2, -p.horn_slot_l / 2, p.horn_slot_l / 2,
                      p.disc_z0 - 1, p.disc_z0 + p.horn_slot_depth))
        return d

    def floor(self):
        """The lid: the plate the disc turns on, with the exit hole, servo posts,
        load-cell boss and the holes for the tube feet. It closes the top of the housing."""
        p = self.p
        f = cyl(p.floor_r, -p.floor_t, 0)
        f = f.cut(cyl(p.exit_r, -p.floor_t - 1, 1, self.ex, self.ey))
        f = f.cut(cyl(6.5, -p.floor_t - 1, 1))  # clears the servo output boss

        # Two posts; the servo tabs are screwed up against their lower faces. Drawn
        # along x, then turned with the servo.
        tab0, tab1 = self.servo_xc - p.servo_tab_span / 2, self.servo_xc + p.servo_tab_span / 2
        body0, body1 = self.servo_xc - p.servo_body_l / 2, self.servo_xc + p.servo_body_l / 2
        w = p.servo_body_w / 2
        for x0, x1 in ((tab0, body0 - 0.3), (body1 + 0.3, tab1)):
            f = f.fuse(rotated(box(x0, x1, -w, w, p.servo_tab_top_z, -p.floor_t), p.servo_angle_deg))
        for s in (-1, 1):
            x, y = rotated_xy(self.servo_xc + s * p.servo_tab_hole_spacing / 2, 0.0, p.servo_angle_deg)
            f = f.cut(cyl(0.9, p.servo_tab_top_z - 1, -p.floor_t, x, y))

        # Boss over the free (front) end of the load cell; M4 countersunk screws from above.
        f = f.fuse(box(p.lc_x - p.lc_w / 2, p.lc_x + p.lc_w / 2, p.lc_y1 - p.lc_pad_l, p.lc_y1,
                       p.lc_top_z, -p.floor_t))
        for y in p.lc_free_holes_y:
            f = f.cut(cyl(2.25, p.lc_top_z - 1, 1, p.lc_x, y))
            f = f.cut(Part.makeCone(2.25, 4.6, 2.35, V(p.lc_x, y, -2.25)))

        # Pilot holes for each tube foot (M3 self-tapping).
        for angle in p.tube_angles_deg:
            for hx, hy in self.foot_holes:
                x, y = rotated_xy(hx, hy, angle)
                f = f.cut(cyl(1.4, -p.floor_t - 1, 1, x, y))
        # M3 countersunk screws into the housing's bosses.
        for x, y in self.lid_screws:
            f = f.cut(cyl(1.7, -p.floor_t - 1, 1, x, y))
            f = f.cut(Part.makeCone(1.7, 3.3, 1.6, V(x, y, -1.6)))
        return f

    def housing(self):
        """The shell under the lid: wall, rounded belly, exit channel, and a hole in
        the belly for the stand's post. Everything in it is weighed."""
        p = self.p
        R, t, ft = p.housing_r, p.housing_t, p.housing_top_fillet
        wall, bottom, cx, br = -p.housing_wall_h, p.housing_bottom_z, p.bowl_cx, p.bowl_r
        outer = revolve([(0, 0), (R - ft, 0), ("arc", quarter(R - ft, -ft, ft, 90, 0), (R, -ft)),
                         (R, wall), ("arc", quarter(cx, wall, br, 0, -90), (cx, bottom)), (0, bottom)])
        ri, top_c = R - t, -p.floor_t - p.ledge_h
        cavity = revolve([(0, top_c), (ri, top_c), (ri, wall),
                          ("arc", quarter(cx, wall, br - t, 0, -90), (cx, bottom + t)), (0, bottom + t)])
        cavity = cavity.fuse(cyl(ri - p.ledge_w, top_c - 0.5, -p.floor_t + 0.01))
        h = outer.cut(cavity).cut(cyl(ri, -p.floor_t, 1))

        # Bosses for the lid screws, each tied to the wall by a rib.
        for (x, y), a in zip(self.lid_screws, p.lid_screw_angles_deg):
            z0 = -p.floor_t - p.lid_boss_h
            boss = cyl(p.lid_boss_r, z0, -p.floor_t, p.lid_screw_r, 0)
            boss = boss.fuse(box(p.lid_screw_r, ri + 0.5, -p.lid_boss_r, p.lid_boss_r, z0, -p.floor_t))
            boss = boss.cut(cyl(1.4, z0 + 2, -p.floor_t + 1, p.lid_screw_r, 0))
            h = h.fuse(rotated(boss, a))

        # Exit channel from the lid down through the belly, with a rounded lip below.
        r_out = p.exit_r + p.channel_wall
        h = h.fuse(cyl(r_out, bottom + 1.5, -p.floor_t, self.ex, self.ey))
        lip = p.exit_lip_r
        cutter = revolve([(0, bottom - 5), (p.exit_r + lip + 6, bottom - 5), (p.exit_r + lip + 6, bottom),
                          (p.exit_r + lip, bottom),
                          ("arc", quarter(p.exit_r + lip, bottom + lip, lip, -90, -180), (p.exit_r, bottom + lip)),
                          (p.exit_r, 1), (0, 1)])
        cutter.translate(V(self.ex, self.ey, 0))
        h = h.cut(cutter)
        # Break-beam holes straight across the channel (sensor inside the housing).
        z_ir = (bottom - p.floor_t) / 2
        length = 2 * r_out + 4
        h = h.cut(Part.makeCylinder(p.ir_hole_d / 2, length, V(self.ex - length / 2, self.ey, z_ir), V(1, 0, 0)))

        # Hole for the stand's post, with the same clearance the stand is shaped with.
        px, py = p.post_xy
        c = p.post_clear
        h = h.cut(rounded_box(px, py, p.post_half[0] + c, p.post_half[1] + c, Stand.POST_CORNER + c,
                              bottom - 5, self.post_hole_top))
        return h

    def tube(self):
        """Capsule tube with its arm, post and foot, drawn at angle 0."""
        p = self.p
        tx = p.track_r
        arm_z1 = p.tube_z0 + p.tube_arm_h
        pw = p.tube_post_w / 2
        t = cyl(p.tube_outer_r, p.tube_z0, p.tube_z1, tx, 0)
        t = t.fuse(box(tx, self.post_x1, -pw, pw, p.tube_z0, arm_z1))
        t = t.fuse(box(self.post_x0, self.post_x1, -pw, pw, 0, arm_z1))
        t = t.fuse(box(self.post_x0, self.foot_x1, -p.tube_foot_w / 2, p.tube_foot_w / 2,
                       0, p.tube_foot_t))
        t = t.cut(cyl(p.tube_inner_r, p.tube_z0 - 1, p.tube_z1 + 1, tx, 0))
        for x, y in self.foot_holes:
            t = t.cut(cyl(1.7, -1, p.tube_foot_t + 1, x, y))
        return t

    def servo(self):
        """Bought part, as a block: body, tabs and shaft."""
        p = self.p
        w = p.servo_body_w / 2
        body_top = p.servo_tab_top_z + 4.3
        s = box(self.servo_xc - p.servo_body_l / 2, self.servo_xc + p.servo_body_l / 2, -w, w,
                p.servo_bottom_z, body_top)
        s = s.fuse(box(self.servo_xc - p.servo_tab_span / 2, self.servo_xc + p.servo_tab_span / 2,
                       -w, w, p.servo_tab_top_z - p.servo_tab_t, p.servo_tab_top_z))
        s = s.fuse(cyl(2.4, body_top, p.servo_shaft_tip_z))
        return rotated(s, p.servo_angle_deg)

    def load_cell(self):
        """Bought part, as a block, along y."""
        p = self.p
        return box(p.lc_x - p.lc_w / 2, p.lc_x + p.lc_w / 2, p.lc_y0, p.lc_y1, p.lc_bottom_z, p.lc_top_z)

    def capsule_stacks(self, which=None):
        """Capsules in the tubes listed in `which` (default all), with the disc at home."""
        p = self.p
        one = self.capsule()
        capsules = []
        for i, (in_pocket, (tx, ty)) in enumerate(zip(p.preloaded, p.tubes_xy)):
            if which is not None and i not in which:
                continue
            z0 = 0.0 if in_pocket else p.disc_z1
            for k in range(p.n_capsules):
                c = one.copy()
                c.translate(V(tx, ty, z0 + k * p.capsule_h))
                capsules.append(c)
        return Part.makeCompound(capsules)


# --- checks on the stand ------------------------------------------------------------

def surface_points(shape, spacing=2.0, seed=1):
    """Points on the surface of a solid: its tessellation plus random points inside
    each triangle, about one per spacing**2 mm2."""
    pts, faces = shape.tessellate(0.1)
    v = np.array([(q.x, q.y, q.z) for q in pts])
    f = np.array(faces, dtype=np.int64)
    if f.size == 0:
        return v
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = np.ceil(area / spacing ** 2).astype(int)
    rng = np.random.default_rng(seed)
    tri = np.repeat(np.arange(len(f)), n)
    u, w = rng.random(tri.size), rng.random(tri.size)
    flip = u + w > 1
    u[flip], w[flip] = 1 - u[flip], 1 - w[flip]
    inner = a[tri] + u[:, None] * (b[tri] - a[tri]) + w[:, None] * (c[tri] - a[tri])
    return np.concatenate([v, inner])


def mesh_mass_props(verts, tris):
    """Volume (mm3) and centre of mass of a closed, outward-facing triangle mesh."""
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    vol6 = np.einsum("ij,ij->i", a, np.cross(b, c))
    volume = vol6.sum() / 6
    com = ((a + b + c) * vol6[:, None]).sum(0) / (4 * vol6.sum())
    return volume, com


def centre_of_mass(shape):
    """Centre of mass of a shape made of one or more solids."""
    solids = shape.Solids
    total = sum(s.Volume for s in solids)
    return sum((np.array(tuple(s.CenterOfMass)) * s.Volume for s in solids), np.zeros(3)) / total


def convex_hull_2d(pts):
    pts = sorted(set(map(tuple, np.round(pts, 3))))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def inside_margin(hull, q):
    """Distance from q to the nearest edge of a counter-clockwise convex polygon
    (negative if q is outside)."""
    best = float("inf")
    for i in range(len(hull)):
        (x0, y0), (x1, y1) = hull[i], hull[(i + 1) % len(hull)]
        ex, ey = x1 - x0, y1 - y0
        best = min(best, (ex * (q[1] - y0) - ey * (q[0] - x0)) / math.hypot(ex, ey))
    return best


def build(p):
    """Build, check and write the dispenser. Returns the list of problems found."""
    problems = p.check()
    if problems:
        return problems
    m = Module(p)

    tube, disc = m.tube(), m.disc()
    tubes = {f"tube_{i + 1}": rotated(tube, angle) for i, angle in enumerate(p.tube_angles_deg)}
    fixed = {**tubes, "floor": m.floor(), "housing": m.housing(), "servo": m.servo(),
             "load_cell": m.load_cell()}
    placed = {**fixed, "disc": rotated(disc, p.home_angle_deg), "capsules": m.capsule_stacks()}
    printed = {"tube": tube, "disc": disc, "floor": fixed["floor"], "housing": fixed["housing"]}

    for name, shape in printed.items():
        if not shape.isValid():
            problems.append(f"{name}: geometry is not a valid solid")

    # No two solid parts may share volume. Everything is tested with the disc at home;
    # the disc is then tested against the fixed parts at each angle where it stops.
    names = list(placed)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = placed[a].common(placed[b]).Volume
            if v > 1e-3:
                problems.append(f"{a} and {b} overlap by {v:.1f} mm3 (disc at home)")
    for stop in sorted(set(p.stops_deg)):
        turned = rotated(disc, p.home_angle_deg + stop)
        for b, shape in fixed.items():
            v = turned.common(shape).Volume
            if v > 1e-3:
                problems.append(f"disc and {b} overlap by {v:.1f} mm3 (disc turned {stop:g} degrees)")

    # The stand: mesh it, then measure its distance to every other part.
    stand = Stand(p)
    verts, tris = stand.mesh(p.mesh_step)
    print(f"stand mesh: {len(tris)} triangles")
    clearance = {}
    for name, shape in placed.items():
        q = surface_points(shape)
        clearance[name] = float(stand.sdf(q[:, 0], q[:, 1], q[:, 2]).min())
    for name, gap in clearance.items():
        if name == "load_cell":
            if gap < -0.2:
                problems.append(f"stand enters the load cell by {-gap:.2f} mm")
            if gap > 0.2:
                problems.append(f"stand does not reach the load cell ({gap:.2f} mm short)")
        elif name in ("housing", "floor"):
            if gap < p.stand_gap - 0.1:
                problems.append(f"stand comes within {gap:.2f} mm of the {name} "
                                f"(needs {p.stand_gap:g} mm, or it disturbs the weighing)")
        elif gap < 1.0:
            problems.append(f"stand comes within {gap:.2f} mm of {name}")
    if abs(verts[:, 2].min() - p.ground_z) > 0.05:
        problems.append(f"stand bottom is at z = {verts[:, 2].min():.2f}, not on the table")

    # Read the stand mesh into FreeCAD (as an STL reader does: equal points merged)
    # and check it is a closed solid.
    out = os.path.join(HERE, "export" + p.suffix)
    os.makedirs(out, exist_ok=True)
    scratch = os.path.join(out, "_stand_raw.stl")
    write_stl(scratch, verts, tris)
    stand_mesh = Mesh.Mesh(scratch)
    os.remove(scratch)
    accuracy = float(np.abs(stand.sdf(verts[:, 0], verts[:, 1], verts[:, 2])).max())
    # The mesh is only as close as the grid allows, so also measure the gap from the
    # mesh itself to the housing (with its post hole).
    x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
    mesh_gap = float(stand.carve(x, y, z).min())
    clearance["housing (mesh)"] = mesh_gap
    if mesh_gap < p.stand_gap - 0.05:
        problems.append(f"stand mesh comes within {mesh_gap:.2f} mm of the housing")
    for problem, bad in (("is not closed", not stand_mesh.isSolid()),
                         ("has non-manifold edges", stand_mesh.hasNonManifolds()),
                         ("has inconsistent facet orientation", stand_mesh.hasNonUniformOrientedFacets()),
                         ("intersects itself", stand_mesh.hasSelfIntersections())):
        if bad:
            problems.append(f"stand mesh {problem}")
    sv = np.array([(q.x, q.y, q.z) for q in stand_mesh.Points])
    st = np.array([f.PointIndices for f in stand_mesh.Facets], dtype=np.int64)
    stand_vol, stand_com = mesh_mass_props(sv, st)

    # Tipping: centre of mass against the footprint of the stand.
    hull = convex_hull_2d(sv[sv[:, 2] < p.ground_z + 0.3][:, :2])
    density = p.print_density / 1000.0  # g/mm3
    base_parts = [(stand_vol * density, stand_com)]
    for name in (*tubes, "floor", "housing", "disc"):
        s = placed[name]
        base_parts.append((s.Volume * density, centre_of_mass(s)))
    base_parts.append((p.servo_mass_g, centre_of_mass(placed["servo"])))
    base_parts.append((p.lc_mass_g, centre_of_mass(placed["load_cell"])))
    one_capsule_g = p.capsule_mass_g
    tipping = {}
    loads = [("full", tuple(range(p.n_tubes)))]
    if p.n_tubes > 1:
        loads += [(f"tube {i + 1} only", (i,)) for i in range(p.n_tubes)]
    for label, which in loads + [("empty", ())]:
        parts = list(base_parts)
        for i in which:
            tx, ty = p.tubes_xy[i]
            parts.append((one_capsule_g * p.n_capsules,
                          np.array([tx, ty, p.disc_z1 + p.n_capsules * p.capsule_h / 2])))
        mass = sum(w for w, _ in parts)
        com = sum(w * c for w, c in parts) / mass
        margin = inside_margin(hull, com[:2])
        tipping[label] = (mass, com, margin)
        if margin < TIP_MARGIN:
            problems.append(f"{label}: centre of mass is only {margin:.1f} mm inside the footprint")

    print()
    print(f"{'part':<10} {'x':>7} {'y':>7} {'z':>7}  {'volume cm3':>10}")
    for name, shape in {**printed, "servo": fixed["servo"], "load_cell": fixed["load_cell"]}.items():
        bb = shape.BoundBox
        print(f"{name:<10} {bb.XLength:7.1f} {bb.YLength:7.1f} {bb.ZLength:7.1f}  {shape.Volume / 1000:10.1f}")
    span = sv.max(0) - sv.min(0)
    print(f"{'stand':<10} {span[0]:7.1f} {span[1]:7.1f} {span[2]:7.1f}  {stand_vol / 1000:10.1f}"
          f"   ({stand_mesh.CountFacets} triangles, within {accuracy:.2f} mm of the exact surface)")
    print()
    print("stand clearance to each part (mm):")
    for name, gap in clearance.items():
        print(f"  {name:<10} {gap:6.2f}")
    print("centre of mass inside the footprint:")
    for label, (mass, com, margin) in tipping.items():
        print(f"  {label:<16} {mass:6.0f} g at ({com[0]:6.1f}, {com[1]:6.1f}, {com[2]:6.1f}),"
              f" {margin:5.1f} mm inside")
    if problems:
        return problems

    # The full mesh goes to print as 3MF (a quarter of the size of the same STL).
    # The assembly gets a lighter copy, for display only.
    stand_mesh.write(os.path.join(out, "stand.3mf"))
    shown = stand_mesh.copy()
    shown.decimate(STAND_SHOWN_TRIANGLES)
    # An even lighter copy is the stand's picture in the simulation.
    pictured = shown.copy()
    pictured.decimate(STAND_PICTURE_TRIANGLES)
    pictured.write(os.path.join(out, "stand_picture.stl"))
    doc = App.newDocument("dispenser")
    for name, shape in placed.items():
        doc.addObject("Part::Feature", name).Shape = shape
    doc.addObject("Mesh::Feature", "stand").Mesh = shown
    doc.recompute()
    assembly = os.path.join(HERE, "dispenser.FCStd")
    if os.path.exists(assembly):
        os.remove(assembly)  # otherwise FreeCAD keeps the old one as a .FCBak next to it
    doc.saveAs(assembly)

    to_export = dict(printed)
    to_export["capsule"] = m.capsule()  # not printed; used as the picture in the simulation
    for name, shape in to_export.items():
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2)
        mesh.write(os.path.join(out, name + ".stl"))
    print(f"OK: no overlaps, stand clear; wrote dispenser.FCStd, {len(to_export)} STL files, "
          f"stand.3mf and stand_picture.stl")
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
