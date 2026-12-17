# Schematics

Circuit diagrams generated from text. The images are committed, so the tools are only needed to change a diagram.

| Hardware | Wiring | Schematic |
|---|---|---|
| Physical capsule module | [C3 wiring](c3_wiring.svg) | [C3 circuit](c3_schematic.svg) |
| Main controller | [S3 wiring](s3_wiring.svg) | [S3 circuit](s3_schematic.svg) |
| Three-board HIL bench | [HIL wiring](hil_wiring.svg) | [HIL schematic](hil_schematic.svg) |

The earlier maintenance C3 design is also retained:
[wiring](maintenance_c3_wiring.svg) and [schematic](maintenance_c3_schematic.svg).
The physical capsule module design above is the current C3 reference.

Use signal names, not connector row numbers. Only the Pico 2 includes physical header numbers.

- **C3:** Power the [C3](c3_pinout.jpeg) by USB. Use a separate regulated 5 V supply rated for servo stall current, with common ground and C1 near the servo. Check the load cell colours and the HW-201 output: the firmware expects high when blocked by default. Match the firmware polarity to the actual sensor.
- **S3:** GPIO12/11/10/9/8/7 follow the firmware display defaults. This design assumes a 3.3 V ILI9488 module with a logic-level backlight enable and sufficient regulator capacity. Never power the backlight directly from GPIO7. GPIO19/20 are native USB D-/D+; use a host port with current-limited VBUS, not a simultaneous USB connection to a PC on that port.
- **Proposed S3 GPIOs:** Encoder A/B on 13/14, OK/Cancel on 15/16 (enable internal pull-ups on all four), green/red LEDs on 17/18. Confirm board availability before assembly. The proposed controls, LEDs and NFC host require firmware support.
- **HIL:** With power off, disconnect the physical HX711, IR sensor and servo. Connect only the four 3.3 V signals and common ground between Pico 2 and C3. The S3 communicates with the C3 over BLE, with no GPIO jumpers. Each grey line represents a complete USB cable to the PC or hub. The S3 cable carries UART controls/logs (COM9) and native USB display data (COM10). Wi-Fi connects to the remote server.

For the HIL pinout, flash the C3 with `idf.py -B build-pico2 -D MODULE_PICO2=1 -p COMxx flash` and use the matching Pico 2 bridge firmware. Flash both with jumpers disconnected before rewiring. GPIO8 and GPIO9 are C3 strapping pins: do not pull them low at reset or press BOOT during operation.

## Regenerate

```
pip install schemdraw matplotlib wireviz
python c3_schematic.py
python s3_schematic.py
python hil_schematic.py
wireviz -f ps c3_wiring.yml s3_wiring.yml hil_wiring.yml
```

WireViz needs [Graphviz](https://graphviz.org/download/) (`dot`) on the PATH. Both tools write PNG and SVG.
