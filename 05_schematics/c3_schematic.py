"""Physical ESP32-C3 capsule module."""

from pathlib import Path

import schemdraw
import schemdraw.elements as elm

OUT = Path(__file__)

# Load cell wire colours (the usual ones; check the cell's datasheet)
CELL_WIRES = [("E+", "red"), ("E-", "black"), ("A-", "white"), ("A+", "green")]
UNUSED = ["B-", "B+"]  # HX711 channel B, not connected
ROWS = 15  # pin rows on the tall sides of the C3 block

with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=13, unit=3, bgcolor="white")  # opaque, so it reads in dark mode

    # ---- ESP32-C3 ----
    c3_pins = [
        elm.IcPin(name="3V3", side="top"),
        elm.IcPin(name="GND", side="bottom", slot="1/1"),
        elm.IcPin(name="GPIO6", side="right", slot=f"{ROWS}/{ROWS}"),
        elm.IcPin(name="GPIO5", side="right", slot=f"{ROWS - 1}/{ROWS}"),
        elm.IcPin(name="GPIO3", side="right", slot=f"5/{ROWS}"),
        elm.IcPin(name="GPIO10", side="right", slot=f"1/{ROWS}"),
    ]
    c3 = elm.Ic(pins=c3_pins, size=(6.5, ROWS + 1), pinspacing=1).label("ESP32-C3", "center", fontsize=16)

    elm.Vdd().at(c3["3V3"]).label("3V3")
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

    # ---- IR break-beam: two unmodified HW-201 boards facing each other across the rail ----
    # B receives (its own IR LED covered); A only lights its IR LED, output unused.
    # Beam clear: B sees A, OUT low. Capsule in the beam: OUT high.
    elm.Line().right().at(c3["GPIO3"]).length(4)
    ir_rx_pins = [
        elm.IcPin(name="OUT", side="left", slot="1/1"),
        elm.IcPin(name="VCC", side="right", slot="2/2"),
        elm.IcPin(name="GND", side="right", slot="1/2"),
    ]
    ir_rx = (
        elm.Ic(pins=ir_rx_pins, size=(4.5, 2.4), pinspacing=1.2)
        .anchor("OUT")
        .label("HW-201 B\nreceiver", "center", fontsize=12)
        .label("own IR LED covered", "top", fontsize=11)
    )
    elm.Line().right().at(ir_rx["VCC"]).length(1.5)
    ir_vcc = elm.Dot()
    elm.Vdd().at(ir_vcc.center).label("3V3")
    elm.Line().right().at(ir_rx["GND"]).length(1.5)
    ir_gnd = elm.Dot()
    elm.Ground().at(ir_gnd.center)
    elm.Line().right().at(ir_vcc.center).length(1.5)
    ir_tx_pins = [
        elm.IcPin(name="VCC", side="left", slot="2/2"),
        elm.IcPin(name="GND", side="left", slot="1/2"),
        elm.IcPin(name="OUT", side="right", slot="1/1"),
    ]
    ir_tx = (
        elm.Ic(pins=ir_tx_pins, size=(4.5, 2.4), pinspacing=1.2)
        .anchor("VCC")
        .label("HW-201 A\nemitter", "center", fontsize=12)
        .label("faces B across the rail", "top", fontsize=11)
    )
    elm.Line().right().at(ir_gnd.center).to(ir_tx["GND"])
    elm.Line().right().at(ir_tx["OUT"]).length(1)
    elm.NoConnect()

    # ---- Servo, with a bulk capacitor across its supply ----
    elm.Line().right().at(c3["GPIO10"]).length(4)
    servo_pins = [
        elm.IcPin(name="SIG", side="left", slot="1/1"),
        elm.IcPin(name="V+", side="right", slot="2/2"),
        elm.IcPin(name="GND", side="right", slot="1/2"),
    ]
    servo = elm.Ic(pins=servo_pins, size=(4.5, 2.4), pinspacing=1.2).anchor("SIG").label("MG90S", "center")
    elm.Line().right().at(servo["V+"]).length(1.5)
    supply = elm.Dot()
    elm.Vdd().at(supply.center).label("External 5 V")
    elm.Line().right().at(supply.center).length(2)
    elm.Capacitor2(polar=True).down().length(1.2).label("C1\n470 µF", loc="bottom")
    cap_low = d.here
    elm.Line().left().to(servo["GND"])
    elm.Line().down().at(cap_low).length(0.6)
    elm.Ground()

    d.save(str(OUT.with_suffix(".svg")), transparent=False)
    d.save(str(OUT.with_suffix(".png")), transparent=False, dpi=200)
