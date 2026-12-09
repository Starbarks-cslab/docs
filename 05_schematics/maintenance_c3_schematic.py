"""Schematic of the module controller (ESP32-C3) maintenance circuit.

Run:  python maintenance_c3_schematic.py
Writes maintenance_c3_schematic.svg and .png next to this file.
"""

from pathlib import Path

import schemdraw
import schemdraw.elements as elm

OUT = Path(__file__).with_name("maintenance_c3_schematic")

# (segment, C3 pin, display pin), top to bottom
SEGMENTS = [
    ("a", "GPIO3", "7"),
    ("b", "GPIO4", "6"),
    ("c", "GPIO5", "4"),
    ("d", "GPIO6", "2"),
    ("e", "GPIO7", "1"),
    ("f", "GPIO20", "9"),
    ("g", "GPIO21", "10"),
]
ROWS = 10  # pin rows on the tall sides of the C3 block

with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=13, unit=3, bgcolor="white")  # opaque, so it reads in dark mode

    # ---- ESP32-C3 ----
    c3_pins = [
        elm.IcPin(name="3V3", side="top", slot="1/2"),
        elm.IcPin(name="5V", side="top", slot="2/2"),
        elm.IcPin(name="GND", side="bottom", slot="1/1"),
        elm.IcPin(name="GPIO0", side="left", slot=f"9/{ROWS}"),
        elm.IcPin(name="GPIO1", side="left", slot=f"3/{ROWS}"),
        elm.IcPin(name="GPIO10", side="right", slot=f"1/{ROWS}"),
    ]
    for row, (_, gpio, _) in enumerate(SEGMENTS):
        c3_pins.append(elm.IcPin(name=gpio, side="right", slot=f"{ROWS - row}/{ROWS}"))
    c3 = elm.Ic(pins=c3_pins, size=(6.5, ROWS + 1), pinspacing=1).label("ESP32-C3", "center", fontsize=16)

    elm.Vdd().at(c3["3V3"]).label("3V3")
    elm.Vdd().at(c3["5V"]).label("5V")
    elm.Ground().at(c3["GND"])

    # ---- 7-segment display: one 330 ohm resistor per segment ----
    for i, (segment, gpio, _) in enumerate(SEGMENTS):
        r = elm.Resistor().right().at(c3[gpio]).length(4)
        r.label(f"R{i + 1}  330 Ω", loc="top", fontsize=10)
        if i == 0:
            first_resistor = r

    display_pins = [elm.IcPin(name="CA", pin="3, 8", side="top", slot="1/1")]
    for row, (segment, _, pin) in enumerate(SEGMENTS):
        display_pins.append(
            elm.IcPin(name=segment, pin=pin, side="left", slot=f"{len(SEGMENTS) - row}/{len(SEGMENTS)}")
        )
    display = (
        elm.Ic(pins=display_pins, size=(4.5, len(SEGMENTS) + 1), pinspacing=1)
        .anchor("a")
        .at(first_resistor.end)
        .label("HDSP-H101\n\n7-segment display\n(common anode)", "center", fontsize=12)
    )
    elm.Vdd().at(display["CA"]).label("3V3")

    # ---- Servo, with a bulk capacitor across its supply ----
    elm.Line().right().at(c3["GPIO10"]).length(4)
    servo_pins = [
        elm.IcPin(name="SIG", side="left", slot="1/1"),
        elm.IcPin(name="V+", side="right", slot="2/2"),
        elm.IcPin(name="GND", side="right", slot="1/2"),
    ]
    servo = elm.Ic(pins=servo_pins, size=(4.5, 2.4), pinspacing=1.2).anchor("SIG").label("Servo", "center")
    elm.Line().right().at(servo["V+"]).length(1.5)
    supply = elm.Dot()
    elm.Vdd().at(supply.center).label("5V")
    elm.Line().right().at(supply.center).length(2)
    elm.Capacitor2(polar=True).down().length(1.2).label("C1\n470 µF", loc="bottom")
    cap_low = d.here
    elm.Line().left().to(servo["GND"])
    elm.Line().down().at(cap_low).length(0.6)
    elm.Ground()

    # ---- Potentiometer on GPIO0 ----
    elm.Line().left().at(c3["GPIO0"]).length(2)
    pot = elm.Potentiometer().down().anchor("tap").label("RV1\n10 kΩ", loc="top")
    elm.Resistor().up().at(pot.start).length(2.5).label("R8\n3.3 kΩ", loc="top")
    elm.Vdd().label("3V3")
    elm.Line().down().at(pot.end).length(0.5)
    elm.Ground()

    # ---- Test button on GPIO1 (internal pull-up) ----
    elm.Line().left().at(c3["GPIO1"]).length(1)
    elm.Button().left().label("SW1  test", loc="bottom")
    elm.Line().down().length(1)
    elm.Ground()

    d.save(str(OUT.with_suffix(".svg")), transparent=False)
    d.save(str(OUT.with_suffix(".png")), transparent=False, dpi=200)
