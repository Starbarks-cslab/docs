"""Dimensions of the single capsule dispenser, in millimetres.

This is the only place dimensions live. `build.py` (FreeCAD) and
`../../07_simulation/rail.py` (MuJoCo) both read it, so the CAD model and the
simulation always describe the same geometry.

Coordinate system: z is up and z = 0 is the top of the shelf, where the lowest
capsule's rim stands. +y is the front. The rim groove starts at y = 0 (the front face
of the back wall) and the rails are centred on x = 0.

How it works: the capsules lie on their side, bodies to the front, with their rims in
two grooves. They stack rim edge on rim edge and cannot tilt. A rocker on the servo
shaft, behind the back wall, has a shelf under the lowest rim and two pins level with
the gap between the lowest two rims. Swinging the rocker pushes the pins forward
under the second rim and pulls the shelf back: the lowest capsule slides down out of
the grooves and the pins hold the rest. Swinging back, the shelf returns, the pins
withdraw, and the stack drops one place onto the shelf.

Rails, rocker and servo are all on the free end of the load cell, so friction between
capsules and rails is an internal force and does not reach the reading. The stand
holds only the fixed end of the load cell.

Values marked UNMEASURED are nominal figures. Measure the real part with calipers
and correct them before printing.
"""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Params:
    name: str = "dispenser"            # names the output files
    variant: str = "single"            # the folder in 06_cad
    mechanism: str = "rail"

    # --- Capsule: Nespresso Original ---------------------------------------------
    # Rim diameter and thickness, height and flat top are caliper measurements of one
    # capsule. The body diameters and the shoulder height are read off a photo of it
    # (UNMEASURED).
    capsule_rim_d: float = 36.74      # diameter of the rim (widest part)
    capsule_rim_t: float = 1.25       # thickness of the rim's rolled edge
    capsule_body_d_rim: float = 30.5  # body diameter where it meets the rim
    capsule_shoulder_d: float = 24.4  # body diameter at the shoulder, where the cone starts
    capsule_shoulder_h: float = 24.0  # height of the shoulder above the rim's face
    capsule_body_d_top: float = 10.0  # diameter of the flat top of the cone
    capsule_h: float = 29.4           # total height
    capsule_mass_g: float = 6.0
    n_capsules: int = 6
    capsule_rim_up: bool = False      # (the simulation's capsule mesh is built rim first)

    # --- Rails -------------------------------------------------------------------
    # The groove must be narrower than two rims (2.5 mm), or one rim slips beside the next.
    # The tighter it is, the less a capsule can tip nose down.
    groove_w: float = 1.6             # groove, front to back
    rim_play: float = 0.6             # groove bottom to the rim, each side
    lip: float = 2.7                  # how far each front lip covers the rim
    lip_t: float = 2.5
    wall: float = 2.5                 # side walls
    back_t: float = 2.5               # back wall
    exit_guide: float = 20.0          # the grooves go on this far below the shelf
    top_room: float = 15.0            # rails above a full stack
    window_play: float = 0.8          # around the shelf and the pins where they pass the back wall

    # --- Exit sensor: HW-201 reflective IR module, behind the back wall below the shelf.
    # Its two LEDs look forward through the back wall at the foil of a falling capsule,
    # which passes within 2 mm of them. Board and LEDs are caliper measurements. ---
    ir_led_d: float = 5.0             # both LEDs (measured 4.94 and 5.04)
    ir_led_gap: float = 4.08          # clear gap between the two LEDs
    ir_led_l: float = 8.4             # LED tip beyond the end of the board (measured 8.19 and 8.67)
    ir_board_w: float = 14.0
    ir_board_l: float = 35.64
    ir_board_t: float = 1.11
    # LED axis above the underside of the board: the leads straddle the board's end
    # (1.99 over both), so the axis is in the middle of the board. The leads bend easily.
    ir_led_up: float = 0.55
    ir_hole_d: float = 5.6            # holes for the LEDs in the back wall
    ir_tip: float = 0.5               # LED tips behind the groove, so a rim cannot catch on them
    ir_above_exit: float = 6.5        # LED axis above the bottom of the rails
    ir_board_play: float = 0.25       # board to the cradle wall, each side
    ir_cradle_wall: float = 2.0
    ir_cradle_ledge: float = 2.0      # the board rests on this much of each long edge
    ir_cradle_below: float = 3.0      # cradle under the board; the solder joints hang between the ledges
    ir_cradle_above: float = 3.0      # cradle walls above the underside of the board
    ir_cradle_free: float = 6.0       # the pin end of the board sticks out this far, for the plug
    ir_mass_g: float = 3.0            # (UNMEASURED)

    # --- Guard: the side walls carried forward and a front cover, so the bodies cannot
    # be reached, bent or pulled out. A narrow slot down the cover shows the level. ---
    guard_gap: float = 2.0            # capsule nose to the cover
    guard_t: float = 2.0              # cover thickness
    guard_slot_w: float = 6.0         # viewing slot: narrower than a finger and than the capsule's top

    # --- Rocker: shelf and pins on the servo shaft, behind the back wall -----------
    shelf_hw: float = 9.0             # half width of the shelf
    shelf_t: float = 5.0
    shelf_front: float = 3.0          # front edge of the shelf at rest
    pin_x: float = 12.0               # the two pins, each side of the centre line
    pin_r: float = 2.0
    pin_tip: float = -0.3             # tip of the pins at rest: just behind the groove
    # The stack settles this far onto the pins. With less than 2 mm the pins clip the
    # second rim on their way in (simulated: 0.8 mm jams every cycle).
    pin_drop: float = 2.5
    pivot_y: float = -10.0            # servo shaft (along x)
    # Servo travel for one release. 6 degrees does not take the shelf clear of the rim
    # (simulated); 8, 10 and 14 do.
    swing_deg: float = 10.0
    # Commanded speed as a fraction of the servo's rated speed.
    rocker_speed_fraction: float = 0.25
    arm_hx: float = 15.0              # the arm: a plate behind the back wall carrying shelf and pins
    arm_t: float = 4.0
    arm_above_pins: float = 3.0
    hub_r: float = 5.0                # hub that takes the servo shaft, on the +x side of the arm
    hub_l: float = 8.0

    # --- Servo: MG90S, shaft along x, body pointing up (UNMEASURED) ----------------
    servo_body_l: float = 22.8
    servo_body_w: float = 12.2
    servo_tab_span: float = 32.3      # length over the mounting tabs
    servo_tab_t: float = 2.5
    servo_tab_hole_spacing: float = 27.8
    servo_shaft_from_end: float = 6.0   # shaft axis to the near end of the body
    servo_shaft_above_tab: float = 13.0  # shaft tip beyond the face of the tabs
    servo_below_tab: float = 18.4       # body beyond the face of the tabs, away from the shaft
    servo_body_above_tab: float = 4.3
    servo_torque_kgcm: float = 2.0
    servo_speed_s_per_60deg: float = 0.10
    servo_mass_g: float = 14.0
    servo_post_l: float = 10.0        # posts on the rails that the tabs are screwed to
    servo_flange_margin: float = 3.0  # back wall carried sideways, above and below the tabs

    # --- Load cell: 1 kg bar type, along y, behind the rails (UNMEASURED) ----------
    # The free end (front) carries the rails by a block on their back wall; the fixed
    # end (back) is screwed to the stand's arm.
    lc_l: float = 80.0
    lc_w: float = 12.7
    lc_h: float = 12.7
    lc_hole_1: float = 5.0            # hole distances from each end
    lc_hole_2: float = 20.0
    lc_pad_l: float = 25.0            # clamped length at each end
    lc_bottom: float = 60.0           # underside of the bar above the shelf
    lc_gap: float = 2.0               # free end to the back wall
    lc_block_t: float = 8.0           # block on the back wall that sits on the free end
    lc_block_side: float = 3.0        # block wider than the bar, each side
    lc_mass_g: float = 30.0

    # --- Stand: base, back wall and an arm under the fixed end of the load cell ----
    drop_room: float = 50.0           # table below the bottom of the rails
    stand_wall_t: float = 14.0
    stand_arm_t: float = 10.0
    stand_arm_side: float = 6.0       # arm and wall wider than the load cell, each side
    stand_base_t: float = 4.0
    stand_base_front: float = 30.0    # base in front of the guard
    stand_base_side: float = 4.0      # base beyond the weighed parts, each side
    # --- Electronics: a half-size breadboard on the front face of the stand's back wall,
    # under the arm, with the microcontroller plugged in at its lower end, USB socket
    # down. Not weighed. Breadboard outline and controller width are caliper measurements.
    bb_w: float = 54.05
    bb_l: float = 84.13
    bb_t: float = 9.5                 # (UNMEASURED)
    bb_fit: float = 0.3               # play in the frame
    bb_below_arm: float = 2.0
    bb_frame_w: float = 2.0           # frame on the wall that locates the breadboard
    bb_frame_h: float = 3.0
    bb_mass_g: float = 45.0           # with the controller (UNMEASURED)
    mcu_w: float = 21.01              # ESP32-C3 board, over its pin rows
    mcu_l: float = 22.5               # (UNMEASURED)
    mcu_t: float = 4.0                # above the breadboard (UNMEASURED)
    usb_room: float = 25.0            # under the breadboard, for the USB plug
    module_gap: float = 2.0           # between modules standing side by side
    print_density: float = 0.4        # g/cm3, PLA at a typical infill

    # --- Derived: capsule and rails ------------------------------------------------
    def capsule_profile(self):
        """The body of a capsule standing rim down, as (radius, height above the rim's
        face) points: a slightly tapered side, then a cone up to a small flat top."""
        return [(self.capsule_body_d_rim / 2, self.capsule_rim_t),
                (self.capsule_shoulder_d / 2, self.capsule_shoulder_h),
                (self.capsule_body_d_top / 2, self.capsule_h)]

    @property
    def rim_r(self):
        return self.capsule_rim_d / 2

    @property
    def pitch(self):
        """Capsules stack rim on rim."""
        return self.capsule_rim_d

    @property
    def groove_hx(self):
        """Half width between the groove bottoms."""
        return self.rim_r + self.rim_play

    @property
    def slot_hx(self):
        """Half width of the slot between the front lips, where the bodies stick out."""
        return self.groove_hx - self.lip

    @property
    def rails_hx(self):
        """Half width of the rails over their side walls."""
        return self.groove_hx + self.wall

    @property
    def lip_y1(self):
        """Front face of the lips."""
        return self.groove_w + self.lip_t

    @property
    def guard_y0(self):
        """Inner face of the front cover."""
        return self.groove_w + self.capsule_h + self.guard_gap

    @property
    def guard_y1(self):
        return self.guard_y0 + self.guard_t

    @property
    def rail_z0(self):
        return -self.exit_guide

    @property
    def rail_z1(self):
        return self.n_capsules * self.pitch + self.top_room

    # --- Derived: exit sensor ----------------------------------------------------------
    @property
    def ir_z(self):
        """Height of the LEDs' axes."""
        return self.rail_z0 + self.ir_above_exit

    @property
    def ir_led_x(self):
        """The two LEDs, each side of the centre line."""
        return (self.ir_led_gap + self.ir_led_d) / 2

    @property
    def ir_board_z0(self):
        """Underside of the board (components and trimmer on top)."""
        return self.ir_z - self.ir_led_up

    @property
    def ir_board_y(self):
        """Pin end and LED end of the board."""
        y1 = -self.ir_tip - self.ir_led_l
        return (y1 - self.ir_board_l, y1)

    @property
    def ir_cradle_hx(self):
        """Half width of the cradle between its walls."""
        return self.ir_board_w / 2 + self.ir_board_play

    # --- Derived: rocker -------------------------------------------------------------
    @property
    def pin_hold_z(self):
        """Height of a pin's axis under the second rim (in the middle of the groove)
        while it holds the stack."""
        centre = self.pitch + self.rim_r - self.pin_drop
        return centre - math.sqrt((self.rim_r + self.pin_r) ** 2 - self.pin_x ** 2)

    @property
    def pivot_z(self):
        """The shaft is midway between the shelf and the pins, so both move about as far."""
        return self.pin_hold_z / 2

    @property
    def pin_rest_z(self):
        """Height of the pins at rest, where they are level. Swung forward they slope
        down; this puts them at `pin_hold_z` in the middle of the groove."""
        a = math.radians(self.swing_deg)
        y = self.groove_w / 2 - self.pivot_y
        return self.pivot_z + ((self.pin_hold_z - self.pivot_z) + y * math.tan(a)) * math.cos(a)

    @property
    def arm_y(self):
        """Back and front faces of the arm at rest."""
        return (self.pivot_y - self.arm_t / 2, self.pivot_y + self.arm_t / 2)

    @property
    def arm_z1(self):
        return self.pin_rest_z + self.arm_above_pins

    @property
    def hub_x(self):
        return (self.arm_hx - 1.0, self.arm_hx - 1.0 + self.hub_l)

    def swung(self, y, z, deg):
        """Where a point of the rocker, at (y, z) at rest, is with the servo turned
        `deg` forward."""
        a = math.radians(deg)
        dy, dz = y - self.pivot_y, z - self.pivot_z
        return (self.pivot_y + dy * math.cos(a) + dz * math.sin(a),
                self.pivot_z - dy * math.sin(a) + dz * math.cos(a))

    def window_z(self, corners):
        """Lowest and highest z at which rocker points, given at rest as (y, z), pass
        through the back wall anywhere in the swing, with `window_play` added."""
        zs = []
        for deg in range(0, int(math.ceil(self.swing_deg)) + 1):
            pts = [self.swung(y, z, deg) for y, z in corners]
            zs += [z for _, z in pts]
        return (min(zs) - self.window_play, max(zs) + self.window_play)

    @property
    def shelf_window_z(self):
        y0 = self.arm_y[1]
        return self.window_z([(y0, 0.0), (self.shelf_front, 0.0), (y0, -self.shelf_t), (self.shelf_front, -self.shelf_t)])

    @property
    def pin_window_z(self):
        y0, z, r = self.arm_y[1], self.pin_rest_z, self.pin_r
        return self.window_z([(y0, z - r), (y0, z + r), (self.pin_tip, z - r), (self.pin_tip, z + r)])

    # --- Derived: servo (shaft along x, pointing at the rocker from the +x side) ------
    @property
    def servo_shaft_tip_x(self):
        return self.hub_x[0] + 1.0

    @property
    def servo_tab_x(self):
        """The tabs: the face nearer the rocker, then the face that lies on the posts."""
        x = self.servo_shaft_tip_x + self.servo_shaft_above_tab
        return (x, x + self.servo_tab_t)

    @property
    def servo_body_x(self):
        x = self.servo_tab_x[0]
        return (x - self.servo_body_above_tab, x + self.servo_below_tab)

    @property
    def servo_body_y(self):
        return (self.pivot_y - self.servo_body_w / 2, self.pivot_y + self.servo_body_w / 2)

    @property
    def servo_body_z(self):
        z0 = self.pivot_z - self.servo_shaft_from_end
        return (z0, z0 + self.servo_body_l)

    @property
    def servo_tab_z(self):
        mid = sum(self.servo_body_z) / 2
        return (mid - self.servo_tab_span / 2, mid + self.servo_tab_span / 2)

    @property
    def servo_tab_holes_z(self):
        mid = sum(self.servo_body_z) / 2
        return (mid - self.servo_tab_hole_spacing / 2, mid + self.servo_tab_hole_spacing / 2)

    @property
    def servo_post_x(self):
        x = self.servo_tab_x[1]
        return (x, x + self.servo_post_l)

    @property
    def flange_z(self):
        """The back wall is carried sideways to the posts between these heights."""
        return (self.servo_tab_z[0] - self.servo_flange_margin, self.servo_tab_z[1] + self.servo_flange_margin)

    @property
    def servo_torque_nm(self):
        return self.servo_torque_kgcm * 9.81 / 100.0

    @property
    def servo_speed_rad_s(self):
        return math.radians(60.0) / self.servo_speed_s_per_60deg

    # --- Derived: load cell -----------------------------------------------------------
    @property
    def lc_y1(self):
        return -self.back_t - self.lc_gap

    @property
    def lc_y0(self):
        return self.lc_y1 - self.lc_l

    @property
    def lc_bottom_z(self):
        return self.lc_bottom

    @property
    def lc_top_z(self):
        return self.lc_bottom + self.lc_h

    @property
    def lc_fixed_holes_y(self):
        return [self.lc_y0 + self.lc_hole_1, self.lc_y0 + self.lc_hole_2]

    @property
    def lc_free_holes_y(self):
        return [self.lc_y1 - self.lc_hole_1, self.lc_y1 - self.lc_hole_2]

    # --- Derived: stand ---------------------------------------------------------------
    @property
    def ground_z(self):
        return self.rail_z0 - self.drop_room

    @property
    def stand_back_y(self):
        return self.lc_y0 - 1.0 - self.stand_wall_t

    @property
    def stand_arm_y1(self):
        return self.lc_y0 + self.lc_pad_l

    @property
    def stand_arm_hx(self):
        return self.lc_w / 2 + self.stand_arm_side

    @property
    def stand_x(self):
        """Left and right edges of the base: just beyond the rails and the servo."""
        return (-self.rails_hx - self.stand_base_side, self.servo_body_x[1] + self.stand_base_side)

    @property
    def bb_x(self):
        """Left and right edges of the breadboard: centred on the stand."""
        mid = sum(self.stand_x) / 2
        return (mid - self.bb_w / 2, mid + self.bb_w / 2)

    @property
    def bb_y(self):
        """Back (on the wall) and front faces of the breadboard."""
        y = self.stand_back_y + self.stand_wall_t
        return (y, y + self.bb_t)

    @property
    def bb_z(self):
        z1 = self.lc_bottom_z - self.stand_arm_t - self.bb_below_arm
        return (z1 - self.bb_l, z1)

    @property
    def stand_base_y(self):
        return self.guard_y1 + self.stand_base_front

    @property
    def module_pitch(self):
        return self.stand_x[1] - self.stand_x[0] + self.module_gap

    @property
    def dispensed_below_z(self):
        """A capsule whose centre is lower than this has left the rails."""
        return self.rail_z0 - 10.0

    def check(self):
        """Return a list of problems with the dimensions (empty when they are consistent)."""
        problems = []

        def need(ok, text):
            if not ok:
                problems.append(text)

        need(self.capsule_rim_t < self.capsule_shoulder_h < self.capsule_h
             and self.capsule_body_d_top <= self.capsule_shoulder_d <= self.capsule_body_d_rim,
             "the capsule's shoulder is not between its rim and its top")
        need(self.capsule_rim_t < self.groove_w < 2 * self.capsule_rim_t,
             "the groove must be wider than one rim and narrower than two")
        need(self.slot_hx >= self.capsule_body_d_rim / 2 + 0.5, "the body has less than 0.5 mm in the slot")
        need(self.lip >= 1.5, "the lips cover less than 1.5 mm of the rim")
        need(self.ir_z + self.ir_hole_d / 2 + 2 <= self.shelf_window_z[0],
             "less than 2 mm of back wall between the sensor holes and the shelf opening")
        need(self.ir_z - self.ir_hole_d / 2 - 2 >= self.rail_z0, "the sensor holes are too close to the bottom of the rails")
        need(self.ir_board_y[1] <= -self.back_t - 2, "the sensor board is closer than 2 mm to the back wall")
        need(self.guard_gap >= 1.0, "the cover is less than 1 mm from the capsules")
        need(self.guard_slot_w < self.capsule_body_d_top, "a capsule's top fits through the viewing slot")

        # Rocker.
        need(self.shelf_hw + 1 <= self.pin_x - self.pin_r, "the shelf and the pins overlap")
        need(self.pin_tip <= 0, "the pins stand in the groove at rest")
        need(self.shelf_front >= self.groove_w, "the shelf does not reach under the whole rim")
        gap = 2 * (self.rim_r - math.sqrt(self.rim_r ** 2 - self.pin_x ** 2))
        need(2 * self.pin_r + self.pin_drop + 1.5 <= gap, "the pins do not fit between two rims")
        need(self.pin_x + self.pin_r + 1 <= self.arm_hx, "the pins are not on the arm")
        need(self.shelf_window_z[1] + 2 <= self.pin_window_z[0], "the shelf and pin openings run together")
        tip = self.swung(self.pin_tip, self.pin_rest_z, self.swing_deg)[0]
        need(tip >= self.groove_w, "the pins do not reach across the groove")
        edge = self.swung(self.shelf_front, 0.0, self.swing_deg)[0]
        need(edge <= -0.3, "the shelf does not clear the groove")
        top = self.swung(self.arm_y[1], self.arm_z1, self.swing_deg)[0]
        need(top <= -self.back_t - 0.8, "the arm comes closer than 0.8 mm to the back wall")

        # Servo and load cell.
        need(self.servo_body_y[1] <= -self.back_t - 1, "the servo is closer than 1 mm to the back wall")
        need(self.hub_x[1] + 0.5 <= self.servo_body_x[0], "the hub runs into the servo body")
        need(self.arm_z1 + 5 <= self.lc_bottom_z and self.flange_z[1] + 3 <= self.lc_bottom_z,
             "the load cell is too close above the rocker or the servo")
        need(self.stand_arm_t >= 8, "the stand's arm is thinner than 8 mm")
        need(self.bb_z[0] >= self.ground_z + self.stand_base_t + self.usb_room,
             "no room for the USB plug under the breadboard")
        need(self.stand_x[0] + self.bb_frame_w <= self.bb_x[0] - self.bb_fit
             and self.bb_x[1] + self.bb_fit <= self.stand_x[1] - self.bb_frame_w,
             "the breadboard is wider than the stand's back wall")
        need(self.drop_room >= self.capsule_rim_d + 10, "a dispensed capsule does not fit under the rails")
        return problems


P = Params()
SCENARIOS = {P.name: P}
