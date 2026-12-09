# UI test on all test data (2026-12-09)

Every file in `test_data/` (36 files) was opened in the PhysPlot window and plotted by
one click in the new plot gallery, and the three folder series were bulk-run from
**Advanced > Run Sequence**: **39 of 39 steps passed**. Each step has two pictures in
`screenshots/`: the main window after import (table with its units row) and the plot.

- `RESULTS.md`: one row per file (loader, rows, columns, roles, plot clicked, result,
  links to both pictures), then every picture inline.
- `run_ui_test.py`: the script that drives the window and takes the pictures; run it
  again with
  `QT_QPA_PLATFORM=offscreen .venv/bin/python docs/test/run_ui_test.py`.

Loaders are the ones `test_data/README.md` names (Auto Loader for most; the
Nanoindentation, OES HRF and TA Instruments loaders where it says so; the example
Acme UV-Vis loader from `config/data_importers/examples/` for the two `.uvs` files).
Pictures are rendered headless on macOS.

## Findings

Everything loaded and plotted. Things a user would notice:

1. **`EDS/eds_spectrum.msa` and `XPS/phi_c1s_scan.csv` load with unnamed columns**
   (`Column 1`, `Column 2`) and no X/Y roles, so plots read "Column 2 vs Column 1".
   `test_data/README.md` promises energy/counts and binding energy/counts. The `.msa`
   header names its axes (`#XUNITS: Energy (EV)`, `#YUNITS: Intensity`), and the XPS file
   holds several regions (C1s, V2p3, Nb3d …), of which only the first is shown. This is how
   the existing loaders behave; it was not changed here.
2. **`EDS/edax_map.csv`** is a map (one column per map column); the default line plot of
   it is not meaningful. *Images & contours › imshow* is the right picture for it.
3. When a file is loaded with a chosen plugin loader, the **Data Loader** menu in panel 1
   still reads *Auto Loader* in these pictures, because the script calls the loader
   directly instead of picking it in the menu first.
