# Bookstops

Magnetic bookstops for the steel shelves, in black PLA with engraved faces to
fill with paint pens. Each design is a side profile extruded across the shelf
depth, with the flat face against the books. Both side faces carry the same
engraving, so one model works at either end of a row: turn it around.

Two 30 mm disc magnets press into pockets open on the bottom, so they touch the
steel directly. The pockets sit near the book face, which gives the longest
lever against tipping.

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

Set `MAG_T` in `make.py` to the measured magnet thickness first (it assumes 3 mm).
Grooves are `GW` 1.6 mm wide and `GD` 1.0 mm deep; widen `GW` for a broader pen.

## Printing

- Print base down with no supports. The pocket ceilings are 30 mm bridges, and the
  grooves on the side faces print fine as small bridges.
- Use 3 or 4 walls and about 15% gyroid infill.
- Glue the magnets in with CA, one at a time. Hold the first one down while the
  second goes in, or it will jump out toward it.

## Painting

Fill the grooves with a fine paint pen and wipe any overrun off the flat face
straight away with a damp cloth. Don't sand: it scuffs black PLA grey.
