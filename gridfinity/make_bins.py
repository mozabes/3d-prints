#!/usr/bin/env python3
"""Lightweight Gridfinity bins (hollow feet, stacking lip, no magnets) built with Sculta.

  ./make_bins.py                 # the default set, 3 units tall
  ./make_bins.py 2x3x3 1x1x6     # any WIDTHxDEPTHxHEIGHT (height in 7 mm units, 2 or more)
"""
import math, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCULTA = os.environ.get("SCULTA", str(Path.home() / "Work/sculta/target/release/sculta"))
PITCH, T, FLOOR = 42.0, 0.95, 1.0   # grid pitch, wall, bottom of each foot
DEFAULT = ["1x1x3", "1x2x3", "1x3x3", "1x4x3", "2x2x3", "2x3x3"]

def rrect(hx, hy, r, cx=0.0, cy=0.0, n=8):
    """Rounded rectangle, counter-clockwise."""
    pts = []
    for i, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for k in range(n + 1):
            a = math.radians(90 * i + 90 * k / n)
            pts.append((cx + sx * (hx - r) + r * math.cos(a), cy + sy * (hy - r) + r * math.sin(a)))
    return "[" + ",".join(f"({x:.4f},{y:.4f})" for x, y in pts) + "]"

def loft(rings):
    return "loft([" + ",".join(f"({z:.4f},{p})" for z, p in rings) + "])"

def script(w, d, u):
    hx, hy, top = (w * PITCH - 0.5) / 2, (d * PITCH - 0.5) / 2, u * 7.0
    cells = [((i - (w - 1) / 2) * PITCH, (j - (d - 1) / 2) * PITCH) for i in range(w) for j in range(d)]
    out = ['units("mm")']
    # outside: (z, inset from the outline, corner radius)
    body = [(4.75, 0, 3.75), (top + 4.0, 0, 3.75)]
    out.append("bin = " + loft([(z, rrect(hx - i, hy - i, r)) for z, i, r in body]))
    foot = [(0, 17.8, 0.8), (0.8, 18.6, 1.6), (2.6, 18.6, 1.6), (4.75, 20.75, 3.75)]
    for cx, cy in cells:
        out.append("bin = bin | add(" + loft([(z, rrect(h, h, r, cx, cy)) for z, h, r in foot]) + ")")
    # inside: one hollow per foot, then the main cavity and the stacking lip
    hollow = [(FLOOR, 17.65, 0.65), (2.99, 17.65, 0.65), (5.14, 19.8, 2.8), (6.4, 19.8, 2.8)]
    for cx, cy in cells:
        out.append("bin = bin | cut(" + loft([(z, rrect(h, h, r, cx, cy)) for z, h, r in hollow]) + ")")
    lip = [(5.95, T), (top - 1.65, T), (top, 2.6), (top + 0.7, 1.9), (top + 2.5, 1.9),
           (top + 4.0, 0.4), (top + 5.0, 0.4)]
    out.append("bin = bin | cut(" + loft([(z, rrect(hx - i, hy - i, max(3.75 - i, 0.6))) for z, i in lip]) + ")")
    return "\n".join(out) + "\n"

(HERE / "sculta").mkdir(exist_ok=True)
(HERE / "stl").mkdir(exist_ok=True)
for name in sys.argv[1:] or DEFAULT:
    w, d, u = map(int, name.split("x"))
    if u < 2:
        sys.exit(f"{name}: height must be at least 2 units")
    src = HERE / "sculta" / f"bin_{name}.sculta"
    src.write_text(script(w, d, u))
    res = subprocess.run([SCULTA, "eval", "--strict", "--out", str(HERE / "stl" / f"bin_{name}.stl"), str(src)],
                         capture_output=True, text=True)
    lines = (res.stdout + res.stderr).strip().splitlines()
    print(name, "exit", res.returncode, next((l for l in lines if l.startswith("- bin")), "\n".join(lines[-6:])))
