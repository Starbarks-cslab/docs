"""Render the exported parts as one picture, from four sides: preview.png.

    python preview.py

Needs MuJoCo and numpy (see ../../../controllers/simulation/requirements.txt), and the files that
`build.py` writes to export/. Only draws; it checks nothing.
"""

import math
import os
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import mujoco
import numpy as np

from params import P

HERE = os.path.dirname(os.path.abspath(__file__))
EXPORT = os.path.join(HERE, "export")
MM = 0.001
VIEWS = (("front", 120, -12), ("back", -60, -12), ("side", 180, -5), ("below", 100, 35))
SIZE = (800, 800)


def read_3mf(path):
    """Vertices and triangles of the first mesh in a 3MF file."""
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith(".model"))
        root = ET.fromstring(z.read(name))
    ns = {"m": root.tag.split("}")[0].strip("{")}
    mesh = root.find(".//m:mesh", ns)
    v = np.array([(float(e.get("x")), float(e.get("y")), float(e.get("z")))
                  for e in mesh.find("m:vertices", ns)])
    t = np.array([(int(e.get("v1")), int(e.get("v2")), int(e.get("v3")))
                  for e in mesh.find("m:triangles", ns)])
    # A 3MF object may carry a transform on its build item.
    item = root.find(".//m:build/m:item", ns)
    if item is not None and item.get("transform"):
        m = np.array([float(x) for x in item.get("transform").split()]).reshape(4, 3)
        v = v @ m[:3] + m[3]
    return v, t


def write_obj(path, v, t):
    with open(path, "w") as fh:
        fh.write("".join(f"v {a:.4f} {b:.4f} {c:.4f}\n" for a, b, c in v))
        fh.write("".join(f"f {a + 1} {b + 1} {c + 1}\n" for a, b, c in t))


def quat_z(deg):
    a = math.radians(deg) / 2
    return f"{math.cos(a):.6f} 0 0 {math.sin(a):.6f}"


def model_xml(stand_obj):
    p = P
    meshes = {name: os.path.join(EXPORT, name + ".stl") for name in ("tube", "disc", "floor", "housing", "capsule")}
    meshes["stand"] = stand_obj
    assets = "\n".join(f'<mesh name="{n}" file="{f.replace(os.sep, "/")}" scale="{MM} {MM} {MM}"/>'
                       for n, f in meshes.items())
    geoms = [
        '<geom type="mesh" mesh="stand" rgba="0.17 0.17 0.19 1" material="glossy"/>',
        '<geom type="mesh" mesh="housing" rgba="0.91 0.90 0.87 1" material="glossy"/>',
        '<geom type="mesh" mesh="floor" rgba="0.91 0.90 0.87 1" material="glossy"/>',
        f'<geom type="mesh" mesh="disc" rgba="0.72 0.70 0.67 1" quat="{quat_z(p.home_angle_deg)}"/>',
    ]
    for a in p.tube_angles_deg:
        geoms.append(f'<geom type="mesh" mesh="tube" rgba="0.62 0.88 0.80 0.45" quat="{quat_z(a)}"/>')
    for in_pocket, (tx, ty) in zip(p.preloaded, p.tubes_xy):
        for k in range(p.n_capsules):
            z = ((0.0 if in_pocket else p.disc_z1) + k * p.capsule_h) * MM
            geoms.append(f'<geom type="mesh" mesh="capsule" rgba="0.55 0.36 0.17 1" pos="{tx * MM} {ty * MM} {z}"/>')
    return f"""
<mujoco>
  <visual>
    <global offwidth="{SIZE[0]}" offheight="{SIZE[1]}"/>
    <headlight ambient="0.35 0.35 0.35" diffuse="0.5 0.5 0.5"/>
    <quality shadowsize="4096"/>
  </visual>
  <asset>
    {assets}
    <material name="glossy" specular="0.6" shininess="0.6"/>
  </asset>
  <worldbody>
    <light pos="-0.4 -0.6 0.9" dir="0.4 0.6 -0.9" diffuse="0.7 0.7 0.7" castshadow="true"/>
    <light pos="0.5 0.4 0.4" dir="-0.5 -0.4 -0.4" diffuse="0.3 0.3 0.3" castshadow="false"/>
    <geom type="plane" size="1 1 0.01" pos="0 0 {p.ground_z * MM}" rgba="0.82 0.82 0.80 1"/>
    {chr(10).join(geoms)}
  </worldbody>
</mujoco>"""


def main():
    v, t = read_3mf(os.path.join(EXPORT, "stand.3mf"))
    with tempfile.TemporaryDirectory() as tmp:
        stand_obj = os.path.join(tmp, "stand.obj")
        write_obj(stand_obj, v, t)
        model = mujoco.MjModel.from_xml_string(model_xml(stand_obj))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    renderer = mujoco.Renderer(model, height=SIZE[1], width=SIZE[0])
    cam = mujoco.MjvCamera()
    cam.lookat[:] = (0, 0, (P.ground_z + P.tube_z1) / 2 * MM)
    cam.distance = 0.95
    tiles = []
    ground = 0  # the plane is the first geom
    for _, azimuth, elevation in VIEWS:
        cam.azimuth, cam.elevation = azimuth, elevation
        model.geom_rgba[ground, 3] = 0.0 if elevation > 0 else 1.0  # no table when seen from below
        renderer.update_scene(data, camera=cam)
        tiles.append(renderer.render())
    image = np.concatenate([np.concatenate(tiles[:2], 1), np.concatenate(tiles[2:], 1)], 0)
    out = os.path.join(HERE, "preview.png")
    _write_png(out, image)
    print("wrote", out)


def _write_png(path, rgb):
    import struct
    import zlib
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        fh.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        fh.write(chunk(b"IEND", b""))


if __name__ == "__main__":
    main()
