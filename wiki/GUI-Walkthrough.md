# GUI Walkthrough

This page follows one complete session:

1. Import an XRD scan.
2. Remove its background.
3. Plot it.
4. Look at the protocol PhysPlot recorded.
5. Replay the protocol.

Everything uses `test_data/XRD/schema1.5_scan.XRDML`, so you can repeat it exactly.
Numbered red markers in the screenshots match the numbered notes under each one.

---

**Videos:** [Importing Data](https://youtu.be/AzZ-AloPkW0) (0:16) · [Transformations](https://youtu.be/8iVsJG8xUQ0) (0:31) · [Recorded Protocol](https://youtu.be/I5nPKIvLaWk) (0:17) · [all videos](Video-Tutorials)

[![Importing Data](https://i.ytimg.com/vi/AzZ-AloPkW0/mqdefault.jpg)](https://youtu.be/AzZ-AloPkW0) [![Transformations](https://i.ytimg.com/vi/8iVsJG8xUQ0/mqdefault.jpg)](https://youtu.be/8iVsJG8xUQ0) [![Recorded Protocol](https://i.ytimg.com/vi/I5nPKIvLaWk/mqdefault.jpg)](https://youtu.be/I5nPKIvLaWk)

## 1. Choose a loader

In **1. Data Importer**, open **Data Loader**. **Auto Loader** picks a loader from the
file extension and handles everything in this list, so keep it unless you need a
specific one.

![Data Loader menu](images/walkthrough/walk_02_data_loader_menu.png)

- **Built-in loaders:** CSV, TXT, Excel, Nanoindentation, XRDML (Panalytical XRD).
  The DataFrame loader is disabled; it is used by the API only.
- **Loader plugins** from `config/data_importers/`, for example the Rigaku RAS (XRD),
  TA Instruments TGA/DSC and JCAMP-DX Spectrum loaders. Auto Loader also uses a plugin
  when the plugin declares the file's extension (see [Instrument Data](Instrument-Data)).

Click **Import Data** and choose the file.

## 2. Check the table and roles

![Imported XRDML scan with numbered regions](images/walkthrough/walk_01_overview.png)

1. **Mode switcher.** Stay in **Simple** for now.
2. **Headers.** The XRDML loader names the columns `2Theta` and `Intensity`.
3. **Roles.** They are set for you: `2Theta` is **X** and `Intensity` is **Y**.
   Change a role with its dropdown at any time.
4. **Values.** 6155 points, counts summed over the file's scans.
5. **Data Importer**, 6. **Mathematical Transformation**, 7. **Plotter Module**:
   the three steps of a session, left to right.
8. **Status bar:** `Rows: 6155  Columns: 2  File: schema1.5_scan.XRDML`.

## 3. Transform a column

Every transformation is a button in the panel, all in view at once. Built-in
transforms come first (**copy**, **÷ max**, **× value**, …, **− first**), followed by
every plugin in `config/transformations/` (**x**, **x²**, …, **XRD bkg**).
Hover over a button for its full name and a description. For example, **− first**
(`subtract first value`) explains that it removes one constant and is not a background fit.

![Function menu](images/walkthrough/walk_03_function_menu.png)

*This picture and the next show the earlier layout, with a Function menu in place of the buttons.*

Configure the transformation:

![Transformation configured](images/walkthrough/walk_04_transform_configured.png)

1. **Input.** Set automatically to the **Y** column (`2: Intensity`) whenever new data
   loads. Choose another column if needed; your choice is kept while you work.
2. **Output** (next to Input). Type a new column name (`Intensity_bg`) or pick an
   existing column to overwrite.
3. **XRD bkg** (`XRD: Baseline Remove`). Fits a smooth background under the peaks
   (asymmetric least squares) and subtracts it. It works on any spectrum.
4. **then add:** The value box under the buttons. For this operation it is added to
   the result (`transform(values) × multiplier + offset`); leave `0` here. For
   **× value** and **÷ value** it reads **Factor:** or **Divisor:**, for **+ value**
   and **− value** it reads **Value:**.
5. **Apply.** Runs the transformation and records it as a protocol step.

![Baseline-removed column added](images/walkthrough/walk_05_transform_applied.png)

1. **The new column** `3: Intensity_bg` appears next to the data.
2. **Its values** sit near zero between peaks: the background is gone.

## 4. Plot

Set the `Intensity_bg` role to **Y** (and `Intensity` to **Ignore**), then use
**3. Plotter Module**:

![Plotter Module controls](images/walkthrough/walk_06_plotter_module.png)

*The picture shows the earlier layout, with Plotter Module, Category, Plot Type, Template and Fit Style menus in place of the gallery.*

1. **Plot gallery.** Tabs of clickable plot pictures: the Basic Plotter's categories
   (**Lines & bars**, **Statistics**, **Images & contours**, **Pie & polar**, **3D**,
   **Specialty**, **Presets**), then one tab per other plotter (Histogram, Error Bar,
   Overlay, Subplot Grid, …, and your own modules from `config/plotter_modules/`).
2. **Click the picture.** On **Lines & bars**, click **line** (`plot(x, y) – line`) for a
   diffractogram. The click sets the table's roles to what the plot type uses and draws
   the plot at once, in a plot window. Its **Advanced Styling…** button opens the same
   figure in the Figure Editor (or tick **Advanced Figure Editor** to open plots there
   directly). Double-click a title, axis label or legend entry in the plot window to
   edit it in place.
3. **LSQ fit.** Tick to overlay a least-squares fit. Enter **Fit Function** (for example
   `a*x + b`), **Params / Initial** guesses and **Fit Line** (label, line style, width,
   legend); **Plot → Fit Line Style** fills the Fit Line fields from a preset.
4. **Generate Plot.** Draws the selected plot again, for example after changing the fit.
5. **Export Plot.** Saves the current figure to an image file.

A saved style (fonts, sizes, colours) is chosen in **Plot → Figure Template**;
**Reload Templates** there re-reads `config/templates/`.

The **Figure Editor** opens inside PhysPlot and edits the plot window's figure directly:

![Figure Editor window](images/walkthrough/walk_10_figure_editor.png)

- **Figure Explorer** (left) lists the figure's parts: Figure, Axes, lines, labels.
- **Property Inspector** (below it) edits the selected part: text, fonts, colours,
  line widths, marker sizes.
- The **Figure Editor** menu has PhysPlot actions. **Save as Template** stores the
  current styling as a template you can pick in **Plot → Figure Template** next time.

> Edits made in the Figure Editor are not recorded in the protocol, and neither is the
> figure template choice. A template restyles plots you generate in the GUI. Replays and bulk
> runs draw each plot with the plotter's own look plus any recorded LSQ fit.

## 5. See the recorded protocol

Switch to **Advanced**. **Build Protocol** shows every step PhysPlot recorded, under a
short guide line (*"Your recipe. …"*) that says what the tab is for:

![Build Protocol table](images/walkthrough/walk_07_build_protocol.png)

1. **Protocol table**, one row per step:
   - **File Loader:** the file and loader, plus the role setup.
   - **Transform:** `XRD: Baseline Remove`, `Intensity -> Intensity_bg`.
   - **Set Y:** the role change.
   - **Generate Plot:** `basic line`.

   **Status** fills in when the protocol runs. **Delete** removes a step and replays
   the rest immediately. Right-click a row and choose **Rerun from this step** to resume there without replaying earlier rows.
2. **Table** shows these rows.
3. **Code** shows the same protocol as Python (next screenshot).
4. **Protocol buttons:**
   - **Import Sequence.py** and **Export Sequence.py** load and save the protocol.
   - **Apply This Sequence** replays every row.
   - **Copy as Script** copies the Python to the clipboard.
   - **Clear Sequence** starts over.

![Protocol as Python code](images/walkthrough/walk_08_code_view.png)

1. **Code view.** The protocol is ordinary Python (`WORKFLOW_STEPS = [...]`). The
   baseline removal is `TransformColumnStep(function_name='14_xrd_baseline_remove',
   params={'multiplier': 1.0, 'offset': 0.0})`. You can edit parameters here.
2. **Apply Code to Table** rebuilds the rows from your edits. If the code has an error,
   PhysPlot says which line and leaves the protocol unchanged.

## 6. Replay it

**Protocol → Apply This Sequence** (Ctrl+R) reloads the file and runs every step again:

![All steps OK after replay](images/walkthrough/walk_09_apply_sequence.png)

1. **Status column.** Each row shows **OK**, **Failed** or **Skipped**. When a step
   fails, the steps after it are skipped. The table keeps the state reached before the
   failure, and the row's tooltip gives the reason. See [Troubleshooting](Troubleshooting).

## 7. Save and reuse

- **Protocol → Export Sequence.py…** saves the protocol as a Python file you can
  import later, run from a notebook, or run on other files. See
  [Bulk Runs and Headless Use](Bulk-Runs-and-Headless).
- **Data Importer → Export Data** writes `data.csv`, `columns.csv`, `workflow.py` and
  the plot to a folder.

## Where next

- Load other instruments' files: **[Instrument Data](Instrument-Data)**.
- Save, reopen, edit and bulk-run a protocol step by step: **[Sequence Walkthrough](Sequence-Walkthrough)**.
- Run this protocol over a folder of scans: **[Bulk Runs and Headless Use](Bulk-Runs-and-Headless)**.
- Look up any control: **[UI Reference](UI-Reference)**.
- Add your own functions or loaders: **[Extending PhysPlot](Extending-PhysPlot)**.
