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
    # Caliper measurements of one capsule, except the shoulder height, which is read off
    # a photo of it (UNMEASURED).
    capsule_rim_d: float = 36.74      # diameter of the rim (widest part)
    capsule_rim_t: float = 1.5        # thickness of the rim's rolled edge (1.25 measured on the flat; 1.5 at the rolled edge)
    capsule_body_d_rim: float = 29.51 # body diameter where it meets the rim
    capsule_shoulder_d: float = 24.38 # body diameter at the shoulder, where the cone starts
    capsule_shoulder_h: float = 24.0  # height of the shoulder above the rim's face (UNMEASURED)
    capsule_body_d_top: float = 9.23  # diameter of the flat top of the cone
    # The foil base is not flat: the pressure inside pushes it out into a belly that
    # stands this far proud of the rim's face, in the middle.
    capsule_belly_h: float = 2.0
    capsule_h: float = 29.44          # total height
    capsule_mass_g: float = 6.0
    n_capsules: int = 6
    capsule_rim_up: bool = False      # (the simulation's capsule mesh is built rim first)

    # --- Rails -------------------------------------------------------------------
    # The groove must be narrower than two rims (2.5 mm), or one rim slips beside the next.
    # The tighter it is, the less a capsule can tip nose down.
    groove_w: float = 3.6             # groove, front to back, as drawn (1.6, 2.2, 2.6 and 3.1 printed too tight)
    # The printer makes the grooves this much narrower than drawn (the 2.2 test piece
    # was still tight). The rule that one rim cannot slip beside the next applies to the
    # printed groove: measure it on the test piece, it may be a little wider than two rims
    # (3.0 mm): the rolled edges of two rims then overlap a little where they meet, but
    # the pins still find the gap under the second rim (tried by hand on real capsules).
    groove_print_undersize: float = 0.5
    rim_overlap_ok: float = 0.5       # printed groove may be this much wider than two rims
    rim_play: float = 1.2             # groove bottom to the rim, each side
    lip: float = 4.4                  # how far each front lip reaches in from the groove bottom (covers 3.2 mm of the rim)
    lip_t: float = 2.5
    wall: float = 2.5                 # side walls
    back_t: float = 5.0               # back wall, with a recess in its front face for the capsules' bellies
    belly_recess: float = 2.5         # recess depth: the belly and 0.5 mm, with the rim pressed against the wall
    belly_recess_side: float = 1.0    # recess wider than the belly, each side
    # The inside of the rails follows the capsule with curves instead of square steps:
    # the groove ends are rounded like the rim's rolled edge, the lip tips are half
    # round, and the belly recess is a shallow arc like the belly itself.
    groove_fillet: float = 1.5        # radius of the rounded groove ends
    lip_tip_r: float = 1.25           # radius of the rounded lip tips (half the lip's thickness)
    exit_guide: float = 20.0          # the grooves go on this far below the shelf
    top_room: float = 10.0            # rails above a full stack (keeps the rails under 256 mm, to print standing)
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
    ir_tip: float = 3.0               # LED tips behind the face of the wall: 0.5 mm behind the belly recess
    ir_above_exit: float = 5.5        # LED axis above the bottom of the rails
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
    shelf_front: float = 4.0          # front edge of the shelf at rest
    pin_x: float = 12.5               # the two pins, each side of the centre line (clear of the 4.4 mm lips when swung)
    pin_r: float = 2.0
    pin_tip: float = -0.3             # tip of the pins at rest: just behind the groove
    # The stack settles this far onto the pins. With less than 2 mm the pins clip the
    # second rim on their way in (simulated: 0.8 mm jams every cycle; with the 1.5 mm
    # rim and the 2.6-3.1 mm groove, 2.5 jams too and 3.5 releases one every cycle).
    pin_drop: float = 3.5
    pivot_y: float = -14.0            # servo shaft (along x)
    # Servo travel for one release. 6 degrees does not take the shelf clear of the rim
    # (simulated). With the 3.1 mm groove the shelf and the pins must travel further:
    # 12 degrees is the least that passes the checks.
    swing_deg: float = 13.0
    # Commanded speed as a fraction of the servo's rated speed.
    rocker_speed_fraction: float = 0.25
    arm_hx: float = 16.0              # the arm: a plate behind the back wall carrying shelf and pins
    arm_t: float = 4.0
    arm_above_pins: float = 3.0
    hub_r: float = 6.0                # hub that takes the servo spline, on the +x side of the arm
    hub_boss_gap: float = 0.6         # hub end to the top of the servo's gear boss
    # The spline is pressed into a plain hole a little larger than its crests: PLA
    # prints holes undersize, so the serrations bite. An M2 self-tapping screw across
    # the hub, onto the spline, locks it.
    spline_hole_d: float = 4.6
    lock_screw_d: float = 1.8

    # --- Servo: MG90S (MF90), shaft along x, body pointing up ------------------------
    # Caliper measurements, except the tab thickness, the tab hole spacing and the
    # height of the tabs on the case (UNMEASURED): the screw holes in the posts are
    # slots, and the case is measured from its bottom (22.37 to the top of the case,
    # 28.23 to the top of the gear boss, 32.35 to the tip of the spline).
    servo_body_l: float = 22.7          # 22.87 and 22.57
    servo_body_w: float = 11.71
    servo_tab_span: float = 32.19       # length over the mounting tabs
    servo_tab_t: float = 2.5            # (UNMEASURED)
    servo_tab_hole_spacing: float = 27.7  # (UNMEASURED)
    servo_tab_slot: float = 0.6         # the screw holes in the posts are slots, this far each way
    servo_shaft_from_end: float = 5.8   # shaft axis to the near end of the body
    servo_case_h: float = 22.37         # bottom of the case to its top
    servo_boss_h: float = 5.86          # gear boss above the top of the case
    servo_boss_d: float = 11.71         # (as wide as the case)
    servo_spline_l: float = 4.12        # spline beyond the boss
    servo_spline_d: float = 4.53
    servo_body_above_tab: float = 4.3   # top of the case above the tabs' face (UNMEASURED)
    servo_torque_kgcm: float = 2.0
    servo_speed_s_per_60deg: float = 0.10
    servo_mass_g: float = 14.0
    servo_post_l: float = 10.0        # posts on the rails that the tabs are screwed to
    servo_flange_margin: float = 3.0  # back wall carried sideways, above and below the tabs

    # --- Load cell: 10 kg bar, along y, behind the rails ---------------------------
    # Caliper measurements. Four M4 threaded holes, 10 mm apart at each end. The free end
    # (front) carries the rails by a block on their back wall; the fixed end (back) is
    # screwed to the stand's arm. M4 screws at both ends.
    lc_l: float = 75.03
    lc_w: float = 12.65
    lc_h: float = 12.65
    lc_hole_1: float = 5.3            # hole distances from each end
    lc_hole_2: float = 15.3
    lc_screw_clear_d: float = 4.5     # M4 clearance holes in the printed parts
    lc_pad_l: float = 20.0            # clamped length at each end
    lc_bottom: float = 60.0           # underside of the bar above the shelf
    lc_gap: float = 4.0               # free end to the back wall (room for the screwdriver's handle)
    lc_wall_gap: float = 4.0          # fixed end to the stand's wall (the same)
    lc_block_t: float = 8.0           # block on the back wall that sits on the free end
    lc_block_side: float = 3.0        # block wider than the bar, each side
    lc_mass_g: float = 35.0

    # --- Printed M4 screws for the load cell, slotted for a 2.5 x 0.4 x 75 screwdriver.
    # Cheese heads; the thread is drawn a little under M4 because printed threads come
    # out fat. They print standing on the head. ---
    screw_major_d: float = 3.9        # M4 is 4.0
    screw_pitch: float = 0.7          # M4 coarse
    screw_thread_depth: float = 0.4
    screw_engage: float = 6.0         # thread into the load cell
    screw_head_d: float = 8.0
    screw_head_h: float = 3.5
    screw_slot_w: float = 1.2         # blade 0.4 thick; the printer makes slots about 0.5 narrower
    screw_slot_depth: float = 2.0
    driver_shaft_d: float = 3.0       # round shaft behind the 2.5 mm blade
    driver_l: float = 75.0            # shaft length
    driver_handle_d: float = 18.0     # handle, allowed up to this
    driver_handle_l: float = 100.0

    # --- Stand: base, back wall and an arm under the fixed end of the load cell ----
    drop_room: float = 65.0           # table below the bottom of the rails (15 mm more than at first, for a taller stand)
    stand_wall_t: float = 14.0
    stand_arm_t: float = 10.0
    stand_arm_side: float = 6.0       # arm and wall wider than the load cell, each side
    stand_base_t: float = 14.0         # as thick as the wall, for stiffness
    stand_base_front: float = 30.0    # base in front of the guard
    stand_base_side: float = 4.0      # base beyond the weighed parts, each side
    # The stand prints as two flat pieces: the base, and the wall with the arm. The wall
    # slides onto the base from behind on two dovetails, front to back, and stops against
    # the closed front end of their grooves; the module's weight keeps it there.
    dovetail_n: int = 2
    dovetail_w: float = 16.0          # tenon width where it leaves the wall
    dovetail_depth: float = 7.0       # into the base
    dovetail_deg: float = 15.0        # flank angle from vertical (the groove's overhang when printed)
    dovetail_play: float = 0.3        # on each flank and under the tip
    # The arm under the load cell is a third piece: a dovetail on its back slides down a
    # groove in the front of the wall, open at the top, and rests on the groove's closed
    # bottom end. It prints standing on its top face.
    arm_tenon_w: float = 14.0         # where it leaves the arm
    arm_tenon_depth: float = 6.0      # into the wall
    arm_tenon_below: float = 30.0     # tenon reaches this far below the arm
    # --- Electronics: not mounted on the module (the breadboard and the controller stand
    # beside it). The values below only place the cables in the simulation's picture.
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
    print_density: float = 0.5        # g/cm3: PLA with 3 perimeters and 15% infill, the thin ribs nearly solid

    # --- Lightening: off. The parts print solid; the lattices saved little print time.
    lighten: bool = False
    # Open lattices that can be cut through the panels when `lighten` is on.
    # Diamond holes have a corner up whichever way the part is printed, so they need no
    # support. Every rib is at least 2 mm, five nozzle widths. ---
    diamond_d: float = 6.0            # diamond hole, corner to corner (a finger does not fit)
    diamond_rib: float = 2.0
    diamond_margin: float = 3.0       # solid border kept round a lattice
    truss_rib: float = 4.0            # ribs of the triangular trusses in the stand
    truss_margin: float = 6.0
    nozzle_d: float = 0.4

    # --- Lid on top of the rails, and a tray on the base that catches the dispensed
    # capsule. ---
    lid_t: float = 2.5
    lid_skirt: float = 8.0            # skirt down the outside of the rails
    lid_wall: float = 2.0
    fit: float = 0.3                  # play for parts that slide over each other
    tray_wall: float = 2.0
    tray_floor: float = 2.0
    tray_h: float = 15.0              # back and side walls above the floor
    tray_front_h: float = 6.0         # low front, to take the capsule out
    tray_back: float = 12.0           # tray reaches this far behind the back wall
    tray_front_room: float = 4.0      # tray front inside the base's front edge
    peg_d: float = 4.0                # pegs under the tray, into holes in the base

    # --- Derived: capsule and rails ------------------------------------------------
    def capsule_profile(self):
        """The body of a capsule standing rim down, as (radius, height above the rim's
        face) points: a slightly tapered side, then a cone up to a small flat top."""
        return [(self.capsule_body_d_rim / 2, self.capsule_rim_t),
                (self.capsule_shoulder_d / 2, self.capsule_shoulder_h),
                (self.capsule_body_d_top / 2, self.capsule_h)]

    @property
    def belly_hx(self):
        """Half width of the recess in the back wall for the bellies."""
        return self.capsule_body_d_rim / 2 + self.belly_recess_side

    @property
    def recess_r(self):
        """Radius of the arc of the belly recess: through the recess's edges on the face
        of the wall, and `belly_recess` deep in the middle."""
        return (self.belly_hx ** 2 + self.belly_recess ** 2) / (2 * self.belly_recess)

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
        """From inside the arm to just short of the servo's gear boss."""
        return (self.arm_hx - 1.0, self.servo_boss_top_x - self.hub_boss_gap)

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
        return self.arm_hx

    @property
    def servo_boss_top_x(self):
        return self.servo_shaft_tip_x + self.servo_spline_l

    @property
    def servo_body_x(self):
        """The case, from its top (under the gear boss) to its bottom."""
        x = self.servo_boss_top_x + self.servo_boss_h
        return (x, x + self.servo_case_h)

    @property
    def servo_tab_x(self):
        """The tabs: the face nearer the rocker, then the face that lies on the posts."""
        x = self.servo_body_x[0] + self.servo_body_above_tab
        return (x, x + self.servo_tab_t)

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
        """The back wall is carried sideways to the posts between these heights; the
        posts reach as far."""
        return (self.servo_tab_z[0] - self.servo_flange_margin, self.servo_tab_z[1] + self.servo_flange_margin)

    @property
    def diamond_pitch(self):
        """Centre to centre of the diamond holes, along x or z, in a centred grid."""
        return self.diamond_d + self.diamond_rib * math.sqrt(2)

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
    def screw_free_l(self):
        """Screws through the rails' block into the free end, from above."""
        return self.lc_block_t + self.screw_engage

    @property
    def screw_fixed_l(self):
        """Screws through the stand's arm into the fixed end, from below."""
        return self.stand_arm_t + self.screw_engage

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
    def dovetail_x(self):
        """Centres of the dovetails, spread evenly across the wall."""
        x0, x1 = self.stand_x
        w = (x1 - x0) / self.dovetail_n
        return [x0 + w * (i + 0.5) for i in range(self.dovetail_n)]

    @property
    def dovetail_tip_hw(self):
        """Half width of a tenon at its tip, the widest part."""
        return self.dovetail_w / 2 + self.dovetail_depth * math.tan(math.radians(self.dovetail_deg))

    @property
    def stand_back_y(self):
        return self.lc_y0 - self.lc_wall_gap - self.stand_wall_t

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
        printed = self.groove_w - self.groove_print_undersize
        need(self.capsule_rim_t < printed < 2 * self.capsule_rim_t + self.rim_overlap_ok,
             "the printed groove must be wider than one rim and not much wider than two")
        need(self.slot_hx >= self.capsule_body_d_rim / 2 + 0.4, "the body has less than 0.4 mm in the slot")
        need(self.lip >= 1.5, "the lips cover less than 1.5 mm of the rim")
        need(self.ir_z + self.ir_hole_d / 2 + 2 <= self.shelf_window_z[0],
             "less than 2 mm of back wall between the sensor holes and the shelf opening")
        need(self.ir_z - self.ir_hole_d / 2 - 2 >= self.rail_z0, "the sensor holes are too close to the bottom of the rails")
        need(self.ir_board_y[1] <= -self.back_t - 2, "the sensor board is closer than 2 mm to the back wall")
        need(self.guard_gap >= 1.0, "the cover is less than 1 mm from the capsules")
        need(self.belly_recess >= self.capsule_belly_h + 0.5, "the belly recess is less than 0.5 mm deeper than the belly")
        need(self.back_t - self.belly_recess >= 2.0, "less than 2 mm of back wall behind the belly recess")
        need(self.ir_tip >= self.belly_recess + 0.5, "the LED tips are less than 0.5 mm behind the belly recess")
        need(self.belly_hx + 1.5 <= self.groove_hx, "the rim has less than 1.5 mm of wall to slide on beside the recess")
        need(self.groove_fillet <= self.groove_w / 2, "the groove's rounded ends are larger than the groove")
        need(self.lip_tip_r <= self.lip_t / 2, "the lip tips' rounding is larger than the lip")
        need(self.groove_hx - self.groove_fillet + math.sqrt(self.groove_fillet ** 2 - max(0.0, self.groove_fillet - (self.groove_w - self.capsule_rim_t) / 2) ** 2)
             >= self.rim_r + 0.5, "the rounded groove end comes closer than 0.5 mm to a centred rim")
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
        need(self.hub_x[1] - self.servo_shaft_tip_x >= 3.0, "the spline goes less than 3 mm into the hub")
        need(self.hub_r - self.spline_hole_d / 2 >= 2.5, "the hub's wall round the spline is thinner than 2.5 mm")
        need(self.spline_hole_d > self.servo_spline_d, "the spline hole is smaller than the spline")
        need(self.hub_r <= -self.back_t - self.pivot_y - 1.0, "the hub comes closer than 1 mm to the back wall")
        need(self.servo_tab_hole_spacing / 2 + self.servo_tab_slot + 0.9 + 1.0
             <= self.servo_tab_span / 2 + self.servo_flange_margin, "the slots for the servo screws run off the posts")
        need(min(self.diamond_rib, self.truss_rib) >= 2 * self.nozzle_d, "a lattice rib is thinner than two nozzle widths")
        need(self.diamond_d / math.sqrt(2) < self.capsule_body_d_top, "a capsule's top fits through a diamond hole")
        need(self.arm_z1 + 5 <= self.lc_bottom_z and self.flange_z[1] + 3 <= self.lc_bottom_z,
             "the load cell is too close above the rocker or the servo")
        need(self.stand_arm_t >= 8, "the stand's arm is thinner than 8 mm")
        need(self.drop_room >= self.capsule_rim_d + 10, "a dispensed capsule does not fit under the rails")
        need(self.dovetail_depth + self.dovetail_play <= self.stand_base_t - 4, "less than 4 mm of base under the dovetail grooves")
        x0, x1 = self.stand_x
        pitch = (x1 - x0) / self.dovetail_n
        need(2 * (self.dovetail_tip_hw + self.dovetail_play) <= pitch - 6, "less than 6 mm of base between or beside the dovetail grooves")
        need(self.dovetail_deg <= 30, "the dovetail grooves overhang more than 30 degrees")
        need(self.arm_tenon_depth + self.dovetail_play <= self.stand_wall_t - 6, "less than 6 mm of wall behind the arm's groove")
        need(self.arm_tenon_w / 2 + self.arm_tenon_depth * math.tan(math.radians(self.dovetail_deg)) + self.dovetail_play + 3
             <= self.stand_arm_hx, "the arm's dovetail is wider than the arm")
        need(self.screw_engage + 0.5 <= self.lc_h, "the screws come through the top or bottom of the load cell")
        need(self.screw_slot_depth + 1.0 <= self.screw_head_h, "less than 1 mm of head under the slot")
        need(self.screw_head_d / 2 + 1.0 <= self.lc_w / 2 + self.lc_block_side - 4.0, "the screw heads touch the block's gussets")
        need(self.screw_major_d < self.lc_screw_clear_d - 0.4, "the screws are tight in their clearance holes")
        return problems


P = Params()
SCENARIOS = {P.name: P}
