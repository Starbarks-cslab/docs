"""Render the exported parts as one picture, four views: preview.png.

    python preview.py

Needs MuJoCo and numpy (see ../../../controllers/simulation/requirements.txt), and the files that
`build.py` writes to export/. Only draws; it checks nothing.

Views: the module from the front and from the back, the side, and the mechanism
up close from the back.
"""

import os
import struct
import zlib

import mujoco
import numpy as np

from params import P

HERE = os.path.dirname(os.path.abspath(__file__))
EXPORT = os.path.join(HERE, "export")
MM = 0.001
# name, azimuth, elevation, distance (m), what the camera looks at (mm)
MID = (10, -20, (P.ground_z + P.rail_z1) / 2)
VIEWS = (("front", -55, -14, 0.72, MID), ("back", 125, -14, 0.72, MID),
         ("side", 180, -4, 0.72, MID), ("mechanism", 35, -8, 0.22, (5, -12, 25)))
SIZE = (800, 800)
COLOURS = {"stand_base": "0.10 0.10 0.11 1", "stand_wall": "0.14 0.14 0.15 1", "stand_arm": "0.18 0.18 0.19 1", "rails": "0.62 0.88 0.80 0.45", "rocker": "0.85 0.65 0.29 1", "servo_clamp": "0.55 0.80 0.72 1",
           "servo": "0.18 0.37 0.69 1", "load_cell": "0.79 0.80 0.82 1", "ir_sensor": "0.10 0.25 0.60 1", "electronics": "0.93 0.93 0.90 1",
           "tray": "0.25 0.25 0.27 1", "lid": "0.62 0.88 0.80 0.6"}


def model_xml():
    p = P
    parts = list(COLOURS) + ["capsule"]
    assets = "\n".join(
        f'<mesh name="{n}" file="{os.path.join(EXPORT, n + ".stl").replace(os.sep, "/")}" scale="{MM} {MM} {MM}"/>'
        for n in parts)
    geoms = [f'<geom name="{n}" type="mesh" mesh="{n}" rgba="{rgba}" material="glossy"/>'
             for n, rgba in COLOURS.items()]
    for k in range(p.n_capsules):  # on their side: the mesh's axis (z) to the front
        pos = (0, (p.groove_w - p.capsule_rim_t) / 2 * MM, (p.rim_r + k * p.pitch) * MM)
        geoms.append(f'<geom type="mesh" mesh="capsule" rgba="0.42 0.24 0.11 1" '
                     f'pos="{pos[0]} {pos[1]} {pos[2]}" quat="0.7071068 -0.7071068 0 0"/>')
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
    <light pos="-0.4 0.6 0.9" dir="0.4 -0.6 -0.9" diffuse="0.7 0.7 0.7" castshadow="true"/>
    <light pos="0.5 -0.4 0.4" dir="-0.5 0.4 -0.4" diffuse="0.3 0.3 0.3" castshadow="false"/>
    <geom name="table" type="plane" size="1 1 0.01" pos="0 0 {p.ground_z * MM}" rgba="0.82 0.82 0.80 1"/>
    {chr(10).join(geoms)}
  </worldbody>
</mujoco>"""


def main():
    model = mujoco.MjModel.from_xml_string(model_xml())
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    renderer = mujoco.Renderer(model, height=SIZE[1], width=SIZE[0])
    cam = mujoco.MjvCamera()
    tiles = []
    for _, azimuth, elevation, distance, lookat in VIEWS:
        cam.azimuth, cam.elevation, cam.distance = azimuth, elevation, distance
        cam.lookat[:] = [v * MM for v in lookat]
        renderer.update_scene(data, camera=cam)
        tiles.append(renderer.render())
    image = np.concatenate([np.concatenate(tiles[:2], 1), np.concatenate(tiles[2:], 1)], 0)
    out = os.path.join(HERE, "preview.png")
    write_png(out, image)
    print("wrote", out)


def write_png(path, rgb):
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
