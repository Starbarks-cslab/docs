"""Dimensions of the capsule dispenser, in millimetres.

This is the only place dimensions live. `build.py` and `stand.py` (FreeCAD) and
`../../../controllers/simulation/scene.py` (MuJoCo) all read it, so the CAD model and the
simulation always describe the same geometry.

Coordinate system: z is up, the disc axis is the z axis, and the top face of the
lid (the floor plate the disc turns on) is z = 0. +y is the front: the exit hole
is there, the stand's arm is at the back. Angles are counter-clockwise seen from
above, from the +x axis.

The module has two tubes on one disc. One pocket fetches a capsule from either
tube and drops it through one exit hole between them. The firmware can disable a
tube (for example when it is empty); the mechanism is the same.

build.py, stand.py and preview.py are the same files as in ../01_single; only this
file differs.

Values marked UNMEASURED are nominal figures. Measure the real part with calipers
and correct them before printing.
"""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Params:
    name: str = "dispenser"            # names the output files
    variant: str = "dual"              # the folder in 06_cad: 01_single or 02_dual
    tube_angles_deg: tuple = (26.0, 154.0)

    # --- Capsule: Nespresso Original, stacked rim down --------------------------
    # Rim diameter, height and flat top are caliper measurements of one capsule. The
    # body diameters and the shoulder height are read off a photo of it (UNMEASURED).
    capsule_rim_d: float = 36.74      # diameter of the rim (widest part)
    capsule_rim_t: float = 1.0        # thickness of the rim (UNMEASURED)
    capsule_body_d_rim: float = 30.5  # body diameter where it meets the rim
    capsule_shoulder_d: float = 24.4  # body diameter at the shoulder, where the cone starts
    capsule_shoulder_h: float = 24.0  # height of the shoulder above the rim's face
    capsule_body_d_top: float = 10.0  # diameter of the flat top of the cone
    capsule_h: float = 29.4           # total height
    capsule_mass_g: float = 6.0
    n_capsules: int = 6               # capacity of each tube
    capsule_rim_up: bool = False      # how the capsules are loaded into the tube

    # --- Clearances ----------------------------------------------------------
    clearance: float = 1.5            # radial play around the rim in tube and pocket
    # Pocket radius minus tube inner radius. The capsule waiting on the disc top can
    # be pushed a few millimetres off-centre; a wider pocket still catches it.
    pocket_extra: float = 4.0
    exit_extra: float = 4.0           # exit hole radius minus pocket radius

    # --- Disc ----------------------------------------------------------------
    track_r: float = 45.0             # axis to centre of tubes, pocket and exit hole
    disc_r: float = 74.0
    # Disc thickness minus capsule height. Negative: the capsule in the pocket stands
    # slightly proud of the disc, so the next capsule steps down onto the disc and
    # never has to be lifted. That makes the mechanism work either way up.
    disc_extra_t: float = -1.0
    pocket_chamfer: float = 1.5       # chamfer on the top edge of the pocket
    disc_floor_gap: float = 0.3       # air gap between disc and lid
    release_angle_deg: float = 90.0   # where the exit hole is (the front)
    # Commanded disc speed as a fraction of the servo's rated speed. At full speed
    # the last capsule (nothing resting on it) tips over in the pocket and jams.
    disc_speed_fraction: float = 0.25
    # After reaching the exit hole the disc backs off by this angle and returns. A
    # capsule can hang by its rim on the pocket edge; taking the pocket wall away
    # from it lets it drop.
    exit_backoff_deg: float = 8.0
    disc_bore_d: float = 8.0          # through hole for the horn screw
    horn_slot_l: float = 36.0         # recess for the servo horn (UNMEASURED)
    horn_slot_w: float = 7.5
    horn_slot_depth: float = 6.0

    # --- Tube ----------------------------------------------------------------
    tube_gap: float = 2.0             # air gap between disc top and tube end
    tube_wall: float = 2.0
    tube_arm_h: float = 25.0          # height of the arm joining tube and post
    tube_post_w: float = 20.0
    tube_post_t: float = 10.0
    tube_foot_w: float = 40.0
    tube_foot_t: float = 4.0

    # --- Housing: a shell with a rounded belly, closed on top by the lid --------
    # Outside: a cylinder from z = 0 down to -housing_wall_h, then a quarter-round
    # bowl of radius bowl_r down to the flat bottom.
    housing_r: float = 92.0
    housing_wall_h: float = 30.0
    bowl_r: float = 22.0
    housing_t: float = 3.0            # wall thickness
    housing_top_fillet: float = 3.0
    floor_t: float = 4.0              # lid thickness
    lid_clear: float = 0.3            # radial gap between lid and shell
    ledge_w: float = 3.0              # ring inside the shell the lid rests on
    ledge_h: float = 4.0
    lid_screw_r: float = 80.0         # M3 screws holding the lid to the shell
    lid_screw_angles_deg: tuple = (60.0, 120.0, 240.0, 300.0)
    lid_boss_r: float = 4.5
    lid_boss_h: float = 10.0
    channel_wall: float = 2.5         # wall of the exit channel through the housing
    exit_lip_r: float = 3.0           # rounded lip where the channel leaves the belly
    ir_hole_d: float = 5.2            # break-beam sensor holes across the channel (UNMEASURED)

    # --- Servo: MG90S 180 degrees (UNMEASURED) ---------------------------------
    servo_body_l: float = 22.8
    servo_body_w: float = 12.2
    servo_tab_span: float = 32.3      # length over the mounting tabs
    servo_tab_t: float = 2.5
    servo_tab_hole_spacing: float = 27.8
    servo_shaft_from_end: float = 6.0   # shaft axis to the near end of the body
    servo_shaft_above_tab: float = 13.0  # shaft tip above the top of the tabs
    servo_below_tab: float = 18.4       # body bottom below the top of the tabs
    servo_shaft_tip_z: float = 3.0      # where the shaft tip ends up (inside the disc)
    servo_angle_deg: float = 0.0        # direction from the shaft to the far end of the body
    servo_torque_kgcm: float = 2.0
    servo_speed_s_per_60deg: float = 0.10
    servo_mass_g: float = 14.0

    # --- Load cell: 1 kg bar type, along y (UNMEASURED) -------------------------
    # The free end (front) hangs the lid from its boss; the fixed end (back) sits on
    # the stand's post, which rises through a hole in the belly.
    lc_l: float = 80.0
    lc_w: float = 12.7
    lc_h: float = 12.7
    lc_hole_1: float = 5.0            # hole distances from each end
    lc_hole_2: float = 20.0
    lc_x: float = -20.0               # centre line of the bar, parallel to y
    lc_y1: float = 10.0               # front (free) end of the bar
    lc_spacer: float = 2.0            # raised pad so only the bar ends are clamped
    lc_pad_l: float = 25.0
    lc_mass_g: float = 30.0

    # --- Stand: one smooth piece (see stand.py) ---------------------------------
    stand_h: float = 180.0            # lid top above the table
    stand_gap: float = 1.5            # air gap between stand and housing
    cradle_rise: float = 4.0          # cradle top above the bottom of the housing wall
    foot_R: float = 96.0              # floor crescent: outer circle (centred on the axis)
    foot_RI: float = 70.0             # floor crescent: inner circle, moved forward by
    foot_D: float = 30.0              #   foot_D; the tips are where the circles cross
    foot_hh: tuple = (4.5, 6.5)       # half thickness: at the tips, plus at the back
    cradle_R: float = 104.0           # upper crescent (cradle), as above
    cradle_RI: float = 78.0
    cradle_D: float = 30.0
    cradle_hh: tuple = (6.0, 11.0)
    arm_r: float = 57.0               # where the arm meets both crescents, behind the axis
    arm_bow: float = 121.0            # how far back the arm bows (control points)
    arm_w: tuple = (15.0, 16.0)       # half width: at the waist, plus at the ends
    arm_t: tuple = (12.0, 5.0)        # half thickness: at the waist, plus at the ends
    blend: float = 26.0               # size of the fillets between arm and crescents
    post_half: tuple = (8.4, 14.5)    # load-cell post, x and y half sizes
    post_clear: float = 3.0           # post to belly hole
    post_bottom_z: float = -58.0      # just into the top of the arm
    lc_screw_d: float = 5.5           # M5 screws from below into the fixed end
    mesh_step: float = 1.0            # stand mesh: grid step (smaller is smoother)
    print_density: float = 0.4        # g/cm3, PLA at a typical infill

    def capsule_profile(self):
        """The body of a capsule standing rim down, as (radius, height above the rim's
        face) points: a slightly tapered side, then a cone up to a small flat top."""
        return [(self.capsule_body_d_rim / 2, self.capsule_rim_t),
                (self.capsule_shoulder_d / 2, self.capsule_shoulder_h),
                (self.capsule_body_d_top / 2, self.capsule_h)]

    def capsule_r(self, h):
        """Radius of the body at height h above the rim's face."""
        pts = self.capsule_profile()
        h = min(max(h, pts[0][1]), pts[-1][1])
        for (ra, ha), (rb, hb) in zip(pts, pts[1:]):
            if h <= hb:
                return ra + (rb - ra) * (h - ha) / (hb - ha)

    # --- Derived -------------------------------------------------------------
    @property
    def tube_inner_r(self):
        return self.capsule_rim_d / 2 + self.clearance

    @property
    def pocket_r(self):
        return self.tube_inner_r + self.pocket_extra

    @property
    def tube_outer_r(self):
        return self.tube_inner_r + self.tube_wall

    @property
    def exit_r(self):
        return self.pocket_r + self.exit_extra

    @property
    def disc_t(self):
        return self.capsule_h + self.disc_extra_t

    @property
    def disc_z0(self):
        return self.disc_floor_gap

    @property
    def disc_z1(self):
        return self.disc_z0 + self.disc_t

    @property
    def tube_z0(self):
        return self.disc_z1 + self.tube_gap

    @property
    def tube_len(self):
        return self.n_capsules * self.capsule_h + 10.0

    @property
    def tube_z1(self):
        return self.tube_z0 + self.tube_len

    @property
    def floor_r(self):
        """Lid radius (the lid sits inside the top of the shell)."""
        return self.housing_r - self.housing_t - self.lid_clear

    @property
    def housing_inner_r(self):
        return self.housing_r - self.housing_t

    @property
    def housing_bottom_z(self):
        return -self.housing_wall_h - self.bowl_r

    @property
    def bowl_cx(self):
        """Radius of the centre of the bowl's quarter round (where the flat bottom ends)."""
        return self.housing_r - self.bowl_r

    @property
    def ground_z(self):
        return -self.stand_h

    @property
    def cradle_top_z(self):
        return -self.housing_wall_h + self.cradle_rise

    @property
    def release_angle(self):
        return math.radians(self.release_angle_deg)

    @property
    def n_tubes(self):
        return len(self.tube_angles_deg)

    @property
    def tubes_xy(self):
        return [(self.track_r * math.cos(math.radians(a)), self.track_r * math.sin(math.radians(a)))
                for a in self.tube_angles_deg]

    @property
    def tube_xy(self):
        return self.tubes_xy[0]

    @property
    def home_angle_deg(self):
        """Where the pocket rests between dispenses. With one tube: under it, holding
        the next capsule. With two: empty, over the exit hole, under no tube."""
        return self.tube_angles_deg[0] if self.n_tubes == 1 else self.release_angle_deg

    @property
    def preloaded(self):
        """For each tube, whether the pocket rests under it (never, with two tubes)."""
        return [a == self.home_angle_deg for a in self.tube_angles_deg]

    @property
    def stops_deg(self):
        """Every disc angle, measured from rest, at which the disc stops."""
        angles = list(self.tube_angles_deg) + [self.release_angle_deg]
        return sorted({a - self.home_angle_deg for a in angles})

    @property
    def suffix(self):
        return ""

    @property
    def exit_xy(self):
        a = self.release_angle
        return (self.track_r * math.cos(a), self.track_r * math.sin(a))

    @property
    def servo_tab_top_z(self):
        return self.servo_shaft_tip_z - self.servo_shaft_above_tab

    @property
    def servo_bottom_z(self):
        return self.servo_tab_top_z - self.servo_below_tab

    @property
    def lc_top_z(self):
        return -self.floor_t - self.lc_spacer

    @property
    def lc_bottom_z(self):
        return self.lc_top_z - self.lc_h

    @property
    def lc_y0(self):
        return self.lc_y1 - self.lc_l

    @property
    def lc_fixed_holes_y(self):
        return [self.lc_y0 + self.lc_hole_1, self.lc_y0 + self.lc_hole_2]

    @property
    def lc_free_holes_y(self):
        return [self.lc_y1 - self.lc_hole_1, self.lc_y1 - self.lc_hole_2]

    @property
    def post_xy(self):
        """Centre of the stand's post: under the fixed end's pad."""
        return (self.lc_x, self.lc_y0 + self.lc_pad_l / 2)

    @property
    def servo_xc(self):
        """Distance from the shaft to the centre of the servo body, along servo_angle_deg."""
        return self.servo_body_l / 2 - self.servo_shaft_from_end

    def servo_frame(self, x, y):
        """Point (x, y) in the servo's frame: along the body, and across it."""
        a = math.radians(self.servo_angle_deg)
        return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))

    def servo_corners(self):
        """Corners, seen from above, of the servo with its tabs (and the lid's posts)."""
        a = math.radians(self.servo_angle_deg)
        w = self.servo_body_w / 2
        out = []
        for u in (self.servo_xc - self.servo_tab_span / 2, self.servo_xc + self.servo_tab_span / 2):
            for v in (-w, w):
                out.append((u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)))
        return out

    def servo_distance(self, x, y):
        """Distance seen from above from (x, y) to the servo with its tabs (0 inside)."""
        u, v = self.servo_frame(x, y)
        du = max(abs(u - self.servo_xc) - self.servo_tab_span / 2, 0.0)
        dv = max(abs(v) - self.servo_body_w / 2, 0.0)
        return math.hypot(du, dv)

    @property
    def servo_torque_nm(self):
        return self.servo_torque_kgcm * 9.81 / 100.0

    @property
    def servo_speed_rad_s(self):
        return math.radians(60.0) / self.servo_speed_s_per_60deg

    def housing_outer_r_at(self, z):
        """Outer radius of the housing at height z (0 outside its height)."""
        if z > 0 or z < self.housing_bottom_z:
            return 0.0
        if z >= -self.housing_wall_h:
            return self.housing_r
        dz = z + self.housing_wall_h
        return self.bowl_cx + math.sqrt(max(self.bowl_r ** 2 - dz * dz, 0.0))

    def housing_inner_r_at(self, z):
        """Radius of the cavity inside the housing at height z (0 outside it)."""
        t = self.housing_t
        bottom = self.housing_bottom_z + t
        if z > 0 or z < bottom:
            return 0.0
        if z >= -self.housing_wall_h:
            return self.housing_r - t
        dz = z + self.housing_wall_h
        return self.bowl_cx + math.sqrt(max((self.bowl_r - t) ** 2 - dz * dz, 0.0))

    def check(self):
        """Return a list of problems with the dimensions (empty when they are consistent)."""
        problems = []

        def need(ok, text):
            if not ok:
                problems.append(text)

        need(self.clearance > 0, "capsule has no clearance in the tube and pocket")
        need(self.track_r + self.pocket_r + 3 <= self.disc_r,
             "pocket is closer than 3 mm to the disc edge")
        need(self.track_r - self.pocket_r >= self.horn_slot_w / 2 + 3,
             "pocket is closer than 3 mm to the horn recess")

        def chord(a, b):
            return 2 * self.track_r * math.sin(math.radians(abs(a - b)) / 2)

        for i, a in enumerate(self.tube_angles_deg):
            for b in self.tube_angles_deg[i + 1:]:
                need(chord(a, b) >= 2 * self.tube_outer_r + 2, "two tubes overlap")
        # Wherever the disc stops, the pocket is either exactly under a tube or clear of it.
        for stop in self.stops_deg:
            where = self.home_angle_deg + stop
            for i, a in enumerate(self.tube_angles_deg):
                need(where == a or chord(where, a) >= self.tube_inner_r + self.pocket_r + 3,
                     f"with the disc turned {stop:g} degrees, the pocket partly overlaps "
                     f"tube {i + 1}")
        need(max(self.stops_deg) - min(self.stops_deg) <= 150,
             "disc travel leaves no margin on a 180 degree servo")
        need(self.pocket_chamfer < self.disc_t, "pocket chamfer is larger than the disc thickness")
        need(self.tube_gap > 0, "tube touches the disc")
        proud = -(self.disc_extra_t + self.disc_floor_gap)
        need(proud + 0.5 <= self.tube_gap,
             "less than 0.5 mm between the capsule in the pocket and the tube end")
        need(self.pocket_extra >= 3.0,
             "pocket is less than 3 mm wider than the tube; an off-centre capsule hangs on its edge")

        # Housing and lid.
        need(self.disc_r + 2 + self.tube_post_t <= self.floor_r,
             "tube posts do not fit on the lid")
        need(self.track_r + self.exit_r + self.channel_wall + 2 <= self.housing_r - self.housing_t,
             "exit channel does not fit inside the housing")
        need(self.servo_distance(*self.exit_xy) >= self.exit_r + self.channel_wall + 1,
             "servo is closer than 1 mm to the exit channel")
        need(self.servo_bottom_z >= self.housing_bottom_z + self.housing_t + 3,
             "servo is closer than 3 mm to the inside of the belly")
        need(self.bowl_r > self.housing_t + 2, "bowl radius is too small for the wall")
        # The load cell must stay inside the cavity and clear of the servo tabs.
        corner = math.hypot(abs(self.lc_x) + self.lc_w / 2, abs(self.lc_y0))
        need(corner + 2 <= self.housing_inner_r_at(self.lc_bottom_z),
             "load cell is closer than 2 mm to the housing wall")
        servo_x0 = min(x for x, _ in self.servo_corners())  # the load cell is on the -x side
        need(self.lc_x + self.lc_w / 2 + 2 <= servo_x0,
             "load cell is closer than 2 mm to the servo tabs")
        # The post must stay inside the cavity where it passes through.
        px, py = self.post_xy
        hx, hy = self.post_half
        post_corner = math.hypot(abs(px) + hx, abs(py) + hy)
        for z in (self.lc_bottom_z, -self.housing_wall_h, self.housing_bottom_z + self.bowl_r / 2):
            r_in = self.housing_inner_r_at(z)
            if r_in:
                need(post_corner + 1 <= r_in,
                     f"load-cell post is closer than 1 mm to the housing wall at z = {z:g}")
        need(self.post_bottom_z < self.housing_bottom_z - self.stand_gap - 3,
             "post does not reach below the belly into the arm")
        # Stand.
        need(self.cradle_R > self.housing_r + self.stand_gap + 5,
             "cradle is less than 5 mm wide beside the housing")
        need(self.cradle_top_z < 0, "cradle reaches above the lid")
        need(self.stand_gap >= 1.0, "less than 1 mm between stand and housing")
        need(self.ground_z < self.housing_bottom_z - 60,
             "less than 60 mm under the exit hole for a cup")
        return problems


P = Params()
SCENARIOS = {P.name: P}
