# Gridfinity bins

![Lightweight bins in several sizes](images/cover.png)

Lightweight bins with hollow feet and a stacking lip, without magnet holes.
They sit in a laser-cut wood frame (37.5 mm openings, 42 mm pitch) in an Ikea
Alex drawer.

Files are named `bin_WIDTHxDEPTHxHEIGHT`, with height in 7 mm units:

| Height | Overall with lip | For |
|---|---|---|
| 3 units | 25 mm | low bins, or two stacked |
| 6 units | 46 mm | the shallow Alex drawers (about 54 mm inside) |

Sizes: 1x1, 1x2, 1x3, 1x4, 2x2 and 2x3.

```bash
./make_bins.py                 # the 3-unit set
./make_bins.py 2x2x6 3x2x12    # any size
```

## Printing

No supports. Print a 1x1 first to check the fit: the feet have only 0.15 mm of
play per side.

In a test slice (2 walls, 15% infill) a 2x2x3 took about 19 g of PLA and a
1x4x3 about 22 g.
