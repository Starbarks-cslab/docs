"""Three-board HIL bench: wired peripheral emulation and wireless control."""

from pathlib import Path

import schemdraw
import schemdraw.elements as elm

signals = [
    ("GP2", "GPIO10", "HX711 DT", True),
    ("GP3", "GPIO9", "HX711 SCK", False),
    ("GP4", "GPIO8", "Servo PWM", False),
    ("GP5", "GPIO7", "IR blocked", True),
    ("GND", "GND", "Common ground", None),
]

with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=13, bgcolor="white")
    pico_pins = []
    c3_pins = []
    for i, (gp, gpio, _, _) in enumerate(signals):
        slot = f"{5 - i}/5"
        pico_pins.append(elm.IcPin(name=gp, pin=str(4 + i), side="right", slot=slot))
        c3_pins.append(elm.IcPin(name=gpio, side="left", slot=slot))

    pico = elm.Ic(pins=pico_pins, size=(6, 10), pinspacing=2).anchor("GP2").at((0, 0))
    pico.label("Pico 2\nGPIO bridge", "center")
    c3 = elm.Ic(pins=c3_pins, size=(6, 10), pinspacing=2).anchor(signals[0][1]).at((8, 0))
    c3.label("ESP32-C3\nModule", "center")
    s3 = elm.Ic(size=(6, 10)).anchor("center").at((23, -4))
    s3.label("ESP32-S3\nMain controller", "center")
    elm.Line(arrow="<->").at((14.5, -4)).to((20, -4)).linestyle("--").label("BLE").label(
        "No GPIO cable", loc="bottom"
    )
    for board, label in [(pico, "USB: HIL data"), (c3, "USB: power / logs"),
                         (s3, "USB: mock input")]:
        x = board.center.x
        elm.Line().at((x, 1)).up().length(1.5)
        elm.Label().at((x, 2.6)).label(label)
    elm.Label().at((11, 4)).label("Simulation PC / USB hub    |    S3: COM9 controls + COM10 display")
    for gp, gpio, label, from_pico in signals:
        wire = elm.Line().at(pico[gp]).to(c3[gpio]).label(label)
        if from_pico is not None:
            elm.Arrow().at(wire.center).length(0.4).theta(0 if from_pico else 180)
    elm.Label().at((11, -10)).label("3.3 V logic   |   Separate USB supplies   |   Disconnect HX711, IR and servo")

    d.save(str(Path(__file__).with_suffix(".svg")), transparent=False)
    d.save(str(Path(__file__).with_suffix(".png")), transparent=False, dpi=200)
