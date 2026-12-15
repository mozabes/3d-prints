# Bookstops

Magnetic bookstops for the steel shelves, in black PLA with engraved faces to
fill with paint pens. Each design is a side profile extruded across the shelf
depth, with the flat face against the books. Both side faces carry the same
engraving, so one model works at either end of a row: turn it around.

Two 30 mm disc magnets press into pockets open on the bottom, so they touch the
steel directly. They sit on the base diagonal, one at the front near the book
face and one at the back far corner, to spread the hold in both directions.
`png/truchet_bottom.png` shows the layout.

| Design | |
|---|---|
| `rainbow` | arch with five bands over a sun |
| `strata` | mountain ridge, skyline repeated down the face |
| `albers` | two stacked Homage-to-the-Square studies |
| `truchet` | seeded Truchet arcs, each connected curve its own colour |
| `deco` | art deco setback tower with pinstripes |
| `waves` | wavy top over stacked sine lines |
| `moons` | arched slab with the phases of the moon |

`png/lineup.png` shows them all; the renders use suggested paint colours.
The first, plain set is in `v1/`.

```bash
./make.py              # rebuild every design into sculta/, stl/, png/ (uv fetches shapely)
./make.py moons        # just one
```

Magnets are 30 × 3 mm (`MAG_D`, `MAG_T` in `make.py`); pockets are 30.5 × 3.1 mm.
Grooves are `GW` 1.6 mm wide and `GD` 1.0 mm deep; widen `GW` for a broader pen.

## Pillar

`pillar.py` builds a triangular prism, 68 mm sides and 153 mm tall, with one
face against the books and a single 30 mm magnet centred underneath. It writes
`stl/pillar_plain.stl`, `stl/pillar_truchet.stl` and `stl/pillar_moons.stl`.
On the truchet one the 17 mm tile divides each face exactly, so loops cross the
back edge unbroken. The moons one has five phases waxing up one outer face and
waning down the other, each an engraved ring with its lit part recessed for
paint. The book face stays plain.

## Truchet on smooth curves

`curves.py` is the slimmer, smooth take: a spline side profile with one flat
book face and a flat bottom, 60 mm across the shelf depth. The curved back and
top unroll flat, so one truchet grid wraps over the whole curve unbroken; its
grooves are round channels about 1.7 mm wide and 1 mm deep. Each flat side
carries its own truchet, kept 3.5 mm inside the outline.

Profiles (about 90 × 60 × 150 mm): `swoop` (concave scoop to a slim top),
`ogee` (S-curve), `wave` (a crest leaning back over a waisted neck). Edit the
spline points in `PROFILES`; don't let the back lean in more than ~45°.
`png/curve_lineup.png` shows all three.

```bash
./curves.py                  # every profile
SEED=3 ./curves.py swoop     # a different tile layout
```

## Truchet all round, from cubes

`truchet.py` builds truchet bookstops engraved on every face except the book
face and the bottom. The body is a height map of 16 mm cubes, the same size as
a tile, so every face is a whole number of tiles and the loops run unbroken
over every edge and step. Previews colour each closed loop separately.

Shapes (80 × 96 × 144 mm): `ziggurat` (steps down to the back and both sides),
`ramp` (steps down diagonally), `skyline` (uneven blocks). The height maps are
at the top of the script; keep the first row full height for a flat book face.
`png/truchet_lineup.png` shows all three from both sides.

```bash
./truchet.py                 # every shape
SEED=3 ./truchet.py ramp     # a different tile layout
```

## Printing

- Print base down with no supports. The pocket ceilings are 30 mm bridges, and the
  grooves on the side faces print fine as small bridges.
- Use 3 or 4 walls and about 15% gyroid infill.
- Glue the magnets in with CA, one at a time. Hold the first one down while the
  second goes in, or it will jump out toward it.

## Painting

Fill the grooves with a fine paint pen and wipe any overrun off the flat face
straight away with a damp cloth. Don't sand: it scuffs black PLA grey.
