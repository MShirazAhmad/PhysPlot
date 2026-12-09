# UI test on all test data (2026-12-09)

Every file in `test_data/` (36 files) was opened in the PhysPlot window and plotted by
one click in the new plot gallery, and the three folder series were bulk-run from
**Advanced > Run Sequence**: **39 of 39 steps passed**. Each step has two pictures in
`screenshots/`: the main window after import (table with its units row) and the plot,
which opens as a tab of the Figure Editor (PhysPlot's plot window).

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

1. **Fixed:** `EDS/eds_spectrum.msa` and `XPS/phi_c1s_scan.csv` first loaded with unnamed
   columns (`Column 1`, `Column 2`) and no X/Y roles. The loaders now read these formats
   themselves: the EMSA file gives `Energy (eV)` (X) and `Intensity` (Y) from its header;
   the PHI file gives two columns per region (`C1s Binding Energy (eV)` (X),
   `C1s Intensity (counts)` (Y), then V2p3, Nb3d, Ta4f, Mo3d and W4f). The pictures here
   are from after the fix.
2. **`EDS/edax_map.csv`** is a map (one column per map column); the default line plot of
   it is not meaningful. *Images & contours › imshow* is the right picture for it.
3. When a file is loaded with a chosen plugin loader, the **Data Loader** menu in panel 1
   still reads *Auto Loader* in these pictures, because the script calls the loader
   directly instead of picking it in the menu first.
