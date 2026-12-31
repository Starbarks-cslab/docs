"""Dimensions of the single capsule dispenser, in millimetres.

This is the only place dimensions live. `build.py` (FreeCAD) and
`../../07_simulation/rail.py` (MuJoCo) both read it, so the CAD model and the
simulation always describe the same geometry.

Coordinate system: z is up and z = 0 is the top of the shelf, where the lowest
capsule's rim stands. +y is the front. The rim groove starts at y = 0 (the front face
of the back wall) and the rails are centred on x = 0.

How it works: the capsules lie on their side, bodies to the front, with their rims in
two grooves. They stack rim edge on rim edge and cannot tilt. A rocker on the servo
shaft, behind the back wall, has a shelf under the lowest rim and two horns level with
the gap between the lowest two rims. Swinging the rocker pushes the horns forward
under the second rim and pulls the shelf back: the lowest capsule slides down out of
the grooves and the horns hold the rest. Swinging back, the shelf returns, the horns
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
    groove_w: float = 2.2             # groove, front to back, as drawn (was 2.5, before that 3.6; 1.6, 2.2, 2.6 and 3.1 once printed too tight)
    # The printer makes the grooves this much narrower than drawn (the 2.2 test piece
    # was still tight). The rule that one rim cannot slip beside the next applies to the
    # printed groove: measure it on the test piece, it may be a little wider than two rims
    # (3.0 mm): the rolled edges of two rims then overlap a little where they meet, but
    # the pins still find the gap under the second rim (tried by hand on real capsules).
    groove_print_undersize: float = 0.5
    rim_overlap_ok: float = 0.5       # printed groove may be this much wider than two rims
    rim_play: float = 0.6             # groove bottom to the rim, each side (was 1.2; prints about 0.25 tighter)
    lip_t: float = 2.5
    wall: float = 2.5                 # side walls
    back_t: float = 5.0               # back wall; its front face is hollow for the capsules' bellies
    # The hollow is one arc across the whole width, from groove bottom to groove bottom,
    # this deep in the middle. No flat strip or edge is left beside it: the rim touches
    # the wall only at its two outer edges, a little behind y = 0 (`rim_back`).
    # (Now the hollow stops at the lips' edges, the groove's back is flat and `rim_back` is 0.)
    belly_recess: float = 1.5         # (was 2.7, then 2.2) shallower than the 2.0 mm drawn for the foil's belly:
                                      # a full belly presses lightly on the wall
    belly_inset: float = 3.0          # the hollow starts this far inside the lips' edges
    # The inside of the rails follows the capsule with curves instead of square steps:
    # the groove ends are rounded like the rim's rolled edge, the lip tips are half
    # round, and the belly recess is a shallow arc like the belly itself.
    groove_fillet: float = 0.6        # (0.75 with the 2.5 mm groove) radius of the rounded groove ends: the curve starts close to the corner
    lip_tip_r: float = 1.25           # radius of the rounded back edge of each lip, where the rim slides
    exit_guide: float = 20.0          # the grooves go on this far below the shelf
    top_room: float = 10.0            # rails above a full stack (keeps the rails under 256 mm, to print standing)
    window_play: float = 0.8          # around the shelf and the horns where they pass the back wall

    # --- Exit sensor: two whole HW-201 IR modules, one on each side of the exit, as
    # bought (nothing unsoldered). Board and LEDs are caliper measurements. ---
    ir_led_d: float = 5.0             # both LEDs (measured 4.94 and 5.04)
    ir_led_gap: float = 4.08          # clear gap between the two LEDs
    ir_led_l: float = 8.4             # LED tip beyond the end of the board (measured 8.19 and 8.67)
    ir_board_w: float = 14.0
    ir_board_l: float = 35.64
    ir_board_t: float = 1.11
    # LED axis above the underside of the board: the leads straddle the board's end
    # (1.99 over both), so the axis is in the middle of the board. The leads bend easily.
    ir_led_up: float = 0.55
    ir_hole_d: float = 5.6            # holes for the LEDs in their holders
    # Each module lies flat in a tray that sticks out sideways from the guard, its two
    # LEDs side by side (front to back) through two holes in the guard's wall. The two
    # modules are the same way up and face each other, so each one's emitter looks into
    # the other one's receiver across the exit: two beams, one each way.
    ir_above_exit: float = 5.5        # LED axis above the bottom of the rails
    ir_beam_y: float = 15.2           # middle of the two LEDs, in front of the back wall: across the capsule's body
    ir_led_set_back: float = 0.8      # LED tips behind the guard's inner face (the rear LED; the front one is further back)
    ir_led_flange: float = 1.0        # the LED's flange stays outside the holder
    ir_holder_hw: float = 5.0         # holder: height above the LEDs' axis
    ir_holder_wall: float = 2.0       # holder: wall in front of the front LED's hole
    ir_tray_l: float = 26.0           # the tray carries this much of the board; the header end sticks out
    ir_tray_start: float = 3.0        # the tray's ledges and walls start this far from the board's LED end (flanges, solder)
    ir_tray_play: float = 0.3         # board edge to the tray's walls
    ir_tray_wall: float = 1.6
    ir_tray_ledge: float = 1.5        # the board rests on this much of each long edge
    ir_tray_relief: float = 3.0       # room under the board for solder joints and the LEDs' flanges
    ir_tray_wall_up: float = 2.0      # walls above the board's top face
    # --- Cables: the LEDs and servo route to the comb on the weighed carrier.
    gutter_w: float = 2.6             # gutter up each side of the rails for the LED's wires
    gutter_t: float = 1.6
    gutter_bump: float = 0.6          # narrows the gutter's mouth so the wires stay in
    gutter_below_key: float = 4.0
    eye_w: float = 8.0                # opening beside the T key
    eye_d: float = 7.0                # opening, front to back
    eye_t: float = 2.0
    eye_h: float = 7.0
    eye_slit: float = 1.6             # slit in the eye to press the wires in
    comb_slots: int = 4               # left LED, spare, servo, right LED
    comb_slot_w: float = 5.0
    comb_tooth_w: float = 2.5
    comb_h: float = 6.0               # slot depth
    comb_head_t: float = 1.5          # the teeth have heads that narrow the mouths
    comb_head_over: float = 1.0
    ir_mass_g: float = 6.0            # the two modules and their wires on the rails (UNMEASURED)

    # --- Guard: the side walls carried forward and a front cover, so the bodies cannot
    # be reached, bent or pulled out. A narrow slot down the cover shows the level. ---
    # The guard follows the capsule's body: its walls lean in along the body's side and
    # along the cone to a narrow front, so a capsule only goes in rim to the back.
    guard_gap: float = 1.5            # capsule nose to the cover, with the rim against the lips
    # The lips have no tip of their own: their inner face is the start of the guard's
    # wall, so the inside is one surface from the groove to the viewing slot.
    guard_side: float = 0.8           # capsule body to the guard's walls and to the lips
    guard_t: float = 2.0              # cover thickness
    corner_r: float = 2.0             # the outside corners of the rails are rounded to this radius

    # --- Rocker: shelf and horns on the servo shaft, behind the back wall ----------
    shelf_hw: float = 13.0            # half width of the shelf
    shelf_t: float = 5.5
    shelf_front: float = 3.0          # front edge of the shelf at rest (its raised ends must still clear the groove, swung)
    # The top of the shelf is a shallow hollow, an arc of this radius across x, so the
    # rim stands in the middle and the shelf's ends rise round it.
    shelf_curve_r: float = 40.0
    # The two horns that hold the stack, one each side of the centre line. In front
    # view each fills part of the gap between the lowest two rims, which is a curved
    # wedge: its top edge is an arc that follows the second rim, its bottom edge an arc
    # that follows the lowest rim, and the two meet in a thin tip pointing to the centre,
    # where the rims touch. The outer end is straight. They run along y through the back
    # wall like the pins they replace.
    horn_out_x: float = 17.6          # outer end of each horn, from the centre line
    horn_tip_t: float = 1.2           # thickness of the tip, where the horn starts (it is rounded)
    horn_under: float = 2.0           # bottom edge above the lowest rim, swung
    horn_flat: float = 1.0            # the top and bottom corners of the outer end are cut flat this wide, not left as spikes
    horn_lip_gap: float = 0.8         # front of the horns to the lips, swung
    # The stack settles this far onto the horns: the horns pass this far under the
    # second rim on their way in. With less than 2 mm round pins clipped it (simulated:
    # 0.8 mm jammed every cycle, 2.5 jammed with a 2.6-3.1 groove, 3.5 did not). With
    # 6 mm the top edge passes well under the second rim all along its length, so two
    # rims whose rolled edges overlap and sit lower do not block the horns.
    pin_drop: float = 6.0
    pivot_y: float = -14.0            # servo shaft (along x)
    # Servo travel for one release. 6 degrees does not take the shelf clear of the rim
    # (simulated). With the 3.1 mm groove the shelf and the pins must travel further:
    # 12 degrees is the least that passes the checks.
    swing_deg: float = 13.0
    # Commanded speed as a fraction of the servo's rated speed.
    rocker_speed_fraction: float = 0.25
    arm_hx: float = 19.5              # the arm: a plate behind the back wall carrying shelf and horns
    arm_t: float = 4.0
    arm_above_pins: float = 0.5       # arm above the top of the horns (more and its top comes too close to the back wall, swung)
    arm_rib_up: float = 6.0           # rear crossbar above the taller insert posts
    hub_r: float = 6.0                # hub that takes the servo spline, on the +x side of the arm
    hub_boss_gap: float = 0.6         # hub end to the top of the servo's gear boss
    # The spline is pressed into a plain hole a little larger than its crests: PLA
    # prints holes undersize, so the serrations bite. An M2 self-tapping screw across
    # the hub, onto the spline, locks it.
    spline_hole_d: float = 4.6        # (no longer used: the hub takes the servo's own arm)
    # The servo's own single arm, pressed on the spline and held by the servo's screw,
    # drops from behind into a pocket in the rocker's hub. The arm points down. Its
    # blade lies against the pocket's front wall, which takes the load of the capsules
    # and the return stroke; a screw across the pocket behind the blade keeps it in
    # and takes the release stroke. Typical MG90S values.
    sarm_hub_d: float = 6.65          # the arm's sleeve over the spline (measured)
    sarm_hub_h: float = 4.74          # sleeve, along the shaft (measured)
    sarm_l: float = 18.0              # shaft axis to the tip of the arm (21.34 measured over all, less half the sleeve)
    sarm_w_hub: float = 5.6           # blade width where it leaves the sleeve (UNMEASURED)
    sarm_w_tip: float = 4.0           # blade width at the tip (UNMEASURED)
    sarm_t: float = 2.08              # blade, flush with the sleeve's outer end (measured)
    sarm_play: float = 0.35           # pocket to the arm, each side (0.2 printed too tight)
    sarm_screw_head_d: float = 5.0    # room for the head of the arm's screw, and the driver
    sarm_outer: float = 6.17          # arm face above the gear housing (34.40 - 28.23)
    sarm_end_wall: float = 1.0        # hub's end wall outside the blade
    servo_cable_notch: float = 2.5    # notch in the opening at the case's bottom end, for the cable
    servo_cable_w: float = 4.5        # the cable leaves the underside of the case within this of its bottom end
    servo_cable_drop: float = 1.2     # below the lowered window, preserving the cable route
    sarm_wall: float = 2.0            # pocket's wall in front of the blade
    sarm_pin_r: float = 12.0          # the screw behind the blade, below the shaft axis
    sarm_pin_d: float = 2.0           # M2 x 8 self-tapping screw
    sarm_pin_reach: float = 5.5       # its thread, into the rocker beyond the blade
    lock_screw_d: float = 1.8

    # --- Miuzei 9G metal gear, shaft along -x, flat case bottom at +x ---------------
    servo_body_l: float = 22.5
    servo_body_w: float = 12.2
    servo_tab_span: float = 32.19       # length over the mounting tabs
    servo_tab_t: float = 3.0
    servo_tab_from_bottom: float = 18.0  # provisional: 21 mm to far face less 3 mm tab
    servo_tab_hole_spacing: float = 27.7  # (UNMEASURED)
    servo_tab_slot: float = 0.6         # the screw holes in the posts are slots, this far each way (left empty: see servo_hook_t)
    servo_shaft_from_end: float = 5.8   # shaft axis to the near end of the body (5.75 measured again)
    servo_case_h: float = 22.65
    servo_bottom_x: float = 11.2      # retain the old flat-end datum, not the case centre
    servo_boss_h: float = 5.58        # 28.23 - 22.65
    servo_boss_d: float = 11.71
    # The gear housing on top of the case is not round: beside the boss round the shaft
    # there is a lower bump over the next gear, towards the middle of the case.
    servo_boss_l: float = 14.8          # housing along the case, from the end nearer the shaft (14.68 and 14.91)
    servo_bump_h: float = 5.58
    servo_bump_d: float = 6.0           # the bump's diameter (UNMEASURED, from a photo)
    servo_spline_l: float = 4.21        # 32.44 - 28.23
    servo_spline_d: float = 4.53
    servo_torque_kgcm: float = 2.0
    servo_speed_s_per_60deg: float = 0.10
    servo_mass_g: float = 14.0
    servo_post_l: float = 12.0
    servo_side_pilot_l: float = 4.0   # M2 x 6 through a 3 mm tab; stop before the insert
    servo_flange_margin: float = 3.8
    servo_clamp_t: float = 3.0
    servo_clamp_w: float = 9.0
    servo_clamp_nip: float = 0.2      # strap bears against the case before the posts
    servo_clamp_hole_d: float = 3.4
    servo_clamp_screw_l: float = 16.0
    servo_clamp_head: tuple = (6.0, 3.0)
    # The sideways tab screws cannot be reached once the servo is in the rocker: the
    # plate lies across them, and the servo's arm across the lower one. Instead the strap
    # reaches round both ends of the case with a hook onto each tab's face nearer the
    # shaft, which holds the tabs against the posts.
    servo_hook_t: float = 2.0         # hook, along the shaft
    servo_hook_l: float = 6.0         # how far forward it lies along the tab
    servo_hook_gap: float = 0.1       # hook to the tab's face
    servo_insert_d: float = 5.0
    servo_insert_l: float = 4.0
    servo_insert_bore: float = 4.4    # starting heat-set pilot; check insert supplier
    # The servo sits in the middle, behind the back wall, and the rocker's plate has an
    # opening round it (case, tabs and posts), with these gaps.
    servo_window_side: float = 1.1    # axial clearance to the case ends
    servo_window_gap: float = 0.6     # plate to the posts, top and bottom, over the whole swing
    servo_boss_gap: float = 1.3       # plate to the gear boss, all round (1.0 printed too tight)
    # The rocker is held on its axis at both sides, so it can only turn about it.
    # Right (+x): an M3 x 12 screw through a bearing block on the rails, into a boss on
    # the rocker's side bar; the screw turns with the rocker, in the block's hole.
    # Left (-x), where the servo's shaft already holds it: a stub on the end of the hub
    # runs in a saddle on the rails, open to the back so the rocker goes in from behind.
    pivot_block_t: float = 5.5        # bearing block, along the axis
    pivot_block_hz: float = 6.5       # its half height
    pivot_gap: float = 0.8            # rocker to the bearing block and to the saddle, along the axis
    pivot_hole_d: float = 3.3         # the block's hole: M3 running fit
    pivot_pilot_d: float = 2.6        # hole in the boss that the M3 screw cuts its thread in
    pivot_pilot_depth: float = 6.0
    pivot_screw_l: float = 12.0
    pivot_boss_r: float = 4.5
    journal_r: float = 4.0            # the stub on the hub
    journal_l: float = 4.0
    journal_fit: float = 0.25         # saddle to the stub, all round

    # --- Load cell: horizontal at the foot, fixed at rear, loaded at front ----------
    lc_l: float = 75.03
    lc_w: float = 12.65
    lc_h: float = 12.65
    lc_hole_1: float = 5.3            # hole distances from each end
    lc_hole_2: float = 15.3
    lc_screw_clear_d: float = 4.5     # M4 clearance holes in the printed parts
    lc_pad_l: float = 20.0            # clamped length at each end
    lc_gap: float = 4.0               # set the cell behind the capsule exit
    lc_block_t: float = 8.0           # thickness under the upper screw heads
    lc_block_side: float = 3.0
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
    driver_l: float = 75.0
    driver_handle_d: float = 18.0     # handle, allowed up to this
    driver_handle_l: float = 100.0

    # --- Fixed plate and separate weighed carrier --------------------------------
    drop_room: float = 65.0
    carrier_front: float = -35.0
    carrier_back: float = -54.0
    carrier_w: float = 60.65
    carrier_top: float = 100.0
    track_bottom: float = 60.0
    track_neck: float = 12.0
    track_width: float = 24.0
    track_depth: float = 6.0
    track_lip: float = 5.0
    stand_arm_t: float = 10.0
    stand_relief: float = 6.0
    stand_access: float = 9.0
    stand_base_t: float = 10.0
    stand_rear: float = 6.0
    stand_base_half_w: float = 34.4   # keep the existing plate independent of servo changes
    # --- Electronics: breadboard taped to the flat rear of the carrier -------------
    bb_w: float = 54.05
    bb_l: float = 84.13
    bb_t: float = 9.5                 # (UNMEASURED)
    bb_top_below: float = 4.0         # top of the breadboard below the top of the wall
    bb_mass_g: float = 45.0           # with the controller (UNMEASURED)
    mcu_w: float = 21.01              # ESP32-C3 board, over its pin rows
    mcu_l: float = 22.5               # (UNMEASURED)
    mcu_t: float = 4.0                # above the breadboard (UNMEASURED)
    hx_w: float = 21.0                # HX711 amplifier board, drawn only (UNMEASURED)
    hx_l: float = 34.0                # (UNMEASURED)
    hx_t: float = 3.0                 # (UNMEASURED)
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
    nozzle_d: float = 0.4

    # --- Lid on top of the rails --------------------------------------------------
    lid_t: float = 2.5
    lid_skirt: float = 8.0            # skirt down the outside of the rails
    lid_wall: float = 2.0
    fit: float = 0.3                  # play for parts that slide over each other

    # --- Derived: capsule and rails ------------------------------------------------
    def capsule_profile(self):
        """The body of a capsule standing rim down, as (radius, height above the rim's
        face) points: a slightly tapered side, then a cone up to a small flat top."""
        return [(self.capsule_body_d_rim / 2, self.capsule_rim_t),
                (self.capsule_shoulder_d / 2, self.capsule_shoulder_h),
                (self.capsule_body_d_top / 2, self.capsule_h)]

    @property
    def belly_hx(self):
        """Half width of the hollow in the back wall for the bellies: the whole opening
        between the lips, and no wider. Behind the lips the back of the groove is
        flat, so the rim is held between two flat faces and the capsule cannot tip
        nose down. (When the hollow ran to the groove bottoms it was 0.9 mm deep at
        the lips' edges, and the rim tipped back into it.)"""
        return self.slot_hx - self.belly_inset

    def belly_press(self):
        """How far the back wall presses in a full foil belly (a dome `capsule_belly_h`
        high over the body's opening), with the rim in the middle of its groove."""
        a, h = self.capsule_body_d_rim / 2, self.capsule_belly_h
        R = (a * a + h * h) / (2 * h)
        play = (self.groove_w - self.capsule_rim_t) / 2
        worst = 0.0
        for k in range(201):
            x = a * k / 200
            dome = h - (R - math.sqrt(R * R - x * x))
            worst = max(worst, dome - play - self.recess_depth(x))
        return worst

    @property
    def rim_guide_h(self):
        """Height over which the lips hold a rim: the chord of the rim at the lips' edge."""
        return 2 * math.sqrt(self.rim_r ** 2 - self.slot_hx ** 2)

    def nose_tilt_deg(self, printed=True):
        """How far a capsule can tip nose down: the rim's play in the groove over the
        height the lips hold it."""
        play = self.groove_w - (self.groove_print_undersize if printed else 0.0) - self.capsule_rim_t
        return math.degrees(math.atan2(play + self.rim_back, self.rim_guide_h))

    def recess_depth(self, x):
        """How far the front face of the back wall is behind y = 0, at x."""
        r = self.recess_r
        return max(0.0, self.belly_recess - (r - math.sqrt(r * r - x * x)))

    @property
    def rim_back(self):
        """How far behind y = 0 a rim can sit: it touches the hollow wall at its outer edges."""
        return self.recess_depth(self.rim_r)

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
        return self.guard_outline()[0][0][0]

    @property
    def lip(self):
        """How far each front lip reaches in from the groove bottom, at the groove."""
        return self.groove_hx - self.slot_hx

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
        return self.groove_w - self.capsule_rim_t + self.capsule_h + self.guard_gap

    def guard_outline(self):
        """Inner and outer outlines of the guard's +x half, seen from above, as three
        (x, y) points each: at its foot (the inner face starts at the groove, as the
        lip's inner face; the outer face on the lips' front), at the corner by the body's
        shoulder, and at the end of the wall. The wall follows the side of the body and
        then the cone, and ends where its inner face reaches `guard_y0`: there is no
        flat front, the gap between the two ends is the viewing slot."""
        play = self.groove_w - self.capsule_rim_t
        e = [(r, play + h) for r, h in self.capsule_profile()]
        out = []
        for d in (self.guard_side, self.guard_side + self.guard_t):
            lines = []
            for (xa, ya), (xb, yb) in zip(e, e[1:]):
                dx, dy = xb - xa, yb - ya
                n = math.hypot(dx, dy)
                lines.append((xa + d * dy / n, ya - d * dx / n, dx, dy))   # a point on the moved line, and its direction
            (x1, y1, dx1, dy1), (x2, y2, dx2, dy2) = lines
            t = ((x2 - x1) * dy2 - (y2 - y1) * dx2) / (dx1 * dy2 - dy1 * dx2)
            foot = self.lip_y1 if out else self.groove_w
            start = (x1 + dx1 * (foot - y1) / dy1, foot)
            out.append([start, (x1 + t * dx1, y1 + t * dy1)])
        # The end of the wall, square across it.
        (xa, ya), (xb, yb) = e[1], e[2]
        dx, dy = xb - xa, yb - ya
        n = math.hypot(dx, dy)
        nx, ny = dy / n, -dx / n
        ox, oy = xa + self.guard_side * nx, ya + self.guard_side * ny
        end = (ox + dx * (self.guard_y0 - oy) / dy, self.guard_y0)
        out[0].append(end)
        out[1].append((end[0] + self.guard_t * nx, end[1] + self.guard_t * ny))
        return tuple(out)

    @property
    def guard_slot_w(self):
        """The viewing slot: the gap between the ends of the guard's two walls."""
        return 2 * self.guard_outline()[0][2][0]

    @property
    def guard_y1(self):
        """The foremost point of the guard (the rounded ends of its walls)."""
        (_, _, a), (_, _, b) = self.guard_outline()
        return (a[1] + b[1]) / 2 + self.guard_t / 2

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

    def guard_wall_x(self, y):
        """Inner and outer faces of the guard's wall at `y`, along the side of the body."""
        inner, outer = self.guard_outline()
        def at(a, b):
            return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        return (at(inner[0], inner[1]), at(outer[0], outer[1]))

    @property
    def ir_led_y(self):
        """The two LEDs of a module, side by side: rear and front."""
        half = (self.ir_led_d + self.ir_led_gap) / 2
        return (self.ir_beam_y - half, self.ir_beam_y + half)

    @property
    def ir_led_tip_x(self):
        """Tips of a module's LEDs, from the centre line: behind the guard's inner face
        at both (the wall leans in towards the front, so the rear LED decides)."""
        return max(self.guard_wall_x(y)[0] for y in self.ir_led_y) + self.ir_led_set_back

    @property
    def ir_board_x(self):
        """A module's board, from its LED end to its header end."""
        x = self.ir_led_tip_x + self.ir_led_l
        return (x, x + self.ir_board_l)

    @property
    def ir_board_y(self):
        return (self.ir_beam_y - self.ir_board_w / 2, self.ir_beam_y + self.ir_board_w / 2)

    @property
    def ir_board_z(self):
        """Underside and top of a board: the LEDs' axis is `ir_led_up` above the underside."""
        z = self.ir_z - self.ir_led_up
        return (z, z + self.ir_board_t)

    @property
    def ir_holder_x(self):
        """The block with the two LED holes: its outer face (the inner one follows the
        guard's wall), just short of the LEDs' flanges."""
        return (min(self.guard_wall_x(y)[1] for y in self.ir_holder_y) - 0.5, self.ir_board_x[0] - self.ir_led_flange)

    @property
    def ir_holder_y(self):
        """From the front face of the lips, which it is joined to, to in front of the
        front LED."""
        return (self.lip_y1 - 0.2, self.ir_led_y[1] + self.ir_hole_d / 2 + self.ir_holder_wall)

    @property
    def ir_tray_x(self):
        return (self.ir_holder_x[1], self.ir_board_x[0] + self.ir_tray_l)

    @property
    def ir_tray_y(self):
        """Outer faces of the tray's two walls."""
        d = self.ir_tray_play + self.ir_tray_wall
        return (self.ir_board_y[0] - d, self.ir_board_y[1] + d)

    @property
    def ir_holder_z(self):
        """From the bottom of the rails, so it prints from the build plate."""
        return (self.rail_z0, self.ir_z + self.ir_holder_hw)

    # --- Derived: cables -----------------------------------------------------------------
    @property
    def gutter_x(self):
        """Inside and outside of a gutter's channel, from the centre line."""
        return (self.rails_hx, self.rails_hx + self.gutter_w)

    @property
    def gutter_z(self):
        return (self.rail_z0, self.track_bottom - self.gutter_below_key)

    @property
    def eye_x(self):
        """An eye's opening, from the side of the key outwards."""
        x = self.lc_w / 2 + self.lc_block_side
        return (x, x + self.eye_w)

    @property
    def eye_centre(self):
        """Middle of the +x eye's opening."""
        top = self.track_bottom + self.eye_h + 2
        return (sum(self.eye_x) / 2, -self.back_t - self.eye_d / 2, top - self.eye_h / 2)

    @property
    def comb_y(self):
        return (self.carrier_back, self.carrier_back + 6)

    @property
    def comb_slot_x(self):
        """Centres of the comb's slots."""
        pitch = self.comb_slot_w + self.comb_tooth_w
        return [pitch * (i - (self.comb_slots - 1) / 2) for i in range(self.comb_slots)]

    # --- Derived: rocker -------------------------------------------------------------
    def _horn_top(self, x):
        """Top edge, swung: the arc of the second rim where the stack rests on the horns."""
        r = self.rim_r
        return self.pitch + r - self.pin_drop - math.sqrt(r * r - x * x)

    def _horn_bottom(self, x):
        """Bottom edge, swung: an arc `horn_under` outside the lowest rim."""
        r = self.rim_r + self.horn_under
        return self.rim_r + math.sqrt(r * r - x * x)

    @property
    def horn_x(self):
        """Inner end (where the wedge is `horn_tip_t` thick) and outer end of the
        right-hand horn; the left one is its mirror."""
        lo, hi = 0.0, self.horn_out_x
        for _ in range(60):
            mid = (lo + hi) / 2
            if self._horn_top(mid) - self._horn_bottom(mid) < self.horn_tip_t:
                lo = mid
            else:
                hi = mid
        return (hi, self.horn_out_x)

    def _horn_edges(self, n=10):
        """(x, bottom, top) across the right-hand horn, swung, with the outer corners cut flat."""
        x0, x1 = self.horn_x
        xf = x1 - self.horn_flat
        xs = [x0 + (xf - x0) * k / n for k in range(n + 1)] + [x1]
        return [(x, self._horn_bottom(min(x, xf)), self._horn_top(min(x, xf))) for x in xs]

    @property
    def pin_hold_z(self):
        """Height of the horns' tips while they hold the stack (at the middle of the
        groove, servo swung)."""
        _, bottom, top = self._horn_edges()[0]
        return (bottom + top) / 2

    @property
    def pivot_z(self):
        """The shaft is midway between the shelf and the horns' tips, so both move about as far."""
        return self.pin_hold_z / 2

    def _rest_z(self, z_held):
        """Height at rest of a point of the horns that is at `z_held` in the middle of the
        groove when the servo is swung. Swung forward the horns slope down."""
        a = math.radians(self.swing_deg)
        y = self.groove_w / 2 - self.pivot_y
        return self.pivot_z + ((z_held - self.pivot_z) + y * math.tan(a)) * math.cos(a)

    def horn_strips(self, side=1):
        """A horn in front view at rest, cut into convex pieces (for the simulation):
        lists of (x, z) points. `side` -1 for the left one."""
        e = [(side * x, self._rest_z(b), self._rest_z(t)) for x, b, t in self._horn_edges()]
        out = [[(xa, ba), (xb, bb), (xb, tb), (xa, ta)] for (xa, ba, ta), (xb, bb, tb) in zip(e, e[1:])]
        x, b, t = e[0]
        return [[(x - side * (t - b) / 2, (b + t) / 2), (x, b), (x, t)]] + out

    def horn_profile(self, side=1, n=6):
        """A horn in front view at rest, as (x, z) points round its outline, with the tip
        rounded. `side` -1 for the left one."""
        e = [(side * x, self._rest_z(b), self._rest_z(t)) for x, b, t in self._horn_edges()]
        x, b, t = e[0]
        r, mid = (t - b) / 2, (b + t) / 2
        tip = [(x - side * r * math.sin(math.pi * k / n), mid - r * math.cos(math.pi * k / n)) for k in range(1, n)]
        return [(x, t) for x, _, t in e] + [(x, b) for x, b, _ in reversed(e)] + tip

    @property
    def pin_rest_z(self):
        """Height of the horns' tips at rest."""
        return self._rest_z(self.pin_hold_z)

    @property
    def horn_z(self):
        """Lowest and highest points of the horns at rest."""
        zs = [z for _, z in self.horn_profile()]
        return (min(zs), max(zs))

    @property
    def horn_front_swung(self):
        """Front of the horns, swung: a vertical plane short of the lips."""
        return self.groove_w - self.horn_lip_gap

    def horn_front_y(self, z):
        """At rest, the front face of the horns at height z. It leans back, so that swung it
        stands upright at `horn_front_swung`."""
        a = math.radians(self.swing_deg)
        return self.pivot_y + (self.horn_front_swung - self.pivot_y - (z - self.pivot_z) * math.sin(a)) / math.cos(a)

    @property
    def horn_back_y(self):
        return self.arm_y[1] - 0.5

    @property
    def pin_tip(self):
        """The foremost point of the horns at rest (their lowest front corner)."""
        return self.horn_front_y(self.horn_z[0])

    @property
    def shelf_rise(self):
        """How far the ends of the shelf's hollow top rise above its middle."""
        r = self.shelf_curve_r
        return r - math.sqrt(r * r - self.shelf_hw ** 2)

    def shelf_top(self, x):
        r = self.shelf_curve_r
        return r - math.sqrt(r * r - x * x)

    @property
    def arm_y(self):
        """Back and front faces of the arm at rest."""
        return (self.pivot_y - self.arm_t / 2, self.pivot_y + self.arm_t / 2)

    @property
    def rocker_back_y(self):
        """The rocker's flat back face, which lies on the bed when it is printed: level
        with the back of the block that holds the servo arm's blade."""
        return self.sarm_block_y[0]

    @property
    def rocker_back_slope(self):
        """How fast the bottom edge of the opening for the servo drops towards the back,
        behind the arm's own thickness (mm per mm): 45 degrees, which prints unsupported."""
        return 1.0

    @property
    def arm_z1(self):
        return self.horn_z[1] + self.arm_above_pins

    @property
    def hub_x(self):
        """From its end wall, outside the blade of the servo's arm, to just short of the
        servo's gear boss."""
        return (self.sarm_blade_x[0] - self.sarm_play - self.sarm_end_wall, self.servo_boss_top_x - self.hub_boss_gap)

    @property
    def pivot_block_x(self):
        """The bearing block on the +x side, beside the rocker's plate."""
        x = self.arm_hx + self.pivot_gap
        return (x, x + self.pivot_block_t)

    @property
    def pivot_boss_x(self):
        """The boss on the rocker's +x side bar that takes the pivot screw."""
        return (self.servo_window_x[1] + 0.7, self.arm_hx)

    @property
    def journal_x(self):
        """The stub on the closed end of the hub."""
        return (self.hub_x[0] - self.journal_l, self.hub_x[0])

    @property
    def saddle_x(self):
        """The saddle on the -x side that the stub runs in."""
        return (self.journal_x[0], self.hub_x[0] - self.pivot_gap)

    @property
    def pivot_y0(self):
        """Back face of the bearing block and of the saddle."""
        return self.pivot_y - self.pivot_block_hz

    @property
    def sarm_blade_x(self):
        """The arm's blade along the shaft, from its outer face."""
        x = self.servo_boss_top_x - self.sarm_outer
        return (x, x + self.sarm_t)

    def sarm_half_w(self, r):
        """Half width of the blade at `r` from the shaft axis."""
        r0 = self.sarm_hub_d / 2
        t = min(1.0, max(0.0, (r - r0) / (self.sarm_l - r0)))
        return (self.sarm_w_hub + (self.sarm_w_tip - self.sarm_w_hub) * t) / 2

    @property
    def sarm_pin_y(self):
        """Axis of the screw: touching the back edge of the blade."""
        return self.pivot_y - self.sarm_half_w(self.sarm_pin_r) - self.sarm_play - self.sarm_pin_d / 2

    @property
    def sarm_block_y(self):
        """The block under the hub that holds the blade: back face and front face."""
        return (self.sarm_pin_y - self.sarm_pin_d / 2 - 1.5, self.pivot_y + self.sarm_w_hub / 2 + self.sarm_play + self.sarm_wall)

    @property
    def sarm_block_z(self):
        return (self.pivot_z - self.sarm_l - self.sarm_play - 1.5, self.pivot_z)

    @property
    def sarm_pin_x(self):
        """The screw, from its head on the hub's end to the end of its hole."""
        return (self.hub_x[0], self.sarm_blade_x[1] + self.sarm_play + self.sarm_pin_reach + 0.5)

    @property
    def servo_window_x(self):
        """The opening in the rocker's plate round the servo's case."""
        x0, x1 = self.servo_body_x
        return (x0 - self.servo_window_side, x1 + self.servo_window_side)

    @property
    def servo_window_z(self):
        """Bottom and top of that opening: clear of the posts by `servo_window_gap`
        wherever the plate is in its swing."""
        a = math.radians(self.swing_deg)
        extra = self.servo_window_gap + self.arm_t / 2 * math.sin(a)
        lo, hi = self.flange_z
        return (self.pivot_z - (self.pivot_z - lo + extra) / math.cos(a),
                self.pivot_z + (hi - self.pivot_z + extra) / math.cos(a))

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
        y0, top = self.arm_y[1], self.shelf_rise
        return self.window_z([(y0, top), (self.shelf_front, top), (y0, -self.shelf_t), (self.shelf_front, -self.shelf_t)])

    @property
    def pin_window_z(self):
        y0, (za, zb) = self.horn_back_y, self.horn_z
        return self.window_z([(y0, za), (y0, zb), (self.horn_front_y(za), za), (self.horn_front_y(zb), zb)])

    def horn_rim_clearance(self, steps=52):
        """Least distance, in front view, from the horns to the rims of the lowest two
        capsules where they stand at rest, over the whole swing, counting only the parts
        of the horns inside the groove (taken as filled by the rims front to back)."""
        least = math.inf
        centres = (self.rim_r, self.rim_r + self.pitch)
        for k in range(steps + 1):
            deg = self.swing_deg * k / steps
            for x, z in self.horn_profile():
                y1 = self.horn_front_y(z)
                for j in range(9):
                    y = self.horn_back_y + (y1 - self.horn_back_y) * j / 8
                    ys, zs = self.swung(y, z, deg)
                    if -self.rim_back <= ys <= self.groove_w:
                        for c in centres:
                            least = min(least, math.hypot(x, zs - c) - self.rim_r)
        return least

    # --- Derived: servo (shaft along x; the case is centred on the rails and the shaft
    # points to -x, where the hub is at the edge of the rocker's plate) -----------------
    @property
    def servo_shaft_tip_x(self):
        return self.servo_bottom_x - self.servo_case_h - self.servo_boss_h - self.servo_spline_l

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
        seat = self.servo_bottom_x - self.servo_tab_from_bottom
        return (seat - self.servo_tab_t, seat)

    @property
    def servo_body_y(self):
        return (self.pivot_y - self.servo_body_w / 2, self.pivot_y + self.servo_body_w / 2)

    @property
    def servo_body_z(self):
        z0 = self.pivot_z - self.servo_shaft_from_end
        return (z0, z0 + self.servo_body_l)

    @property
    def servo_housing_z(self):
        """The gear housing along the case: the boss round the shaft and the bump beside it."""
        z0 = self.pivot_z - self.servo_boss_d / 2
        return (z0, z0 + self.servo_boss_l)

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
    def servo_post_zs(self):
        return ((self.flange_z[0], self.servo_body_z[0] - 0.5),
                (self.servo_body_z[1] + 0.5, self.flange_z[1]))

    @property
    def servo_clamp_screws(self):
        """Offset the rear bores towards +x to miss the sideways M2 pilots."""
        x = self.servo_post_x[1] - self.servo_clamp_w / 2
        return tuple((x, (a + b) / 2) for a, b in self.servo_post_zs)

    @property
    def servo_hook_x(self):
        """The strap's hooks, along the shaft: just off the tabs' faces nearer the hub."""
        x = self.servo_tab_x[0] - self.servo_hook_gap
        return (x - self.servo_hook_t, x)

    @property
    def servo_hook_zs(self):
        """The ends of the tabs beyond the case, where the posts are: one hook on each."""
        (_, lo), (hi, _) = self.servo_post_zs
        return ((self.servo_tab_z[0], lo), (hi, self.servo_tab_z[1]))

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
        return self.ground_z + self.stand_base_t + self.stand_relief

    @property
    def lc_top_z(self):
        return self.lc_bottom_z + self.lc_h

    @property
    def screw_free_l(self):
        """Screws through the carrier shoe into the free end, from above."""
        return self.lc_block_t + self.screw_engage

    @property
    def screw_fixed_l(self):
        """Screws through the plate into the fixed end, from below."""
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
    def stand_back_y(self):
        return self.lc_y0 - self.stand_rear

    @property
    def stand_arm_y1(self):
        return self.lc_y0 + self.lc_pad_l

    @property
    def stand_x(self):
        """Left and right edges of the base: beyond the rails and the rocker's bearings."""
        return (-self.stand_base_half_w, self.stand_base_half_w)

    @property
    def bb_x(self):
        """Left and right edges of the breadboard: centred on the stand."""
        mid = sum(self.stand_x) / 2
        return (mid - self.bb_w / 2, mid + self.bb_w / 2)

    @property
    def bb_y(self):
        """The breadboard's top face (towards the back) and the face stuck to the wall."""
        return (self.carrier_back - self.bb_t, self.carrier_back)

    @property
    def bb_z(self):
        z1 = self.carrier_top - self.bb_top_below
        return (z1 - self.bb_l, z1)

    @property
    def stand_base_y(self):
        return -self.back_t

    @property
    def module_pitch(self):
        """Modules side by side: the sensor boards stick out beyond the base."""
        return 2 * max(self.stand_x[1], self.ir_board_x[1]) + self.module_gap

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
        need(self.rim_r - self.slot_hx >= 2.0, "the lips cover less than 2 mm of the rim")
        need(self.ir_z + self.ir_hole_d / 2 + 2 <= -self.shelf_t, "the sensor's beam is less than 2 mm below the shelf")
        need(self.ir_z - self.ir_hole_d / 2 - 2 >= self.rail_z0, "the sensor holes are too close to the bottom of the rails")
        need(self.ir_led_y[0] - self.ir_hole_d / 2 >= self.shelf_front + 2, "the sensor's beam is less than 2 mm in front of the shelf")
        need(self.ir_holder_y[1] <= self.guard_outline()[0][1][1], "the LED holders are not on the straight part of the guard")
        need(self.ir_led_tip_x < self.capsule_body_d_rim / 2 + 3, "the LEDs are far from the capsule's body")
        need(self.ir_tray_y[0] >= self.lip_y1 + 1, "the sensor trays cover the gutters")
        need(self.ir_board_z[0] - self.ir_tray_relief >= self.rail_z0 + 1.5, "the sensor trays' floor is thinner than 1.5 mm")
        need(self.ir_tray_start < self.ir_tray_l < self.ir_board_l, "the sensor tray is longer than the board")
        need(self.gutter_x[1] + self.gutter_t <= self.stand_x[1], "the gutters stick out beyond the base")
        need(self.eye_x[1] + self.eye_t <= self.rails_hx, "the cable eyes are wider than the rails")
        comb_hw = (self.comb_slots * (self.comb_slot_w + self.comb_tooth_w) + self.comb_tooth_w) / 2
        need(comb_hw <= self.stand_x[1] and self.comb_y[1] - self.comb_y[0] >= 5, "the comb does not fit on the wall")
        need(self.bb_w <= self.carrier_w <= 2 * self.stand_base_half_w,
             "check breadboard width against carrier and base")
        need(self.bb_z[0] >= self.ground_z + self.stand_base_t + self.usb_room,
             "no room for the USB plug under the breadboard")
        need(self.guard_gap >= 1.0, "the cover is less than 1 mm from the capsules")
        inner, outer = self.guard_outline()
        need(outer[0][0] <= self.groove_hx, "the guard does not stand on the lips")
        need(self.corner_r <= self.wall and self.corner_r <= self.back_t / 2, "the rails' corners are rounded more than their walls allow")
        need(self.belly_recess >= 1.0 and self.belly_hx >= 10.0, "the belly recess is shallower than 1 mm or narrower than 20 mm")
        need(self.back_t - self.belly_recess >= 2.0, "less than 2 mm of back wall behind the belly recess")
        need(self.groove_fillet <= self.groove_w / 2, "the groove's rounded ends are larger than the groove")
        need(self.lip_tip_r <= self.lip_t / 2, "the lip tips' rounding is larger than the lip")
        need(self.groove_hx - self.groove_fillet + math.sqrt(self.groove_fillet ** 2 - max(0.0, self.groove_fillet - (self.groove_w - self.capsule_rim_t) / 2) ** 2)
             >= self.rim_r + 0.5, "the rounded groove end comes closer than 0.5 mm to a centred rim")
        need(self.guard_slot_w + 0.5 <= self.capsule_body_d_top, "a capsule's top fits through the viewing slot")

        # Rocker.
        need(self.pin_tip <= -self.rim_back - 0.3, "the horns stand in the groove at rest")
        need(self.shelf_front >= self.groove_w, "the shelf does not reach under the whole rim")
        need(self.horn_rim_clearance() >= 1.0, "the horns pass closer than 1 mm to a rim on their way in")
        need(self.horn_x[1] <= self.rim_r - 0.5, "the horns reach less than 0.5 mm under the rim's outer edge")
        need(self.horn_x[1] + 1 <= self.arm_hx, "the horns are not on the arm")
        need(self.horn_x[1] + self.window_play + 0.5 <= self.groove_hx, "the horns' openings cut into the groove's side")
        need(self.shelf_hw + 1.5 <= self.slot_hx, "the shelf comes closer than 1.5 mm to the lips")
        need(self.shelf_window_z[1] + 2 <= self.pin_window_z[0], "the shelf and horn openings run together")
        need(self.horn_front_swung >= self.groove_w / 2 + 0.3, "the horns do not reach past the middle of the groove")
        edge = self.swung(self.shelf_front, self.shelf_rise, self.swing_deg)[0]
        need(edge <= -0.3, "the shelf does not clear the groove")
        top = self.swung(self.arm_y[1], self.arm_z1, self.swing_deg)[0]
        need(top <= -self.back_t - 0.8, "the arm comes closer than 0.8 mm to the back wall")

        # Servo and load cell.
        need(max(self.rails_hx, -self.journal_x[0], self.pivot_block_x[1]) <= self.stand_base_half_w,
             "rails or bearings extend beyond the module footprint")
        need(0 < self.servo_tab_from_bottom <= self.servo_case_h - self.servo_tab_t,
             "check tab contact depth from the flat bottom of the servo")
        need(self.servo_body_y[1] <= -self.back_t - 1, "the servo is closer than 1 mm to the back wall")
        wx, wz = self.servo_window_x, self.servo_window_z
        need(self.horn_x[0] >= wx[1] + 0.2, "the horns stand over the opening for the servo")
        need(self.arm_z1 + self.arm_rib_up - wz[1] - 0.8 >= 4, "less than 4 mm of crossbar over the posts")
        need(wz[0] >= self.shelf_top(max(map(abs, self.servo_post_x))) + 0.5,
             "lower post too close to the shelf")
        need(wz[0] - self.servo_cable_drop + self.shelf_t >= 5.0, "less than 5 mm of plate under the notch for the servo's cable")
        need(-self.arm_hx <= self.hub_x[1] - 1.5, "the hub does not reach the plate")
        engage = self.pivot_screw_l - self.pivot_block_t - self.pivot_gap
        need(4.0 <= engage <= self.pivot_pilot_depth - 0.3, "the pivot screw goes less than 4 mm into the boss, or bottoms in it")
        need(self.pivot_boss_x[1] - self.pivot_pilot_depth >= self.pivot_boss_x[0] + 0.5, "the pivot screw's hole comes through the boss")
        need(self.pivot_boss_r <= -self.back_t - self.pivot_y - 1.0, "the pivot boss comes closer than 1 mm to the back wall")
        need(self.pivot_block_hz - self.pivot_hole_d / 2 >= 3.0 and self.pivot_block_hz - self.journal_r - self.journal_fit >= 2.0,
             "the bearing block or the saddle is too thin round its bearing")
        need(self.journal_r < self.hub_r, "the stub is as thick as the hub")
        need(self.servo_post_x[1] <= wx[1] - 1.0, "the posts are wider than the opening for the servo")
        need(self.servo_post_x[1] <= self.servo_body_x[1] - self.servo_cable_w - 1,
             "rear clamp crowds the servo cable")
        need(self.servo_clamp_w <= self.servo_post_l and
             min(b - a for a, b in self.servo_post_zs) >= self.servo_insert_d + 3,
             "not enough material around the servo inserts")
        need(self.servo_clamp_hole_d < self.servo_insert_bore < self.servo_insert_d,
             "check the heat-set pilot against the insert diameter")
        x = self.servo_clamp_screws[0][0]
        need(x - self.servo_insert_d / 2 - (self.servo_post_x[0] + self.servo_side_pilot_l) >= 1,
             "M2 slot too close to the M3 insert")
        need(self.servo_hook_x[0] - wx[0] >= 0.5, "the strap's hooks come closer than 0.5 mm to the rocker's plate")
        need(self.servo_hook_l <= self.servo_body_w, "the strap's hooks reach past the front of the tabs")
        reach = self.servo_clamp_screw_l - self.servo_clamp_t
        need(self.servo_insert_l + self.servo_clamp_nip <= reach and
             self.servo_body_y[0] + reach + 2 <= -self.back_t,
             "rear screws must engage the inserts without bottoming out")
        need(self.hub_r - self.sarm_hub_d / 2 - self.sarm_play >= 2.0, "the hub's wall round the arm's sleeve is thinner than 2 mm")
        bx = self.sarm_blade_x
        need(self.hub_x[1] - bx[1] - self.sarm_play >= 1.2, "less than 1.2 mm of hub inside the arm's blade")
        need(self.sarm_screw_head_d / 2 <= self.journal_r - 1.2, "the stub's wall round the arm's screw is thinner than 1.2 mm")
        need(self.sarm_block_y[1] <= -self.back_t - 2.0, "the block for the servo's arm comes closer than 2 mm to the back wall")
        need(self.sarm_pin_x[1] <= self.servo_body_x[0] - 1.0, "the screw behind the servo's arm reaches the servo's case")
        need(self.pivot_z - self.sarm_pin_r + 2.5 <= self.pivot_z - self.pivot_block_hz - 1.0, "the head of the screw behind the servo's arm meets the saddle")
        need(self.sarm_pin_r - 3.0 >= self.servo_boss_d / 2 + self.servo_boss_gap, "the screw behind the servo's arm is beside the gear boss")
        need(self.hub_r <= -self.back_t - self.pivot_y - 1.0, "the hub comes closer than 1 mm to the back wall")
        need(self.servo_tab_hole_spacing / 2 + self.servo_tab_slot + 0.9 + 1.0
             <= self.servo_tab_span / 2 + self.servo_flange_margin, "the slots for the servo screws run off the posts")
        need(self.diamond_rib >= 2 * self.nozzle_d, "a lattice rib is thinner than two nozzle widths")
        need(self.diamond_d / math.sqrt(2) < self.capsule_body_d_top, "a capsule's top fits through a diamond hole")
        need(max(self.arm_z1, self.flange_z[1]) + 5 <= self.track_bottom, "rail key too low")
        need(self.track_width > self.track_neck + 2 * self.fit and
             self.carrier_front - self.track_lip - self.track_depth - self.fit >= self.comb_y[1],
             "check rail key capture and comb clearance")
        need(self.lc_bottom_z - self.stand_arm_t >= self.ground_z + self.screw_head_h + 1,
             "fixed screw heads must clear the table")
        need(self.drop_room >= self.capsule_rim_d + 10, "a dispensed capsule does not fit under the rails")
        need(self.stand_relief >= 5 and self.lc_pad_l * 2 < self.lc_l, "keep the flexure clear")
        need(self.screw_head_d + 1 <= self.stand_access <= self.lc_hole_2 - self.lc_hole_1 - 2 * self.nozzle_d,
             "check screw head clearance and the web between the driver bores")
        need(self.driver_l >= self.lc_bottom_z - self.stand_arm_t - self.ground_z,
             "driver shaft too short for the plate")
        need(self.screw_engage + 0.5 <= self.lc_h, "the screws come through the top or bottom of the load cell")
        need(self.screw_slot_depth + 1.0 <= self.screw_head_h, "less than 1 mm of head under the slot")
        need(self.screw_major_d < self.lc_screw_clear_d - 0.4, "the screws are tight in their clearance holes")
        return problems


P = Params()
SCENARIOS = {P.name: P}
