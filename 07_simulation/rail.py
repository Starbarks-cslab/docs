"""Simulate the single dispenser: capsules in rails (../06_cad/01_single/params.py).

    python rail.py                       sweep: loadings and tolerances, print the tables
    python rail.py --seeds 10            more random fills per setting
    python rail.py --view                watch one fill and its release cycles
    python rail.py --view --loading dropped
    python rail.py --render rail.png     save a picture of the loaded rails

The capsules lie on their side with their rims in two grooves and stack rim on rim.
A rocker behind the back wall carries a shelf under the lowest rim and two pins. One
cycle swings the rocker forward (pins under the second rim, shelf away: the lowest
capsule falls out of the grooves) and back (the stack drops onto the shelf).

Loadings: `stacked` starts with the capsules in place; `dropped` lets them fall in
from the top of the rails one after another, as when the module is filled by hand.

Rim against rim: two rims are 2.5 mm thick together and the groove is narrower, so
rigid rims cannot pass each other. The simulation's contacts are slightly soft, and a
1.25 mm disc landing on the edge of another at 2 m/s squeezed past it. So one capsule
meets another through a thicker disc on the same axis (`EDGE_T`), which touches
nothing else. This builds in that rims do not pass each other; it is only true while
the groove is narrower than two rims.

Everything else collides as boxes and cylinders. The back wall has no openings for the
shelf and pins: the rocker simply does not collide with the rails (build.py checks
that the real openings clear the rocker over its swing). Rails, rocker and
servo are weighed together in this design, so no load-cell reading is simulated.
"""

import argparse
import dataclasses
import importlib.util
import math
import os
import random
from concurrent.futures import ProcessPoolExecutor

import mujoco

import run
import scene

HERE = os.path.dirname(os.path.abspath(__file__))
MM = scene.MM
LOADINGS = ("stacked", "dropped")
DROP_EVERY_S = 0.6     # between capsules dropped into the rails
SETTLE_S = 1.0
DWELL_S = 0.6          # wait at each end of the swing
JAM_TOL = math.radians(1.0)
EDGE_T = 6.0           # thickness (mm) of the disc that stands in for a rim against another rim


def _load():
    spec = importlib.util.spec_from_file_location(
        "params_rail", os.path.join(HERE, "..", "06_cad", "01_single", "params.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.P


P = _load()


def _box(cls, x0, x1, y0, y1, z0, z1, extra=""):
    return (f'<geom class="{cls}" type="box" pos="{(x0 + x1) / 2 * MM:.6f} {(y0 + y1) / 2 * MM:.6f} '
            f'{(z0 + z1) / 2 * MM:.6f}" size="{(x1 - x0) / 2 * MM:.6f} {(y1 - y0) / 2 * MM:.6f} '
            f'{(z1 - z0) / 2 * MM:.6f}" {extra}/>')


EXPORT = os.path.join(HERE, "..", "06_cad", "01_single", "export")
# CAD parts drawn in the scene: name -> colour. The rocker's turns with the servo.
DRAWN = {"rails": "0.62 0.88 0.80 0.4", "stand_base": "0.10 0.10 0.11 1", "stand_wall": "0.14 0.14 0.15 1", "stand_arm": "0.18 0.18 0.19 1", "servo": "0.18 0.37 0.69 1",
         "load_cell": "0.79 0.80 0.82 1", "ir_sensor": "0.10 0.25 0.60 1",
         "tray": "0.25 0.25 0.27 1", "rocker": "0.85 0.65 0.29 1"}
CABLE_R = 1.2          # mm, drawn radius of a cable (a bundle of jumper wires)
CABLE_STEPS = 14
LYING = (0.7071068, 0.0, 0.7071068, 0.0)   # a capsule lying on the table


def park(p, i):
    """Where capsule `i` lies on the table when it is not in the module (mm)."""
    return (p.stand_x[1] + 40.0 + 45.0 * (i % 3), 40.0 + 45.0 * (i // 3), p.ground_z + p.rim_r)


def cables(p):
    """The wiring, for the picture only: name -> (colour, start, hang, end) in mm. Each
    is drawn as a curve from `start` to `end` that sags towards `hang`. The cables do
    not collide and carry no force: in the real module they must hang slack, because
    the servo, the exit sensor and the free end of the load cell are on the weighed side."""
    bx, bz, face = sum(p.bb_x) / 2, p.bb_z, p.bb_y[1]
    servo = (p.servo_body_x[1], p.pivot_y, p.servo_body_z[0] + 3)
    sensor = (0.0, p.ir_board_y[0] - 6, p.ir_board_z0 + 3)
    cell = (p.lc_w / 2, p.lc_y0 + p.lc_pad_l + 8, (p.lc_bottom_z + p.lc_top_z) / 2)
    usb = (bx, face + 3, bz[0] - 12)
    side = p.stand_x[1] + 60
    return {
        "servo": ("0.85 0.45 0.10 1", servo, (servo[0] - 5, -50, bz[0] + 10), (bx + 18, face, bz[0] + 45)),
        "exit sensor": ("0.20 0.65 0.30 1", sensor, (0, -45, bz[0] - 5), (bx - 18, face, bz[0] + 45)),
        "load cell": ("0.75 0.15 0.15 1", cell, (cell[0] + 12, cell[1] + 8, bz[1] - 5), (bx, face, bz[1] - 12)),
        "usb": ("0.15 0.15 0.15 1", usb, (bx + 10, face + 25, p.ground_z + 2), (side, face + 10, p.ground_z + 3)),
    }


def _cable_geoms(p):
    out = []
    for colour, a, h, b in cables(p).values():
        pts = []
        for k in range(CABLE_STEPS + 1):
            t = k / CABLE_STEPS
            pts.append(tuple(((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * h[i] + t * t * b[i]) * MM for i in range(3)))
        for u, v in zip(pts, pts[1:]):
            out.append(f'<geom type="capsule" size="{CABLE_R * MM}" fromto="{" ".join(f"{c:.5f}" for c in u + v)}" '
                       f'rgba="{colour}" contype="0" conaffinity="0"/>')
    return "".join(out)


def build_xml(p=P, friction=0.3, guard=True):
    """MJCF text: the whole module on the table. The rails, the rocker on its hinge
    (joint `servo`, 0 at rest), the stand, the load cell and the servo collide as
    boxes and cylinders. With the nominal dimensions and the CAD build's STL files in
    place, the parts are drawn from those files and the boxes are hidden. The
    capsules lie on the table beside the module until they are put in."""
    z0, z1 = p.rail_z0, p.rail_z1
    gx, sx, front = p.groove_hx, p.slot_hx, p.groove_w + p.lip_t
    rails = [_box("rail", -gx - p.wall, gx + p.wall, -p.back_t, 0, z0, z1)]           # back wall
    for s in (-1, 1):
        a, b = sorted((s * gx, s * (gx + p.wall)))
        rails.append(_box("rail", a, b, 0, front, z0, z1))                             # side wall
        a, b = sorted((s * sx, s * gx))
        rails.append(_box("rail", a, b, p.groove_w, front, z0, z1))                    # front lip
    if guard:
        for s in (-1, 1):
            a, b = sorted((s * gx, s * (gx + p.wall)))
            rails.append(_box("rail", a, b, front, p.guard_y1, z0, z1))                    # side wall, carried forward
            a, b = sorted((s * p.guard_slot_w / 2, s * (gx + p.wall)))
            rails.append(_box("rail", a, b, p.guard_y0, p.guard_y1, z0, z1))               # front cover, slot in the middle
    # The rocker, in its own frame: origin on the shaft, drawn at rest.
    py, pz = p.pivot_y, p.pivot_z
    rocker = [_box("rocker", -p.shelf_hw, p.shelf_hw, 0, p.shelf_front - py, -p.shelf_t - pz, -pz)]
    zp = p.pin_rest_z - pz
    for s in (-1, 1):
        rocker.append(f'<geom class="rocker" type="cylinder" size="{p.pin_r * MM}" '
                      f'fromto="{s * p.pin_x * MM:.6f} 0 {zp * MM:.6f} '
                      f'{s * p.pin_x * MM:.6f} {(p.pin_tip - py) * MM:.6f} {zp * MM:.6f}"/>')
    rocker.append(_box("rocker", -p.pin_x - 3, p.pin_x + 3, -2, 2, -p.shelf_t - pz, zp + 3,
                       'contype="0" conaffinity="0"'))                                 # the arm, for the picture
    # The parts the capsules never touch in the rails, but may land on or roll against.
    sx0, sx1 = p.stand_x
    yb = p.stand_back_y
    fixed = [_box("rail", sx0, sx1, yb, p.stand_base_y, p.ground_z, p.ground_z + p.stand_base_t),
             _box("rail", sx0, sx1, yb, yb + p.stand_wall_t, p.ground_z, p.lc_bottom_z),
             _box("rail", -p.stand_arm_hx, p.stand_arm_hx, yb, p.stand_arm_y1,
                  p.lc_bottom_z - p.stand_arm_t, p.lc_bottom_z),
             _box("rail", -p.lc_w / 2, p.lc_w / 2, p.lc_y0, p.lc_y1, p.lc_bottom_z, p.lc_top_z),
             _box("rail", *p.servo_body_x, *p.servo_body_y, *p.servo_body_z)]
    drawn = p == P and all(os.path.exists(os.path.join(EXPORT, n + ".stl")) for n in DRAWN)
    meshes, pictures, rocker_picture = "", "", ""
    hidden = 'group="3"' if drawn else ""
    if drawn:
        meshes = "".join(f'<mesh name="{n}" file="{os.path.join(EXPORT, n + ".stl").replace(os.sep, "/")}" '
                         f'scale="{MM} {MM} {MM}"/>' for n in DRAWN)
        pictures = "".join(f'<geom type="mesh" mesh="{n}" rgba="{c}" contype="0" conaffinity="0"/>'
                           for n, c in DRAWN.items() if n != "rocker") + _cable_geoms(p)
        rocker_picture = (f'<geom type="mesh" mesh="rocker" rgba="{DRAWN["rocker"]}" contype="0" conaffinity="0" '
                          f'mass="0" pos="0 {-py * MM:.6f} {-pz * MM:.6f}"/>')
    capsule_mesh, rim_z = scene._capsule_body(p)
    rim_mass, body_mass = 0.1 * p.capsule_mass_g / 1000, 0.9 * p.capsule_mass_g / 1000
    capsules = "".join(f"""
    <body name="capsule_{i}" pos="{" ".join(f"{c * MM:.6f}" for c in park(p, i))}" quat="{" ".join(map(str, LYING))}">
      <freejoint/>
      <geom class="capsule" type="cylinder" size="{p.rim_r * MM} {p.capsule_rim_t / 2 * MM}" pos="0 0 {rim_z * MM}"
            mass="{rim_mass}"/>
      <geom class="capsule" type="mesh" mesh="capsule_body" mass="{body_mass}"/>
      <geom class="edge" type="cylinder" size="{p.rim_r * MM} {EDGE_T / 2 * MM}" pos="0 0 {rim_z * MM}"/>
    </body>""" for i in range(p.n_capsules))
    mid = (p.ground_z + z1) / 2
    eye = (-0.42, 0.50, (mid + 120) * MM)
    target = (0.02, -0.02, (mid - 10) * MM)
    return f"""
<mujoco model="capsule_dispenser_rail">
  <compiler angle="radian"/>
  <option timestep="0.0001" integrator="implicitfast" cone="elliptic"/>
  <visual><global offwidth="1280" offheight="960"/><map znear="0.01"/></visual>
  <default>
    <geom friction="{friction} 0.005 0.0001" solref="0.001 1"/>
    <default class="rail"><geom contype="0" conaffinity="1" rgba="0.6 0.75 0.9 0.35" {hidden}/></default>
    <default class="rocker"><geom contype="0" conaffinity="1" density="{scene.PRINT_DENSITY}" rgba="0.85 0.65 0.29 1" {hidden}/></default>
    <default class="capsule"><geom contype="1" conaffinity="0" rgba="0.35 0.6 0.7 1"/></default>
    <default class="edge"><geom contype="2" conaffinity="2" mass="0.000001" group="3"/></default>
  </default>
  <asset>{capsule_mesh}{meshes}</asset>
  <worldbody>
    <light pos="-0.3 0.5 0.8" dir="0.3 -0.5 -0.8" diffuse="0.8 0.8 0.8"/>
    <light pos="0.4 0.3 0.3" dir="-0.4 -0.3 -0.2" diffuse="0.35 0.35 0.35" castshadow="false"/>
    <camera name="overview" pos="{eye[0]} {eye[1]} {eye[2]:.4f}" xyaxes="{scene.look_at(eye, target)}"/>
    <geom name="table" type="plane" size="0.6 0.6 0.01" pos="0 0 {p.ground_z * MM}" conaffinity="1" contype="0"
          rgba="0.82 0.82 0.80 1"/>
    {chr(10).join(rails)}
    {chr(10).join(fixed)}
    {pictures}
    <body name="rocker" pos="0 {py * MM:.6f} {pz * MM:.6f}">
      <joint name="servo" type="hinge" axis="-1 0 0" armature="0.00001" damping="0.0005"/>
      {chr(10).join(rocker)}
      {rocker_picture}
    </body>
    {capsules}
  </worldbody>
  <actuator>
    <position name="servo" joint="servo" kp="8" kv="0.05" forcerange="{-p.servo_torque_nm:.4f} {p.servo_torque_nm:.4f}"/>
  </actuator>
</mujoco>
"""


# A capsule lying on its side: its axis (the body's z) points to the front (+y).
ON_SIDE = (math.cos(-math.pi / 4), math.sin(-math.pi / 4), 0.0, 0.0)


def run_trial(p=P, friction=0.3, speed_scale=None, seed=0, loading="stacked", on_step=None, cycles=None,
              built=None):
    """Fill the rails, then run one release cycle per capsule.

    A released capsule falls onto the stand's base. It is taken away (put back on the
    table beside the module) before the next cycle, as a user would.

    Returns `loaded` (capsules standing in the rails after the fill), `per_cycle`
    (capsules released by each cycle), `jams` (cycles in which the servo did not reach
    a target) and `left` (capsules still in the rails at the end).
    """
    rng = random.Random(seed)
    if built:   # the viewer's model, reset by the caller
        model, data = built
    else:
        model = mujoco.MjModel.from_xml_string(build_xml(p, friction))
        data = mujoco.MjData(model)
    dt = model.opt.timestep
    speed = p.servo_speed_rad_s * (speed_scale or p.rocker_speed_fraction)
    qadr = model.joint("servo").qposadr[0]
    caps = []
    for i in range(p.n_capsules):
        b = model.body(f"capsule_{i}").id
        j = model.body_jntadr[b]
        caps.append((b, model.jnt_qposadr[j], model.jnt_dofadr[j]))
    below = p.dispensed_below_z * MM
    command = 0.0

    def step(seconds):
        for _ in range(max(1, int(seconds / dt))):
            data.ctrl[0] = command
            mujoco.mj_step(model, data)
            if on_step and on_step(model, data) is False:
                raise KeyboardInterrupt

    def put(i, z):
        _, q, v = caps[i]
        y = rng.uniform(0.05, p.groove_w - p.capsule_rim_t - 0.05)
        x = rng.uniform(-0.8, 0.8) * p.rim_play
        data.qpos[q:q + 7] = (x * MM, y * MM, z * MM, *ON_SIDE)
        data.qvel[v:v + 6] = 0

    def drive(target):
        nonlocal command
        end = data.time + abs(target - command) / speed + DWELL_S
        while data.time < end:
            command += max(-speed * dt, min(speed * dt, target - command))
            step(dt)
        return abs(data.qpos[qadr] - target) > JAM_TOL

    def in_rails():
        return [b for b, _, _ in caps if data.xpos[b][2] > p.rail_z0 * MM
                and abs(data.xpos[b][0]) < p.groove_hx * MM and abs(data.xpos[b][1]) < 0.01]

    filled = set()

    def out():
        """Capsules that were put in the rails and have left them."""
        return {i for i in filled if data.xpos[caps[i][0]][2] < below}

    def take(which):
        for i in which:
            _, q, v = caps[i]
            data.qpos[q:q + 3] = [c * MM for c in park(p, i)]
            data.qpos[q + 3:q + 7] = LYING
            data.qvel[v:v + 6] = 0

    mujoco.mj_forward(model, data)
    if loading == "stacked":
        for i in range(p.n_capsules):
            put(i, p.rim_r + 0.3 + i * (p.pitch + 0.5))
    else:
        for i in range(p.n_capsules):
            put(i, p.rail_z1 - p.rim_r + 5.0)   # the rim just inside the top of the grooves
            step(DROP_EVERY_S)
    step(SETTLE_S)
    filled.update(range(p.n_capsules))
    loaded = len(in_rails())
    per_cycle, jams, taken = [], [], set()
    for cycle in range(cycles or p.n_capsules):
        take(out() - taken)
        taken |= out()
        jammed = drive(math.radians(p.swing_deg))
        jammed = drive(0.0) or jammed
        per_cycle.append(len(out() - taken))
        if jammed:
            jams.append(cycle + 1)
    return {"loaded": loaded, "per_cycle": per_cycle, "jams": jams, "left": len(in_rails()),
            "model": model, "data": data}


# name -> (how the value is applied, field, values)
SWEEPS = {
    "loading: how the rails are filled": ("loading", None, list(LOADINGS)),
    "groove_w (mm): groove width, front to back, as simulated (a rim is 1.5)": ("param", "groove_w", [2.6, 3.1, 3.6, 4.0]),
    "rim_play (mm): groove bottom to the rim, each side": ("param", "rim_play", [0.2, 0.6, 1.2]),
    "pin_drop (mm): how far the stack settles onto the pins": ("param", "pin_drop", [0.8, 1.5, 2.5, 3.5]),
    "swing_deg: servo travel": ("param", "swing_deg", [10.0, 12.0, 13.0, 16.0]),
    "speed: fraction of the servo's rated speed": ("speed", None, [0.1, 0.25, 0.5, 1.0]),
    "friction: coefficient between all surfaces": ("friction", None, [0.15, 0.3, 0.5]),
}


def _job(job):
    kind, field, value, seed, loading = job
    p, kw = P, {"loading": loading}
    if kind == "param":
        p = dataclasses.replace(P, **{field: value})
    elif kind == "speed":
        kw["speed_scale"] = value
    elif kind == "friction":
        kw["friction"] = value
    else:
        kw["loading"] = value
    r = run_trial(p, seed=seed, **kw)
    return {k: r[k] for k in ("loaded", "per_cycle", "jams", "left")}


def sweep(seeds, loading):
    jobs = [(kind, field, value, seed, loading) for kind, field, values in SWEEPS.values()
            for value in values for seed in range(seeds)]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as pool:
        results = dict(zip(jobs, pool.map(_job, jobs)))
    nominal = {"speed": P.rocker_speed_fraction, "friction": 0.3, "loading": None}
    for title, (kind, field, values) in SWEEPS.items():
        usual = getattr(P, field) if kind == "param" else nominal[kind]
        print(f"\n{title}\n")
        print("| value | stood in the rails after the fill | cycles | released exactly one | two or more | none | jammed |")
        print("|---|---|---|---|---|---|---|")
        for value in values:
            rows = [results[(kind, field, value, s, loading)] for s in range(seeds)]
            cycles = [n for r in rows for n in r["per_cycle"]]
            single = sum(1 for n in cycles if n == 1)
            label = f"**{value}** (nominal)" if value == usual else f"{value}"
            print(f"| {label} | {sum(r['loaded'] for r in rows)}/{seeds * P.n_capsules} | {len(cycles)} "
                  f"| {single} ({100 * single // len(cycles)}%) | {sum(1 for n in cycles if n > 1)} "
                  f"| {sum(1 for n in cycles if n == 0)} | {sum(len(r['jams']) for r in rows)} |")


def view(args):
    """Show one fill and its release cycles in a window. The script, not the viewer,
    advances the simulation, so the viewer's own pause and reset controls have no
    effect; these keys do."""
    import time

    import mujoco.viewer

    friction = getattr(args, "friction", 0.3)
    model = mujoco.MjModel.from_xml_string(build_xml(P, friction))
    data = mujoco.MjData(model)
    redraw = max(1, round(0.01 / model.opt.timestep))  # every 10 ms of simulated time
    state = {"paused": False, "restart": False, "n": 0, "t0": 0.0}

    def on_key(key):
        if key == run.KEY_SPACE:
            state["paused"] = not state["paused"]
        elif key in (run.KEY_R, run.KEY_BACKSPACE):
            state["restart"] = True

    print("Space: pause / resume    R or Backspace: restart    close the window to quit")
    with mujoco.viewer.launch_passive(model, data, key_callback=on_key) as viewer:

        def on_step(m, d):
            state["n"] += 1
            if state["n"] % redraw:
                return True
            viewer.sync()
            if state["paused"]:
                while state["paused"] and not state["restart"] and viewer.is_running():
                    viewer.sync()
                    time.sleep(0.02)
                state["t0"] = time.time() - d.time  # do not rush to catch up afterwards
            if not viewer.is_running():
                return False
            if state["restart"]:
                raise run.Restart
            lag = d.time - (time.time() - state["t0"])  # keep to real time
            if lag > 0:
                time.sleep(lag)
            return True

        while viewer.is_running():
            state.update(restart=False, paused=False, n=0, t0=time.time())
            mujoco.mj_resetData(model, data)
            mujoco.mj_forward(model, data)
            try:
                r = run_trial(friction=friction, speed_scale=getattr(args, "speed", None), seed=args.seed,
                              loading=args.loading, on_step=on_step, cycles=getattr(args, "cycles", None),
                              built=(model, data))
            except run.Restart:
                continue
            except KeyboardInterrupt:
                return
            print({k: r[k] for k in ("loaded", "per_cycle", "jams", "left")})
            # Finished: wait for a restart or for the window to close.
            while viewer.is_running() and not state["restart"]:
                viewer.sync()
                time.sleep(0.02)


def render(path, args):
    r = run_trial(seed=args.seed, loading=args.loading, cycles=1)
    with mujoco.Renderer(r["model"], 960, 1280) as renderer:
        renderer.update_scene(r["data"], camera="overview")
        run.write_png(path, renderer.render())
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=5, help="random fills per setting")
    ap.add_argument("--loading", choices=LOADINGS, default="dropped",
                    help="how the rails are filled (in the sweep: for every table but the loading one)")
    ap.add_argument("--view", action="store_true", help="watch one fill in a window")
    ap.add_argument("--render", metavar="PNG", help="save a picture after the first cycle and exit")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    problems = P.check()
    if problems:
        raise SystemExit("inconsistent dimensions: " + "; ".join(problems))
    if args.view:
        view(args)
    elif args.render:
        render(args.render, args)
    else:
        sweep(args.seeds, args.loading)


if __name__ == "__main__":
    main()
