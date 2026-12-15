#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["shapely>=2"]
# ///
"""Smooth-profile truchet bookstops, built with Sculta.

The side profile (x, z) is a smooth spline with one flat book face (x = 0) and
a flat bottom, extruded across the shelf depth (y). The curved back and top
form one surface that unrolls flat, so a truchet grid laid on it wraps over
the whole curve unbroken; its grooves are round channels swept along the
surface. The two flat side faces carry their own truchet. Two 30 mm magnets sit
on the base diagonal. Previews colour each loop separately.

  ./curves.py                 # every profile
  ./curves.py wave            # one
  SEED=3 ./curves.py swoop    # another tile layout
"""
import math, os, random, subprocess, sys
from pathlib import Path

from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
SCULTA = os.environ.get("SCULTA", str(Path.home() / "Work/sculta/target/release/sculta"))
SEED0 = SEED = int(os.environ.get("SEED", "7"))

W = 60.0       # across the shelf depth (y)
TILE = 15.0    # truchet tile, about; the curved surface fits a whole number
GW, GD = 1.6, 1.0   # flat-face groove width and depth
TUBE_R = 0.85       # curved-surface grooves: round channel, centre just under the surface,
TUBE_SINK = 0.15    #   1.7 mm wide and 1.0 mm deep
EDGE = 3.5          # flat-face grooves stay this far inside the outline
MAG_D, MAG_T, FIT, MAG_WALL = 30.0, 3.0, 0.5, 4.0

# Profiles: spline points from the back of the base round to the top of the
# book face. Start at (L, 0) and end at (0, H); the book face and the base are
# added as straight edges. The back must not lean in more than ~45° anywhere.
PROFILES = {
    # a concave scoop from a long toe up to a slim, rounded top
    "swoop": [(90, 0), (90, 6), (82, 14), (62, 22), (44, 38), (32, 66), (26, 104), (24, 132), (18, 146), (8, 150), (0, 150)],
    # S-curve: hollow low down, full near the top
    "ogee": [(88, 0), (88, 6), (78, 12), (62, 22), (50, 40), (44, 66), (39, 98), (29, 126), (15, 145), (0, 150)],
    # a crest leaning back over a waisted neck
    "wave": [(90, 0), (90, 6), (78, 12), (58, 22), (44, 42), (38, 72), (41, 104), (50, 130), (55, 147), (48, 158), (34, 161),
             (18, 156), (6, 151), (0, 150)],
}

PALETTE = [(0.93, 0.72, 0.25), (0.95, 0.42, 0.35), (0.2, 0.72, 0.7), (0.55, 0.8, 0.98),
           (0.95, 0.55, 0.75), (0.95, 0.92, 0.84), (0.98, 0.6, 0.2), (0.45, 0.85, 0.45)]


def spline(pts, step=0.5):
    """Centripetal Catmull-Rom through pts, sampled about every `step` mm."""
    p = [pts[0]] + pts + [pts[-1]]
    p[0] = (2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1])
    p[-1] = (2 * pts[-1][0] - pts[-2][0], 2 * pts[-1][1] - pts[-2][1])
    out = []
    for i in range(1, len(p) - 2):
        P0, P1, P2, P3 = p[i - 1:i + 3]
        d = lambda a, b: max(math.dist(a, b) ** 0.5, 1e-6)
        t0, t1 = 0, d(P0, P1)
        t2, t3 = t1 + d(P1, P2), t1 + d(P1, P2) + d(P2, P3)
        n = max(2, int(math.dist(P1, P2) / step))
        for k in range(n):
            t = t1 + (t2 - t1) * k / n
            L = lambda A, B, ta, tb: tuple((tb - t) / (tb - ta) * a + (t - ta) / (tb - ta) * b for a, b in zip(A, B))
            A1, A2, A3 = L(P0, P1, t0, t1), L(P1, P2, t1, t2), L(P2, P3, t2, t3)
            B1, B2 = L(A1, A2, t0, t2), L(A2, A3, t1, t3)
            out.append(L(B1, B2, t1, t2))
    return out + [pts[-1]]


class Band:
    """The curved surface by arc length s along the profile, s = 0 at the base of the back."""
    def __init__(self, pts):
        self.p = pts
        self.s = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.s.append(self.s[-1] + math.dist(a, b))
        self.S = self.s[-1]

    def at(self, s):
        """Point and outward normal at s; straight-line extension past either end."""
        import bisect
        i = min(max(bisect.bisect_right(self.s, s) - 1, 0), len(self.p) - 2)
        (x0, z0), (x1, z1) = self.p[i], self.p[i + 1]
        seg = self.s[i + 1] - self.s[i]
        t = (s - self.s[i]) / seg
        tx, tz = (x1 - x0) / seg, (z1 - z0) / seg
        return (x0 + (x1 - x0) * t, z0 + (z1 - z0) * t), (tz, -tx)

    def to3d(self, s, y, depth):
        (x, z), (nx, nz) = self.at(s)
        return (x + nx * depth, y, z + nz * depth)


def arc(cu, cv, ru, rv, a0, n=12):
    return [(cu + ru * math.cos(math.radians(a0 + 90 * k / n)), cv + rv * math.sin(math.radians(a0 + 90 * k / n)))
            for k in range(n + 1)]


def tile_arcs(u0, v0, cu, cv, flip):
    """Two quarter arcs of one cu x cv tile, joining edge midpoints."""
    if flip:
        return [arc(u0, v0, cu / 2, cv / 2, 0), arc(u0 + cu, v0 + cv, cu / 2, cv / 2, 180)]
    return [arc(u0 + cu, v0, cu / 2, cv / 2, 90), arc(u0, v0 + cv, cu / 2, cv / 2, 270)]


def chains(arcs):
    """Join arcs end to end into (points, closed) curves."""
    key = lambda p: (round(p[0], 3), round(p[1], 3))
    at = {}
    for n, a in enumerate(arcs):
        for e in (key(a[0]), key(a[-1])):
            at.setdefault(e, []).append(n)
    used, out = set(), []
    def walk(n, start):
        pts, cur, end = [], n, start
        while cur is not None and cur not in used:
            used.add(cur)
            a = arcs[cur] if key(arcs[cur][0]) == end else arcs[cur][::-1]
            pts += a if not pts else a[1:]
            end = key(a[-1])
            cur = next((m for m in at[end] if m != cur), None)
        return pts, end
    for n, a in enumerate(arcs):   # open curves first, from a free end
        for e in (key(a[0]), key(a[-1])):
            if n not in used and len(at[e]) == 1:
                out.append((walk(n, e)[0], False))
    for n, a in enumerate(arcs):   # what's left are closed loops
        if n not in used:
            pts, _ = walk(n, key(a[0]))
            out.append((pts[:-1], True))
    return out


def fmt(pts, nd=3):
    return "[" + ",".join("(" + ",".join(f"{c:.{nd}f}" for c in p) + ")" for p in pts) + "]"


def script(name):
    rng = random.Random(SEED)
    band = Band(spline(PROFILES[name]))
    outline = orient(Polygon([(0, 0)] + band.p), 1.0)
    L = band.p[0][0]
    lines = ['units("mm")', f"# Truchet bookstop: {name}, seed {SEED}. Generated by curves.py; edit there.",
             f"_tube = {fmt([(TUBE_R * math.cos(2 * math.pi * k / 12), TUBE_R * math.sin(2 * math.pi * k / 12)) for k in range(12)])}",
             f"bookstop = extrude2d({fmt(list(outline.exterior.coords)[:-1])}, {-W / 2}, {W / 2}) | rot(90, 0, 0)",
             '  | mat("pla", color=(0.07, 0.07, 0.08), roughness=0.6)']
    r = (MAG_D + FIT) / 2
    mx0, mx1, my = r + MAG_WALL, L - r - MAG_WALL, W / 2 - r - MAG_WALL
    lines.append(f"  | cut(cyl({r}, {2 * MAG_T + 0.2}, segs=128), at=[({mx0:.2f}, {-my:.2f}, 0), ({mx1:.2f}, {my:.2f}, 0)])")

    # curved surface: grid in (s, y), swept round grooves
    m = round(W / TILE)
    n = round(band.S / TILE)
    cs, cw = band.S / n, W / m
    arcs = [a for i in range(n) for j in range(m)
            for a in tile_arcs(i * cs, -W / 2 + j * cw, cs, cw, rng.random() < 0.5)]
    cutters = []
    for k, (pts, closed) in enumerate(chains(arcs)):
        if not closed:   # run open ends 1.5 mm past the edge, out into the air
            for idx, nxt in ((0, 1), (-1, -2)):
                (s, y), (s2, y2) = pts[idx], pts[nxt]
                d = math.dist((s, y), (s2, y2))
                ext = (s + (s - s2) / d * 1.5, y + (y - y2) / d * 1.5)
                pts = [ext] + pts if idx == 0 else pts + [ext]
        path = [band.to3d(s, y, -TUBE_SINK) for s, y in pts]
        c = k % len(PALETTE)
        cl = ", closed=true" if closed else ""
        cutters.append(f'  sweep(_tube, {fmt(path)}{cl}) | mat("paint{c}", color={PALETTE[c]}),')

    # flat side faces: square grid in (x, z), clipped inside the outline
    keep = outline.buffer(-EDGE)
    flat = []
    for i in range(int(L // TILE) + 1):
        for j in range(int(max(z for _, z in band.p) // TILE) + 1):
            flat += [LineString(a).buffer(GW / 2, quad_segs=6) for a in
                     tile_arcs(i * TILE, j * TILE, TILE, TILE, rng.random() < 0.5)]
    side = unary_union(flat).intersection(keep)
    parts = sorted([p for p in (side.geoms if isinstance(side, MultiPolygon) else [side]) if p.area > 0.3],
                   key=lambda p: -p.area)
    for k, p in enumerate(parts):
        p = orient(p.simplify(0.02), 1.0)
        c = (k + 3) % len(PALETTE)
        holes = f", holes=[{','.join(fmt(list(h.coords)[:-1]) for h in p.interiors)}]" if p.interiors else ""
        for z0, z1 in [(W / 2 - GD, W / 2 + 1), (-W / 2 - 1, -W / 2 + GD)]:
            cutters.append(f'  extrude2d({fmt(list(p.exterior.coords)[:-1])}, {z0}, {z1}{holes}) | rot(90, 0, 0)'
                           f' | mat("paint{c}", color={PALETTE[c]}),')
    lines += ["  | cut([", *cutters, "  ])", f"section(bookstop, {MAG_T / 2})", ""]
    return "\n".join(lines)


CAMERA = '{{"eye":[{ex},{ey},{ez}],"target":[45,0,75],"up":[0,0,1],"width":800,"height":800,"ortho_height":210}}'

if __name__ == "__main__":
    for d in ("sculta", "stl", "png"):
        (HERE / d).mkdir(exist_ok=True)
    for name in sys.argv[1:] or PROFILES:
        stem = f"curve_{name}"
        src = HERE / "sculta" / f"{stem}.sculta"
        # a rare layout puts two cutters close enough that Sculta has to shift one,
        # which strict mode rejects: move on to the next seed
        for SEED in range(SEED0, SEED0 + 5):
            src.write_text(script(name))
            res = subprocess.run([SCULTA, "eval", "--strict", "--out", str(HERE / "stl" / f"{stem}.stl"), str(src)],
                                 capture_output=True, text=True)
            if "BOOLEAN_APPROXIMATE" not in res.stdout + res.stderr:
                break
        out = (res.stdout + res.stderr).strip().splitlines()
        print(name, "seed", SEED, "exit", res.returncode,
              *[l.strip()[:140] for l in out if "WT=" in l or "loops=" in l] or out[-8:])
        if res.returncode:
            continue
        for tag, (ex, ey, ez) in {"a": (300, -320, 240), "b": (360, 280, 220), "side": (45, -400, 75)}.items():
            cam = HERE / "png" / f".cam_{tag}.json"
            cam.write_text(CAMERA.format(ex=ex, ey=ey, ez=ez))
            subprocess.run([SCULTA, "render", "--camera", str(cam), "-o", str(HERE / "png" / f"{stem}_{tag}.png"), str(src)],
                           capture_output=True)
            cam.unlink()
