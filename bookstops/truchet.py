#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["shapely>=2"]
# ///
"""Truchet bookstops engraved on every face, built from 16 mm cubes.

The body is a height map of CELL-sized columns, so every face is a whole
number of tiles. Truchet arcs meet tile edges at their midpoints, so the loops
run unbroken over every edge, convex or concave, all the way round. The book
face (x = 0) and the bottom stay plain. Two 30 mm magnets sit on the base
diagonal. Previews colour each closed loop separately.

  ./truchet.py                  # every shape
  ./truchet.py ziggurat         # one
  SEED=3 ./truchet.py ramp      # another tile layout
"""
import math, os, random, subprocess, sys
from pathlib import Path

from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
SCULTA = os.environ.get("SCULTA", str(Path.home() / "Work/sculta/target/release/sculta"))
SEED = int(os.environ.get("SEED", "7"))

CELL = 16.0    # tile and cube size
GW = 1.6       # groove width
GD = 1.0       # groove depth
REACH = 0.7    # grooves run this far past a face edge, so neighbours join cleanly
MAG_D, MAG_T, FIT, MAG_WALL = 30.0, 3.0, 0.5, 4.0

# Height maps in cells: one row per column of cubes moving away from the book
# face (x), one value per cube across the shelf depth (y). The first row is the
# book face, so keep it full height.
SHAPES = {
    "ziggurat": [
        [9, 9, 9, 9, 9, 9],
        [6, 7, 8, 8, 7, 6],
        [4, 5, 6, 6, 5, 4],
        [2, 3, 4, 4, 3, 2],
        [1, 2, 2, 2, 2, 1],
    ],
    "ramp": [
        [9, 9, 9, 9, 9, 9],
        [8, 8, 7, 7, 6, 6],
        [7, 6, 6, 5, 4, 4],
        [6, 5, 4, 3, 2, 2],
        [5, 4, 3, 2, 1, 1],
    ],
    "skyline": [
        [9, 9, 9, 9, 9, 9],
        [7, 8, 8, 6, 6, 7],
        [5, 5, 7, 6, 4, 4],
        [3, 4, 4, 2, 2, 3],
        [2, 2, 1, 1, 1, 2],
    ],
}

PALETTE = [(0.93, 0.72, 0.25), (0.95, 0.42, 0.35), (0.2, 0.72, 0.7), (0.55, 0.8, 0.98),
           (0.95, 0.55, 0.75), (0.95, 0.92, 0.84), (0.98, 0.6, 0.2), (0.45, 0.85, 0.45)]


def check(h):
    """Reject height maps where two columns touch only along an edge (non-manifold)."""
    for i in range(len(h) - 1):
        for j in range(len(h[0]) - 1):
            for k in range(1, max(map(max, h)) + 1):
                a, b, c, d = (h[i][j] >= k), (h[i + 1][j + 1] >= k), (h[i + 1][j] >= k), (h[i][j + 1] >= k)
                if a == b and c == d and a != c:
                    sys.exit(f"cells ({i},{j}) and ({i + 1},{j + 1}) meet only on an edge at level {k}")


def faces(h):
    """Exposed tile faces as (axis, sign, plane, u0, v0). Plain: book face, bottom."""
    nx, ny = len(h), len(h[0])
    y0 = -ny * CELL / 2
    H = lambda i, j: h[i][j] if 0 <= i < nx and 0 <= j < ny else 0
    for i in range(nx):
        for j in range(ny):
            x, y = i * CELL, y0 + j * CELL
            for k in range(h[i][j]):
                z = k * CELL
                if k == h[i][j] - 1:
                    yield ("z", 1, z + CELL, x, y)
                if H(i + 1, j) <= k:
                    yield ("x", 1, x + CELL, y, z)
                if i > 0 and H(i - 1, j) <= k:
                    yield ("x", -1, x, y, z)
                if H(i, j + 1) <= k:
                    yield ("y", 1, y + CELL, x, z)
                if H(i, j - 1) <= k:
                    yield ("y", -1, y, x, z)


def to3d(axis, p, u, v):
    return {"x": (p, u, v), "y": (u, p, v), "z": (u, v, p)}[axis]


def arcs(f, rng):
    """The two quarter arcs of one tile, each with the 3D midpoints it joins."""
    axis, sign, p, u0, v0 = f
    r = CELL / 2
    if rng.random() < 0.5:
        corners = [(u0, v0, 0), (u0 + CELL, v0 + CELL, 180)]
    else:
        corners = [(u0 + CELL, v0, 90), (u0, v0 + CELL, 270)]
    for cu, cv, a in corners:
        pts = [(cu + r * math.cos(math.radians(a + 90 * t / 16)), cv + r * math.sin(math.radians(a + 90 * t / 16)))
               for t in range(17)]
        ends = [tuple(round(c, 3) for c in to3d(axis, p, *pts[e])) for e in (0, -1)]
        yield pts, ends


def build(h):
    check(h)
    rng = random.Random(SEED)
    tiles = list(faces(h))
    parent = {}
    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    strokes = []
    for f in tiles:
        for pts, (a, b) in arcs(f, rng):
            parent[find(a)] = find(b)
            strokes.append((f, pts, a))
    loops = {}
    for f, pts, a in strokes:
        loops.setdefault(find(a), []).append((f, pts))
    regions = {}
    for f in tiles:
        regions.setdefault(f[:3], []).append(box(f[3], f[4], f[3] + CELL, f[4] + CELL))
    regions = {k: unary_union(v).buffer(REACH, join_style="mitre") for k, v in regions.items()}
    groups = {}
    for n, (_, members) in enumerate(sorted(loops.items(), key=lambda kv: -len(kv[1]))):
        for f, pts in members:
            groups.setdefault((f[:3], n % len(PALETTE)), []).append(LineString(pts).buffer(GW / 2, quad_segs=6))
    return [(plane, c, unary_union(g).intersection(regions[plane])) for (plane, c), g in groups.items()], len(loops)


def ring(r):
    return "[" + ",".join(f"({x:.3f},{y:.3f})" for x, y in list(r.coords)[:-1]) + "]"


def cutter(plane, poly, colour):
    axis, sign, p = plane
    lo, hi = (p - GD, p + 1) if sign > 0 else (p - 1, p + GD)
    if axis == "y":
        lo, hi = -hi, -lo
    holes = f", holes=[{','.join(ring(i) for i in poly.interiors)}]" if poly.interiors else ""
    rot = {"x": " | rot(90, 0, 0) | rot(0, 0, 90)", "y": " | rot(90, 0, 0)", "z": ""}[axis]
    return f"  extrude2d({ring(poly.exterior)}, {lo:.3f}, {hi:.3f}{holes}){rot} | mat(\"paint{colour}\", color={PALETTE[colour]}),"


def script(name):
    h = SHAPES[name]
    nx, ny = len(h), len(h[0])
    cut, n = build(h)
    lines = ['units("mm")', f"# Truchet bookstop: {name}, seed {SEED}, {n} loops. Generated by truchet.py; edit there.",
             "bookstop = union(["]
    for i in range(nx):
        for j in range(ny):
            hz = h[i][j] * CELL
            lines.append(f"  box({CELL}, {CELL}, {hz}, at=({(i + .5) * CELL}, {(j + .5 - ny / 2) * CELL}, {hz / 2})),")
    r = (MAG_D + FIT) / 2
    mx0, mx1, my = r + MAG_WALL, nx * CELL - r - MAG_WALL, ny * CELL / 2 - r - MAG_WALL
    lines += ["  ])", '  | mat("pla", color=(0.07, 0.07, 0.08), roughness=0.6)',
              f"  | cut(cyl({r}, {2 * MAG_T + 0.2}, segs=128), at=[({mx0:.2f}, {-my:.2f}, 0), ({mx1:.2f}, {my:.2f}, 0)])",
              "  | cut(["]
    for plane, colour, g in cut:
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if isinstance(p, Polygon) and p.area > 0.3:
                lines.append(cutter(plane, orient(p.simplify(0.02), 1.0), colour))
    lines += ["  ])", f"section(bookstop, {MAG_T / 2})", ""]
    return "\n".join(lines)


CAMERA = '{{"eye":[{ex},{ey},{ez}],"target":[40,0,60],"up":[0,0,1],"width":800,"height":800,"ortho_height":230}}'

if __name__ == "__main__":
    for d in ("sculta", "stl", "png"):
        (HERE / d).mkdir(exist_ok=True)
    for name in sys.argv[1:] or SHAPES:
        stem = f"truchet_{name}"
        src = HERE / "sculta" / f"{stem}.sculta"
        src.write_text(script(name))
        res = subprocess.run([SCULTA, "eval", "--strict", "--out", str(HERE / "stl" / f"{stem}.stl"), str(src)],
                             capture_output=True, text=True)
        out = (res.stdout + res.stderr).strip().splitlines()
        print(name, "exit", res.returncode, *[l.strip()[:140] for l in out if "WT=" in l or "loops=" in l] or out[-8:])
        if res.returncode:
            continue
        # front-right-above (the shelf-front side face and the back) and back-left-above (the other side)
        for tag, (ex, ey, ez) in {"a": (340, -300, 300), "b": (360, 300, 260)}.items():
            cam = HERE / "png" / f".cam_{tag}.json"
            cam.write_text(CAMERA.format(ex=ex, ey=ey, ez=ez))
            subprocess.run([SCULTA, "render", "--camera", str(cam), "-o", str(HERE / "png" / f"{stem}_{tag}.png"), str(src)],
                           capture_output=True)
            cam.unlink()
