"""Static bottom plate compliance screen. Run with FreeCAD's bin/python.exe after build.py."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import FreeCAD as App
import numpy as np

from params import P


BIN = Path(sys.executable).parent
MODULUS = 1000.0  # N/mm2, assumed effective isotropic print modulus


def solve(folder, size, load_y):
    # Resolve the two fixed-end counterbores separately from the rest of the plate.
    (folder / "mesh.geo").write_text(f"""
Merge "stand.brep";
Field[1] = Box;
Field[1].XMin = -12; Field[1].XMax = 12;
Field[1].YMin = {P.lc_y0 - 5}; Field[1].YMax = {P.stand_arm_y1 + 5};
Field[1].ZMin = {P.lc_bottom_z - 15}; Field[1].ZMax = {P.lc_bottom_z + 1};
Field[1].VIn = {size}; Field[1].VOut = {size * 5};
Field[1].Thickness = 12;
Background Field = 1;
Mesh.MeshSizeExtendFromBoundary = 0;
Mesh.MeshSizeFromPoints = 0;
Physical Volume(1) = Volume{{:}};
""")
    subprocess.run([BIN / "gmsh.exe", "mesh.geo", "-3", "-format", "inp", "-o", "mesh.inp",
                    "-v", "2"], cwd=folder, check=True)
    mesh = (folder / "mesh.inp").read_text()
    nodes, elements = mesh.split("*NODE\n")[1].split("*ELEMENT, type=C3D4, ELSET=")
    group = elements.splitlines()[0]
    ids, x, y, z = np.loadtxt(nodes.splitlines(), delimiter=",", comments="**").T
    base = ids[np.isclose(z, P.ground_z)]
    pad = (np.isclose(z, P.lc_bottom_z) & (abs(x) <= P.lc_w / 2)
           & (y >= P.lc_y0) & (y <= P.stand_arm_y1))
    # A unit downward force at the specified load line, including its overturning moment.
    # Minimum-norm nodal loads; same weights project seat tilt to that load line.
    a = np.vstack((np.ones(pad.sum()), x[pad], y[pad] - P.lc_y0))
    target = [1, 0, load_y - P.lc_y0]
    weights = np.linalg.lstsq(a, target, rcond=None)[0]
    if not len(base) or not np.allclose(a @ weights, target):
        raise ValueError("Missing base nodes or insufficient seat nodes for force and moment")
    with (folder / "case.inp").open("w") as out:
        print(mesh, file=out)
        print(f"*MATERIAL,NAME=PRINT\n*ELASTIC\n{MODULUS},0.35", file=out)
        print(f"*SOLID SECTION,ELSET={group},MATERIAL=PRINT", file=out)
        for name, selected in (("BASE", base), ("PAD", ids[pad])):
            print(f"*NSET,NSET={name}", file=out)
            for node in selected:
                print(int(node), file=out)
        print("*BOUNDARY\nBASE,1,3\n*STEP\n*STATIC\n*CLOAD", file=out)
        for node, weight in zip(ids[pad], weights):
            print(f"{int(node)},3,{-weight:.10e}", file=out)
        print("*NODE PRINT,NSET=PAD\nU\n*END STEP", file=out)
    run = subprocess.run([BIN / "ccx.exe", "case"], cwd=folder, stdout=subprocess.PIPE, text=True)
    if run.returncode or "Job finished" not in run.stdout or "*ERROR" in run.stdout:
        raise RuntimeError(run.stdout)
    data = (folder / "case.dat").read_text().strip().splitlines()
    disp = {int(i): float(uz) for i, ux, uy, uz in (row.split() for row in data[-pad.sum():])}
    motion = np.array([disp[int(i)] for i in ids[pad]])
    plane = np.linalg.lstsq(a.T, motion, rcond=None)[0]
    free = [1, 0, np.mean(P.lc_free_holes_y) - P.lc_y0]
    compliance = -1000 * np.array([free, target]) @ plane
    if not np.isfinite(compliance).all() or (compliance <= 0).any():
        raise ValueError("Invalid displacement result")
    print(f"{size:g} mm seat mesh, {len(ids)} nodes: {compliance[0]:.3f} um/N at free mount, "
          f"{compliance[1]:.3f} um/N at y={load_y:.2f} mm")
    return compliance


def main():
    doc = App.openDocument(str(Path(__file__).with_name("dispenser.FCStd").resolve()))
    masses = {n: doc.getObject(n).Shape.Volume * P.print_density / 1000
              for n in ("carrier", "rails", "rocker", "servo_clamp", "lid")}
    masses.update(electronics=P.bb_mass_g, servo=P.servo_mass_g, ir_sensor=P.ir_mass_g,
                  capsules=P.n_capsules * P.capsule_mass_g)
    grams = sum(masses.values())
    moment = 0.0
    for name, mass in masses.items():
        shape = doc.getObject(name).Shape
        moment += mass * sum(s.Volume * s.CenterOfMass.y for s in shape.Solids) / shape.Volume
    load_y = moment / grams
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        doc.stand_base.Shape.exportBrep(str(folder / "stand.brep"))
        for case, y, mass in (("Full assembly", load_y, grams),
                              ("Front-edge sensitivity", P.guard_y1, grams),
                              ("One capsule", doc.capsules.Shape.Solids[0].CenterOfMass.y, P.capsule_mass_g)):
            print(case)
            coarse = solve(folder, 1.5, y)
            fine = solve(folder, 1.0, y)
            change = max(abs(coarse / fine - 1))
            print(f"Maximum mesh change: {change:.1%}")
            if change > 0.1:
                raise ValueError("Mesh change exceeds 10%; refine before using this estimate")
            mount, line = fine * mass * 0.00980665
            print(f"{mass:.1f} g: projected plate motion {mount:.3f} um at free mount, "
                  f"{line:.3f} um at load line")


if __name__ == "__main__":
    main()
