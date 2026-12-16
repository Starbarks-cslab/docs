"""ESP32-S3 display, native USB host and proposed user interface."""

from pathlib import Path

import schemdraw
import schemdraw.elements as elm


def pins(names, side):
    return [
        elm.IcPin(name=name, side=side, slot=f"{len(names) - i}/{len(names)}")
        for i, name in enumerate(names) if name
    ]


with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=13, bgcolor="white")
    left = ["GPIO12", "GPIO11", "GPIO10", "GPIO9", "GPIO8", "GPIO7",
            "", "", "", "", "GPIO19", "GPIO20"]
    right = ["GPIO13", "GPIO14", "", "", "GPIO15", "", "GPIO16",
             "", "", "GPIO17", "", "GPIO18"]
    power = pins(["3V3"], "top") + pins(["GND"], "bottom")
    s3 = elm.Ic(pins=pins(left, "left") + pins(right, "right") + power,
                size=(8, 18), pinspacing=1.5).label("ESP32-S3", "center")
    elm.Vdd().at(s3["3V3"]).label("3V3")
    elm.Ground().at(s3["GND"])

    spi = ["SCK", "SDI", "CS", "DC", "RST", "BL_EN"]
    elm.Line().left().at(s3["GPIO12"]).length(3)
    lcd = elm.Ic(pins=pins(spi, "right") + pins(["VCC"], "top") + pins(["GND"], "bottom"),
                 size=(7, 9), pinspacing=1.5).right().anchor("SCK")
    lcd.label("ILI9488\nSPI LCD\nwith BL driver", "center", fontsize=12)
    for gpio, signal in zip(left[1:6], spi[1:]):
        elm.Line().at(s3[gpio]).to(lcd[signal])
    elm.Vdd().at(lcd["VCC"]).label("3V3")
    elm.Ground().at(lcd["GND"])

    elm.Line().left().at(s3["GPIO19"]).length(3)
    usb = elm.Ic(pins=pins(["D-", "D+"], "right") + pins(["VBUS"], "top") + pins(["GND"], "bottom"),
                 size=(7, 3), pinspacing=1.5).right().anchor("D-")
    usb.label("USB host port\nNFC reader", "center")
    elm.Line().at(s3["GPIO20"]).to(usb["D+"])
    elm.Vdd().at(usb["VBUS"]).label("Current-limited 5 V")
    elm.Ground().at(usb["GND"])

    elm.Line().right().at(s3["GPIO13"]).length(3)
    enc = elm.Ic(pins=pins(["A", "B"], "left") + pins(["COM"], "bottom"),
                 size=(6, 3), pinspacing=1.5).anchor("A").label("Encoder", "center")
    elm.Line().at(s3["GPIO14"]).to(enc["B"])
    elm.Ground().at(enc["COM"])

    for gpio, name in [("GPIO15", "OK"), ("GPIO16", "CANCEL")]:
        elm.Line().right().at(s3[gpio]).length(3)
        elm.Button().right().label(name)
        elm.Ground()
    for gpio, resistor, colour in [("GPIO17", "R1", "Green"), ("GPIO18", "R2", "Red")]:
        elm.Resistor().right().at(s3[gpio]).length(4).label(f"{resistor}  330 ohm")
        elm.LED().right().length(3).label(colour, loc="bottom")
        elm.Ground()

    elm.Label().at(s3["GND"]).label("GPIO13-18 proposed   |   Enable internal pull-ups on GPIO13-16", ofst=2.2, loc="bottom")
    d.save(str(Path(__file__).with_suffix(".svg")), transparent=False)
    d.save(str(Path(__file__).with_suffix(".png")), transparent=False, dpi=200)
