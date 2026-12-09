PhysPlot GUI Walkthrough
========================

PhysPlot is a table-first scientific plotting and workflow application. You
import data into the central table, assign column roles, transform columns,
and plot through plotter modules. Every step is recorded in a protocol that can
be replayed, exported as Python, and run over whole folders of files.

This walkthrough uses the sample files in the repository's ``test_data/``
folder, so you can follow it exactly. Numbered red markers in the screenshots
match the numbered notes under each figure.

1. Main window overview
2. Importing data
3. Choosing column roles
4. Transforming a column
5. Generating, editing, and templating a plot
6. Adding fit functions
7. Building and replaying the protocol sequence
8. File loaders for instrument formats
9. Exporting processed data

.. _gui-main-window-overview:

1. Main Window Overview
-----------------------

.. youtube:: JhQnXwG3moY
   :title: The PhysPlot Window

.. image:: _static/gui_walkthrough/walk_01_overview.png
   :alt: PhysPlot main window with numbered regions
   :width: 900px

**Figure 1. The main window with an XRD scan loaded** (``test_data/XRD/schema1.5_scan.XRDML``).

1. **Mode switcher.** **Simple** shows the three everyday panels. **Advanced**
   shows the protocol builder (**Build Protocol**) and bulk runs (**Run Sequence**).
2. **Column headers.** Each shows the column number and name. Double-click a
   header to rename the column. Right-click it to rename, copy, paste, or
   delete the column.
3. **Role row.** Each column's dropdown sets its role: **Ignore**, **X**,
   **Y**, **X Error**, **Y Error**, **Group**, **Label**, **Batch Key**, or
   **Fit Weight**. Loaders suggest roles.
4. **Data cells.** Edit, paste, or clear values. Right-click a row number to
   copy, paste, or delete rows. Every edit is recorded in the protocol.
5. **1. Data Importer.** Choose a loader and import or export data.
6. **2. Mathematical Transformation.** Create a new column from an existing one.
7. **3. Plotter Module.** Choose a plotter, plot type, template, and optional
   least-squares fit, then generate the plot.
8. **Status bar.** The last action or error (hover for the full text), row and
   column counts, and the file name.

The native menu bar has **File**, **Protocol**, **View**, **Plot**, and **Help**
menus. **File > Open Config Folder** opens ``Documents/PhysPlot/config/``, and
**File > Reload Config Modules** re-scans it without restarting. **Help** links
to this documentation, the repository, the issue tracker, and the About dialog.

When the window is narrower than the three Simple Mode panels, the panel row
scrolls sideways, so PhysPlot fits laptop screens.

.. _gui-importing-data:

2. Importing Data
-----------------

.. youtube:: AzZ-AloPkW0
   :title: Importing Data

.. image:: _static/gui_walkthrough/walk_02_data_loader_menu.png
   :alt: Data Loader menu
   :width: 900px

**Figure 2. The Data Loader menu.**

1. In **1. Data Importer**, keep **Auto Loader** selected. It picks the loader
   from the file extension: CSV, TXT/DAT/TSV/MSA, Excel, XRDML, and any format
   a loader plugin declares (for example Rigaku ``.ras`` or JCAMP-DX ``.jdx``).
2. Click **Import Data** and choose the file.

Instrument exports load directly, even when they have metadata above the data,
tab-separated values in a ``.csv``, or spectra stored as rows. See
:doc:`user_guide/data_import` for every format.

.. _gui-choosing-axis-roles:

3. Choosing Column Roles
------------------------

.. youtube:: PvGC_4iodYI
   :title: Column Roles

.. image:: _static/gui_walkthrough/data_04_panalytical_csv.png
   :alt: Column headers and role dropdowns
   :width: 900px

**Figure 3. A Panalytical CSV export with suggested roles.**

1. **Headers** come from the file. The instrument's ``[Measurement conditions]``
   block above the data is skipped and kept in the dataset metadata.
2. **Roles** are suggested (``Angle`` → **X**, ``Intensity`` → **Y**). Change
   them with the dropdowns: one **X**, one **Y**, optional **X Error** /
   **Y Error**, and **Ignore** for unused columns.

.. _gui-custom-mathematical-function-system:

4. Transforming a Column
------------------------

.. youtube:: 8iVsJG8xUQ0
   :title: Transformations

.. image:: _static/gui_walkthrough/walk_03_function_menu.png
   :alt: Function menu
   :width: 900px

**Figure 4. The transformations.** Built-in transforms come first, followed by
every plugin in ``config/transformations/``. Hover over an entry for a
description. ``subtract first value`` subtracts one constant and is not a
background fit; ``XRD: Baseline Remove`` fits and removes a smooth background.
Figures 4 and 5 show the earlier layout with a **Function** menu; each entry is
now a button (**copy**, **÷ max**, **× value**, …, **− first**, **x²**, …,
**XRD bkg**), all in view at once.

.. image:: _static/gui_walkthrough/walk_04_transform_configured.png
   :alt: Transformation configured
   :width: 900px

**Figure 5. Removing the background of an XRD scan.**

1. **Input** is set to the **Y** column whenever new data loads.
2. **Output** (next to Input): a new column name, or an existing column to overwrite.
3. The **XRD bkg** button: ``XRD: Baseline Remove``.
4. The value box under the buttons. Its label follows the operation: **Factor:**
   for **× value**, **Divisor:** for **÷ value**, **Value:** for **+ value** and
   **− value**, and **then add:** for the rest, where it is added to the result
   (``transform(values) × multiplier + offset``).
5. **Apply** runs the transformation and records it in the protocol.

.. image:: _static/gui_walkthrough/walk_05_transform_applied.png
   :alt: New baseline-removed column
   :width: 900px

**Figure 6. The result.** (1) The new column ``Intensity_bg`` appears; (2) its
values sit near zero between the peaks.

.. _gui-generating-and-formatting-plot:

5. Generating, Editing, and Templating a Plot
---------------------------------------------

.. youtube:: DbsN_NGNpCM
   :title: Generating Plots

.. image:: _static/gui_walkthrough/walk_06_plotter_module.png
   :alt: Plotter Module controls
   :width: 900px

**Figure 7. Plotter Module controls.** The picture shows the earlier layout,
with Plotter Module, Category, Plot Type, Template and Fit Style menus; the list
describes the current panel.

1. **Plot gallery**: tabs of clickable plot pictures. The Basic Plotter's
   categories come first (**Lines & bars**, **Statistics**, **Images & contours**,
   **Pie & polar**, **3D**, **Specialty**, **Presets**), then one tab per other
   plotter (Histogram, Scatter, Line, Error Bar, Overlay, Subplot Grid, …, and
   modules from ``config/plotter_modules/``). Clicking a picture fills in the
   column roles it needs and draws the plot at once, in a new tab of the Figure
   Editor, PhysPlot's plot window.
2. **Groups…** (shown for plot types that use the **Group** role) opens Group
   Setup: group rows by an existing column, or by row ranges.
3. **LSQ fit**: overlay a least-squares fit, with **Fit Function** (for example
   ``a*x + b``), **Params / Initial**, and **Fit Line** options. **Plot > Fit Line
   Style** fills the Fit Line fields from a preset.
4. **Generate Plot** draws the selected plot again, for example after changing
   the fit.
5. **Export Plot** saves the figure to an image file.

A saved appearance from ``config/templates/`` is chosen in **Plot > Figure
Template**; **Reload Templates** there re-reads the folder. In the plot tab,
double-click a title, axis label or legend entry to edit it in place.

.. image:: _static/gui_walkthrough/walk_10_figure_editor.png
   :alt: Figure Editor
   :width: 900px

**Figure 8. The Figure Editor.** Every plot opens here, one tab per plot;
click any part of the figure to edit it. **Figure Explorer** lists the
figure's parts. **Property Inspector** edits titles, labels, legends, axes,
spines, markers, lines, and fonts. Save the styling with
**Figure Editor > PhysPlot > Save as Template**, then choose it in **Plot > Figure Template**
for the next plot. Neither Figure Editor edits (other than titles and axis labels
typed in place) nor the template choice are recorded in the protocol: a template restyles plots you generate
in the GUI, while replays and bulk runs draw each plot with the plotter's own look
plus any recorded LSQ fit.

.. _gui-curve-fitting-and-fit-labels:

6. Adding Fit Functions
-----------------------

.. youtube:: SnhtG1Fdh4Y
   :title: Curve Fitting

For a quick fit, tick **LSQ fit** in the Plotter Module (Figure 7, item 3).
The fit is stored in the protocol's plot step and replayed with it.

For interactive fitting in the Figure Editor, select an axes, line, or scatter
series and choose **Figure Editor > Fitting > Add Fit Function**. The dialog
accepts expressions such as ``a*x + b``, ``a*x**2 + b*x + c``, or
``a*np.exp(b*x) + c`` with parameter names and initial guesses. The fitted
curve is added as a Matplotlib line that can be styled and saved into a
template. See :doc:`user_guide/curve_fitting`.

.. _gui-protocol-sequences:

7. Building and Replaying the Protocol Sequence
-----------------------------------------------

.. youtube:: I5nPKIvLaWk
   :title: Recorded Protocol

.. youtube:: l1zGnY109j4
   :title: Saving a Sequence

.. image:: _static/gui_walkthrough/walk_07_build_protocol.png
   :alt: Build Protocol table
   :width: 900px

**Figure 9. Advanced Mode > Build Protocol.**

1. **Protocol table**: one row per recorded step (File Loader, Transform, role
   changes, Generate Plot). **Status** fills in when the protocol runs.
   **Delete** removes a step and replays the rest. Right-click a row and choose
   **Rerun from this step** to resume there.
2. **Table** shows the rows.
3. **Code** shows the same protocol as editable Python.
4. **Import Sequence.py**, **Export Sequence.py**, **Apply This Sequence**,
   **Copy as Script**, and **Clear Sequence**.

.. image:: _static/gui_walkthrough/walk_08_code_view.png
   :alt: Protocol code view
   :width: 900px

**Figure 10. The protocol as Python.** (1) ``WORKFLOW_STEPS`` lists the steps,
for example ``TransformColumnStep(function_name='14_xrd_baseline_remove', ...)``.
(2) **Apply Code to Table** rebuilds the rows from your edits. Invalid code is
reported with its line number, and the protocol is left unchanged.

.. image:: _static/gui_walkthrough/walk_09_apply_sequence.png
   :alt: Status column after replay
   :width: 900px

**Figure 11. Protocol > Apply This Sequence (Ctrl+R).** (1) Every row reports
**OK**, **Failed**, or **Skipped**. After a failure the later rows are skipped,
the table keeps the state reached before it, and the row's tooltip explains the
error.

.. image:: _static/gui_walkthrough/bulk_01_run_sequence.png
   :alt: Run Sequence bulk run
   :width: 900px

**Figure 12. Advanced Mode > Run Sequence.**

1. **Input Folder**: the files to process.
2. **Sequence File**: optional; leave blank to use the current protocol.
3. **Output Folder**: one subfolder per input file.
4. **Run Bulk Workflow** starts the run.
5. The protocol that will run.
6. The status bar reports ``Bulk complete: N outputs``, or names the file that
   failed.

See :doc:`user_guide/protocol_sequences` for details, and
:doc:`extensions/functions` for how plugin transformations replay headlessly.

.. _gui-custom-file-loader-system:

8. File Loaders for Instrument Formats
--------------------------------------

.. youtube:: M_ypJWTtSnY
   :title: How to Create a New File Loader

.. image:: _static/loaders/loader_ras_gui.png
   :alt: Rigaku XRD scan loaded through a loader plugin
   :width: 700px

**Figure 13. A Rigaku SmartLab ``.ras`` scan opened with Auto Loader.**

1. **Auto Loader** uses the **Rigaku RAS Loader (XRD)** plugin, because it declares
   ``FILE_EXTENSIONS = [".ras"]``.
2. **Import Data**.
3. The loader's columns, ``2Theta`` and ``Intensity`` (attenuator-corrected).
4. The loader's roles: ``2Theta`` is **X**, ``Intensity`` is **Y**.

Loader plugins live in ``config/data_importers/``. Each defines ``title`` and
``load_data(file_path)``, and optionally ``COLUMN_NAMES``,
``DEFAULT_COLUMN_ROLES``, and ``FILE_EXTENSIONS``. Add a file there, choose
**File > Reload Config Modules**, and pick the loader in **Data Importer** (or
let Auto Loader choose it by extension). See :doc:`extensions/fileloading`.

.. _gui-exporting-processed-data:

9. Exporting Processed Data
---------------------------

Click **Export Data** in **1. Data Importer** and choose a folder. PhysPlot
writes:

- ``data.csv``: the current table.
- ``columns.csv``: one row per column with its number, name, role, type and unit, and
  whether a transformation created it.
- ``workflow.py``: the protocol that produced the table.
- ``plot.png`` and ``fit.json``: when a plot or fit exists.

To save only the protocol, use **Protocol > Export Sequence.py…**. To save the
figure, use **Export Plot** or the Figure Editor.

Complete GUI Workflow Summary
-----------------------------

1. Launch PhysPlot.
2. Import a file with **Auto Loader**, or enter data in the table.
3. Check the suggested **X** and **Y** roles.
4. Apply transformations (the input defaults to the **Y** column).
5. Click a plot picture in the Plotter Module gallery (optionally choose a
   template in **Plot > Figure Template** first).
6. Style the figure in the Figure Editor and save it as a template.
7. Review and replay the protocol in **Advanced > Build Protocol**.
8. Export the protocol as ``Sequence.py``, or run it over a folder with
   **Run Sequence**.
9. Export the processed data and the figure.

Notes for Extending PhysPlot
----------------------------

Reusable modules live in ``config/``; copies in ``Documents/PhysPlot/config/``
override the bundled ones:

- ``config/data_importers/``: file loaders (``FILE_EXTENSIONS`` for Auto Loader)
- ``config/transformations/``: Mathematical Transformation functions
- ``config/fit_functions/``: curve-fit models
- ``config/templates/``: plot style templates
- ``config/plotter_modules/`` and ``config/plot_types/``: plotters and plot-type presets
- ``config/protocol_modules/``, ``config/sequences/``, ``config/pipelines/``: reusable protocol pieces

See :doc:`extensions/modularity` for the full map.
