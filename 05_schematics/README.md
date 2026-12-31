# Schematics

Circuit diagrams generated from text. The images are committed, so the tools are only needed to change a diagram.

| Hardware | Wiring | Schematic |
|---|---|---|
| Physical capsule module | [C3 wiring](c3_wiring.svg) | [C3 circuit](c3_schematic.svg) |
| Main controller | [S3 wiring](s3_wiring.svg) | [S3 circuit](s3_schematic.svg) |
| HIL bench with two modules | [HIL wiring](hil_wiring.svg) | [HIL schematic](hil_schematic.svg) |

The earlier maintenance C3 design is also retained:
[wiring](maintenance_c3_wiring.svg) and [schematic](maintenance_c3_schematic.svg).
The physical capsule module design above is the current C3 reference.

Use signal names, not connector row numbers. Only the Pico 2 includes physical header numbers.

- **C3:** Power the [C3](c3_pinout.jpeg) by USB. Use a separate regulated 5 V supply rated for servo stall current, with common ground and C1 near the servo. Check the load cell colours. The IR exit sensor is a break-beam made of two unmodified HW-201 boards facing each other across the rail: board A only supplies the light (its output stays unconnected) and board B senses it. Cover the IR LED of board B with opaque tape, otherwise its own light reflected by a capsule keeps the beam looking clear. Turn the potentiometer of B down until its output LED is lit with the beam clear and off with a capsule in it. The output is high when blocked, as the firmware expects.
- **S3:** GPIO12/11/10/9/8/7 follow the firmware display defaults. This design assumes a 3.3 V ILI9488 module with a logic-level backlight enable and sufficient regulator capacity. Never power the backlight directly from GPIO7. GPIO19/20 are native USB D-/D+; use a host port with current-limited VBUS, not a simultaneous USB connection to a PC on that port.
- **Proposed S3 GPIOs:** Encoder A/B on 13/14, OK/Cancel on 15/16 (enable internal pull-ups on all four), green/red LEDs on 17/18. Confirm board availability before assembly. The proposed controls, LEDs and NFC host require firmware support.
- **HIL:** With power off, disconnect the physical HX711, both IR sensor boards and servo from each C3, and the encoder, buttons and ILI9488 from the S3. Connect only the four 3.3 V signals and common ground between Pico 2 and C3. One Pico 2 serves two modules: the first C3 on GP2-5 and the second on GP18-21, with the same C3 pins on both. The same Pico 2 replaces the S3 peripherals: GP6-9 pull the encoder and button inputs low, and GP10-13 only listen to the display SPI bus (MOSI, D/C, SCLK, CS) and forward the image to the PC. Leave the S3 display reset (GPIO8) and backlight (GPIO7) unconnected, and keep the 20 MHz display wires short and next to a ground wire. If more modules need another Pico 2, only the first one connects to the S3. The S3 and both C3 boards communicate over BLE. Each grey line represents a complete USB cable to the PC or hub; the S3 cable carries logs only. Wi-Fi connects to the remote server.

For the HIL pinout, all controllers run their normal firmware, the S3 with its ILI9488 display enabled; use the Pico 2 bridge firmware from the `hil` repository. Flash all boards with jumpers disconnected before rewiring. The C3 pins are those of the current module firmware (`pins.h`: HX711 DT on GPIO6, SCK on GPIO5, servo on GPIO10, IR on GPIO3), none of which is a strapping pin.

## Regenerate

```
pip install schemdraw matplotlib wireviz
python c3_schematic.py
python s3_schematic.py
python hil_schematic.py
wireviz -f ps c3_wiring.yml s3_wiring.yml hil_wiring.yml
```

WireViz needs [Graphviz](https://graphviz.org/download/) (`dot`) on the PATH. Both tools write PNG and SVG.
