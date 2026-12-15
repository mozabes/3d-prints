#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["shapely>=2"]
# ///
"""Magnetic bookstops with engraved faces for paint-pen fill, built with Sculta.

Books lean on the flat face at x = 0. Each design is a side profile in (x, z),
the face you see from the front of the shelf, extruded across the shelf depth
(y). Both side faces carry the same engraving, so one model works at either end
of a row: turn it around. Two 30 mm disc magnets sit in pockets open on the
bottom on the base diagonal, touching the steel directly.

Renders show black PLA with the grooves in suggested paint colours.

  ./make.py                # every design
  ./make.py moons waves    # some of them
"""
import math, os, random, subprocess, sys
from pathlib import Path

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
SCULTA = os.environ.get("SCULTA", str(Path.home() / "Work/sculta/target/release/sculta"))

W = 100        # across the shelf depth (y)
MAG_D = 30.0   # magnet diameter
MAG_T = 3.0    # magnet thickness (measured)
FIT = 0.5      # extra diameter so the magnet presses in (glue it)
MAG_WALL = 4.0 # plastic between a pocket and the outside
# Magnets sit on the base diagonal: one near the book face at the front, one at
# the back far corner, so the hold is spread in both directions.
GW = 1.6       # groove width: a fine paint pen fills it in one pass
GD = 1.0       # groove depth
EDGE = 4.0     # no engraving closer than this to an edge

# paint-pen colours for the previews
GOLD, CREAM, CORAL, ORANGE = (0.93, 0.72, 0.25), (0.95, 0.92, 0.84), (0.95, 0.42, 0.35), (0.98, 0.6, 0.2)
TEAL, BLUE, SKY, PINK = (0.2, 0.72, 0.7), (0.25, 0.45, 0.9), (0.55, 0.8, 0.98), (0.95, 0.55, 0.75)
SILVER = (0.78, 0.8, 0.84)


def arc(cx, cz, r, a0, a1, n=64):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def line(pts, w=GW):
    return LineString(pts).buffer(w / 2, cap_style="round", join_style="round", quad_segs=6)


def rounded(poly, r):
    return poly.buffer(r, quad_segs=8).buffer(-2 * r, quad_segs=8).buffer(r, quad_segs=8)


# Each design returns (outline, [(engraving, colour), ...]).

def rainbow():
    """Arch with five concentric bands over a quarter sun."""
    outline = box(0, 0, 80, 70).union(Point(0, 70).buffer(80, quad_segs=32).intersection(box(0, 70, 80, 150)))
    out = []
    for r, c in zip([66, 57, 48, 39, 30], [CORAL, ORANGE, GOLD, TEAL, BLUE]):
        out.append((line([(r, 0), (r, 70)] + arc(0, 70, r, 0, 90), w=3.6), c))
    out.append((Point(0, 70).buffer(18, quad_segs=24).union(box(0, 0, 18, 70)), GOLD))
    return outline, out


def strata():
    """Mountain ridge with the skyline repeated down the face."""
    top = [(0, 116), (15, 136), (29, 98), (40, 110), (61, 58), (71, 66), (86, 42)]
    outline = Polygon(top + [(86, 0), (0, 0)])
    cols = [CREAM, CREAM, SKY, SKY, TEAL, TEAL, BLUE, BLUE]
    out = [(line([(x, z - 8 - 12 * k) for x, z in top]), c) for k, c in enumerate(cols)]
    return outline, out


def albers():
    """Two stacked Homage-to-the-Square studies, the squares sitting low."""
    outline = rounded(box(0, 0, 64, 142), 3)
    out = []
    for z0, cols in [(6, [BLUE, TEAL, SKY, CREAM]), (74, [CORAL, ORANGE, GOLD, CREAM])]:
        s, u = 56.0, 56.0 / 10
        x0, zb = 4.0, z0
        for k, c in enumerate(cols):
            side = s - 2 * u * k
            x = x0 + u * k
            z = zb + 0.5 * u * k
            sq = box(x, z, x + side, z + side)
            out.append((sq.exterior.buffer(GW / 2, join_style="mitre"), c))
    return outline, out


def truchet():
    """Seeded Truchet arcs: every connected curve gets its own colour."""
    cell, cols, rows = 16, 4, 9
    outline = rounded(box(0, 0, cols * cell + 8, rows * cell + 8), 4)
    rng = random.Random(7)
    lines = []
    for i in range(cols):
        for j in range(rows):
            x, z = 4 + i * cell, 4 + j * cell
            corners = [(x, z, 0), (x + cell, z + cell, 180)] if rng.random() < 0.5 \
                else [(x + cell, z, 90), (x, z + cell, 270)]
            lines += [line(arc(cx, cz, cell / 2, a, a + 90, 24)) for cx, cz, a in corners]
    merged = unary_union(lines)
    parts = list(merged.geoms) if isinstance(merged, MultiPolygon) else [merged]
    pal = [GOLD, CORAL, TEAL, SKY, PINK, CREAM]
    return outline, [(p, pal[k % len(pal)]) for k, p in enumerate(sorted(parts, key=lambda p: -p.area))]


def deco():
    """Art deco setback tower: pinstripes, a band under each setback, a sun on top."""
    tiers = [(86, 36), (66, 74), (48, 108), (32, 142)]   # (width, top)
    outline = unary_union([box(0, 0, w, t) for w, t in tiers])
    out = []
    prev = 0
    for w, t in tiers:
        out.append((line([(6, t - 6), (w - 6, t - 6)]), GOLD))
        for x in range(10, int(w) - 7, 6):
            out.append((line([(x, prev + 6), (x, t - 12)]), GOLD))
        prev = t
    out.append((Point(16, 125).buffer(5, quad_segs=16), GOLD))
    return outline, out


def waves():
    """Wavy top over stacked sine lines, deep blue at the bottom to foam at the top."""
    lam, amp = 36.0, 3.2
    def wave(z, ph, a=amp, x0=0, x1=72, n=120):
        return [(x0 + (x1 - x0) * i / n, z + a * math.sin(2 * math.pi * (x0 + (x1 - x0) * i / n) / lam + ph))
                for i in range(n + 1)]
    outline = Polygon([(0, 0), (72, 0)] + wave(136, 0.0, 5, 72, 0))
    cols = [BLUE] * 5 + [TEAL] * 5 + [SKY] * 3 + [CREAM] * 2
    out = [(line(wave(9 + 8.4 * k, 0.55 * k)), c) for k, c in enumerate(cols)]
    return outline, out


def moons():
    """Tombstone slab with the phases of the moon, new at the bottom, full at the top."""
    outline = box(0, 0, 56, 122).union(Point(28, 122).buffer(28, quad_segs=32))
    out = []
    r = 10.5
    for k, f in enumerate([0, 0.25, 0.5, 0.75, 1.0]):
        cx, cz = 28, 19 + 26.5 * k
        disk = Point(cx, cz).buffer(r, quad_segs=24)
        out.append((disk.exterior.buffer(GW / 2), SILVER))
        if f == 1.0:
            lit = disk
        elif f > 0:
            half = disk.intersection(box(cx, cz - r, cx + r, cz + r))
            term = affinity.scale(disk, abs(math.cos(math.pi * f)) or 1e-3, 1)
            lit = half.union(term) if f > 0.5 else half.difference(term)
        else:
            continue
        out.append((lit, CREAM))
    return outline, out


DESIGNS = {f.__name__: f for f in [rainbow, strata, albers, truchet, deco, waves, moons]}


def polys(g):
    g = g.simplify(0.02)
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if isinstance(p, Polygon) and p.area > 0.5:
            yield orient(p, 1.0)


def pts(ring):
    c = list(ring.coords)[:-1]
    return "[" + ",".join(f"({x:.3f},{z:.3f})" for x, z in c) + "]"


def extrude(p, z0, z1):
    holes = f", holes=[{','.join(pts(h) for h in p.interiors)}]" if p.interiors else ""
    return f"extrude2d({pts(p.exterior)}, {z0}, {z1}{holes})"


def script(name):
    outline, engravings = DESIGNS[name]()
    outline = orient(outline.simplify(0.02), 1.0)
    keep = outline.buffer(-EDGE, join_style="mitre")
    lines = ['units("mm")', f"# Bookstop: {name}. Generated by make.py; edit there."]
    colours = {}
    for g, c in engravings:
        colours.setdefault(c, []).append(g.intersection(keep))
    cutters = []
    for k, (c, gs) in enumerate(colours.items()):
        for p in polys(unary_union(gs)):
            for z0, z1 in [(W / 2 - GD, W / 2 + 1), (-W / 2 - 1, -W / 2 + GD)]:
                cutters.append(f'  {extrude(p, z0, z1)} | rot(90, 0, 0) | mat("paint{k}", color={c}),')
    r = (MAG_D + FIT) / 2
    x0, _, x1, _ = outline.intersection(box(-1, -1, 999, 0.5)).bounds
    mx0, mx1, my = x0 + r + MAG_WALL, x1 - r - MAG_WALL, W / 2 - r - MAG_WALL
    lines += [
        f"bookstop = {extrude(outline, -W / 2, W / 2)} | rot(90, 0, 0)",
        '  | mat("pla", color=(0.07, 0.07, 0.08), roughness=0.6)',
        f"  | cut(cyl({r}, {2 * MAG_T + 0.2}, segs=128), at=[({mx0:.2f}, {-my:.2f}, 0), ({mx1:.2f}, {my:.2f}, 0)])",
        "  | cut([", *cutters, "  ])",
        f"section(bookstop, {MAG_T / 2})",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    for d in ("sculta", "stl", "png"):
        (HERE / d).mkdir(exist_ok=True)
    for name in sys.argv[1:] or DESIGNS:
        src = HERE / "sculta" / f"{name}.sculta"
        src.write_text(script(name))
        res = subprocess.run([SCULTA, "eval", "--strict", "--out", str(HERE / "stl" / f"{name}.stl"),
                              "--render", str(HERE / "png" / f"{name}.png"), "--view", "front", "--size", "700", str(src)],
                             capture_output=True, text=True)
        out = (res.stdout + res.stderr).strip().splitlines()
        print(name, "exit", res.returncode, *[l.strip()[:150] for l in out if "WT=" in l or "loops=" in l] or out[-8:])
