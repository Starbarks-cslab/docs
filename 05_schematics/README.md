# Schematics

Circuit diagrams generated from text. The images are committed, so the tools are only needed to change a diagram.

| Source | Tool | Output |
|---|---|---|
| `maintenance_c3_schematic.py` | [Schemdraw](https://schemdraw.readthedocs.io) | `maintenance_c3_schematic.svg`, `.png`: schematic of the module controller maintenance circuit |
| `maintenance_c3_wiring.yml` | [WireViz](https://github.com/wireviz/WireViz) | `maintenance_c3_wiring.svg`, `.png`: the same circuit as a pin-to-pin wiring chart |

## Regenerate

```
pip install schemdraw matplotlib wireviz
python maintenance_c3_schematic.py
wireviz maintenance_c3_wiring.yml
```

WireViz also needs [Graphviz](https://graphviz.org/download/) (`dot`) on the PATH. It writes an `.html` and a `.bom.tsv` file too; they are not kept.
