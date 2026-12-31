"""HIL bench: one Pico 2 emulates the peripherals of two modules, the S3 inputs and its panel."""

from pathlib import Path

import schemdraw
import schemdraw.elements as elm

# Pico 2 pin name, header pin, board pin, signal, True when the Pico drives it.
# Names carry extra spaces where one board needs several distinct GND pins.
espresso = [
    ("GP2", 4, "GPIO6", "HX711 DT", True),
    ("GP3", 5, "GPIO5", "HX711 SCK", False),
    ("GP4", 6, "GPIO10", "Servo PWM", False),
    ("GP5", 7, "GPIO3", "IR blocked", True),
    ("GND", 8, "GND", "Common ground", None),
]
decaf = [
    ("GP18", 24, "GPIO6", "HX711 DT", True),
    ("GP19", 25, "GPIO5", "HX711 SCK", False),
    ("GP20", 26, "GPIO10", "Servo PWM", False),
    ("GP21", 27, "GPIO3", "IR blocked", True),
    ("  GND", 28, "GND", "Common ground", None),
]
main = [
    ("GP6", 9, "GPIO13", "Encoder A", True),
    ("GP7", 10, "GPIO14", "Encoder B", True),
    ("GP8", 11, "GPIO15", "OK", True),
    ("GP9", 12, "GPIO16", "Cancel", True),
    ("GP10", 14, "GPIO11", "LCD MOSI", False),
    ("GP11", 15, "GPIO9", "LCD D/C", False),
    ("GP12", 16, "GPIO12", "LCD SCLK", False),
    ("GP13", 17, "GPIO10", "LCD CS", False),
    ("GND ", 18, "GND", "Common ground", None),
]
GAP = 2  # free rows between the two modules
rows = len(espresso) + GAP + len(decaf)


def pins(names, side, total, numbers=None, first=0):
    return [
        elm.IcPin(name=name, pin=str(numbers[i]) if numbers else None, side=side,
                  slot=f"{total - first - i}/{total}")
        for i, name in enumerate(names)
    ]


def pico_pins(signals, side, first=0):
    return pins([s[0] for s in signals], side, rows, [s[1] for s in signals], first)


def board(signals, side):
    count = len(signals)
    return elm.Ic(pins=pins([s[2] for s in signals], side, count), size=(6, 2 * count), pinspacing=2)


with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=13, bgcolor="white")
    pico = elm.Ic(
        pins=pico_pins(main, "left") + pico_pins(espresso, "right")
        + pico_pins(decaf, "right", len(espresso) + GAP),
        size=(6, 2 * rows), pinspacing=2,
    ).anchor("GP6").at((0, 0))
    pico.label("Pico 2\nGPIO bridge", "center")
    s3 = board(main, "right")
    s3.anchor(main[0][2]).at((-8, 0))
    s3.label("ESP32-S3\nMain controller", "center", ofst=(-1.2, 0))
    modules = []
    for signals, name in [(espresso, "espresso"), (decaf, "decaf")]:
        c3 = board(signals, "left")
        c3.anchor(signals[0][2]).at((pico[signals[0][0]].x + 8, pico[signals[0][0]].y))
        c3.label(f"ESP32-C3\nModule\n{name}", "center", ofst=(0.6, 0))
        modules.append(c3)

    for chip, signals, to_board in [(s3, main, 180), (modules[0], espresso, 0), (modules[1], decaf, 0)]:
        for gp, _, gpio, label, from_pico in signals:
            wire = elm.Line().at(pico[gp]).to(chip[gpio]).label(label)
            if from_pico is not None:
                elm.Arrow().at(wire.center).length(0.4).theta(to_board if from_pico else 180 - to_board)

    top = pico.center.y + rows
    for chip, label in [(s3, "USB: logs"), (pico, "USB: HIL data + display"), (modules[0], "USB: power / logs")]:
        x = chip.center.x
        elm.Line().at((x, top)).up().length(1.5)
        elm.Label().at((x, top + 1.6)).label(label)
    middle = pico.center.x
    elm.Label().at((middle, top + 3)).label("Simulation PC / USB hub")
    below = top - 2 * rows - 1.5
    upper, lower = modules
    x, y = lower.center.x, lower.center.y + len(decaf)
    elm.Line().at((x, y)).up().length(1.5)
    elm.Label().at((x, y + 1.6)).label("USB: power / logs")
    # Each C3 has its own BLE link to the S3; the upper one passes right of the lower.
    side = x + 5
    elm.Line().at((s3.center.x, below)).to((side, below)).linestyle("--").label("BLE to both modules")
    elm.Line().at((s3.center.x, below)).to((s3.center.x, s3.center.y - len(main))).linestyle("--")
    elm.Line().at((x, below)).to((x, below + 1.5)).linestyle("--")
    elm.Line().at((side, below)).to((side, upper.center.y)).linestyle("--")
    elm.Line().at((side, upper.center.y)).to((x + 3, upper.center.y)).linestyle("--")
    elm.Label().at((middle, below - 1.5)).label(
        "3.3 V logic   |   Separate USB supplies   |   Disconnect HX711, both IR boards, servo, encoder, buttons and ILI9488"
    )
    elm.Label().at((middle, below - 2.5)).label(
        "S3 LCD reset (GPIO8) and backlight (GPIO7) stay unconnected   |   Keep the 20 MHz LCD wires short"
    )

    d.save(str(Path(__file__).with_suffix(".svg")), transparent=False)
    d.save(str(Path(__file__).with_suffix(".png")), transparent=False, dpi=200)
