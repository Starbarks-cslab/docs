"""Schematic of the module controller (ESP32-C3) maintenance circuit.

Run:  python maintenance_c3_schematic.py
Writes maintenance_c3_schematic.svg and .png next to this file.
"""

from pathlib import Path

import schemdraw
import schemdraw.elements as elm

OUT = Path(__file__).with_name("maintenance_c3_schematic")

# Load cell wire colours (the usual ones; check the cell's datasheet)
CELL_WIRES = [("E+", "red"), ("E-", "black"), ("A-", "white"), ("A+", "green")]
UNUSED = ["B-", "B+"]  # HX711 channel B, not connected
ROWS = 15  # pin rows on the tall sides of the C3 block

with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=13, unit=3, bgcolor="white")  # opaque, so it reads in dark mode

    # ---- ESP32-C3 ----
    c3_pins = [
        elm.IcPin(name="3V3", side="top", slot="1/2"),
        elm.IcPin(name="5V", side="top", slot="2/2"),
        elm.IcPin(name="GND", side="bottom", slot="1/1"),
        elm.IcPin(name="GPIO0", side="left", slot=f"14/{ROWS}"),
        elm.IcPin(name="GPIO1", side="left", slot=f"3/{ROWS}"),
        elm.IcPin(name="GPIO6", side="right", slot=f"{ROWS}/{ROWS}"),
        elm.IcPin(name="GPIO5", side="right", slot=f"{ROWS - 1}/{ROWS}"),
        elm.IcPin(name="GPIO7", side="right", slot=f"5/{ROWS}"),
        elm.IcPin(name="GPIO10", side="right", slot=f"1/{ROWS}"),
    ]
    c3 = elm.Ic(pins=c3_pins, size=(6.5, ROWS + 1), pinspacing=1).label("ESP32-C3", "center", fontsize=16)

    elm.Vdd().at(c3["3V3"]).label("3V3")
    elm.Vdd().at(c3["5V"]).label("5V")
    elm.Ground().at(c3["GND"])

    # ---- Load cell through the HX711 amplifier (two-wire serial to the C3) ----
    n = len(CELL_WIRES)
    m = n + len(UNUSED)  # terminal rows on the HX711
    elm.Line().right().at(c3["GPIO6"]).length(4)
    hx_pins = [
        elm.IcPin(name="VCC", side="top", slot="1/1"),
        elm.IcPin(name="GND", side="bottom", slot="1/1"),
        elm.IcPin(name="DT", side="left", slot=f"{m}/{m}"),
        elm.IcPin(name="SCK", side="left", slot=f"{m - 1}/{m}"),
    ]
    for row, name in enumerate([name for name, _ in CELL_WIRES] + UNUSED):
        hx_pins.append(elm.IcPin(name=name, side="right", slot=f"{m - row}/{m}"))
    hx = (
        elm.Ic(pins=hx_pins, size=(4.5, m + 1), pinspacing=1)
        .anchor("DT")
        .label("HX711", "center", fontsize=14)
    )
    elm.Line().right().at(c3["GPIO5"]).to(hx["SCK"])
    elm.Vdd().at(hx["VCC"]).label("3V3")
    elm.Ground().at(hx["GND"])

    for name, _ in CELL_WIRES:
        wire = elm.Line().right().at(hx[name]).length(3)
        if name == CELL_WIRES[0][0]:
            first_wire = wire
    for name in UNUSED:
        elm.Line().right().at(hx[name]).length(1)
        elm.NoConnect()
    cell_pins = [
        elm.IcPin(name=name, pin=colour, side="left", slot=f"{n - row}/{n}")
        for row, (name, colour) in enumerate(CELL_WIRES)
    ]
    (
        elm.Ic(pins=cell_pins, size=(4.5, n + 1), pinspacing=1)
        .anchor(CELL_WIRES[0][0])
        .at(first_wire.end)
        .label("Load cell\n10 kg", "center", fontsize=12)
    )

    # ---- IR exit sensor on GPIO7 (output low while a capsule passes) ----
    elm.Line().right().at(c3["GPIO7"]).length(4)
    ir_pins = [
        elm.IcPin(name="OUT", side="left", slot="1/1"),
        elm.IcPin(name="VCC", side="right", slot="2/2"),
        elm.IcPin(name="GND", side="right", slot="1/2"),
    ]
    ir = (
        elm.Ic(pins=ir_pins, size=(4.5, 2.4), pinspacing=1.2)
        .anchor("OUT")
        .label("HW-201\nIR sensor", "center", fontsize=12)
    )
    elm.Line().right().at(ir["VCC"]).length(1.5)
    elm.Vdd().label("3V3")
    elm.Line().right().at(ir["GND"]).length(1.5)
    elm.Ground()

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
