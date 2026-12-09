"""The stand: floor crescent, C-arm, cradle and load-cell post as one smooth piece.

The shape is a signed distance function (negative inside) built from simple pieces
joined with a smooth minimum, so the arm flows into both crescents with wide
fillets. FreeCAD cannot fillet blends like these reliably, so the stand is meshed
here instead, by marching tetrahedra on a grid. Needs numpy only, so it runs inside FreeCAD's Python.

Pieces (params.py coordinates, the arm lies in the plane x = 0, behind the axis):
- floor crescent on the table, widest at the back and tapering to two tips;
- the same shape, larger, as a cradle around the bottom of the housing;
- the arm, a bowed C that joins both crescents at `arm_r` behind the axis;
- a post from the arm up through a hole in the belly to the fixed end of the
  load cell. The housing (with that hole) is carved out with `stand_gap` around it,
  so the stand touches the weighed parts only through the load cell.
"""

import numpy as np


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def rounded_rect(x, y, hx, hy, r):
    """Signed distance to a rectangle of half sizes hx, hy with corner radius r."""
    qx = np.abs(x) - hx + r
    qy = np.abs(y) - hy + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def _box(u, v, cu, cv, hu, hv):
    qu = np.abs(u - cu) - hu
    qv = np.abs(v - cv) - hv
    return np.hypot(np.maximum(qu, 0), np.maximum(qv, 0)) + np.minimum(np.maximum(qu, qv), 0)


class Stand:
    POST_CORNER = 4.0
    # The mesh follows the exact surface only to within part of a grid step, so the
    # housing is carved this much deeper; the printed mesh still keeps `stand_gap`.
    MESH_MARGIN = 0.5

    def __init__(self, p, samples=320):
        self.p = p
        zb = p.ground_z + 8.0
        zt = p.cradle_top_z - 16.0
        zm = (zb + zt) / 2
        ctrl = np.array([(-p.arm_r, zb), (-p.arm_bow, zm - 22.0), (-p.arm_bow, zm + 22.0), (-p.arm_r, zt)])
        t = np.linspace(0.0, 1.0, samples)
        u = 1.0 - t
        b = np.stack([u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3], 1)
        db = np.stack([-3 * u * u, 3 * u * u - 6 * u * t, 6 * u * t - 3 * t * t, 3 * t * t], 1)
        pts, tan = b @ ctrl, db @ ctrl
        tan /= np.linalg.norm(tan, axis=1)[:, None]
        f = u ** 4 + t ** 4
        self.sy, self.sz = pts[:, 0], pts[:, 1]
        self.ty, self.tz = tan[:, 0], tan[:, 1]
        self.ny, self.nz = -tan[:, 1], tan[:, 0]
        self.w = p.arm_w[0] + p.arm_w[1] * f
        self.h = p.arm_t[0] + p.arm_t[1] * f
        self.last = samples - 1

    # --- pieces ---------------------------------------------------------------
    def _arm_terms(self, y, z, chunk=20000):
        """Nearest centre-line sample, normal offset and along offset for points (y, z)."""
        y, z = np.ravel(y), np.ravel(z)
        idx = np.empty(y.shape, dtype=np.int64)
        for s in range(0, y.size, chunk):
            dy = y[s:s + chunk, None] - self.sy[None, :]
            dz = z[s:s + chunk, None] - self.sz[None, :]
            idx[s:s + chunk] = np.argmin(dy * dy + dz * dz, axis=1)
        ry, rz = y - self.sy[idx], z - self.sz[idx]
        return idx, ry * self.ny[idx] + rz * self.nz[idx], ry * self.ty[idx] + rz * self.tz[idx]

    def _arm(self, x, idx, n, a):
        w, h = self.w[idx], self.h[idx]
        d = (np.hypot(x / w, n / h) - 1.0) * np.minimum(w, h)
        d = np.where(idx == 0, np.maximum(d, -a), d)
        return np.where(idx == self.last, np.maximum(d, a), d)

    def _crescent(self, x, y, z, R, RI, D, hh, top):
        d2 = np.maximum(np.hypot(x, y) - R, RI - np.hypot(x, y - D))
        back = np.clip((1.0 - y / R) / 2.0, 0.0, 1.0)
        half = hh[0] + hh[1] * back ** 0.9
        zc = self.p.cradle_top_z - half if top else self.p.ground_z + half
        return np.hypot(np.maximum(d2 + half, 0), np.abs(z - zc)) - half

    def housing(self, x, y, z):
        """Signed distance to the outside of the housing (shell and lid together)."""
        p = self.p
        r = np.hypot(x, y)
        bottom, wall = p.housing_bottom_z, -p.housing_wall_h
        upper = _box(r, z, p.housing_r / 2, wall / 2, p.housing_r / 2, -wall / 2)
        lower = _box(r, z, p.bowl_cx / 2, bottom / 2, p.bowl_cx / 2, -bottom / 2)
        bowl = np.hypot(r - p.bowl_cx, z - wall) - p.bowl_r
        return np.minimum(np.minimum(upper, lower), np.maximum(bowl, z - wall))

    def post_hole(self, x, y):
        p = self.p
        px, py = p.post_xy
        c = p.post_clear
        return rounded_rect(x - px, y - py, p.post_half[0] + c, p.post_half[1] + c, self.POST_CORNER + c)

    def carve(self, x, y, z):
        """Distance to the housing with the post hole cut through its belly. Around
        the hole's rim (a right-angled edge) this is the true, rounded distance, so
        the stand follows it smoothly instead of with a crease."""
        a = self.housing(x, y, z)
        b = -self.post_hole(x, y)
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)

    def _post(self, x, y, z):
        p = self.p
        px, py = p.post_xy
        d = rounded_rect(x - px, y - py, p.post_half[0], p.post_half[1], self.POST_CORNER)
        return np.maximum(d, np.maximum(p.post_bottom_z - z, z - p.lc_bottom_z))

    # --- the whole stand --------------------------------------------------------
    def _sdf(self, x, y, z, arm):
        p = self.p
        d = smin(arm, self._crescent(x, y, z, p.foot_R, p.foot_RI, p.foot_D, p.foot_hh, False), p.blend)
        d = smin(d, self._crescent(x, y, z, p.cradle_R, p.cradle_RI, p.cradle_D, p.cradle_hh, True),
                 p.blend)
        d = np.maximum(d, p.ground_z - z)                  # flat on the table
        d = smax(d, z - p.cradle_top_z, 3.0)               # rounded rim on the cradle
        d = smin(d, self._post(x, y, z), 8.0)
        d = smax(d, p.stand_gap + self.MESH_MARGIN - self.carve(x, y, z), 3.0)
        for hy in p.lc_fixed_holes_y:                      # M5 screws from below
            hole = np.maximum(np.hypot(x - p.lc_x, y - hy) - p.lc_screw_d / 2, p.post_bottom_z - 40 - z)
            d = np.maximum(d, -hole)
        return d

    def sdf(self, x, y, z):
        """Signed distance at points (any shape); negative inside the stand."""
        x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
        shape = x.shape
        x, y, z = x.ravel(), y.ravel(), z.ravel()
        idx, n, a = self._arm_terms(y, z)
        return self._sdf(x, y, z, self._arm(x, idx, n, a)).reshape(shape)

    def bounds(self):
        p = self.p
        r = max(p.foot_R, p.cradle_R) + 4
        back = p.arm_bow + p.arm_t[0] + p.arm_t[1] + 10
        return ((-r, r), (-back, r), (p.ground_z - 1.5, p.lc_bottom_z + 2.0))

    def field(self, step):
        """The distance on a grid. Returns (values[z, y, x], origin, step)."""
        (x0, x1), (y0, y1), (z0, z1) = self.bounds()
        xs = np.arange(x0, x1 + step, step)
        ys = np.arange(y0, y1 + step, step)
        zs = np.arange(z0, z1 + step, step)
        out = np.empty((zs.size, ys.size, xs.size), dtype=np.float32)
        X, Y = np.meshgrid(xs, ys)  # [y, x]
        for k, z in enumerate(zs):
            idx, n, a = self._arm_terms(ys, np.full(ys.size, z))
            arm = self._arm(X, idx[:, None], n[:, None], a[:, None])
            out[k] = self._sdf(X, Y, np.full(X.shape, z), arm)
        # Keep every grid point a little off the surface. Otherwise several vertices
        # land on the same grid point, and a reader that merges equal points (as STL
        # readers do) sees edges shared by more than two triangles.
        eps = np.float32(0.02 * step)
        near = np.abs(out) < eps
        out[near] = np.where(out[near] < 0, -eps, eps)
        return out, np.array([x0, y0, z0]), step

    # --- meshing ------------------------------------------------------------------
    def mesh(self, step):
        """Triangle mesh of the surface: (vertices[n, 3], triangles[m, 3]), outward facing."""
        F, origin, step = self.field(step)
        nz, ny, nx = F.shape
        inside = F < 0
        # Cube corners as (dz, dy, dx); tets share the diagonal 0-6 (consistent between cubes).
        corners = [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)]
        tets = np.array([(0, 1, 2, 6), (0, 2, 3, 6), (0, 3, 7, 6), (0, 7, 4, 6), (0, 4, 5, 6), (0, 5, 1, 6)])

        def view(c):
            dz, dy, dx = c
            return inside[dz:nz - 1 + dz, dy:ny - 1 + dy, dx:nx - 1 + dx]

        any_in = np.zeros((nz - 1, ny - 1, nx - 1), bool)
        all_in = np.ones_like(any_in)
        for c in corners:
            v = view(c)
            any_in |= v
            all_in &= v
        cz, cy, cx = np.nonzero(any_in & ~all_in)
        del any_in, all_in
        flat = F.ravel()
        gidx = np.stack([((cz + dz) * ny + (cy + dy)) * nx + (cx + dx) for dz, dy, dx in corners], 1)
        T = gidx[:, tets].reshape(-1, 4)
        V = flat[T]
        ins = V < 0
        cnt = ins.sum(1)

        def coords(g):
            ix = g % nx
            iy = (g // nx) % ny
            iz = g // (nx * ny)
            return origin + step * np.stack([ix, iy, iz], -1)

        def det(a, b, c, d):
            pa = coords(a)
            return np.einsum("ij,ij->i", coords(b) - pa, np.cross(coords(c) - pa, coords(d) - pa))

        # Each triangle is oriented from the sign of its tetrahedron's volume, which is
        # exact on the grid, so the surface is consistently outward even where a
        # triangle is tiny.
        tris_edges, flips = [], []
        # One corner on its own: one triangle.
        for lone_inside in (True, False):
            sel = cnt == (1 if lone_inside else 3)
            t, ii = T[sel], ins[sel]
            lone = np.argmax(ii if lone_inside else ~ii, axis=1)
            others = np.array([[j for j in range(4) if j != k] for k in range(4)])[lone]
            a = t[np.arange(t.shape[0]), lone]
            o = np.take_along_axis(t, others, 1)
            tris_edges.append(np.stack([np.stack([a, o[:, k]], 1) for k in range(3)], 1))
            vol = det(a, o[:, 0], o[:, 1], o[:, 2])
            flips.append(vol < 0 if lone_inside else vol > 0)
        # Two and two: a quad, as two triangles.
        sel = cnt == 2
        t, ii = T[sel], ins[sel]
        order = np.argsort(~ii, axis=1, kind="stable")
        s = np.take_along_axis(t, order, 1)
        i0, i1, o0, o1 = s[:, 0], s[:, 1], s[:, 2], s[:, 3]
        e = lambda u, v: np.stack([u, v], 1)  # noqa: E731
        quad = [e(i0, o0), e(i0, o1), e(i1, o1), e(i1, o0)]
        vol = det(i0, i1, o0, o1)
        tris_edges += [np.stack([quad[0], quad[1], quad[2]], 1), np.stack([quad[0], quad[2], quad[3]], 1)]
        flips += [vol < 0, vol < 0]

        edges = np.concatenate(tris_edges)          # [m, 3, 2] grid points of each vertex's edge
        flip = np.concatenate(flips)
        lo, hi = np.minimum(edges[..., 0], edges[..., 1]), np.maximum(edges[..., 0], edges[..., 1])
        keys = lo.astype(np.int64) * flat.size + hi
        uniq, first, inv = np.unique(keys.ravel(), return_index=True, return_inverse=True)
        ea, eb = lo.ravel()[first], hi.ravel()[first]
        fa, fb = flat[ea].astype(float), flat[eb].astype(float)
        tt = (fa / (fa - fb))[:, None]
        verts = coords(ea) + tt * (coords(eb) - coords(ea))
        tris = inv.reshape(-1, 3)
        tris[flip] = tris[flip][:, [0, 2, 1]]
        return verts, tris


def write_stl(path, verts, tris):
    """Binary STL."""
    tri = verts[tris].astype(np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as fh:
        fh.write(b"capsule dispenser stand".ljust(80, b" "))
        fh.write(np.uint32(len(tris)).tobytes())
        fh.write(rec.tobytes())
