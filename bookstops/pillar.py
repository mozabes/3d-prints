#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["shapely>=2"]
# ///
"""Triangular pillar bookstop, one 30 mm magnet, built with Sculta.

An equilateral prism: one face against the books (x = 0), the back edge
pointing away along the shelf. The magnet sits in a pocket open on the bottom,
centred on the triangle's incircle. Three finishes: plain; truchet, where the
tile divides the face exactly so loops cross the back edge unbroken; and moons,
the phases waxing up one outer face and waning down the other.

  ./pillar.py                 # plain, truchet and moons
  ./pillar.py moons           # one
  SEED=3 ./pillar.py truchet  # another tile layout
"""
import math, os, random, subprocess, sys
from pathlib import Path

from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
SCULTA = os.environ.get("SCULTA", str(Path.home() / "Work/sculta/target/release/sculta"))
SEED = int(os.environ.get("SEED", "7"))

SIDE = 68.0            # triangle side: leaves 4.4 mm round the magnet
ROWS = 9               # tiles up the height
TILE = SIDE / 4        # 17 mm, four across each face
H = TILE * ROWS        # 153 mm
GW, GD, REACH = 1.6, 1.0, 0.7
MAG_D, MAG_T, FIT = 30.0, 3.0, 0.5

PALETTE = [(0.93, 0.72, 0.25), (0.95, 0.42, 0.35), (0.2, 0.72, 0.7), (0.55, 0.8, 0.98),
           (0.95, 0.55, 0.75), (0.95, 0.92, 0.84), (0.98, 0.6, 0.2), (0.45, 0.85, 0.45)]

h = SIDE * math.sqrt(3) / 2
r_in = SIDE / (2 * math.sqrt(3))
TRI = [(0, -SIDE / 2), (h, 0), (0, SIDE / 2)]          # counter-clockwise; last edge is the book face
FACES = [(TRI[0], TRI[1]), (TRI[1], TRI[2])]           # the two outer faces


def fmt(pts):
    return "[" + ",".join(f"({x:.3f},{y:.3f})" for x, y in pts) + "]"


def arc(cu, cv, a0, n=16):
    r = TILE / 2
    return [(cu + r * math.cos(math.radians(a0 + 90 * k / n)), cv + r * math.sin(math.radians(a0 + 90 * k / n)))
            for k in range(n + 1)]


def truchet():
    rng = random.Random(SEED)
    parent = {}
    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    strokes = []
    for f, (P, Q) in enumerate(FACES):
        d = ((Q[0] - P[0]) / SIDE, (Q[1] - P[1]) / SIDE)
        port = lambda u, v: (round(P[0] + d[0] * u, 3), round(P[1] + d[1] * u, 3), round(v, 3))
        for i in range(4):
            for j in range(ROWS):
                u, v = i * TILE, j * TILE
                corners = [(u, v, 0), (u + TILE, v + TILE, 180)] if rng.random() < 0.5 \
                    else [(u + TILE, v, 90), (u, v + TILE, 270)]
                for cu, cv, a in corners:
                    pts = arc(cu, cv, a)
                    ends = port(*pts[0]), port(*pts[-1])
                    parent[find(ends[0])] = find(ends[1])
                    strokes.append((f, pts, ends[0]))
    loops = {}
    for f, pts, e in strokes:
        loops.setdefault(find(e), []).append((f, pts))
    groups = {}
    for n, (_, members) in enumerate(sorted(loops.items(), key=lambda kv: -len(kv[1]))):
        for f, pts in members:
            groups.setdefault((f, n % len(PALETTE)), []).append(LineString(pts).buffer(GW / 2, quad_segs=6))
    face = box(-REACH, -REACH, SIDE + REACH, H + REACH)
    out = []
    for (f, c), g in groups.items():
        u = unary_union(g).intersection(face)
        for p in (u.geoms if isinstance(u, MultiPolygon) else [u]):
            if isinstance(p, Polygon) and p.area > 0.3:
                out.append((f, c, orient(p.simplify(0.02), 1.0)))
    return out, len(loops)


SILVER, CREAM = (0.78, 0.8, 0.84), (0.95, 0.92, 0.84)


def moons():
    """Moon phases: waxing up the first outer face, waning back down the second,
    so the cycle runs up one side, over the back edge and down the other.
    Each moon is an engraved ring with its lit part recessed for paint."""
    from shapely import affinity
    from shapely.geometry import Point
    r, out = 11.0, []
    zs = [H / 2 + (k - 2) * 28 for k in range(5)]
    for f, (phases, lit_right) in enumerate([([0, .25, .5, .75, 1], True), ([0, .25, .5, .75, 1], False)]):
        for z, ph in zip(zs, phases):
            cu = SIDE / 2
            disk = Point(cu, z).buffer(r, quad_segs=24)
            out.append((f, SILVER, disk.exterior.buffer(GW / 2)))
            if ph == 0:
                continue
            half = disk.intersection(box(cu, z - r, cu + r, z + r) if lit_right else box(cu - r, z - r, cu, z + r))
            term = affinity.scale(disk, abs(math.cos(math.pi * ph)) or 1e-3, 1)
            lit = disk if ph == 1 else half.union(term) if ph > 0.5 else half.difference(term)
            out.append((f, CREAM, lit))
    return [(f, c, orient(p.simplify(0.02), 1.0)) for f, c, p in out]


def script(kind):
    r = (MAG_D + FIT) / 2
    lines = ['units("mm")', f"# Pillar bookstop, {kind}{' seed ' + str(SEED) if kind == 'truchet' else ''}. Generated by pillar.py; edit there.",
             f"bookstop = extrude2d({fmt(TRI)}, 0, {H})",
             '  | mat("pla", color=(0.07, 0.07, 0.08), roughness=0.6)',
             f"  | cut(cyl({r}, {2 * MAG_T + 0.2}, segs=128, at=({r_in:.3f}, 0, 0)))"]
    if kind != "plain":
        if kind == "truchet":
            cuts, n = truchet()
            cuts = [(f, PALETTE[c], p) for f, c, p in cuts]
        else:
            cuts = moons()
        cols = {c: k for k, c in enumerate(dict.fromkeys(c for _, c, _ in cuts))}
        lines.append("  | cut([")
        for f, c, p in cuts:
            (px, py), (qx, qy) = FACES[f]
            ang = math.degrees(math.atan2(qy - py, qx - px))
            holes = f", holes=[{','.join(fmt(list(i.coords)[:-1]) for i in p.interiors)}]" if p.interiors else ""
            # local (u, v, w) -> rot(90,0,0) gives x=u, y=-w (outward), z=v; then turn onto the face
            lines.append(f"    extrude2d({fmt(list(p.exterior.coords)[:-1])}, {-1}, {GD}{holes}) | rot(90, 0, 0)"
                         f" | rot(0, 0, {ang:.4f}) | move({px:.3f}, {py:.3f}, 0) | mat(\"paint{cols[c]}\", color={c}),")
        lines.append("  ])")
    lines += [f"section(bookstop, {MAG_T / 2})", ""]
    return "\n".join(lines)


CAMERA = '{{"eye":[{ex},{ey},{ez}],"target":[25,0,76],"up":[0,0,1],"width":700,"height":800,"ortho_height":190}}'

if __name__ == "__main__":
    for d in ("sculta", "stl", "png"):
        (HERE / d).mkdir(exist_ok=True)
    for kind in sys.argv[1:] or ["plain", "truchet", "moons"]:
        stem = f"pillar_{kind}"
        src = HERE / "sculta" / f"{stem}.sculta"
        src.write_text(script(kind))
        res = subprocess.run([SCULTA, "eval", "--strict", "--out", str(HERE / "stl" / f"{stem}.stl"), str(src)],
                             capture_output=True, text=True)
        out = (res.stdout + res.stderr).strip().splitlines()
        print(stem, "exit", res.returncode, *[l.strip()[:140] for l in out if "WT=" in l or "loops=" in l] or out[-8:])
        for tag, (ex, ey, ez) in {"a": (420, -140, 180), "b": (420, 140, 180)}.items():
            cam = HERE / "png" / f".cam_{tag}.json"
            cam.write_text(CAMERA.format(ex=ex, ey=ey, ez=ez))
            subprocess.run([SCULTA, "render", "--camera", str(cam), "-o", str(HERE / "png" / f"{stem}_{tag}.png"), str(src)],
                           capture_output=True)
            cam.unlink()
