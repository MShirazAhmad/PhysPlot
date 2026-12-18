"""Build and run the PhysPlot main window: table, mode panels, menus and status bar.

This module defines :class:`MainWindow`, the main window of the PyQt6 desktop GUI, the helper
:func:`figureforge_plugin_dirs` and a few module constants. The function ``run_app`` in
:mod:`physplot_gui.app.runner` (used by ``python -m physplot_gui`` and by the
``physplot-gui`` / ``python-physplot-gui`` entry points) creates the ``QApplication``, builds
one ``MainWindow`` and shows it.

The window is an orchestration layer only. It owns the widgets, reacts to what the user does and
forwards every scientific operation to the backend :class:`physplot.PhysPlot` object kept in
``self.state.pp``. Loading, transforming, plotting, exporting and sequence replay all happen in
the ``physplot`` package; this module calls the backend, redraws the table from the backend
dataset and records the user's actions as rows of the protocol, most of them linked to
replayable backend steps.

The user documentation pages "GUI Walkthrough" and "UI Reference" in the project wiki
(``wiki/``), and the Read the Docs walkthrough (``docs/getting_started.rst``), describe the same
window from the user's point of view.

.. rubric:: Window layout

:meth:`MainWindow._build_ui` stacks the parts of the window from top to bottom::

    +--------------------------------------------------------------------------------------+
    | File   Protocol   View   Plot   Help                               (native menu bar) |
    +--------------------------------------------------------------------------------------+
    | [LSF] [PhysLab]           [  PhysPlot wide logo  ]         Mode: [Simple] [Advanced] |
    +--------------------------------------------------------------------------------------+
    |      |  Column 1  |  2: Time   |  3: Volts  | ...   <- headers: number and name      |
    |      | [Ignore v] | [X      v] | [Y      v] | ...   <- role dropdown row             |
    |    1 |            |    0.0     |    1.2     |                                        |
    |    2 |            |    0.5     |    1.9     |       central spreadsheet table        |
    |   .. |            |            |            |       (CentralTable, spare height)     |
    +--------------------------------------------------------------------------------------+
    | (built-in areas: plots open right of the table (Bigger plot hides the panels below; |
    |  Pop out / Dock into PhysPlot move them to and from a window of their own);        |
    |  galleries, Apply forms, Group Setup and the Help me guides open in a side area     |
    |  right of them; the Pipeline Builder opens below the table in place of the lower    |
    |  mode panel; all in resizable splitters remembered in QSettings)                    |
    +--------------------------------------------------------------------------------------+
    | Lower mode panel (QStackedWidget owned by ModeManager)                               |
    |   Simple:   [1. Data Importer] [2. Mathematical Transformation] [3. Plotter Module]  |
    |   Advanced: tabs [Build Protocol] [Run Sequence]                                     |
    +--------------------------------------------------------------------------------------+
    | (o) Status: <last message>   Rows: N   Columns: N   File: <name>   Workflow   Mode   |
    +--------------------------------------------------------------------------------------+

* **Menu bar.** Created with ``QMainWindow.menuBar()``; on macOS Qt shows it in the system menu
  bar at the top of the screen instead of inside the window.
* **Header** (:meth:`MainWindow._header`). The LSF and PhysLab logos sit on the far left, the
  wide PhysPlot logo is centred and the Simple/Advanced switcher
  (:class:`~physplot_gui.widgets.mode_switcher.ModeSwitcher`) is on the right. When the wide
  logo file is missing, a text title "PhysPlot" with the subtitle "Advanced Plotting Made
  Simple" is shown instead. A missing LSF or PhysLab image is simply left out.
* **Central table** (:class:`~physplot_gui.widgets.central_table.CentralTable`). Row 0 holds
  one role dropdown per column (Ignore, X, Y, X Error, Y Error, Group, Label, Batch Key, Fit
  Weight). Data rows are numbered from 1 in the row header. Column headers read ``Column N``
  for default names and ``N: name`` otherwise. Double-click a header to rename the column;
  right-click a header, a row number or a cell for rename, copy, paste, clear and delete. The
  table always shows at least 100 data rows and 26 columns and grows when it is scrolled or
  typed into, so it usually shows more (empty) columns than the dataset has.
* **Lower mode panel** (:class:`~physplot_gui.app.mode_manager.ModeManager`). Simple Mode shows
  :class:`~physplot_gui.panels.simple_mode_panel.SimpleModePanel` (three panels, sized to
  exactly their height). Advanced Mode shows
  :class:`~physplot_gui.panels.advanced_mode_panel.AdvancedModePanel` with the tabs
  *Build Protocol* and *Run Sequence* (300 to 430 px tall). Simple Mode is shown at start-up.
* **Status bar** (:class:`~physplot_gui.widgets.status_bar.PhysPlotStatusBar`). Shows
  ``Status: <message>`` (long messages are cut with an ellipsis; hover for the full text), the
  row and column counts of the backend dataset and the loaded file name (``File: -`` when
  none). In Advanced Mode it also shows a green dot, ``Workflow: <sequence file name>``
  (``Untitled`` until a sequence is saved or imported) and ``Mode: Advanced``.

.. rubric:: Native menu bar

:meth:`MainWindow._build_menu_bar` creates five menus. Shortcuts are Qt key sequences, so
``Ctrl`` appears as the Command key on macOS.

**File**

* *Import Data...* (``Ctrl+O``): :meth:`MainWindow.import_data` with the Auto Loader. Pick a
  file; it replaces the table and is recorded as a *File Loader* protocol row.
* *Import Folder...*: :meth:`MainWindow.import_folder`. Pick a folder; the status bar reports
  ``Folder selected: <name>``. No data is loaded (folders are processed from Advanced Mode >
  Run Sequence).
* *Export Data...* (``Ctrl+E``): :meth:`MainWindow.export_data`. Pick a folder; the backend
  writes ``data.csv``, ``columns.csv`` and ``workflow.py`` there, plus ``fit.json`` and
  ``plot.png`` when a fit result or a figure exists.
* *Open Config Folder*: opens the per-user ``Documents/PhysPlot/config`` folder (or the
  ``config`` folder under ``PHYSPLOT_USER_DIR`` when that variable is set) in the system file
  manager, creating the folder tree first when it is missing.
* *Reload Config Modules* (``Ctrl+Shift+R``): re-scans the ``config/`` folders without a
  restart. It rebuilds the *Insert Protocol Module* submenu, asks every panel that has a
  ``refresh_plugins`` method (Simple Mode) to rebuild its loader, function, plotter, template
  and fit-style lists, refreshes the window and reports
  ``Reloaded config modules from <folder>``.

**Protocol**

* *Import Sequence.py...*: :meth:`MainWindow.open_workflow`. Replaces the protocol with the
  steps of a sequence file. The steps are not run.
* *Export Sequence.py...* (``Ctrl+S``): :meth:`MainWindow.save_workflow`. Writes the protocol
  as a runnable Python file.
* *Apply This Sequence* (``Ctrl+R``): :meth:`MainWindow.apply_current_sequence`. Replays the
  whole protocol on the table and fills the Status column.
* *Copy Sequence Code*: copies the generated Python of the protocol (the text
  :meth:`physplot.PhysPlot.workflow_script` returns) to the clipboard and reports
  ``Sequence script copied``.
* *Clear Sequence*: empties the protocol rows and the backend step list without asking. The
  table data is left as it is.
* *Insert Protocol Module* (submenu): one item per ``.py`` file found in
  ``config/protocol_modules`` (label from the file's ``DISPLAY_NAME`` or its file name,
  tooltip and status tip from ``DESCRIPTION``). A disabled item "No protocol modules in
  config/protocol_modules" is shown when there are none. Choosing a module appends its steps
  to the end of the protocol without running them and reports
  ``Inserted protocol module <name>``; a module that cannot be loaded is reported as
  "Insert protocol module failed".

**View**

* *Simple Mode* (``Ctrl+1``) and *Advanced Mode* (``Ctrl+2``): switch the lower panel through
  :meth:`physplot_gui.app.mode_manager.ModeManager.set_mode`, exactly like the header
  switcher.

**Plot**

* *Generate Plot* (``Ctrl+G``): :meth:`MainWindow.generate_plot`. A Basic Plotter scatter plot
  of the X and Y role columns, styled with the Template selected in Simple Mode and opened in
  the Figure Editor.
* *Update Integrated Preview*: :meth:`MainWindow.generate_integrated_plot`. Refreshes the
  panels' plotter lists and adds a display-only protocol row.

**Help**

* *Documentation*: opens https://physplot.readthedocs.io/en/latest/ in the default browser.
* *GitHub Repository*: opens https://github.com/MShirazAhmad/PhysPlot.
* *Report Issues or Bugs*: opens https://github.com/MShirazAhmad/PhysPlot/issues.
* *About PhysPlot*: :meth:`MainWindow.show_about_dialog`. The item carries Qt's ``AboutRole``,
  so on macOS Qt moves it into the application menu.

.. rubric:: What the panel controls call

``ModeManager(self)`` hands this window to every panel as its ``actions`` object. The panels call
its public methods directly and read shared data through ``actions.state``:

* Simple Mode, **1. Data Importer**: the *Data Loader* list comes from
  :meth:`MainWindow.backend_loader_entries`; *Import Data* calls :meth:`MainWindow.import_data`
  with the selected entry; *Import Folder* calls :meth:`MainWindow.import_folder`; *Export
  Data* calls :meth:`MainWindow.export_data`.
* Simple Mode, **2. Mathematical Transformation**: the *Function* list comes from
  :meth:`MainWindow.simple_function_entries`; *Apply* calls
  :meth:`MainWindow.apply_backend_transform` with the input column, the function entry, a
  multiplier of ``1.0``, the ``+`` offset and the output column.
* Simple Mode, **3. Plotter Module**: the *Plotter Module*, *Plot Type*, *Template* and *Fit
  Style* lists come from :meth:`MainWindow.plotter_entries`,
  :meth:`MainWindow.plot_type_entries`, :meth:`MainWindow.style_module_entries` and
  :meth:`MainWindow.fit_style_entries`; *Generate Plot* calls
  :meth:`MainWindow.generate_module_plot`; *Export Plot* calls
  :meth:`MainWindow.export_module_plot`.
* Advanced Mode, **Build Protocol**: *Import Sequence.py*, *Export Sequence.py*, *Apply This
  Sequence*, *Copy as Script* and *Clear Sequence* call the same methods as the Protocol menu.
  *Apply Code to Table* calls ``apply_sequence_code`` (it replaces the protocol with the steps
  defined by the edited code, without running them). Each row's *Delete* button calls
  ``delete_timeline_step`` (removes the row's steps, then replays what is left). The row
  context menu item *Rerun from this step* calls :meth:`MainWindow.rerun_from_timeline_step`.
  The *Status* column asks ``timeline_row_status`` for OK / Failed / Skipped and a tooltip,
  and the *Code* view shows ``sequence_code_text``.
* Advanced Mode, **Run Sequence**: the *Browse* buttons call
  :meth:`MainWindow.browse_input_folder`, :meth:`MainWindow.browse_workflow_file` and
  :meth:`MainWindow.browse_output_folder`; *Run Bulk Workflow* calls
  :meth:`MainWindow.run_bulk_workflow`.

Edits in the central table arrive as signals connected in :meth:`MainWindow._build_ui`:
``role_changed`` to :meth:`MainWindow.set_column_role`, ``column_renamed`` to
:meth:`MainWindow.rename_column`, ``cell_value_changed`` to :meth:`MainWindow.record_cell_edit`,
``rows_deleted`` to :meth:`MainWindow.record_row_delete`, ``columns_deleted`` to
:meth:`MainWindow.record_column_delete` and ``table_edited`` to
:meth:`MainWindow.sync_table_to_backend`.

.. rubric:: How actions reach the backend and the protocol

All shared state lives in ``self.state`` (:class:`~physplot_gui.app.gui_state.GuiState`) and
survives mode switches: ``pp`` (the backend), ``timeline`` (protocol rows), ``transformations``
(a display list of applied transformations), ``mode``, ``current_file`` and ``workflow_file``.
Two lists describe the protocol:

``self.state.pp.workflow``
    The ordered backend step objects (``LoadDataStep``, ``SetRoleStep``,
    ``TransformColumnStep``, ``PlotModuleStep``, ``RenameColumnStep``, ``SetCellValueStep``,
    ``DeleteRowsStep``, ``DeleteColumnsStep``, ...). This list is the replayable source of
    truth: *Apply This Sequence*, *Export Sequence.py*, *Copy Sequence Code*, the Build Protocol
    *Code* view and bulk runs all read it.
``self.state.timeline``
    One dict per row of the Build Protocol and Run Sequence tables, with the keys ``action``,
    ``details``, ``target``, ``workflow_index``, ``workflow_indices`` and ``code``.
    ``workflow_indices`` links the row to one or more positions in ``pp.workflow`` (a *File
    Loader* row covers the ``LoadDataStep`` and the ``SetRoleStep`` that follows it). A row
    without indices is display-only and is never replayed.

Every recording goes through :meth:`MainWindow._append_sequence`, in one of three ways:

1. The GUI builds the step object and passes it in; ``_append_sequence`` appends it to
   ``pp.workflow``. Used for imports, role changes, column renames, cell edits and row and
   column deletions.
2. The backend records the step itself (:meth:`physplot.PhysPlot.transform` and
   :meth:`physplot.PhysPlot.plot_with_module` append to ``pp.workflow``); the GUI passes the
   new step's index so the row links to it. Used for transformations and plots.
3. Nothing replayable is recorded: :meth:`MainWindow._record` adds a display-only row (used by
   *Update Integrated Preview*), and plots from loader-declared callable plotters add a row
   without a step.

A typical action, *Apply* in Simple Mode, runs:
:meth:`~MainWindow.apply_backend_transform` -> :meth:`~MainWindow.apply_simple_transform` ->
:meth:`~MainWindow._apply_transform` -> :meth:`~MainWindow.sync_table_to_backend` (table
contents copied into the backend dataset) -> :meth:`physplot.PhysPlot.transform` (adds the
column and records a ``TransformColumnStep``) -> table redrawn from the backend dataframe ->
:meth:`~MainWindow._append_sequence` -> status ``Transformation applied`` ->
:meth:`~MainWindow._refresh_all`.

:meth:`MainWindow._refresh_all` redraws the role dropdowns, the panels' column lists, both
protocol tables (including the Status column), the plotter lists and the status bar counts.
Role changes, cell edits and row or column deletions record their rows without calling it, so
those rows appear in Build Protocol at the next full refresh.

*Apply This Sequence* replays ``pp.workflow`` from its first step through
:meth:`physplot.PhysPlot.run_workflow_detailed` (a ``LoadDataStep`` reads its file from disk
again), redraws the table from the backend dataset and fills the Status column from
``pp.last_results``. The run stops at the first failing step; later steps are marked Skipped
and the table keeps the state reached before the failure. *Rerun from this step* resumes from
a state snapshot saved by an earlier run. *Import Sequence.py*, *Apply Code to Table* and
*Insert Protocol Module* replace or extend the protocol but do not run it.

.. rubric:: Dialogs and status messages

* File dialogs: *Import Data* (the built-in types, loader-plugin types or any file),
  *Import Folder*, *Export Data*, *Export Plot* (PNG, PDF or SVG), *Save Sequence.py* and
  *Load Sequence.py* (starting in the writable ``config/sequences`` folder), *Import Pipeline*
  and *Export Pipeline* (``config/pipelines``) and the Run Sequence folder and file pickers.
  Cancelling a dialog leaves the data and the protocol unchanged.
* Message boxes: *About PhysPlot*, *Fit Results*, *Sequence Manager* and the error warnings
  described below.
* Plot window: every plot opens as a tab (``<plotter>: <plot type>``) of the Figure Editor
  window, *PhysPlot Plots*, with the Figure Explorer, Property Inspector, plugins and
  export (same process, same figure).
* Status messages set by this module include ``Ready``, ``Transformation applied``,
  ``Enter or import data before applying a transformation``, ``Plot generated``,
  ``Plot preview updated``, ``Plot exported``, ``Exported``, ``Fit complete``,
  ``Pipeline exported``, ``Sequence saved``, ``Sequence loaded``, ``Sequence complete``,
  ``Sequence updated``, ``Sequence cleared``, ``Sequence code applied``,
  ``Sequence script copied``, ``Reran from row N``, ``Row N has no replayable step``,
  ``Row N failed (<StepName>): <error>``, ``Bulk complete: N outputs``,
  ``Folder selected: <name>``, ``Inserted protocol module <name>`` and
  ``Reloaded config modules from <folder>``. After an error the status bar shows the error
  title (for example ``Import failed``).

.. rubric:: Figure Editor (FigureForge)

Every plot opens in FigureForge, which the UI calls the "Figure Editor": it is PhysPlot's
plot window, one tab per plot. PhysPlot ships its own editable copy in
``physplot_gui/figure_editor`` (FigureForge 0.3.3, MIT License); the PyPI package is not used.
:meth:`MainWindow._open_figure_editor`:

The editor uses the same PyQt6 and Matplotlib as the rest of PhysPlot and runs in the same
process, on the same figure object:

1. Points FigureForge's ``preferences.json`` at the copy's built-in ``plugins`` folder.
   PhysPlot's own plugins (the bundled ``config/figureforge_plugins`` folder, then the
   per-user copy, whose files win) are loaded in place from the folders in
   ``PHYSPLOT_FIGURE_EDITOR_PLUGIN_DIRS``; nothing is copied.
2. Adds hidden placeholder artists (line, scatter, legend, annotation) to every axes.
3. Opens the editor window on the figure (one editor per figure; a second click raises it).
   Each redraw in the editor also redraws the plot window, so edits show there live.
4. When the editor closes, the plot window takes the figure back with the edits. Nothing is
   saved to a file and there is no save prompt.

Edits made in the Figure Editor change the figure only; they are not recorded in the
protocol.

.. rubric:: Bulk runs

*Run Bulk Workflow* on the Run Sequence tab calls :meth:`MainWindow.run_bulk_workflow`, which
passes the chosen sequence file, or a copy of the current protocol when no file is given, to
:meth:`physplot.PhysPlot.run_bulk` (:func:`physplot.bulk.run_folder`). Each matching file of the
input folder is processed in name order with a fresh backend and exported to
``<output folder>/<file stem>/``. The run happens in the GUI thread, so the window does not
respond until it finishes. The first failing file stops the run; the error names it, and
files before it have already been exported.

.. rubric:: Error reporting

Nearly every action method catches exceptions and passes them to :meth:`MainWindow._error`,
which puts the error title in the status bar, stores ``(title, exception)`` in
``MainWindow.last_error`` and then either prints ``<title>: <message>`` to stderr (when the
Qt platform is ``offscreen``, as in headless tests and CI, where no one can dismiss a dialog)
or shows a modal warning box with the title and the exception text. The window stays usable
after an error.

.. rubric:: Module constants

``LOGO_WIDE``, ``LOGO_ICON``, ``LSF_LOGO``, ``PHYSLAB_LOGO``
    Image files in ``physplot/inc``: the centred header logo (``PhysPlotWide1.png``), the
    window icon that is also shown in the About dialog and passed to the Figure Editor
    (``PhysPlot.png``), and the two left header logos (``lsf.jpeg`` and ``physlab.png``).
``FIGUREFORGE_PLUGIN_DIR``
    The bundled ``config/figureforge_plugins`` folder, named in the error raised when no Figure
    Editor plugin folder exists.
``BUILTIN_FUNCTIONS``
    Menu label and tooltip of each built-in transformation in the Simple Mode *Function* list,
    keyed by the backend function name that sequences record.

.. rubric:: Related modules

* :mod:`physplot_gui.app.gui_state`: :class:`~physplot_gui.app.gui_state.GuiState`, the shared
  state holder.
* :mod:`physplot_gui.app.mode_manager`: the lower panel stack and Simple/Advanced switching.
* :mod:`physplot_gui.panels`: the Simple Mode panels, Build Protocol
  (``SequenceTablePanel``), Run Sequence (``RecorderModePanel``) and ``BulkPanel``.
* :mod:`physplot_gui.widgets`: ``CentralTable``, ``ModeSwitcher`` and ``PhysPlotStatusBar``.
* :mod:`physplot_gui.plot_styles`: figure templates in ``config/templates``.
* :mod:`physplot_gui.fit_styles`: LSQ fit-style presets in ``config/figureforge_fit_styles``.
* :mod:`physplot_gui.app.plugin_discovery`: loader plugins, transformation plugins and
  loader-declared plotters.
* :mod:`physplot_gui.style.theme`: ``APP_STYLESHEET``, the window style sheet.
* Backend: :mod:`physplot` (``PhysPlot``), :mod:`physplot.steps`, :mod:`physplot.workflow`,
  :mod:`physplot.execution`, :mod:`physplot.bulk` and :mod:`physplot.user_paths`.
"""

from __future__ import annotations

import copy
import functools
import json
import os
import re
import threading
import time
import sys
from pathlib import Path

from appdirs import user_config_dir
import numpy as np
import pandas as pd
from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot.core.data_warnings import collect_data_warnings
from physplot.core.transformations import list_transforms
from physplot.loaders import list_loaders
from physplot.loaders.plugins import plugin_extensions
from physplot.plotting_modules.gallery import plot_type_info as gallery_plot_type_info
from physplot.plotting_modules import PlotterRegistry

from . import updates
from physplot.user_paths import (
    bundled_plugin_dir,
    ensure_user_physplot_dirs,
    plugin_search_dirs,
    user_physplot_dir,
    writable_plugin_dir,
)
from physplot.execution import SKIP_DISABLED, STATUS_FAILED, STATUS_OK, STATUS_SKIPPED, first_failure
from physplot.workflow import discover_protocol_modules, load_workflow, load_workflow_source
from physplot.steps import STEP_TYPES
from physplot.steps import (
    CalculateColumnStep,
    DeleteColumnsStep,
    DeleteRowsStep,
    LoadDataStep,
    PlotModuleStep,
    RenameColumnStep,
    SetCellValueStep,
    SetRoleStep,
    AssignGroupsStep,
    TransformColumnStep,
)

from physplot_gui.app.gui_state import GuiState
from physplot_gui.app.mode_manager import ModeManager
from physplot_gui.app.plugin_discovery import discover_fileloaders, discover_functions, discover_loader_plotters
from physplot_gui.fit_styles import list_fit_style_presets
from physplot_gui.plot_styles import apply_style_module, list_style_modules
from physplot_gui.widgets.inline_text_edit import InlineTextEditor
from physplot_gui.widgets.group_setup import GroupSetupDialog
from physplot_gui.style.theme import APP_STYLESHEET
from physplot_gui.widgets.central_table import CentralTable
from physplot_gui.widgets.mode_switcher import ModeSwitcher
from physplot_gui.widgets.status_bar import PhysPlotStatusBar
from physplot_gui.widgets.step_editor import StepEditorDialog, choose_step_type


LOGO_WIDE = Path(__file__).resolve().parents[2] / "physplot" / "inc" / "PhysPlotWide1.png"
LOGO_ICON = Path(__file__).resolve().parents[2] / "physplot" / "inc" / "PhysPlot.png"
LSF_LOGO = Path(__file__).resolve().parents[2] / "physplot" / "inc" / "lsf.jpeg"
PHYSLAB_LOGO = Path(__file__).resolve().parents[2] / "physplot" / "inc" / "physlab.png"
FIGUREFORGE_PLUGIN_DIR = bundled_plugin_dir("figureforge_plugins")


def fit_window_to_screen(window, width: int, height: int, *, center: bool = False) -> None:
    """Resize ``window`` to ``width`` x ``height``, but never larger than the usable screen.

    The usable screen is the one holding the window (the primary screen before it is shown),
    without the menu bar and Dock. With ``center`` the window is also moved fully on screen,
    so its bottom controls are not hidden under the Dock on a laptop display.
    """
    screen = None
    try:
        screen = window.screen() or QtGui.QGuiApplication.primaryScreen()
    except Exception:
        screen = QtGui.QGuiApplication.primaryScreen()
    if screen is None:
        window.resize(width, height)
        return
    area = screen.availableGeometry()
    margin = 16
    width = max(window.minimumWidth(), min(width, area.width() - 2 * margin))
    height = max(window.minimumHeight(), min(height, area.height() - 2 * margin))
    window.resize(width, height)
    if center:
        window.move(
            area.x() + max(0, (area.width() - width) // 2),
            area.y() + max(0, min(margin, area.height() - height)),
        )
#: PhysPlot's own copy of FigureForge (the Figure Editor), on the same PyQt6 as the rest of
#: the GUI.
FIGURE_EDITOR_PACKAGE_DIR = Path(__file__).resolve().parents[1] / "figure_editor"


def figure_editor_version() -> str:
    """Return ``__version__`` of PhysPlot's FigureForge copy without importing it."""
    match = re.search(r'__version__\s*=\s*"([^"]+)"', (FIGURE_EDITOR_PACKAGE_DIR / "__init__.py").read_text())
    return match.group(1) if match else "0"


# Menu labels and descriptions for built-in transformations; sequences keep the
# function names, so relabelling here never breaks saved protocols.
BUILTIN_FUNCTIONS = {
    "identity": ("identity", "Copy the column, then add the value."),
    "normalize_max": ("normalize_max", "Divide by the column's largest absolute value."),
    "multiply": ("multiply", "Multiply by the factor in the value box."),
    "add": ("add", "Add the value."),
    "subtract": ("subtract", "Subtract the value."),
    "divide": ("divide", "Divide by the divisor in the value box."),
    "log": ("log", "Natural logarithm (ln)."),
    "log10": ("log10", "Base-10 logarithm."),
    "baseline_subtract": (
        "subtract first value",
        "Subtract the column's first value (one constant). For background removal use XRD: Baseline Remove.",
    ),
}


#: Role labels by the keys ``SetRoleStep`` stores (the inverse of ``MainWindow._role_key``).
ROLE_LABELS = {
    "x": "X",
    "y": "Y",
    "xerr": "X Error",
    "yerr": "Y Error",
    "group": "Group",
    "label": "Label",
    "batch_key": "Batch Key",
    "fit_weight": "Fit Weight",
    "y2": "Y2",
    "z": "Z",
    "u": "U",
    "v": "V",
    "w": "W",
    "ignore": "Ignore",
}


#: Roles that feed a plot's axes or error bars; a plot type that does not read one clears it.
DATA_ROLES = {"X", "Y", "Y2", "Z", "U", "V", "W", "X Error", "Y Error"}


#: File types the built-in loaders read, listed first in the *Import Data* dialog.
BUILT_IN_DATA_EXTENSIONS = [".csv", ".txt", ".dat", ".tsv", ".msa", ".xls", ".xlsx", ".xrdml"]


def reports_data_warnings(method):
    """Run a window action and show the data warnings it raised (empty cells, log of 0, ...).

    The messages are kept in ``MainWindow.data_warnings`` and shown by
    :meth:`MainWindow._show_data_warnings`.
    """

    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        with collect_data_warnings() as messages:
            result = method(self, *args, **kwargs)
        self._show_data_warnings(messages)
        return result

    return wrapper


def data_file_filter() -> str:
    """Return the *Import Data* dialog filter: built-in types plus loader-plugin types.

    Every extension a loader plugin declares in ``FILE_EXTENSIONS`` (for example
    ``.ras`` or ``.jdx``) is added, so a file a plugin can read is listed without
    switching the dialog to *All Files*.

    :returns: A Qt name filter such as ``"Data Files (*.csv ... *.ras);;All Files (*)"``.
    """
    extensions = data_file_extensions()
    return f"Data Files ({' '.join('*' + ext for ext in extensions)});;All Files (*)"


def data_file_extensions() -> list[str]:
    """Return every extension PhysPlot can open: built-in types, then loader-plugin types.

    The installers register these with the operating system so *Open With > PhysPlot*
    appears when a data file is right-clicked.
    """
    extensions = list(BUILT_IN_DATA_EXTENSIONS)
    extensions += sorted(ext for ext in plugin_extensions() if ext not in extensions)
    return extensions


def loader_label(step) -> str:
    """Return the *Data Loader* menu label for a recorded ``LoadDataStep``.

    A loader plugin is named by its ``DISPLAY_NAME`` (matched on the plugin file name, or the
    file name itself when the plugin is missing); a built-in loader by its menu name, for
    example ``"auto"`` becomes "Auto Loader". This is the text a live import records, so rows
    rebuilt from a saved sequence read the same as the rows recorded while working.

    :param step: The ``LoadDataStep``.
    :returns: The loader label.
    """
    if step.loader_plugin:
        stem = Path(str(step.loader_plugin)).stem
        for entry in discover_fileloaders():
            if Path(str(entry.get("path", ""))).stem == stem:
                return entry.get("display_name") or stem
        return stem
    names = {loader.loader_id: loader.name for loader in list_loaders()}
    return names.get(step.loader or "auto", str(step.loader))


def transform_label(function_name: str) -> str:
    """Return the protocol-row text for a transformation, as a live *Apply* records it.

    Built-in transformations keep their backend name (``normalize_max``); a plugin from
    ``config/transformations`` is shown by its ``DISPLAY_NAME`` (``14_xrd_baseline_remove``
    becomes "XRD: Baseline Remove"). An unknown name is returned unchanged.

    :param function_name: The recorded ``function_name``.
    :returns: The row text.
    """
    if function_name in BUILTIN_FUNCTIONS or function_name in list_transforms():
        return function_name
    for entry in discover_functions():
        if entry.get("name") == function_name:
            return entry.get("display_name") or function_name
    return function_name


def plot_details(plotter_id: str, plot_type: str | None, fit_config=None) -> str:
    """Return the *Details* text of a Generate Plot row, for example "Create line line".

    :param plotter_id: The plotter module id.
    :param plot_type: The plot type, or ``None`` for the plotter's default.
    :param fit_config: The step's ``lsq_fit`` settings; an enabled fit adds " with LSQ fit".
    :returns: The row text.
    """
    details = f"Create {plotter_id} {plot_type or ''}".strip()
    if isinstance(fit_config, dict) and fit_config.get("enabled", True):
        details += " with LSQ fit"
    return details


def figureforge_plugin_dirs() -> list[Path]:
    """Return the Figure Editor plugin folders in copy order: bundled first, then per-user.

    :func:`physplot.user_paths.plugin_search_dirs` lists the per-user
    ``Documents/PhysPlot/config/figureforge_plugins`` folder (or the one under
    ``PHYSPLOT_USER_DIR``) before the bundled ``config/figureforge_plugins`` folder. This
    function reverses that order because the Figure Editor loads the folders one after another:
    a per-user plugin file with the same name as a bundled one is loaded last and so replaces
    it. Folders are returned whether or not they exist; the caller
    skips missing ones.

    :returns: The plugin folders, bundled folder first.
    """
    return list(reversed(plugin_search_dirs("figureforge_plugins")))


class _UpdateChecker(QtCore.QObject):
    """Runs :func:`physplot_gui.app.updates.check_for_update` in a background thread."""

    finished = QtCore.pyqtSignal(object)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, channel: str):
        super().__init__()
        self.channel = channel

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        try:
            self.finished.emit(updates.check_for_update(self.channel))
        except Exception as exc:  # network errors, GitHub rate limits
            self.failed.emit(str(exc))


class MainWindow(QtWidgets.QMainWindow):
    """Show the PhysPlot window and route every user action to the backend.

    ``MainWindow`` is the main window of the GUI. See the module documentation above
    for the layout sketch, the complete menu bar and the flow from a click to a recorded
    protocol step.

    **Responsibilities**

    * Build the window: native menu bar, branded header with the mode switcher, the central
      spreadsheet, the lower Simple/Advanced panel stack and the status bar.
    * Act as the ``actions`` object of the panels. ``ModeManager(self)`` passes this window to
      :class:`~physplot_gui.panels.simple_mode_panel.SimpleModePanel` and
      :class:`~physplot_gui.panels.advanced_mode_panel.AdvancedModePanel` (and from there to
      the Build Protocol, Run Sequence and Bulk Run widgets). Those panels call its public
      methods directly, for example :meth:`import_data`, :meth:`apply_backend_transform`,
      :meth:`generate_module_plot`, :meth:`apply_current_sequence` and
      :meth:`run_bulk_workflow`, and fill their dropdowns from the ``*_entries`` methods.
    * Turn each action into calls on the backend :class:`physplot.PhysPlot` (``state.pp``) and
      record it as a protocol step with :meth:`_append_sequence`.
    * Keep every widget in step with the backend after each action (:meth:`_refresh_all`).
    * Open plot windows (an in-app Matplotlib dialog and, from it, the Figure Editor) and
      report errors (:meth:`_error`).

    **Attributes**

    ``state``
        The :class:`~physplot_gui.app.gui_state.GuiState`: the backend ``pp``, the protocol
        rows ``timeline``, the display list ``transformations``, the current ``mode``, the
        loaded data file ``current_file`` and the saved or imported sequence file
        ``workflow_file``.
    ``central_table``
        The :class:`~physplot_gui.widgets.central_table.CentralTable` spreadsheet with the role
        dropdown row.
    ``mode_manager``
        The :class:`~physplot_gui.app.mode_manager.ModeManager`. ``mode_manager.stack`` is the
        lower ``QStackedWidget`` and ``mode_manager.panels`` maps ``"Simple"`` and
        ``"Advanced"`` to the panel widgets.
    ``mode_switcher``
        The :class:`~physplot_gui.widgets.mode_switcher.ModeSwitcher` on the right of the
        header (created by :meth:`_header`).
    ``status``
        The :class:`~physplot_gui.widgets.status_bar.PhysPlotStatusBar` at the bottom.
    ``file_menu``, ``protocol_menu``, ``view_menu``, ``plot_menu``, ``help_menu``
        The ``QMenu`` objects of the native menu bar. ``protocol_modules_menu`` is the
        *Protocol > Insert Protocol Module* submenu.
    ``last_error``
        ``(title, exception)`` of the most recent error passed to :meth:`_error`, or ``None``.
        Tests read it because no dialog is shown on the ``offscreen`` platform.
    ``_active_loader_entry``
        The loader-plugin entry used for the last import, or ``None`` after a built-in loader
        or :meth:`new_table`. Plotters declared by that plugin are added to the Plotter Module
        list by :meth:`plotter_entries`.
    ``_custom_plotters``
        Loader-declared callable plotters by their ``"loader:<id>"`` identifier, rebuilt by
        :meth:`plotter_entries`.

    Attributes created on first use: ``_figure_editors`` (open Figure Editor windows by
    figure), ``_plot_editor`` (the plot window) and ``_plot_canvases`` (plot tab canvases).

    **Signals connected**

    * ``mode_switcher.mode_changed`` to ``mode_manager.set_mode`` (header buttons).
    * ``mode_manager.mode_changed`` to :meth:`_mode_changed`.
    * ``central_table.role_changed`` to :meth:`set_column_role`.
    * ``central_table.column_renamed`` to :meth:`rename_column`.
    * ``central_table.cell_value_changed`` to :meth:`record_cell_edit`.
    * ``central_table.rows_deleted`` to :meth:`record_row_delete`.
    * ``central_table.columns_deleted`` to :meth:`record_column_delete`.
    * ``central_table.table_edited`` to :meth:`sync_table_to_backend`.
    * Each menu action's ``triggered`` signal to its handler (see :meth:`_build_menu_bar`).
    """
    def __init__(self, parent=None):
        """Create the window, its widgets and an empty "Untitled" table.

        Creates a fresh :class:`~physplot_gui.app.gui_state.GuiState`, and with it a new backend
        :class:`physplot.PhysPlot` with an empty sequence. Makes sure the per-user
        ``Documents/PhysPlot/config/<folder>`` tree exists
        (:func:`physplot.user_paths.ensure_user_physplot_dirs`, which skips folders it is not
        allowed to create). Sets the window title "PhysPlot", a 1500 x 900 px size, the
        application style sheet and the PhysPlot window icon (when the image exists). Then it
        builds the UI (:meth:`_build_ui`), loads a blank 17 x 19 table
        (:meth:`_bootstrap_blank_table`) and refreshes every panel (:meth:`_refresh_all`).

        The window is not shown here; :func:`physplot_gui.app.runner.run_app` shows it. Nothing
        is recorded in the protocol.

        :param parent: Optional parent widget, passed on to ``QMainWindow``.
        """
        super().__init__(parent)
        self.state = GuiState()
        self._active_loader_entry = None
        self._custom_plotters: dict[str, dict] = {}
        self.last_error: tuple[str, Exception] | None = None
        self.data_warnings: list[str] = []
        ensure_user_physplot_dirs()
        self.setWindowTitle("PhysPlot")
        fit_window_to_screen(self, 1500, 900)
        from physplot_gui.widgets.accessibility import style_window

        style_window(self, APP_STYLESHEET)
        if LOGO_ICON.exists():
            self.setWindowIcon(QtGui.QIcon(str(LOGO_ICON)))
        self.setAcceptDrops(True)
        self._build_ui()
        self._bootstrap_blank_table()
        self.sheets = [{"name": "Table1", "state": self.state}]
        self._sheet_index = 0
        self.sheet_bar.add_tab("Table1")
        self._refresh_all()
        # macOS hides a top-level menu that is empty, so fill them once now (they refresh when opened)
        self._fill_data_menu()
        self._fill_transform_menu()
        self._fill_choose_plot_menu()

    def _build_ui(self) -> None:
        """Assemble the menu bar and the central widget, top to bottom.

        Builds the native menu bar (:meth:`_build_menu_bar`), then a root widget with a vertical
        layout (margins 12/8/12/0 px, spacing 7 px) containing, in order:

        1. The header from :meth:`_header` (logos and mode switcher), followed by a 10 px gap.
           The :class:`~physplot_gui.app.mode_manager.ModeManager` is created just before it,
           with this window as the panels' ``actions`` object, because the header's switcher
           connects to ``mode_manager.set_mode``. ``mode_manager.mode_changed`` is connected to
           :meth:`_mode_changed`.
        2. The :class:`~physplot_gui.widgets.central_table.CentralTable` with stretch factor 1,
           so it takes all spare height. Its signals are connected here: ``role_changed`` to
           :meth:`set_column_role`, ``column_renamed`` to :meth:`rename_column`,
           ``cell_value_changed`` to :meth:`record_cell_edit`, ``rows_deleted`` to
           :meth:`record_row_delete`, ``columns_deleted`` to :meth:`record_column_delete` and
           ``table_edited`` to :meth:`sync_table_to_backend`.
        3. The lower mode panel stack (``mode_manager.stack``) with stretch factor 0; its height
           is set by the mode manager.
        4. The :class:`~physplot_gui.widgets.status_bar.PhysPlotStatusBar` (``self.status``).

        Called once from :meth:`__init__`.
        """
        self._build_menu_bar()
        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        layout = QtWidgets.QVBoxLayout(root)
        layout.setContentsMargins(12, 8, 12, 0)
        layout.setSpacing(7)
        self.mode_manager = ModeManager(self)
        self.mode_manager.mode_changed.connect(self._mode_changed)
        header_bar = QtWidgets.QFrame()
        header_bar.setObjectName("HeaderBar")
        header_layout = self._header()
        header_layout.setContentsMargins(14, 6, 14, 6)
        header_bar.setLayout(header_layout)
        layout.addWidget(header_bar)
        layout.addSpacing(2)
        self.central_table = CentralTable()
        self.central_table.role_changed.connect(self.set_column_role)
        self.central_table.column_renamed.connect(self.rename_column)
        self.central_table.cell_value_changed.connect(self.record_cell_edit)
        self.central_table.rows_deleted.connect(self.record_row_delete)
        self.central_table.columns_deleted.connect(self.record_column_delete)
        self.central_table.table_edited.connect(self.sync_table_to_backend)
        self.central_table.table_edited.connect(self._schedule_live)
        # Built-in tool areas: a side area right of the table (galleries, Apply forms, guides) and
        # a build area below it (the Pipeline Builder). Both are hidden until a tool opens there.
        self.side_stack = QtWidgets.QStackedWidget()
        self.side_stack.setMinimumWidth(300)
        self.side_stack.hide()
        self._side_current = None
        self.top_split = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.top_split.setChildrenCollapsible(False)
        from physplot_gui.widgets.sheet_bar import SheetBar

        self.sheet_bar = SheetBar()
        self.table_area = QtWidgets.QWidget()
        area = QtWidgets.QVBoxLayout(self.table_area)
        area.setContentsMargins(0, 0, 0, 0)
        area.setSpacing(0)
        area.addWidget(self.central_table, 1)
        area.addWidget(self.sheet_bar, 0)
        self.sheet_bar.current_changed.connect(self.switch_sheet)
        self.sheet_bar.add_requested.connect(lambda: self.new_sheet())
        self.sheet_bar.renamed.connect(self.rename_sheet)
        self.sheet_bar.delete_requested.connect(self.delete_sheet)
        self.sheet_bar.duplicate_requested.connect(self.duplicate_sheet)
        self.sheet_bar.export_requested.connect(self.export_sheet)
        # left to right: the tool panel (opens beside the sidebar), the table, the plot
        self.top_split.addWidget(self.side_stack)
        self.top_split.addWidget(self.table_area)
        self.top_split.setStretchFactor(0, 0)
        self.top_split.setStretchFactor(1, 1)
        self.top_split.splitterMoved.connect(lambda *_a: self._save_layout())
        self.work_split = QtWidgets.QSplitter(QtCore.Qt.Orientation.Vertical)
        self.work_split.setChildrenCollapsible(False)
        self.work_split.addWidget(self.top_split)
        self.work_split.setStretchFactor(0, 1)
        self.work_split.splitterMoved.connect(lambda *_a: self._save_layout())
        self._pipeline_editor = None
        body = QtWidgets.QHBoxLayout()
        body.setSpacing(6)
        body.addWidget(self._build_rail(), 0)
        body.addWidget(self.work_split, 1)
        layout.addLayout(body, 1)
        layout.addWidget(self.mode_manager.stack, 0)
        self.mode_manager.stack.hide()
        self.status = PhysPlotStatusBar()
        layout.addWidget(self.status)

    def _build_menu_bar(self) -> None:
        menu_bar = self.menuBar()

        self.file_menu = file_menu = menu_bar.addMenu("File")
        self._add_menu_action(file_menu, "Start here (guided)...", self.show_start_here, "Ctrl+Shift+N")
        file_menu.addSeparator()
        self._add_menu_action(file_menu, "Import Data...", lambda: self.import_data("auto"), "Ctrl+O")
        self._add_menu_action(file_menu, "Import Folder...", self.import_folder)
        self._add_menu_action(file_menu, "Export...", self.show_export_dialog, "Ctrl+E")
        file_menu.addSeparator()
        self._add_menu_action(file_menu, "Save everything as one shareable file...", self.save_recipe)
        self._add_menu_action(file_menu, "Open a shared file...", self.open_recipe)
        self._add_menu_action(file_menu, "Reopen my last plot after a crash", self.recover_autosave)
        file_menu.addSeparator()
        self._add_menu_action(file_menu, "Open Config Folder", self.open_user_config_folder)
        self._add_menu_action(file_menu, "Reload Config Modules", self.reload_config_modules, "Ctrl+Shift+R")

        self.edit_menu = menu_bar.addMenu("Edit")
        self._add_menu_action(self.edit_menu, "Transformation Builder...", self.show_pipeline_builder, "Ctrl+Shift+B")

        # The three working panels (1 Data Importer, 2 Mathematical Transformation, 3 Plotter
        # Module) are also reachable from the top bar. The menus fill themselves when opened,
        # so they always list the current loaders, transformations and plot types.
        self.data_menu = menu_bar.addMenu("Data")
        self.data_menu.aboutToShow.connect(self._fill_data_menu)
        self.transform_menu = menu_bar.addMenu("Transform")
        self.transform_menu.setToolTipsVisible(True)
        self.transform_menu.aboutToShow.connect(self._fill_transform_menu)

        self.protocol_menu = protocol_menu = menu_bar.addMenu("Protocol")
        self._add_menu_action(protocol_menu, "Import Sequence.py...", self.open_workflow)
        self._add_menu_action(protocol_menu, "Export Sequence.py...", self.save_workflow, "Ctrl+S")
        self._add_menu_action(protocol_menu, "Apply This Sequence", self.apply_current_sequence, "Ctrl+R")
        self._add_menu_action(protocol_menu, "Copy Sequence Code", self.copy_workflow_script)
        self._add_menu_action(protocol_menu, "Clear Sequence", self.clear_recording)
        protocol_menu.addSeparator()
        self._add_menu_action(
            protocol_menu, "Insert Step...", lambda: self.insert_step_dialog(after_row=self._selected_timeline_row())
        )
        self.protocol_modules_menu = protocol_menu.addMenu("Insert Protocol Module")
        self._populate_protocol_modules_menu()

        self.view_menu = view_menu = menu_bar.addMenu("View")

        from physplot_gui.widgets import accessibility

        view_menu.addSeparator()
        panels_action = self._add_menu_action(view_menu, "Show the bottom panels",
                                              lambda: self._set_panels_wanted(panels_action.isChecked()))
        panels_action.setCheckable(True)
        panels_action.setChecked(False)
        self._panels_action = panels_action
        classic = self._add_menu_action(
            view_menu, "Classic plot window (original manner)",
            lambda: QtCore.QSettings("PhysLab", "PhysPlot").setValue("plot/classic", "true" if classic.isChecked() else "false"))
        classic.setCheckable(True)
        classic.setChecked(str(QtCore.QSettings("PhysLab", "PhysPlot").value("plot/classic", "false")).lower() == "true")
        classic.setToolTip("On: clicking a part only selects it, as in the original plotting window: no floating bar, "
                           "no right-click menu. Undo and the other features stay in the menus.")
        self._add_menu_action(view_menu, "Bigger text", lambda: accessibility.set_text_scale(+1), "Ctrl+=")
        self._add_menu_action(view_menu, "Smaller text", lambda: accessibility.set_text_scale(-1), "Ctrl+-")
        contrast = self._add_menu_action(view_menu, "High contrast",
                                         lambda: accessibility.set_high_contrast(contrast.isChecked()))
        contrast.setCheckable(True)
        contrast.setChecked(accessibility.is_high_contrast())

        self.plot_menu = plot_menu = menu_bar.addMenu("Plot")
        self._add_menu_action(plot_menu, "Help me draw a plot...", self.show_plot_guide, "Ctrl+Shift+G")
        self._add_menu_action(plot_menu, "All kinds of plots (gallery)...", self.show_plot_chooser, "Ctrl+Shift+Alt+G")
        self.choose_plot_menu = plot_menu.addMenu("Choose a plot")
        self.choose_plot_menu.aboutToShow.connect(self._fill_choose_plot_menu)
        self._add_menu_action(plot_menu, "Generate Plot", self.generate_plot, "Ctrl+G")
        self._add_menu_action(plot_menu, "Update Integrated Preview", self.generate_integrated_plot)
        plot_menu.addSeparator()
        # Figure templates and fit-line presets live here, not in the Plotter Module panel.
        self.template_menu = plot_menu.addMenu("Figure Template")
        self.fit_style_menu = plot_menu.addMenu("Fit Line Style")
        self._template_path = None
        self._populate_template_menu()
        self._populate_fit_style_menu()

        self.help_menu = help_menu = menu_bar.addMenu("Help")
        self._add_menu_action(help_menu, "Documentation", lambda: self._open_url("https://physplot.readthedocs.io/en/latest/"))
        self._add_menu_action(help_menu, "GitHub Repository", lambda: self._open_url("https://github.com/MShirazAhmad/PhysPlot"))
        self._add_menu_action(help_menu, "Report Issues or Bugs", lambda: self._open_url("https://github.com/MShirazAhmad/PhysPlot/issues"))
        accessibility.enable_help_mode(self)
        help_menu.addSeparator()
        self._add_menu_action(help_menu, "Check for Updates…", lambda: self.check_for_updates(manual=True))
        settings = QtCore.QSettings("PhysLab", "PhysPlot")
        self.auto_update_action = self._add_menu_action(
            help_menu, "Check for Updates Automatically", lambda: settings.setValue(
                "updates/auto_check", self.auto_update_action.isChecked()
            )
        )
        self.auto_update_action.setCheckable(True)
        self.auto_update_action.setChecked(str(settings.value("updates/auto_check", True)).lower() in ("true", "1"))
        channel_menu = help_menu.addMenu("Update Channel")
        channel_group = QtGui.QActionGroup(self)
        current_channel = self.update_channel()
        for ref, label, description in updates.CHANNELS:
            action = channel_menu.addAction(f"{label} ({ref})")
            action.setToolTip(description)
            action.setCheckable(True)
            action.setChecked(ref == current_channel)
            action.triggered.connect(lambda checked=False, ref=ref: self.set_update_channel(ref))
            channel_group.addAction(action)
        channel_menu.setToolTipsVisible(True)
        help_menu.addSeparator()
        self._add_menu_action(help_menu, "About PhysPlot", self.show_about_dialog, menu_role=QtGui.QAction.AboutRole)

    # --- updates ------------------------------------------------------------------------

    def update_channel(self) -> str:
        """The branch PhysPlot updates from: the saved choice, else the installed branch."""
        settings = QtCore.QSettings("PhysLab", "PhysPlot")
        saved = settings.value("updates/channel", "")
        if saved not in updates.CHANNEL_LABELS:
            return updates.installed_channel()
        # A choice made before the installer last ran (another copy, or a re-install of another
        # version) no longer applies: the installed version wins until the user picks again.
        chosen_at = float(settings.value("updates/channel_set", 0) or 0)
        installed_at = updates.install_time()
        if installed_at is not None and installed_at > chosen_at and updates.installed_channel() != saved:
            return updates.installed_channel()
        return saved

    def set_update_channel(self, channel: str) -> None:
        """Follow ``channel`` (main, indevelopment or test) and check it now."""
        settings = QtCore.QSettings("PhysLab", "PhysPlot")
        settings.setValue("updates/channel", channel)
        settings.setValue("updates/channel_set", time.time())
        self.status.set_message(f"Update channel: {updates.CHANNEL_LABELS[channel]} ({channel})")
        self.check_for_updates(manual=True)

    def schedule_update_check(self, delay_ms: int = 5000) -> None:
        """Check for updates in the background after start-up (at most once a day).

        Called by ``run_app``. Skipped when *Check for Updates Automatically* is off, when
        the last check was less than a day ago, and for off-screen runs (tests).
        """
        settings = QtCore.QSettings("PhysLab", "PhysPlot")
        if os.environ.get("QT_QPA_PLATFORM") == "offscreen" or not self.auto_update_action.isChecked():
            return
        if not updates.check_due(settings.value("updates/last_check", 0)):
            return
        QtCore.QTimer.singleShot(delay_ms, lambda: self.check_for_updates(manual=False))

    def check_for_updates(self, manual: bool = True) -> None:
        """Ask GitHub for the newest commit on the update channel, without blocking the UI.

        *Help > Check for Updates…* (``manual``) always reports the result; the automatic
        check only speaks up when an update is available that was not skipped.
        """
        channel = self.update_channel()
        if manual:
            self.status.set_message(f"Checking for updates ({updates.CHANNEL_LABELS[channel]})…")
        checker = _UpdateChecker(channel)
        checker.finished.connect(lambda info: self._update_check_finished(info, manual))
        checker.failed.connect(lambda message: self._update_check_failed(message, manual))
        self._update_checker = checker  # keep a reference until it reports back
        checker.start()

    def _update_check_failed(self, message: str, manual: bool) -> None:
        if manual:
            self.status.set_message("Update check failed")
            QtWidgets.QMessageBox.warning(
                self, "Check for Updates", f"Could not reach GitHub to check for updates.\n\n{message}"
            )

    def _update_check_finished(self, info, manual: bool) -> None:
        settings = QtCore.QSettings("PhysLab", "PhysPlot")
        settings.setValue("updates/last_check", time.time())
        label = f"{updates.CHANNEL_LABELS[info.channel]} ({info.channel})"
        if not info.available:
            self.status.set_message(f"PhysPlot is up to date ({label})")
            if manual:
                QtWidgets.QMessageBox.information(
                    self, "Check for Updates", f"PhysPlot is up to date on the {label} channel."
                )
            return
        if not manual and settings.value("updates/skipped", "") == info.latest_commit:
            return
        self.status.set_message(f"Update available ({label})")
        first_line = info.latest_message.splitlines()[0] if info.latest_message else ""
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle("PhysPlot Update")
        box.setIcon(QtWidgets.QMessageBox.Icon.Information)
        box.setText(f"A PhysPlot update is available on the {label} channel.")
        details = (
            f"Latest: {first_line}\n"
            f"Commit {info.latest_commit[:7]}, {info.latest_date[:10]}\n"
            f"Installed: {info.installed_commit[:7] if info.installed_commit else 'another channel or unknown'}"
        )
        if info.installed_by_installer:
            box.setInformativeText(
                details + "\n\nInstall Update closes PhysPlot, updates it in a new window and "
                "reopens it (a few minutes). Save your work first."
            )
            install = box.addButton("Install Update", QtWidgets.QMessageBox.ButtonRole.AcceptRole)
            skip = box.addButton("Skip This Update", QtWidgets.QMessageBox.ButtonRole.RejectRole)
            box.addButton("Later", QtWidgets.QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(install)
            box.exec()
            if box.clickedButton() is install:
                self.install_update(info.channel)
            elif box.clickedButton() is skip:
                settings.setValue("updates/skipped", info.latest_commit)
        else:
            box.setInformativeText(
                details + "\n\nPhysPlot runs from a source checkout, so update it with git:\n"
                f"git pull origin {info.channel}"
            )
            box.exec()

    def install_update(self, channel: str) -> None:
        """Start the installer for ``channel`` in its own window, then quit PhysPlot."""
        try:
            updates.launch_installer(channel)
        except Exception as exc:
            self._error("Install update failed", exc)
            return
        self.status.set_message("Installing update…")
        QtCore.QTimer.singleShot(500, QtWidgets.QApplication.instance().quit)

    def _add_menu_action(self, menu, text: str, callback, shortcut: str | None = None, menu_role=None):
        action = QtWidgets.QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        if menu_role is not None:
            action.setMenuRole(menu_role)
        action.triggered.connect(lambda checked=False: callback())
        menu.addAction(action)
        return action

    def _populate_protocol_modules_menu(self) -> None:
        menu = self.protocol_modules_menu
        menu.clear()
        entries = discover_protocol_modules()
        if not entries:
            placeholder = menu.addAction("No protocol modules in config/protocol_modules")
            placeholder.setEnabled(False)
            return
        for entry in entries:
            action = self._add_menu_action(
                menu,
                entry["display_name"],
                lambda path=entry["path"]: self.insert_protocol_module(path, after_row=self._selected_timeline_row()),
            )
            if entry.get("description"):
                action.setStatusTip(entry["description"])
                action.setToolTip(entry["description"])

    def insert_protocol_module(self, path, after_row: int | None = None) -> None:
        """Insert a reusable protocol module after ``after_row`` (default: append)."""
        try:
            steps = load_workflow(path)
        except Exception as exc:
            self._error("Insert protocol module failed", exc)
            return
        self.insert_steps(steps, after_row=after_row, message=f"Inserted protocol module {Path(path).stem}")

    def _populate_template_menu(self) -> None:
        """Fill *Plot > Figure Template*: *None*, every template in ``config/templates``, Reload.

        The checked entry is applied to every plot drawn afterwards; the choice is kept by
        file path across reloads (falling back to *None* when the file is gone).
        """
        menu = self.template_menu
        menu.clear()
        group = QtGui.QActionGroup(menu)
        entries = self.style_module_entries()
        paths = {str(entry["path"]) for entry in entries if entry["path"]}
        if self._template_path and str(self._template_path) not in paths:
            self._template_path = None
        for entry in entries:
            path = str(entry["path"]) if entry["path"] else None
            action = menu.addAction(entry["name"])
            action.setCheckable(True)
            action.setChecked(path == (str(self._template_path) if self._template_path else None))
            action.triggered.connect(lambda checked=False, path=path: self.set_template_path(path))
            group.addAction(action)
        menu.addSeparator()
        menu.addAction("Reload Templates", self._populate_template_menu).setToolTip("Re-scan config/templates")
        menu.setToolTipsVisible(True)

    def set_template_path(self, path) -> None:
        """Apply the figure template at ``path`` (``None``: no template) to the next plots."""
        self._template_path = str(path) if path else None
        name = Path(path).stem.replace("_", " ") if path else "None"
        self.status.set_message(f"Figure template: {name}")

    def current_template_path(self):
        """The template chosen in *Plot > Figure Template*, or ``None``."""
        return self._template_path

    def _populate_fit_style_menu(self) -> None:
        """Fill *Plot > Fit Line Style* with the presets in ``config/figureforge_fit_styles``.

        Choosing one copies its label, line style, width and legend setting into Simple
        Mode's **Fit Line** controls, where they stay editable.
        """
        menu = self.fit_style_menu
        menu.clear()
        # A preset that only repeats the Fit Line defaults changes nothing (the bundled
        # "Default LSQ Fit" is exactly the defaults: dashed, width 2, no label, legend on),
        # so it is not offered; with no other preset the menu is hidden (tester feedback 6).
        presets = [p for p in list_fit_style_presets() if not self._same_as_fit_defaults(p.get("style"))]
        menu.menuAction().setVisible(bool(presets))
        for preset in presets:
            action = menu.addAction(preset["name"])
            action.triggered.connect(lambda checked=False, style=preset.get("style"): self.apply_fit_style(style))
        if not presets:
            menu.addAction("(no presets in config/figureforge_fit_styles)").setEnabled(False)
        menu.addSeparator()
        menu.addAction("Reload Fit Line Styles", self._populate_fit_style_menu).setToolTip(
            "Re-scan config/figureforge_fit_styles"
        )
        menu.setToolTipsVisible(True)

    @staticmethod
    def _same_as_fit_defaults(style: dict | None) -> bool:
        """True when a fit-line preset holds exactly the Fit Line defaults of the Plotter panel."""
        style = style or {}
        try:
            width = float(style.get("line_width", 2.0))
        except (TypeError, ValueError):
            return False
        return (str(style.get("label", "")) == "" and str(style.get("line_style", "--")) == "--"
                and abs(width - 2.0) < 1e-9 and bool(style.get("show_legend", True)))

    def apply_fit_style(self, style: dict | None) -> None:
        """Copy a fit-style preset into Simple Mode's Fit Line controls."""
        panel = self.mode_manager.panels.get("Simple")
        if hasattr(panel, "apply_fit_style"):
            panel.apply_fit_style(style)
            self.status.set_message("Fit line style applied")

    def open_user_config_folder(self) -> None:
        root = ensure_user_physplot_dirs() / "config"
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(root)))

    def reload_config_modules(self) -> None:
        """Re-scan every ``config/`` folder without restarting the application."""
        ensure_user_physplot_dirs()
        self._populate_protocol_modules_menu()
        self._populate_template_menu()
        self._populate_fit_style_menu()
        for panel in self.mode_manager.panels.values():
            if hasattr(panel, "refresh_plugins"):
                panel.refresh_plugins()
        self._refresh_all()
        self.status.set_message(f"Reloaded config modules from {user_physplot_dir() / 'config'}")

    def _header(self):
        """Build the branded header row and create the mode switcher.

        The header is a three-column grid:

        * Left: the LSF logo (72 px high) and the PhysLab logo (46 px high), left-aligned. A
          logo whose image file is missing is left out.
        * Centre: the wide PhysPlot logo (72 px high). When ``PhysPlotWide1.png`` is missing, a
          bold "PhysPlot" title with the blue subtitle "Advanced Plotting Made Simple" is shown
          instead.
        * Right: the :class:`~physplot_gui.widgets.mode_switcher.ModeSwitcher` ("Mode:" with
          *Simple* and *Advanced* buttons), stored as ``self.mode_switcher``. Its
          ``mode_changed`` signal is connected to ``mode_manager.set_mode``, so
          ``self.mode_manager`` must exist before this method runs.

        The left and right columns get equal stretch and the centre none, which keeps the
        PhysPlot logo centred in the window.

        :returns: The ``QGridLayout``, which :meth:`_build_ui` adds to the root layout.
        """
        header = QtWidgets.QGridLayout()
        header.setContentsMargins(4, 0, 4, 0)
        header.setHorizontalSpacing(12)

        left_logos = QtWidgets.QHBoxLayout()
        left_logos.setContentsMargins(0, 0, 0, 0)
        left_logos.setSpacing(10)
        for path, height in ((LSF_LOGO, 46), (PHYSLAB_LOGO, 30)):
            label = self._logo_label(path, height)
            if label is not None:
                left_logos.addWidget(label)
        left_logos.addStretch(1)

        title_wrap = QtWidgets.QHBoxLayout()
        title_wrap.setContentsMargins(0, 0, 0, 0)
        if LOGO_WIDE.exists():
            logo = self._logo_label(LOGO_WIDE, 46)
            if logo is not None:
                title_wrap.addWidget(logo)
        else:
            labels = QtWidgets.QVBoxLayout()
            title = QtWidgets.QLabel("PhysPlot")
            title.setStyleSheet("font-size:30px;font-weight:800;color:#0f172a;")
            subtitle = QtWidgets.QLabel("Advanced Plotting Made Simple")
            subtitle.setStyleSheet("color:#0b65d8;font-weight:600;")
            labels.addWidget(title, alignment=QtCore.Qt.AlignCenter)
            labels.addWidget(subtitle, alignment=QtCore.Qt.AlignCenter)
            title_wrap.addLayout(labels)

        self.mode_switcher = ModeSwitcher()
        self.mode_switcher.mode_changed.connect(self.mode_manager.set_mode)

        header.addLayout(left_logos, 0, 0, alignment=QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        header.addLayout(title_wrap, 0, 1, alignment=QtCore.Qt.AlignCenter)
        header.addWidget(self.mode_switcher, 0, 2, alignment=QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        header.setColumnStretch(0, 1)
        header.setColumnStretch(1, 0)
        header.setColumnStretch(2, 1)
        return header

    @staticmethod
    def _logo_label(path: Path, height: int):
        """Return a centred label showing an image scaled to a given height.

        The image is scaled with smooth transformation; its width follows from the aspect
        ratio. Used for the header logos and the About dialog icon.

        :param path: Image file to show.
        :param height: Height of the shown image in pixels.
        :returns: A ``QLabel`` with the scaled pixmap, or ``None`` when ``path`` does not exist.
        """
        if not path.exists():
            return None
        logo = QtWidgets.QLabel()
        logo.setAlignment(QtCore.Qt.AlignCenter)
        pixmap = QtGui.QPixmap(str(path))
        logo.setPixmap(pixmap.scaledToHeight(height, QtCore.Qt.SmoothTransformation))
        return logo

    def show_about_dialog(self) -> None:
        """Show the modal *About PhysPlot* dialog (Help > About PhysPlot).

        The dialog shows, top to bottom: the PhysPlot icon (64 px, when the image exists), the
        title "PhysPlot", the summary "Table-first scientific plotting and replayable workflow
        builder.", three links (Documentation on Read the Docs, GitHub Repository and Report
        issues or bugs) that open in the default browser, and a *Close* button. The call blocks
        until the dialog is closed. Nothing is recorded and the status bar is not changed.
        """
        about = QtWidgets.QDialog(self)
        about.setWindowTitle("About PhysPlot")
        about.setModal(True)
        layout = QtWidgets.QVBoxLayout(about)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)

        logo = self._logo_label(LOGO_ICON, 64)
        if logo is not None:
            layout.addWidget(logo, alignment=QtCore.Qt.AlignCenter)

        title = QtWidgets.QLabel("PhysPlot")
        title.setAlignment(QtCore.Qt.AlignCenter)
        title.setStyleSheet("font-size:22px;font-weight:800;color:#0f172a;")
        layout.addWidget(title)

        summary = QtWidgets.QLabel("Table-first scientific plotting and replayable workflow builder.")
        summary.setAlignment(QtCore.Qt.AlignCenter)
        summary.setWordWrap(True)
        layout.addWidget(summary)

        links = QtWidgets.QLabel(
            "<p><a href='https://physplot.readthedocs.io/en/latest/'>Documentation</a></p>"
            "<p><a href='https://github.com/MShirazAhmad/PhysPlot'>GitHub Repository</a></p>"
            "<p><a href='https://github.com/MShirazAhmad/PhysPlot/issues'>Report issues or bugs</a></p>"
        )
        links.setAlignment(QtCore.Qt.AlignCenter)
        links.setTextFormat(QtCore.Qt.RichText)
        links.setOpenExternalLinks(True)
        layout.addWidget(links)

        close_button = QtWidgets.QPushButton("Close")
        close_button.clicked.connect(about.accept)
        layout.addWidget(close_button, alignment=QtCore.Qt.AlignCenter)
        about.exec_()

    @staticmethod
    def _open_url(url: str) -> None:
        """Open a web address in the system's default browser.

        Used by the Help menu items *Documentation*, *GitHub Repository* and *Report Issues or
        Bugs*. The result of ``QDesktopServices.openUrl`` is ignored, so a failure to open the
        browser is not reported.

        :param url: The address to open.
        """
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(url))

    # tables (sheets) ----------------------------------------------------------------------------------

    def _unique_sheet_name(self, wanted: str | None = None) -> str:
        taken = {sheet["name"].lower() for sheet in self.sheets}
        if wanted:
            name, number = wanted, 2
            while name.lower() in taken:
                name, number = f"{wanted} ({number})", number + 1
            return name
        number = len(self.sheets) + 1
        while f"table{number}" in taken:
            number += 1
        return f"Table{number}"

    def new_sheet(self, df: pd.DataFrame | None = None, name: str | None = None, roles: dict | None = None) -> int:
        """Add a table (a blank one, or ``df``), name it Table2, Table3 ... and open it."""
        from .gui_state import GuiState

        state = GuiState()
        state.mode = self.state.mode
        if df is None:
            df = pd.DataFrame("", index=range(17), columns=[f"Column {i}" for i in range(1, 20)])
        sheet_name = self._unique_sheet_name(name)
        state.load_dataframe(df, name=sheet_name)
        for column, role in (roles or {}).items():
            if column in state.dataframe.columns and role and role != "Ignore":
                state.set_role(column, role)
        self.sheets.append({"name": sheet_name, "state": state})
        index = len(self.sheets) - 1
        self.sheet_bar.add_tab(sheet_name)
        self.switch_sheet(index)
        return index

    def switch_sheet(self, index: int) -> None:
        """Open table ``index``: every calculation, plot and export now works on it."""
        if not 0 <= index < len(self.sheets):
            return
        if index != getattr(self, "_sheet_index", 0):
            try:
                self.sync_table_to_backend()  # keep what was typed in the table being left
            except Exception:
                pass
            self._live_spec = None
            if self._side_current is not None:
                self.close_side_panel()  # galleries and forms hold the columns of the table they opened on
            self._sheet_index = index
            self.state = self.sheets[index]["state"]
            self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
            self._active_loader_entry = None
            self._refresh_all()
            self.status.set_message(f"{self.sheets[index]['name']} opened")
        self.sheet_bar.set_current(index)

    def rename_sheet(self, index: int, name: str) -> None:
        name = name.strip()
        if not name or not 0 <= index < len(self.sheets):
            return
        if any(i != index and s["name"].lower() == name.lower() for i, s in enumerate(self.sheets)):
            self.status.set_message(f"Another table is already called “{name}”.")
            return
        self.sheets[index]["name"] = name
        self.sheet_bar.set_name(index, name)
        self.status.set_message(f"Table renamed to {name}")

    def delete_sheet(self, index: int) -> None:
        if len(self.sheets) <= 1:
            self.status.set_message("Keep at least one table: this is the last one.")
            return
        sheet = self.sheets[index]
        filled = sheet["state"].row_count or (index == self._sheet_index and self.state.row_count)
        if filled:
            answer = QtWidgets.QMessageBox.question(
                self, "Delete table", f"Delete “{sheet['name']}” and its data? This cannot be undone.",
                QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
                QtWidgets.QMessageBox.StandardButton.No)
            if answer != QtWidgets.QMessageBox.StandardButton.Yes:
                return
        was_open = index == self._sheet_index
        self.sheets.pop(index)
        self.sheet_bar.remove_tab(index)
        if was_open:
            self._sheet_index = -1  # the table that was open is gone: nothing to save from it
            target = min(index, len(self.sheets) - 1)
            self.state = self.sheets[target]["state"]
            self._sheet_index = target
            self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
            self._live_spec = None
            self._refresh_all()
        else:
            self._sheet_index = self._sheet_index - 1 if index < self._sheet_index else self._sheet_index
        self.sheet_bar.set_current(self._sheet_index)

    def duplicate_sheet(self, index: int) -> None:
        if index == self._sheet_index:
            self.sync_table_to_backend()
        source = self.sheets[index]
        self.new_sheet(source["state"].dataframe.copy(), name=f"{source['name']} copy", roles=source["state"].roles)

    def sheet_frame(self, index: int) -> pd.DataFrame:
        """The data of table ``index`` without its blank padding rows and columns."""
        if index == self._sheet_index:
            self.sync_table_to_backend()
        frame = self.sheets[index]["state"].dataframe.copy()
        blank = frame.replace("", np.nan).isna().all(axis=0)
        frame = frame.loc[:, ~blank]
        keep = ~frame.replace("", np.nan).isna().all(axis=1)
        return frame.loc[keep]

    def show_export_dialog(self) -> None:
        """*File > Export...*: one window that says what can be saved (table, plot, steps, everything)."""
        from physplot_gui.widgets.export_dialog import show_export_dialog

        show_export_dialog(self)

    def export_sheet(self, index: int) -> None:
        """Save one table as .csv or .xlsx (its name becomes the suggested file name)."""
        frame = self.sheet_frame(index)
        name = self.sheets[index]["name"]
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export table", f"{name}.csv", "CSV (*.csv);;Excel (*.xlsx);;Tab separated (*.tsv)")
        if not path:
            return
        try:
            if path.lower().endswith(".xlsx"):
                frame.to_excel(path, index=False, sheet_name=name[:31])
            else:
                frame.to_csv(path, index=False, sep="\t" if path.lower().endswith(".tsv") else ",")
            self.status.set_message(f"{name} saved to {path}")
        except Exception as exc:
            self._error("Export failed", exc)

    def export_all_tables(self) -> None:
        """Save every table as a sheet of one Excel file."""
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Export all tables", "tables.xlsx", "Excel (*.xlsx)")
        if not path:
            return
        try:
            used = set()
            with pd.ExcelWriter(path) as writer:
                for index, sheet in enumerate(self.sheets):
                    title = re.sub(r"[\[\]:*?/\\]", "_", sheet["name"])[:31] or f"Table{index + 1}"
                    while title.lower() in used:
                        title = (title[:28] + f"_{index + 1}")[:31]
                    used.add(title.lower())
                    self.sheet_frame(index).to_excel(writer, index=False, sheet_name=title)
            self.status.set_message(f"{len(self.sheets)} table(s) saved to {path}")
        except Exception as exc:
            self._error("Export failed", exc)

    def import_tables_from_excel(self) -> None:
        """Open every sheet of an Excel file as its own table."""
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Import tables", "", "Excel (*.xlsx *.xls)")
        if not path:
            return
        try:
            book = pd.read_excel(path, sheet_name=None)
        except Exception as exc:
            self._error("Import failed", exc)
            return
        for name, frame in book.items():
            self.new_sheet(frame, name=str(name))
        self.status.set_message(f"{len(book)} table(s) imported from {Path(path).name}")

    def import_into_new_table(self, loader="auto") -> None:
        """Import a file into a new table, leaving the open one alone."""
        previous = self._sheet_index
        index = self.new_sheet()
        before = self.state.current_file
        self.import_data(loader)
        if self.state.current_file == before:  # cancelled or failed: take the empty table away again
            self.sheets.pop(index)
            self.sheet_bar.remove_tab(index)
            self._sheet_index = -1
            self.state = self.sheets[previous]["state"]
            self._sheet_index = previous
            self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
            self.sheet_bar.set_current(previous)
            self._refresh_all()
        else:
            if self.state.current_file is not None:  # the table takes the file's name
                self.rename_sheet(index, self._unique_sheet_name(self.state.current_file.stem))

    def _bootstrap_blank_table(self) -> None:
        """Load an empty 17-row by 19-column table as the "Untitled" dataset.

        The columns are named ``Column 1`` to ``Column 19`` and every cell is an empty string.
        The frame is loaded into the backend through the ``dataframe`` loader
        (:meth:`~physplot_gui.app.gui_state.GuiState.load_dataframe`) and shown in the central
        table with every role at ``Ignore``. Called once from :meth:`__init__`; nothing is
        recorded in the protocol.
        """
        df = pd.DataFrame("", index=range(17), columns=[f"Column {i}" for i in range(1, 20)])
        self.state.load_dataframe(df, name="Untitled")
        self.central_table.set_dataframe(df, self.state.roles)

    def discover_function_entries(self) -> list[dict]:
        """Return the transformation plugins in ``config/transformations``, or a placeholder.

        No control in the bundled panels calls this method; the Simple Mode *Function* list
        comes from :meth:`simple_function_entries`.

        :returns: The entries from
            :func:`physplot_gui.app.plugin_discovery.discover_functions` (keys ``name``,
            ``display_name``, ``path`` and ``module``). When no plugin is found, a single
            placeholder ``{"display_name": "x", "path": None, "module": None}``.
        """
        entries = discover_functions()
        if not entries:
            entries = [{"display_name": "x", "path": None, "module": None}]
        return entries

    def discover_loader_entries(self) -> list[dict]:
        """Return the loader plugins in ``config/data_importers``, or an Auto Loader placeholder.

        No control in the bundled panels calls this method; the Simple Mode *Data Loader* list
        comes from :meth:`backend_loader_entries`.

        :returns: The entries from
            :func:`physplot_gui.app.plugin_discovery.discover_fileloaders` (keys
            ``display_name``, ``path`` and ``module``). When no plugin is found, a single entry
            ``{"display_name": "Auto Loader", "path": None, "module": None,
            "loader_id": "auto"}``.
        """
        entries = discover_fileloaders()
        if not entries:
            entries = [{"display_name": "Auto Loader", "path": None, "module": None, "loader_id": "auto"}]
        return entries

    def backend_loader_entries(self) -> list[dict]:
        """Return the entries of the Simple Mode *Data Loader* dropdown.

        The list starts with the built-in backend loaders in the order
        :func:`physplot.loaders.list_loaders` gives them (currently Auto Loader, CSV, TXT, Excel,
        Nanoindentation, XRDML and DataFrame loaders), each as ``{"display_name", "loader_id",
        "enabled"}``. ``enabled`` is ``False`` only for the internal ``dataframe`` loader, which
        the panel shows greyed out and :meth:`import_data` refuses. Loader plugins from
        ``config/data_importers`` follow, as returned by
        :func:`physplot_gui.app.plugin_discovery.discover_fileloaders` (``{"display_name",
        "path", "module"}``); the plugin files are imported again on every call.

        The panel stores each entry as item data and passes the selected one back to
        :meth:`import_data`. The list is also rebuilt after *File > Reload Config Modules*.

        :returns: The loader entries, built-in loaders first.
        """
        entries = [
            {"display_name": loader.name, "loader_id": loader.loader_id, "enabled": loader.loader_id != "dataframe"}
            for loader in list_loaders()
        ]
        entries.extend(discover_fileloaders())
        return entries

    def backend_transform_entries(self) -> list[str]:
        """Return the names of the built-in backend transformations.

        A thin wrapper around :func:`physplot.core.transformations.list_transforms`. No control
        in the bundled panels calls it; see :meth:`simple_function_entries` for the list the
        user sees.

        :returns: Backend function names such as ``"normalize_max"`` or ``"log10"``.
        """
        return list_transforms()

    def simple_function_entries(self) -> list[dict]:
        """Return the entries of the Simple Mode *Function* dropdown.

        The order is:

        1. ``identity`` followed by every built-in backend transformation from
           :func:`physplot.core.transformations.list_transforms`. Each becomes
           ``{"display_name", "function_name", "tooltip"}``, with the label and tooltip taken
           from :data:`BUILTIN_FUNCTIONS` (for example ``baseline_subtract`` is shown as
           "subtract first value"); a name missing from that table is shown as is, without a
           tooltip.
        2. Every transformation plugin from ``config/transformations``
           (:func:`physplot_gui.app.plugin_discovery.discover_functions`), keeping its
           ``name``, ``display_name``, ``path`` and ``module`` keys. Its tooltip is the first
           line of the plugin module's docstring followed by the file name in brackets, or just
           the file name when the module has no docstring.

        Labels are made unique: a plugin whose label is already taken is relabelled
        ``"<label> (<name>)"`` so it stays reachable, and any other repeated label is dropped
        (the first entry wins). The selected entry is passed back to
        :meth:`apply_backend_transform` when the user clicks *Apply*.

        :returns: The function entries in display order.
        """
        entries = []
        for name in ["identity", *list_transforms()]:
            label, tooltip = BUILTIN_FUNCTIONS.get(name, (name, ""))
            entries.append({"display_name": label, "function_name": name, "tooltip": tooltip})
        for entry in discover_functions():
            summary = (entry["module"].__doc__ or "").strip().splitlines()
            tooltip = f"{summary[0]} ({entry['path'].name})" if summary else entry["path"].name
            module = entry["module"]
            # A plugin with two or more inputs or outputs (XRD peak fit: 2θ and intensity) cannot
            # run on the one Input column; its button opens the form that asks for every column.
            several = len(getattr(module, "INPUTS", None) or ()) >= 2 or len(getattr(module, "OUTPUTS", None) or ()) >= 2
            entries.append({**entry, "tooltip": tooltip, "multi": several})
        seen = set()
        unique = []
        for entry in entries:
            key = entry.get("display_name")
            if key in seen and entry.get("name"):
                # A plugin whose DISPLAY_NAME matches another entry stays reachable.
                entry = {**entry, "display_name": f"{key} ({entry['name']})"}
                key = entry["display_name"]
            if key in seen:
                continue
            seen.add(key)
            unique.append(entry)
        return unique

    def plotter_entries(self) -> list[dict]:
        """Return the entries of the Simple Mode *Plotter Module* dropdown.

        The list starts with the backend plotter modules that
        :meth:`physplot.plotting_modules.PlotterRegistry.list_plotters` offers for the current
        dataset, each as ``{"plotter_id", "name", "category"}``.

        When the last import used a loader plugin (``self._active_loader_entry``), the
        plotters that plugin declares (see
        :func:`physplot_gui.app.plugin_discovery.discover_loader_plotters`) are appended with
        the category ``"Loader"``:

        * An entry backed by a Python callable gets the id ``"loader:<plotter_id>"`` and is
          stored in ``self._custom_plotters`` so :meth:`generate_module_plot` can run it.
        * Any other entry uses its ``backend_plotter_id`` and is plotted by the backend.
        * An id already in the list is skipped.

        ``self._custom_plotters`` is reset on every call. The Simple Mode panel calls this
        whenever the window refreshes (through ``ModeManager.refresh_plots``).

        :returns: The plotter entries in display order.
        """
        dataset = self.state.pp.dataset
        entries = [
            {"plotter_id": plotter.plotter_id, "name": plotter.name, "category": plotter.category}
            for plotter in PlotterRegistry.default().list_plotters(dataset)
        ]
        self._custom_plotters = {}
        if isinstance(self._active_loader_entry, dict) and self._active_loader_entry.get("module") is not None:
            for entry in discover_loader_plotters(self._active_loader_entry["module"]):
                plotter_id = entry.get("backend_plotter_id") or f"loader:{entry['plotter_id']}"
                if "callable" in entry:
                    plotter_id = f"loader:{entry['plotter_id']}"
                    self._custom_plotters[plotter_id] = entry
                if any(existing["plotter_id"] == plotter_id for existing in entries):
                    continue
                entries.append(
                    {
                        "plotter_id": plotter_id,
                        "name": entry.get("name", plotter_id),
                        "category": "Loader",
                    }
                )
        return entries

    def plot_type_entries(self, plotter_id: str) -> list[str]:
        """Return the *Plot Type* choices for the selected plotter module.

        Called by Simple Mode whenever the *Plotter Module* selection changes.

        :param plotter_id: Id of the selected plotter, as returned by :meth:`plotter_entries`.
        :returns: For a loader-declared callable plotter, its declared ``plot_types`` (or
            ``["publication_ready"]`` when it declares none). For a backend plotter, the types
            :meth:`physplot.plotting_modules.PlotterRegistry.list_plot_types` offers for the
            current dataset (for the Basic Plotter, for example ``scatter``, ``line`` and
            ``scatter_line``). An empty list when ``plotter_id`` is empty.
        """
        if plotter_id in self._custom_plotters:
            return list(self._custom_plotters[plotter_id].get("plot_types") or ["publication_ready"])
        dataset = self.state.pp.dataset
        return PlotterRegistry.default().list_plot_types(plotter_id, dataset) if plotter_id else []

    def plot_type_categories(self, plotter_id: str) -> list[dict] | None:
        """Return the plotter's plot types grouped into categories, or ``None``.

        The Basic Plotter groups its types like the Matplotlib gallery
        (:data:`physplot.plotting_modules.gallery.PLOT_CATEGORIES`). Only the types the
        plotter offers are kept (a subclass such as the Line Plotter offers fewer), and
        plot-type presets from ``config/plot_types`` go in a last *Presets* category.
        Plotters without categories return ``None`` and keep the flat Plot Type menu.

        :param plotter_id: Id of the selected plotter.
        :returns: ``[{"name": str, "types": [{"id", "label", "description"}, ...]}, ...]``.
        """
        if not plotter_id or plotter_id in self._custom_plotters:
            return None
        registry = PlotterRegistry.default()
        plotter = registry.get(plotter_id)
        categories = getattr(plotter, "plot_categories", None)
        if not categories:
            return None
        offered = self.plot_type_entries(plotter_id)
        grouped, seen = [], set()
        for category in categories:
            types = [dict(entry) for entry in category["types"] if entry["id"] in offered]
            seen.update(entry["id"] for entry in types)
            if types:
                grouped.append({"name": category["name"], "types": types})
        presets = [
            {"id": entry, "label": entry, "description": "Plot type preset from config/plot_types."}
            for entry in offered
            if entry not in seen
        ]
        if presets:
            grouped.append({"name": "Presets", "types": presets})
        return grouped if sum(len(c["types"]) for c in grouped) > 1 else None

    def _plot_type_roles(self, plotter_id: str, plot_type: str) -> dict | None:
        """Return the roles a plot type reads: ``{"id", "label", "roles", "optional", ...}``.

        The Basic Plotter (and its Scatter/Line subclasses) use the gallery catalogue;
        other plotters their ``role_requirements``. ``None`` means "every role" (plotters
        that find their columns by name, loader plotters, unknown plot types).
        """
        if not plotter_id or plotter_id in self._custom_plotters or not plot_type:
            return None
        registry = PlotterRegistry.default()
        try:
            plotter = registry.get(plotter_id)
            base_type, _ = registry.resolve_plot_type(plotter_id, plot_type, {})
        except Exception:
            return None
        if getattr(plotter, "plot_categories", None):
            return gallery_plot_type_info(base_type)
        requirements = getattr(plotter, "role_requirements", {}) or {}
        if base_type not in requirements:
            return None
        roles, optional = requirements[base_type]
        return {"id": base_type, "label": plot_type, "roles": tuple(roles), "optional": tuple(optional), "description": ""}

    @staticmethod
    def _roles_hint(info: dict) -> str:
        """``"Uses: X, Y, Z"`` or ``"Uses: X, Y (Y2 optional)"`` for a plot type's roles."""
        hint = "Uses: " + ", ".join(info["roles"])
        if info["optional"]:
            hint += f" ({', '.join(info['optional'])} optional)"
        return hint

    def plot_type_selected(self, plotter_id: str, plot_type: str) -> dict:
        """Limit the table's role menus to the roles a plot type uses; return its hint.

        Called by Simple Mode whenever **Plot Type** changes (also during refreshes); it
        never changes a role. For a catalogued plot type the role menus offer ``Ignore``,
        the roles it uses, and ``Group``, ``Label`` and ``Batch Key``; a column keeps a
        role the plot type does not use (shown greyed as "not used by this plot type").
        Other plotters offer every role.

        :returns: ``{"hint": "Uses: X, Y, Z", "description": ...}`` (empty for other plotters).
        """
        info = self._plot_type_roles(plotter_id, plot_type)
        table = getattr(self, "central_table", None)  # not built yet while panels are created
        if info is None:
            if table is not None:
                table.set_allowed_roles(None)
            return {"hint": "", "description": ""}
        allowed = ["Ignore", *info["roles"], *info["optional"], "Group", "Label", "Batch Key"]
        if table is not None:
            table.set_allowed_roles(list(dict.fromkeys(allowed)))
        return {"hint": self._roles_hint(info), "description": info.get("description", "")}

    def assign_roles_for_plot_type(self, plotter_id: str, plot_type: str) -> list[tuple[str, str]]:
        """Give free columns the roles a plot type still needs, in table order.

        Called when the user picks a plotter, category or plot type. Data roles the plot
        type does not read (X, Y, Y2, Z, U, V, W, X Error, Y Error) are first set back to
        ``Ignore``; Group, Label, Batch Key and Fit Weight are kept. Each required role no column
        has yet goes to the next column whose role is ``Ignore``: a numeric column for
        X, Y, Z and the other axis roles, a text column (or any free column) for Label and
        Group. Each assignment goes through :meth:`set_column_role`, so it is recorded in
        the protocol like a role picked by hand. Nothing happens for plotters that read
        columns by name.

        :returns: The ``(column, role)`` pairs assigned.
        """
        info = self._plot_type_roles(plotter_id, plot_type)
        dataset = self.state.pp.dataset
        if info is None or dataset is None:
            return []
        self.sync_table_to_backend()
        dataframe = dataset.dataframe
        assigned = []
        # Data roles the plot type does not read go back to Ignore, so the table shows
        # exactly what this plot uses. Group, Label, Batch Key and Fit Weight are kept.
        used = set(info["roles"]) | set(info["optional"])
        for column, role in list(self.state.roles.items()):
            if role in DATA_ROLES and role not in used:
                self.set_column_role(column, "Ignore")
                assigned.append((column, "Ignore"))
        for role in info["roles"]:
            roles = self.state.roles
            if role in roles.values():
                continue
            free = [column for column in dataframe.columns if roles.get(column, "Ignore") == "Ignore"]
            numeric = [c for c in free if pd.to_numeric(dataframe[c], errors="coerce").notna().any()]
            text = [c for c in free if c not in numeric]
            pool = (text or free) if role in ("Label", "Group") else numeric
            if not pool:
                continue
            self.set_column_role(pool[0], role)
            assigned.append((pool[0], role))
        if assigned:
            self._refresh_all()
            self.status.set_message(
                "Roles set for " + (info.get("label") or plot_type) + ": "
                + ", ".join(f"{column} → {role}" for column, role in assigned if role != "Ignore")
                + (
                    "; cleared " + ", ".join(column for column, role in assigned if role == "Ignore")
                    if any(role == "Ignore" for _, role in assigned) else ""
                )
            )
        return assigned

    def style_module_entries(self) -> list[dict]:
        """Return the entries of *Plot > Figure Template*.

        The first entry, ``{"name": "None", "path": None}``, means "no template". It is followed
        by every figure template JSON file from :func:`physplot_gui.plot_styles.list_style_modules`
        (the per-user ``config/templates`` folder first, then the bundled one, or only the
        folder in ``PHYSPLOT_STYLE_DIR`` when that variable is set), sorted by name. Templates
        are saved from the Figure Editor with *PhysPlot > Save as Template*.

        :returns: Entries of the form ``{"name", "path"}``.
        """
        return [{"name": "None", "path": None}, *list_style_modules()]

    def fit_style_entries(self) -> list[dict]:
        """Return ``Default`` plus the LSQ fit-style presets (*Plot > Fit Line Style* lists the presets).

        The first entry, ``{"name": "Default", "path": None, "style": None}``, keeps the Fit
        Line fields as they are. It is followed by the LSQ fit-style presets from
        :func:`physplot_gui.fit_styles.list_fit_style_presets` (``config/figureforge_fit_styles``,
        or the folder in ``PHYSPLOT_FIT_STYLE_DIR``), sorted by name. Choosing a preset fills
        the fit label, line style, line width and legend fields from its ``style`` payload.

        :returns: Entries of the form ``{"name", "path", "style"}``, where ``style`` is the
            preset's JSON content.
        """
        return [{"name": "Default", "path": None, "style": None}, *list_fit_style_presets()]

    def refresh_style_modules(self) -> None:
        """Refresh the plotter-related dropdowns of the panels.

        Calls ``ModeManager.refresh_plots``: Simple Mode rebuilds its plotters, plot types and
        plot gallery, and Advanced Mode's ``refresh_plot`` does nothing. No control in the
        bundled panels calls this method; templates are re-read by *Plot > Figure Template >
        Reload Templates*.
        """
        self.mode_manager.refresh_plots()

    def _selected_style_module(self):
        """Return the template path selected in Simple Mode, or ``None``.

        Reads ``SimpleModePanel.current_style_module()`` (the *Plot > Figure Template* choice).
        :meth:`generate_plot` (*Plot > Generate Plot*) uses it so the menu command applies the
        same template as the gallery.

        :returns: The template file path as a string, or ``None`` when *None* is selected or
            the Simple Mode panel has no ``current_style_module`` method.
        """
        panel = self.mode_manager.panels.get("Simple")
        if hasattr(panel, "current_style_module"):
            return panel.current_style_module()
        return None

    def _mode_changed(self, mode: str) -> None:
        """React to a switch between Simple and Advanced Mode.

        Connected to ``ModeManager.mode_changed``, which fires after the header switcher or
        *View > Simple Mode* / *Advanced Mode* has already swapped the lower panel. Stores the
        mode in ``state.mode``, updates the switcher's checked button, sets the status to
        ``Ready`` and runs :meth:`_refresh_all` (which also shows or hides the Advanced-only
        status bar fields). Nothing is recorded in the protocol.

        :param mode: ``"Simple"`` or ``"Advanced"``.
        """
        self.state.mode = mode
        self.mode_switcher.set_mode(mode)
        rail = getattr(self, "rail", None)
        if rail is not None:
            rail.set_advanced(True)  # the Advanced group of the sidebar is always shown
        if getattr(self, "_plot_bigger", False):
            self.set_plot_bigger(False)  # show the panels of the mode just chosen
        self.status.set_message("Ready")
        self._refresh_all()

    def _fill_tooltips(self) -> None:
        """Hover hints for every control that has none (new controls appear when tables and panels change)."""
        from physplot_gui.widgets.tooltips import fill_missing_tooltips

        fill_missing_tooltips(self)

    def _refresh_all(self) -> None:
        """Bring every widget in line with the current state.

        Called at the end of most actions. In order it:

        1. Takes the column names from the central table, which include its empty padding
           columns (or from the backend dataframe if the table does not exist yet).
        2. Makes the mode switcher visible.
        3. Sets the role dropdowns from the backend roles (``state.roles``).
        4. Refreshes the panels' column lists (Simple Mode *Input* and *Output*; Simple Mode
           selects the Y-role column as *Input* when a new dataset was loaded).
        5. Passes ``state.transformations`` to the panels' ``refresh_pipeline`` (the bundled
           panels ignore it).
        6. Rebuilds the Build Protocol and Run Sequence tables from ``state.timeline``,
           including the Status column (see ``timeline_row_status``), and the Code view unless
           it is open with unapplied edits.
        7. Passes ``state.pp.recording`` to the Advanced panel's ``set_recording`` (the bundled
           panel always shows "Tracking: ON").
        8. Rebuilds the Simple Mode plotter, plot type and template lists (``refresh_plots``).
        9. Updates the status bar counts, file name, sequence file name and mode.

        It does not change the table cells and does not set a status message.
        """
        QtCore.QTimer.singleShot(0, self._fill_tooltips)
        columns = self.central_table.column_names() if hasattr(self, "central_table") else list(self.state.dataframe.columns)
        self.mode_switcher.setVisible(False)  # no Simple/Advanced buttons: the Advanced group is always in the sidebar
        self.central_table.set_roles(self.state.roles)
        self.mode_manager.refresh_columns(columns)
        self.mode_manager.refresh_pipeline(self.state.transformations)
        self.mode_manager.refresh_timeline(self.state.timeline)
        pane = getattr(self, "plot_pane", None)
        if pane is not None and pane.isVisible() and not self._layout_settings().value("layout/plot_width", 0):
            self._fit_top_split()  # the table follows its filled columns until the user drags the divider
        panel = getattr(self, "_recipe_panel", None)
        if panel is not None and self._side_current is panel:
            row = panel.categories.currentRow()
            panel.build()
            if 0 <= row < panel.categories.count():
                panel.categories.setCurrentRow(row)
        self.mode_manager.set_recording(bool(getattr(self.state.pp, "recording", False)))
        self.mode_manager.refresh_plots()
        self.status.update_state(self.state)
        editor = getattr(self, "_pipeline_editor", None)
        if editor is not None and editor.isVisible():
            editor.fill_library()  # new columns appear in the builder's library and drop-downs
            editor.refresh()
        self._schedule_live()

    def sync_table_to_backend(self) -> None:
        """Copy the visible table contents into the backend dataset.

        Connected to ``CentralTable.table_edited`` (emitted after typing, pasting, clearing,
        renaming and deleting rows or columns) and called before every action that reads the
        data: export, plotting, transformations, fitting and sequence replay.

        ``CentralTable.to_dataframe`` trims the table to its used extent (keeping columns that
        have a role) and converts columns whose non-empty cells are all numbers to numeric.
        :meth:`~physplot_gui.app.gui_state.GuiState.refresh_dataset_values` then reloads that
        frame into ``state.pp`` while keeping the dataset name, roles, metadata, source path
        and loader information. The status bar counts are updated.

        Nothing is recorded here; the individual edits are recorded by
        :meth:`record_cell_edit`, :meth:`record_row_delete`, :meth:`record_column_delete` and
        :meth:`rename_column`.
        """
        self.state.refresh_dataset_values(self.central_table.to_dataframe())
        self.status.update_state(self.state)

    def new_table(self, rows: int, columns: int, delete_old: bool) -> None:
        """Replace the data with a blank or resized table named "Untitled".

        ``CentralTable.resize_table`` either builds a blank table (``delete_old`` true) or
        keeps the current values, padding or cutting them to the new size; in both cases the
        roles are cleared. The result is loaded into the backend as ``Untitled``, the active
        loader plugin and the current file are forgotten, the status is set to ``Ready`` and the
        window is refreshed. Nothing is recorded in the protocol. No control in the bundled
        panels or menus calls this method.

        :param rows: Number of data rows.
        :param columns: Number of columns.
        :param delete_old: ``True`` to discard the current values.
        """
        df = self.central_table.resize_table(rows, columns, delete_old)
        self.state.load_dataframe(df, name="Untitled")
        self._active_loader_entry = None
        self.state.current_file = None
        self.status.set_message("Ready")
        self._refresh_all()

    def import_data(self, loader: str | dict = "auto") -> None:
        """Ask for a data file, load it into the table and record a *File Loader* row.

        Triggered by *File > Import Data...* (``Ctrl+O``, always the Auto Loader) and by the
        *Import Data* button of Simple Mode's **1. Data Importer** (the loader selected in
        *Data Loader*). An *Import Data* file dialog opens in the current working directory
        with two filters: "Data Files" from :func:`data_file_filter` (the built-in types plus
        every loader plugin's ``FILE_EXTENSIONS``) and "All Files".
        Cancelling does nothing.

        **Loader plugin** (an entry with a ``module``, from ``config/data_importers``): the
        plugin's ``load_data(path)`` is called. A returned DataFrame keeps its column names
        unless the plugin defines ``COLUMN_NAMES`` (or ``column_names``); any other result is
        turned into an array and named from those names or ``Column N`` (see
        :meth:`_plugin_column_names`). A 1-D result becomes one column; anything that is not
        2-D raises "Loader must return a 2D table-like array.". The table is loaded into the
        backend through the ``dataframe`` loader under the file's stem, the plugin path and
        name are stored in the dataset
        metadata (``loader_plugin``, ``loader_name``), the plugin's ``DEFAULT_COLUMN_ROLES`` are
        applied (:meth:`_apply_loader_roles`) and the entry is remembered as the active loader,
        so its declared plotters appear in the Plotter Module list. The recorded step is
        ``LoadDataStep(path, loader="dataframe", dataset_name=<stem>,
        loader_plugin=<plugin path>)``.

        **Built-in loader** (a loader id string or an entry with a ``loader_id``):
        :meth:`physplot.PhysPlot.load` reads the file (``"auto"`` picks the loader from the
        file extension), the loader's suggested roles are applied and the active loader plugin
        is cleared. The recorded step is ``LoadDataStep(path, loader=<id>,
        dataset_name=<stem>)``.

        In both cases the file becomes ``state.current_file`` (shown as ``File:`` in the status
        bar) and the table is redrawn from the backend dataset. The load step and, when any
        column has a role other than Ignore, a ``SetRoleStep`` with those roles are appended to
        the protocol as one *File Loader* row whose details read ``"<loader> (column names and
        role setup)"`` (or ``"(column names)"`` without roles) and whose target is the file
        name. The status is set to ``Ready`` and the window refreshed.

        Errors, including choosing a disabled entry such as the DataFrame loader ("... is not
        available yet."), are reported as "Import failed" through :meth:`_error`.

        :param loader: A backend loader id such as ``"auto"`` or ``"csv"``, or an entry from
            :meth:`backend_loader_entries`.
        """
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Import Data",
            str(Path.cwd()),
            data_file_filter(),
        )
        if not path:
            return
        self.load_file(path, loader)

    @reports_data_warnings
    def load_file(self, path, loader: str | dict = "auto") -> bool:
        """Load ``path`` into the table and record a *File Loader* row, without a dialog.

        This is :meth:`import_data` after the file has been chosen; see there for what each
        kind of loader does. Errors are reported as "Import failed".

        :param path: The data file.
        :param loader: A backend loader id or an entry from :meth:`backend_loader_entries`.
        :returns: ``True`` when the file was loaded.
        """
        path = str(path)
        try:
            loader_id = loader.get("loader_id") if isinstance(loader, dict) else loader
            loader_display = (
                loader.get("display_name")
                if isinstance(loader, dict)
                else {entry.loader_id: entry.name for entry in list_loaders()}.get(loader_id or "auto", str(loader_id))
            )
            if isinstance(loader, dict) and not loader.get("enabled", True):
                raise ValueError(f"{loader.get('display_name', 'Selected loader')} is not available yet.")
            if isinstance(loader, dict) and loader.get("module") is not None:
                loaded = loader["module"].load_data(path)
                if isinstance(loaded, pd.DataFrame):
                    table_data = loaded.to_numpy()
                    column_names = self._plugin_column_names(loader["module"], len(loaded.columns), list(loaded.columns))
                else:
                    table_data = np.asarray(loaded)
                    column_names = self._plugin_column_names(loader["module"], table_data.shape[1] if table_data.ndim > 1 else 1)
                if table_data.ndim == 1:
                    table_data = table_data.reshape(-1, 1)
                if table_data.ndim != 2:
                    raise ValueError("Loader must return a 2D table-like array.")
                df = pd.DataFrame(
                    table_data,
                    columns=column_names,
                )
                self.state.load_dataframe(df, name=Path(path).stem)
                self.state.pp.dataset.metadata["loader_plugin"] = str(loader.get("path", ""))
                self.state.pp.dataset.metadata["loader_name"] = loader.get("display_name")
                self._apply_loader_roles(loader, df.columns)
                self._active_loader_entry = loader
                workflow_step = LoadDataStep(
                    path=str(path),
                    loader="dataframe",
                    dataset_name=Path(path).stem,
                    loader_plugin=str(loader.get("path")) if loader.get("path") else None,
                )
            else:
                self.state.pp.load(path, loader=loader_id or "auto")
                self.state.pp.dataset.apply_suggested_roles()
                self._active_loader_entry = None
                workflow_step = LoadDataStep(path=str(path), loader=loader_id or "auto", dataset_name=Path(path).stem)
            self.state.current_file = Path(path)
            self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
            workflow_steps = [workflow_step]
            role_step = self._role_step_from_current_roles()
            if role_step is not None:
                workflow_steps.append(role_step)
            setup_note = "column names"
            if role_step is not None:
                setup_note += " and role setup"
            self._append_sequence(
                "File Loader",
                f"{loader_display or 'Auto Loader'} ({setup_note})",
                Path(path).name,
                workflow_steps=workflow_steps,
            )
            self.status.set_message("Ready")
            self._refresh_all()
            return True
        except Exception as exc:
            self._error("Import failed", exc)
            return False

    # top-bar menus for the three panels ----------------------------------------------------------

    def _simple_panel(self):
        return self.mode_manager.panels["Simple"]

    def _fill_data_menu(self) -> None:
        """*Data* menu: panel 1 (Data Importer) in the top bar."""
        menu = self.data_menu
        menu.clear()
        self._add_menu_action(menu, "Import Data...", lambda: self.import_data("auto"))
        self._add_menu_action(menu, "Import Folder...", self.import_folder)
        self._add_menu_action(menu, "Export...", self.show_export_dialog)
        menu.addSeparator()
        tables = menu.addMenu("Tables")
        self._add_menu_action(tables, "New table", lambda: self.new_sheet(), "Ctrl+T")
        self._add_menu_action(tables, "Import a file into a new table...", self.import_into_new_table)
        self._add_menu_action(tables, "Import tables from an Excel file...", self.import_tables_from_excel)
        self._add_menu_action(tables, "Export this table...", lambda: self.export_sheet(self._sheet_index))
        self._add_menu_action(tables, "Export all tables to one Excel file...", self.export_all_tables)
        menu.addSeparator()
        sub = menu.addMenu("Import with a specific loader")
        for entry in self.backend_loader_entries():
            action = self._add_menu_action(sub, entry["display_name"], lambda e=entry: self.import_data(e))
            action.setEnabled(entry.get("enabled", True))

    def _selected_column_name(self) -> str | None:
        """The column the table cursor is in, or the first column."""
        names = list(self.state.dataframe.columns) if self.state.dataframe is not None else []
        index = self.central_table.table.currentColumn() if hasattr(self, "central_table") else -1
        if 0 <= index < len(names):
            return names[index]
        return names[0] if names else None

    def _fill_transform_menu(self) -> None:
        """*Transform* menu: panel 2 (Mathematical Transformation) in the top bar."""
        menu = self.transform_menu
        menu.clear()
        column = self._selected_column_name()
        self._add_menu_action(menu, "Help me calculate...", self.show_calculate_guide, "Ctrl+Shift+T")
        from physplot.core.multi_transforms import all_multi_transforms

        advanced = menu.addMenu("More ways to calculate")
        self._add_menu_action(advanced, "All calculations (gallery)...", self.show_transform_chooser, "Ctrl+Shift+Alt+T")
        several = advanced.addMenu("Using two or more columns")
        for spec in all_multi_transforms():
            action = several.addAction(f"{spec.label}  ({spec.help})" if spec.help else spec.label)
            action.triggered.connect(lambda _c=False, spec=spec: self.open_multi_transform(spec))
        menu.addSeparator()
        header = menu.addAction(f"Applies to: {column}" if column else "Load data first")
        header.setEnabled(False)
        panel = self._simple_panel()
        for index in range(panel.function.count()):
            label = panel.function.itemText(index)
            action = self._add_menu_action(menu, panel.OPERATION_LABELS.get(label, label),
                                           lambda i=index: self.transform_selected_column(i))
            tip = panel.function.itemData(index, QtCore.Qt.ItemDataRole.ToolTipRole)
            action.setToolTip(f"{label}: {tip}" if tip else label)
            action.setEnabled(column is not None)

    # built-in panels ------------------------------------------------------------------------------

    def _layout_settings(self):
        return QtCore.QSettings("PhysLab", "PhysPlot")

    def _save_layout(self) -> None:
        """Remember the widths of the plot and side areas and the height of the build area (QSettings)."""
        settings = self._layout_settings()
        sizes = self.top_split.sizes()
        if self.side_stack.isVisible():
            settings.setValue("layout/side_width", sizes[self.top_split.indexOf(self.side_stack)])
        pane = getattr(self, "plot_pane", None)
        if pane is not None and pane.isVisible():
            settings.setValue("layout/plot_width", sizes[self.top_split.indexOf(pane)])

    def _table_fit_width(self) -> int:
        """Width the table needs for the row numbers and the columns that hold something (empty padding columns ignored)."""
        table = self.central_table.table
        frame = self.state.dataframe
        filled = []
        if frame is not None and len(frame.columns):
            blank = frame.replace("", np.nan).isna().all(axis=0)
            filled = [i for i, empty in enumerate(blank.tolist()) if not empty]
        if not filled:
            return 520
        return table.verticalHeader().width() + sum(table.columnWidth(i) for i in range(table.columnCount())
                                                    if i in filled) + 24

    def _fit_top_split(self) -> None:
        """Share the width right of the table: the plot area and the side area get their
        remembered widths (plot about 60 %, side panel 470 px by default), the table the rest."""
        settings = self._layout_settings()
        total = sum(self.top_split.sizes()) or self.width()
        pane = getattr(self, "plot_pane", None)
        side = int(settings.value("layout/side_width", 0) or 0) or 360 if self.side_stack.isVisible() else 0
        plot = 0
        if pane is not None and pane.isVisible():
            # Unless the user dragged the divider, the table is as wide as its filled columns and the plot gets the rest.
            saved = int(settings.value("layout/plot_width", 0) or 0)
            plot = saved or max(260, total - side - self._table_fit_width())
            if not saved:  # the filled columns keep their room; the plot gives way down to 260 px
                side = min(side, max(0, total - 260 - plot)) if total - side - plot < 260 else side
        room = max(0, total - 260)  # the table keeps at least 260 px
        if side + plot > room:
            scale = room / max(1, side + plot)
            side, plot = int(side * scale), int(plot * scale)
        sizes = [0] * self.top_split.count()
        sizes[self.top_split.indexOf(self.table_area)] = max(1, total - side - plot)
        if side:
            sizes[self.top_split.indexOf(self.side_stack)] = side
        if plot:
            sizes[self.top_split.indexOf(pane)] = plot
        self.top_split.setSizes(sizes)

    def _build_rail(self) -> QtWidgets.QWidget:
        """The left sidebar (:class:`~physplot_gui.widgets.nav_rail.NavRail`): one press-in row per tool.

        Pressed shows the tool, released hides it. 1 Import, 2 Transform and 3 Plot open in the side area
        beside the table (one at a time); Sequence opens the Pipeline Builder below it. A pressed row shows
        its sub-actions. Opening a tool from a menu presses its row too; the chevron folds the rail to icons.
        """
        from physplot_gui.widgets import nav_rail as nr

        rail = nr.NavRail("PhysPlot", "Plotting made simple", LOGO_ICON if LOGO_ICON.exists() else None)
        self.rail = rail
        rail.add_section("Steps")
        rail.add_tool("import", "1  File", "Open data (import) or save your work (export)", nr.icon_import,
                      self.show_import_panel, self.close_side_panel,
                      [("Help me start", "A few questions, then your plot", self.show_start_here)])
        rail.add_tool("transform", "2  Transform", "The gallery of calculations", nr.icon_transform,
                      self.show_transform_chooser, self.close_side_panel,
                      [("Help me calculate", "Step-by-step", self.show_calculate_guide)])
        rail.add_tool("plot", "3  Plot", "The gallery of plots", nr.icon_plot,
                      self.show_plot_chooser, self.close_side_panel,
                      [("Help me draw", "Step-by-step", self.show_plot_guide)])
        rail.add_section("Advanced", advanced=True)
        rail.add_tool("recipe", "Steps and repeat", "Every recorded step, run them again, do the same on a folder, "
                      "save or open a recipe, see the code", nr.icon_sequence,
                      self.show_recipe_panel, self.close_side_panel, [], advanced=True)
        rail.add_stretch()
        rail.add_card("Let's start!", "New here? A few questions, then your plot.", "Start here", self.show_start_here)
        self._rail_buttons = rail.buttons
        settings = self._layout_settings()
        rail.set_advanced(True)
        rail.set_folded(str(settings.value("layout/rail_folded", "false")).lower() == "true")
        rail.folded_changed.connect(lambda folded: self._layout_settings().setValue(
            "layout/rail_folded", "true" if folded else "false"))
        return rail

    def _sync_rail(self) -> None:
        """Press the buttons of the tools that are showing, release the others."""
        buttons = getattr(self, "_rail_buttons", None)
        if not buttons:
            return
        panel = self._side_current
        keys = {id(getattr(self, "_import_panel", None)): "import",
                id(getattr(self, "_transform_chooser", None)): "transform",
                id(getattr(self, "_plot_chooser", None)): "plot",
                id(getattr(self, "_recipe_panel", None)): "recipe"}
        owner = keys.get(id(panel)) or keys.get(id(getattr(panel, "back", None)))
        if panel is None:
            owner = None
        for key, button in buttons.items():
            button.blockSignals(True)  # only a press by the user opens or closes a tool
            button.setChecked(key == owner)
            button.blockSignals(False)
            if key != owner and key in getattr(self, "_rail_categories", set()):
                self._rail_categories.discard(key)
                self.rail.set_children(key, [g for g in [self._rail_guide(key)] if g])
        self.rail.refresh()

    def show_recipe_panel(self) -> None:
        """Advanced: recorded steps, repeat, recipes and code, as a gallery like File, Transform and Plot."""
        from physplot_gui.widgets.advanced_chooser import AdvancedChooser

        self._recipe_panel = AdvancedChooser(self)
        self.show_side_panel(self._recipe_panel)
        self._rail_fill_categories("recipe", self._recipe_panel)

    def show_import_panel(self) -> None:
        """Step 1 beside the table: the Import gallery (open, spreadsheets, instrument files, save ...)."""
        from physplot_gui.widgets.import_chooser import ImportChooser

        self._import_panel = ImportChooser(self)
        self.show_side_panel(self._import_panel)
        self._rail_fill_categories("import", self._import_panel)

    # live plot --------------------------------------------------------------------------------------

    def _remember_live(self, figure, plotter_id: str, plot_type: str, config: dict) -> None:
        """Note how the newest plot was drawn, so *Live* can draw it again when the table changes."""
        self._live_spec = {"figure": figure, "plotter": plotter_id, "plot_type": plot_type, "config": dict(config or {})}
        self._schedule_live()

    def set_live_plot(self, on: bool) -> None:
        """*Live* in the plot's title row: the plot follows the table while this is on."""
        self._live_on = bool(on)
        pane = getattr(self, "plot_pane", None)
        if pane is not None and pane.live_button.isChecked() != self._live_on:
            pane.live_button.blockSignals(True)
            pane.live_button.setChecked(self._live_on)
            pane.live_button.blockSignals(False)
        if self._live_on:
            self.status.set_message("Live plot on: the plot follows the table")
            self._schedule_live()
        else:
            self.status.set_message("Live plot off")

    def _schedule_live(self, *_args) -> None:
        if not getattr(self, "_live_on", False) or getattr(self, "_live_spec", None) is None:
            return
        timer = getattr(self, "_live_timer", None)
        if timer is None:
            timer = self._live_timer = QtCore.QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(self._live_refresh)
        timer.start(250)  # typing fast gives one redraw, not one per key

    def _live_refresh(self) -> None:
        """Draw the plot again from the table and move the new numbers into the plot on screen."""
        spec = getattr(self, "_live_spec", None)
        if spec is None or getattr(self, "_live_busy", False) or not getattr(self, "_live_on", False):
            return
        editor = getattr(self, "_plot_editor", None)
        figure = spec["figure"]
        try:
            manager = editor.manager_for(figure) if editor is not None else None
        except RuntimeError:
            manager = None
        if manager is None:  # the plot was closed
            self._live_spec = None
            return
        from physplot_gui.app.live_plot import copy_plot_data

        self._live_busy = True
        pp = self.state.pp
        last = getattr(pp, "last_figure", None)
        fresh = None
        try:
            self.state.refresh_dataset_values(self.central_table.to_dataframe())
            fresh = pp.plot_with_module(spec["plotter"], spec["plot_type"], record=False, **spec["config"])
            if copy_plot_data(figure, fresh):
                manager.canvas.draw_idle()
                self.status.set_message("Live plot updated")
            else:
                self.status.set_message("Live plot: this plot changed shape. Choose the plot again to redraw it.")
        except Exception as exc:
            self.status.set_message(f"Live plot waits: {exc}")
        finally:
            pp.last_figure = last
            if fresh is not None:
                import matplotlib.pyplot as plt

                plt.close(fresh)
            self._live_busy = False

    def _set_panels_wanted(self, on: bool) -> None:
        """The three working panels stay hidden unless View > Show the bottom panels asks for them;
        Data, Transform and Plot in the top bar open their own screens instead."""
        self._panels_wanted = bool(on)
        self._update_lower_area()

    def _update_lower_area(self) -> None:
        """The lower panels show only when View > Show the bottom panels asks for them (and not with *Bigger plot*)."""
        bigger = getattr(self, "_plot_bigger", False)
        wanted = getattr(self, "_panels_wanted", False)
        self.mode_manager.stack.setVisible(wanted and not bigger)
        self._sync_rail()

    # built-in plots ---------------------------------------------------------------------------------

    def plots_docked(self) -> bool:
        """Whether plots open in the main window (``True``) or in a window of their own."""
        return str(self._layout_settings().value("plot/docked", "true")).lower() != "false"

    def _ensure_plot_pane(self):
        from physplot_gui.widgets.plot_pane import PlotPane

        if getattr(self, "plot_pane", None) is None:
            self.plot_pane = PlotPane()
            self.plot_pane.hide()
            self.top_split.insertWidget(self.top_split.indexOf(self.table_area) + 1, self.plot_pane)
            self.top_split.setStretchFactor(self.top_split.indexOf(self.plot_pane), 1)
            self.plot_pane.pop_out_requested.connect(self.pop_out_plots)
            self.plot_pane.close_requested.connect(self.close_plots)
            self.plot_pane.bigger_toggled.connect(self.set_plot_bigger)
            self.plot_pane.live_toggled.connect(self.set_live_plot)
        return self.plot_pane

    def dock_plots(self, editor=None) -> None:
        """Put the plot window into the main window, right of the table (and remember that)."""
        editor = editor or getattr(self, "_plot_editor", None)
        if editor is None:
            return
        pane = self._ensure_plot_pane()
        dock = getattr(editor, "_dock_action", None)
        if dock is not None:
            dock.setVisible(False)
        pane.attach(editor)
        was_visible = pane.isVisible()
        pane.show()
        if not was_visible:
            self._fit_top_split()
        self._layout_settings().setValue("plot/docked", "true")
        bigger = str(self._layout_settings().value("plot/bigger", "false")).lower() == "true"
        if not bigger and self.top_split.height() < 480 and self.mode_manager.stack.isVisible():
            # A short window would leave the plot a strip: give it the lower panels' height
            # for now (not remembered; Bigger plot gives the panels back).
            self.set_plot_bigger(True, remember=False)
        elif bigger != getattr(self, "_plot_bigger", False):
            pane.bigger_button.setChecked(bigger)

    def pop_out_plots(self) -> None:
        """Move the plots into their own window (for a second screen); *Dock into PhysPlot* brings them back."""
        from physplot_gui.widgets.plot_pane import set_embedded

        pane = getattr(self, "plot_pane", None)
        editor = pane.detach() if pane is not None else None
        if editor is None:
            return
        self._save_layout()
        self.set_plot_bigger(False, remember=False)
        pane.hide()
        editor.setParent(None)
        editor.setWindowFlags(QtCore.Qt.WindowType.Window)
        set_embedded(editor, False)
        self._add_dock_action(editor).setVisible(True)
        fit_window_to_screen(editor, 1300, 820, center=True)
        editor.show()
        editor.raise_()
        self._layout_settings().setValue("plot/docked", "false")

    def _add_dock_action(self, editor):
        """The plot window's *Dock into PhysPlot* toolbar button (made once per window)."""
        dock = getattr(editor, "_dock_action", None)
        if dock is None:
            toolbar = next(iter(editor.findChildren(QtWidgets.QToolBar)), None)
            dock = QtGui.QAction("Dock into PhysPlot", editor)
            dock.setToolTip("Put the plots back into the PhysPlot window, right of the table")
            dock.triggered.connect(lambda _c=False, e=editor: self.dock_plots(e))
            if toolbar is not None:
                toolbar.addSeparator()
                toolbar.addAction(dock)
            editor._dock_action = dock
        return dock

    def close_plots(self) -> None:
        """Close every plot tab (as closing the plot window did)."""
        editor = getattr(self, "_plot_editor", None)
        if editor is not None:
            try:
                editor.close()
            except RuntimeError:
                pass

    def _plots_closed(self) -> None:
        self._live_spec = None
        pane = getattr(self, "plot_pane", None)
        if pane is not None:
            try:
                pane.detach()
                if pane.isVisible():
                    self._save_layout()
                pane.hide()
            except RuntimeError:
                return
        self.set_plot_bigger(False, remember=False)

    def set_plot_bigger(self, on: bool, remember: bool = True) -> None:
        """*Bigger plot*: hide the lower panels so the plots take most of the window's height."""
        self._plot_bigger = bool(on)
        pane = getattr(self, "plot_pane", None)
        if pane is not None and pane.bigger_button.isChecked() != bool(on):
            pane.bigger_button.blockSignals(True)
            pane.bigger_button.setChecked(bool(on))
            pane.bigger_button.blockSignals(False)
        if pane is not None:
            pane._bigger_text(bool(on))
        if remember:
            self._layout_settings().setValue("plot/bigger", "true" if on else "false")
        self._update_lower_area()

    def side_panel(self):
        """The panel showing in the side area, or ``None``."""
        return self._side_current

    def show_side_panel(self, panel, keep=None) -> None:
        """Show ``panel`` right of the table (one at a time). The panel it replaces is closed,
        unless it is ``keep`` (a gallery an *Apply* form can go back to)."""
        QtCore.QTimer.singleShot(0, self._fill_tooltips)
        old = self._side_current
        for index in reversed(range(self.side_stack.count())):
            widget = self.side_stack.widget(index)
            if widget is not panel and widget is not keep:
                self.side_stack.removeWidget(widget)
                widget.hide()
                widget.deleteLater()
        if self.side_stack.indexOf(panel) < 0:
            self.side_stack.addWidget(panel)
        self.side_stack.setCurrentWidget(panel)
        panel.show()
        self._side_current = panel
        if not self.side_stack.isVisible() or old is None:
            self.side_stack.show()
            self._fit_top_split()
        focus = getattr(panel, "search", None) or panel
        focus.setFocus()
        self._sync_rail()

    def close_side_panel(self) -> None:
        """Close the side area and every panel in it; the table gets the room back."""
        self._save_layout()
        self._side_current = None
        for index in reversed(range(self.side_stack.count())):
            widget = self.side_stack.widget(index)
            self.side_stack.removeWidget(widget)
            widget.hide()
            widget.deleteLater()
        self.side_stack.hide()
        self.central_table.setFocus()
        self._sync_rail()

    def _rail_guide(self, key: str) -> tuple | None:
        if key == "recipe":
            return None
        if key == "import":
            return ("Help me start", "A few questions, then your plot", self.show_start_here)
        if key == "transform":
            return ("Help me calculate", "Step-by-step", self.show_calculate_guide)
        return ("Help me draw", "Step-by-step", self.show_plot_guide)

    def _rail_fill_categories(self, key: str, chooser) -> None:
        """The gallery's categories go into the sidebar under its row; the gallery shows only the tiles."""
        chooser.categories.hide()
        self._rail_categories = getattr(self, "_rail_categories", set())

        def fill() -> None:
            try:
                names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
                current = chooser.categories.currentRow()
            except RuntimeError:  # the gallery was closed
                return
            items = [(name, name, lambda i=i: chooser.categories.setCurrentRow(i), i == current)
                     for i, name in enumerate(names)]
            self._rail_categories.add(key)
            self.rail.set_children(key, items + [g for g in [self._rail_guide(key)] if g])

        chooser.categories_changed.connect(fill)
        chooser.categories.currentRowChanged.connect(lambda _row: key in self._rail_categories and fill())
        fill()

    def show_pipeline_builder(self) -> None:
        """Open the Transformation Builder (*Edit > Transformation Builder...*) in a window of its own.

        The diagram is kept when the window is closed and opened again.
        """
        from physplot_gui.widgets.accessibility import style_window
        from physplot_gui.widgets.pipeline_editor import PipelineEditor

        if self._pipeline_editor is None:
            editor = PipelineEditor(self)
            editor.setParent(None)
            editor.setWindowFlag(QtCore.Qt.WindowType.Window, True)
            editor.setWindowTitle("Transformation Builder")
            editor.title_label.setText("Transformation Builder")
            style_window(editor, APP_STYLESHEET)
            if LOGO_ICON.exists():
                editor.setWindowIcon(QtGui.QIcon(str(LOGO_ICON)))
            fit_window_to_screen(editor, 1240, 780, center=True)
            editor.closed.connect(self.close_pipeline_builder)
            self._pipeline_editor = editor
        editor = self._pipeline_editor
        editor.fill_library()
        editor.refresh()
        editor.show()
        editor.raise_()
        editor.activateWindow()
        editor.search.setFocus()

    def edit_custom_transformation(self, slug: str) -> None:
        """Open a saved transformation in its own window to change it (inputs and outputs stay as defined)."""
        from physplot.core import pipeline as pl
        from physplot_gui.widgets.accessibility import style_window
        from physplot_gui.widgets.pipeline_editor import PipelineEditor

        item = next((i for i in pl.list_custom() if i["slug"] == slug), None)
        if item is None:
            self.status.set_message("That transformation is no longer saved.")
            return
        editor = PipelineEditor(self)
        editor.setParent(None)
        editor.setWindowFlag(QtCore.Qt.WindowType.Window, True)
        editor.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose, True)
        style_window(editor, APP_STYLESHEET)
        if LOGO_ICON.exists():
            editor.setWindowIcon(QtGui.QIcon(str(LOGO_ICON)))
        fit_window_to_screen(editor, 1100, 700, center=True)
        editor.edit_custom(item)
        editor.closed.connect(editor.close)
        editor.saved.connect(self._custom_transformations_changed)
        self._edit_windows = [w for w in getattr(self, "_edit_windows", []) if w is not editor]
        self._edit_windows.append(editor)
        editor.show()
        editor.raise_()

    def delete_custom_transformation(self, slug: str) -> None:
        from physplot.core import pipeline as pl

        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle("Delete transformation")
        box.setText(f"Delete “{slug.replace('_', ' ')}” from my transformations?\nBlocks that use it in other "
                    "transformations will stop working.")
        box.setStandardButtons(QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.Cancel)
        box.setDefaultButton(QtWidgets.QMessageBox.StandardButton.Cancel)
        if box.exec() == QtWidgets.QMessageBox.StandardButton.Yes:
            pl.delete_custom(slug)
            self._custom_transformations_changed()

    def _custom_transformations_changed(self) -> None:
        chooser = getattr(self, "_transform_chooser", None)
        try:
            if chooser is not None and chooser.isVisible():
                chooser.build()
        except RuntimeError:
            pass
        if self._pipeline_editor is not None:
            self._pipeline_editor.fill_library()

    def close_pipeline_builder(self) -> None:
        """Hide the Transformation Builder window (its diagram is kept)."""
        editor = self._pipeline_editor
        if editor is not None:
            editor.hide()

    def apply_pipeline(self, pipeline, keep_intermediate: bool = True) -> list[str] | None:
        """Run a wired pipeline: import, calculate, then plot and export if the diagram has those blocks.

        One new column per module output, one protocol row per module. Returns the new column names,
        or ``None`` when something failed (the reason is shown).
        """
        path = pipeline.import_path()
        if path and not self.load_file(path, "auto"):
            return None
        self.sync_table_to_backend()
        names = pipeline.output_names(self.state.dataframe.columns)
        before = len(self.state.pp.workflow)
        try:
            added = pipeline.run(self.state.pp, keep_intermediate=keep_intermediate)
        except Exception as exc:
            self._error("Pipeline failed", exc)
            return None
        for index in range(before, len(self.state.pp.workflow)):
            step = self.state.pp.workflow[index]
            if not hasattr(step, "function_name"):  # the delete-columns step of "hide the in-between columns"
                self._append_sequence("Delete columns", "in-between columns", ", ".join(step.columns),
                                      workflow_index=index)
                continue
            outputs = getattr(step, "outputs", None) or [getattr(step, "output", "")]
            inputs = getattr(step, "input_columns", None) or [getattr(step, "input_column", "")]
            self.state.transformations.append({"input": ", ".join(inputs), "function": step.function_name,
                                               "params": "", "output": ", ".join(outputs)})
            self._append_sequence("Transform", step.function_name, f"{', '.join(inputs)} -> {', '.join(outputs)}",
                                  workflow_index=index)
        self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
        self._refresh_all()
        saved = []
        try:
            saved = pipeline.export_to(self.state.dataframe)
        except Exception as exc:
            self._error("Export failed", exc)
        for plot_type, x_column, y_column in pipeline.plots(names):
            self.set_column_role(x_column, "X")
            self.set_column_role(y_column, "Y")
            self._simple_panel()._gallery_plot_chosen("basic", plot_type)
        extra = f"; saved {', '.join(saved)}" if saved else ""
        self.status.set_message(f"Pipeline applied: {len(added)} new column(s){extra}")
        return added

    def open_multi_transform(self, spec) -> None:
        """Ask which columns a several-column calculation reads and what to call its results."""
        from physplot_gui.widgets.transform_chooser import ApplyDialog, multi_tile, numeric_columns

        tile = multi_tile(spec, len(numeric_columns(self.state.dataframe)))
        if not tile.enabled:
            self.status.set_message(f"{spec.label}: this needs more columns ({tile.reason})")
            return
        self._multi_dialog = ApplyDialog(self, tile)
        self.show_side_panel(self._multi_dialog)

    def show_transform_chooser(self) -> None:
        """Show the gallery of calculations beside the table: search, categories, tiles."""
        from physplot_gui.widgets.transform_chooser import TransformChooser

        self._transform_chooser = TransformChooser(self)
        self.show_side_panel(self._transform_chooser)
        self._rail_fill_categories("transform", self._transform_chooser)

    def unique_column_name(self, name: str) -> str:
        """``name``, or ``name (2)``, ``name (3)``... when a column of that name exists."""
        existing = {str(c) for c in self.state.dataframe.columns} if self.state.dataframe is not None else set()
        candidate, number = name, 2
        while candidate in existing:
            candidate, number = f"{name} ({number})", number + 1
        return candidate

    def apply_multi_transform(self, input_columns: list[str], function_name: str, outputs: list[str]) -> None:
        """Run a calculation with several input and/or output columns and record it in the protocol.

        See :mod:`physplot.core.multi_transforms`. Errors are shown in plain words.
        """
        self.sync_table_to_backend()
        try:
            self.state.pp.transform_many(input_columns, function_name, outputs)
            workflow_index = len(self.state.pp.workflow) - 1 if self.state.pp.workflow else None
            self.state.transformations.append({"input": ", ".join(input_columns), "function": function_name,
                                               "params": "", "output": ", ".join(outputs)})
            self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
            self._append_sequence("Transform", function_name, f"{', '.join(input_columns)} -> {', '.join(outputs)}",
                                  workflow_index=workflow_index)
            self.status.set_message("Transformation applied")
            self._refresh_all()
        except Exception as exc:
            self._error("Transformation failed", exc)

    def show_calculate_guide(self) -> None:
        """*Help me calculate*: one question per screen."""
        from physplot_gui.widgets.guided import CalculateGuide

        self._guide = CalculateGuide(self)
        self.show_side_panel(self._guide)

    def show_plot_guide(self) -> None:
        """*Help me draw a plot*: one question per screen."""
        from physplot_gui.widgets.guided import PlotGuide

        self._guide = PlotGuide(self)
        self.show_side_panel(self._guide)

    def transform_selected_column(self, index: int, column: str | None = None, value: float | None = None,
                                  output: str | None = None) -> None:
        """Apply operation ``index`` of the Function list to a column (asks for a value if needed).

        ``column`` defaults to the column the table cursor is in. A ``value`` given by the caller
        replaces the question for multiply, divide, add and subtract.
        """
        panel = self._simple_panel()
        column = column or self._selected_column_name()
        if column is None:
            return
        entry = panel.function.itemData(index)
        name = (entry.get("function_name") or entry.get("display_name", "")) if isinstance(entry, dict) \
            else panel.function.itemText(index)
        if value is not None:
            pass
        elif name in {"multiply", "divide", "add", "subtract"}:
            value, ok = QtWidgets.QInputDialog.getDouble(
                self, "Value", f"{panel.function.itemText(index)}: type the value", 1.0 if name in {"multiply", "divide"} else 0.0,
                -1e12, 1e12, 6)
            if not ok:
                return
        value = 0.0 if value is None else float(value)
        if name == "divide" and value == 0:
            self.status.set_message("Cannot divide by 0: type a divisor")
            return
        multiplier, offset = (value, 0.0) if name in {"multiply", "divide"} else (1.0, value)
        self.apply_backend_transform(column, entry if entry else name, multiplier, offset, output or "")

    def show_plot_chooser(self) -> None:
        """Show the Plot Gallery beside the table: search, categories, pictures."""
        from physplot_gui.widgets.plot_chooser import PlotChooser

        self._plot_chooser = PlotChooser(self._simple_panel(), self)
        self.show_side_panel(self._plot_chooser)
        self._rail_fill_categories("plot", self._plot_chooser)

    def _fill_choose_plot_menu(self) -> None:
        """*Plot > Choose a plot*: panel 3's gallery as menus, one per tab."""
        menu = self.choose_plot_menu
        menu.clear()
        panel = self._simple_panel()
        for group in panel.gallery._groups:
            sub = menu.addMenu(group["name"])
            for entry in group["types"]:
                label = entry.get("label") or entry["id"]
                action = self._add_menu_action(
                    sub, str(label).replace("_", " "),
                    lambda p=group["plotter_id"], t=entry["id"]: panel._gallery_plot_chosen(p, t))
                if entry.get("description"):
                    action.setToolTip(str(entry["description"]))

    def save_recipe(self, path=None) -> str | None:
        """Pack the data, the recorded steps and the latest plot picture into one ``.zip`` to share."""
        import tempfile
        import zipfile

        if self.state.pp.dataset is None:
            self._error("Nothing to share yet", "Load some data first.")
            return None
        if path is None:
            path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save everything as one file",
                                                            "my_plot.physplot.zip", "Zip file (*.zip)")
        if not path:
            return None
        self.sync_table_to_backend()
        with tempfile.TemporaryDirectory() as folder:
            out = self.state.pp.export(Path(folder) / "recipe")
            (out / "README.txt").write_text(
                "Made with PhysPlot.\n\ndata.csv      your data\nworkflow.py   the steps that were done\n"
                "plot.png      the latest picture\n\nTo continue: PhysPlot > File > Open a shared file...\n",
                encoding="utf-8")
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                for item in sorted(out.iterdir()):
                    archive.write(item, item.name)
        self.status.set_message(f"Saved: {path}")
        return str(path)

    def open_recipe(self, path=None) -> bool:
        """Open a file made by *Save everything as one shareable file*: its data, then its plot."""
        import tempfile
        import zipfile

        if path is None:
            path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Open a shared file", str(Path.home()),
                                                            "Zip file (*.zip)")
        if not path:
            return False
        try:
            folder = Path(tempfile.mkdtemp(prefix="physplot_shared_"))
            with zipfile.ZipFile(path) as archive:
                archive.extractall(folder)
            if not (folder / "data.csv").exists():
                raise ValueError("this zip file has no data.csv; it was not made by PhysPlot")
            if not self.load_file(folder / "data.csv", "auto"):
                return False
            if (folder / "workflow.py").exists():
                # data.csv already holds every calculation, so only the column roles and the plot
                # are repeated (repeating a calculation would apply it twice).
                names = {"x": "X", "y": "Y", "z": "Z", "y2": "Y2", "u": "U", "v": "V", "w": "W",
                         "xerr": "X Error", "yerr": "Y Error", "group": "Group", "label": "Label"}
                shared = self.state.pp.load_workflow(folder / "workflow.py")
                for step in shared:
                    if type(step).__name__ == "SetRoleStep":
                        for key, column in step.roles.items():
                            if key in names and column in self.state.pp.dataset.dataframe.columns:
                                self.set_column_role(column, names[key])
                plots = [step for step in shared if type(step).__name__ == "PlotModuleStep"]
                if plots:
                    plot = plots[-1]
                    self.sync_table_to_backend()
                    figure = self.state.pp.plot_with_module(plot.plotter_id, plot.plot_type, record=False,
                                                            **(plot.config or {}))
                    self.state.pp.workflow.append(plot)
                    figure._physplot_workflow_index = len(self.state.pp.workflow) - 1
                    self._show_module_figure(figure, f"{plot.plotter_id}: {plot.plot_type}")
            self._refresh_all()
            self.status.set_message("Shared file opened.")
            return True
        except Exception as exc:
            self._error("Could not open the shared file", exc)
            return False

    def recover_autosave(self) -> bool:
        """Open the plot the editor autosaved after its last edit (use after a crash)."""
        from physplot_gui.figure_editor.extras import load_autosave

        figure = load_autosave()
        if figure is None:
            self._error("Nothing to reopen", "No autosaved plot was found.")
            return False
        self._open_figure_editor(figure, title="Recovered plot")
        return True

    def show_start_here(self) -> None:
        """Open the guided helper: choose a file, then click the plot you want to see."""
        from physplot_gui.widgets.start_here import StartHereDialog

        self._start_here = StartHereDialog(self)
        self._start_here.show()

    def dragEnterEvent(self, event) -> None:  # noqa: N802 (Qt name)
        """Accept a file dragged onto the window."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802 (Qt name)
        """Open a dropped data file and plot it when its columns allow."""
        for url in event.mimeData().urls():
            if url.isLocalFile():
                self.open_and_plot(url.toLocalFile())
                break

    def open_and_plot(self, path) -> None:
        """Load a file with the Auto Loader and plot it, for *Open with PhysPlot*.

        Used for files named on the command line (``physplot-gui data.csv``) and files the
        operating system asks PhysPlot to open (right-click > *Open With* > PhysPlot, or a
        double-click when PhysPlot is the default app). The Auto Loader picks the loader from
        the file extension, including loader plugins' ``FILE_EXTENSIONS``. When the loaded
        columns have both an X and a Y role, :meth:`generate_plot` draws them; otherwise the
        table is left for the user to assign roles.

        :param path: The data file.
        """
        if not self.load_file(path, "auto"):
            return
        roles = set(self.state.roles.values())
        if {"X", "Y"} <= roles:
            self.generate_plot()
        else:
            self.status.set_message("Loaded: assign X and Y roles, then Generate Plot")

    def _apply_loader_roles(self, loader: dict, columns) -> None:
        """Apply a loader plugin's ``DEFAULT_COLUMN_ROLES`` to the loaded columns.

        The plugin's ``DEFAULT_COLUMN_ROLES`` list (empty when missing) is matched to the
        columns by position; extra roles or extra columns are ignored. Common spellings are
        normalised, case-insensitively: ``x`` and ``x-axis`` become X, ``y`` and ``y-axis``
        become Y, ``x error`` / ``x-error`` and ``y error`` / ``y-error`` become X Error and
        Y Error, ``group`` and ``label`` become Group and Label. Any other text is used as
        written (stripped); an empty role is skipped. Roles are set on the backend dataset
        only; the caller records them as part of the *File Loader* row.

        :param loader: The loader-plugin entry; its ``module`` is read.
        :param columns: The loaded column names, in table order.
        """
        role_map = {
            "x": "X",
            "x-axis": "X",
            "y": "Y",
            "y-axis": "Y",
            "x error": "X Error",
            "x-error": "X Error",
            "y error": "Y Error",
            "y-error": "Y Error",
            "group": "Group",
            "label": "Label",
        }
        roles = getattr(loader["module"], "DEFAULT_COLUMN_ROLES", [])
        for column, role in zip(columns, roles):
            normalized = role_map.get(str(role).strip().lower(), str(role).strip())
            if normalized:
                self.state.set_role(str(column), normalized)

    @staticmethod
    def _plugin_column_names(module, column_count: int, fallback_names=None) -> list[str]:
        """Return exactly ``column_count`` column names for data from a loader plugin.

        Names come from the plugin's ``COLUMN_NAMES`` or ``column_names`` attribute (called
        first when it is a function), otherwise from ``fallback_names``. Each name is converted
        to text and stripped, and blank names are dropped. Missing trailing names are filled
        with ``Column N``, where N is the column's position, and surplus names are cut off.

        :param module: The imported loader plugin module.
        :param column_count: Number of columns the loaded data has.
        :param fallback_names: Names to use when the plugin declares none, for example the
            columns of a returned DataFrame.
        :returns: The column names, one per column.
        """
        raw_names = getattr(module, "COLUMN_NAMES", None) or getattr(module, "column_names", None)
        if callable(raw_names):
            raw_names = raw_names()
        names = [str(name).strip() for name in (raw_names or fallback_names or []) if str(name).strip()]
        if len(names) < column_count:
            names.extend(f"Column {index}" for index in range(len(names) + 1, column_count + 1))
        return names[:column_count]

    def import_folder(self) -> None:
        """Ask for a folder and report the choice in the status bar.

        Triggered by *File > Import Folder...* and Simple Mode's *Import Folder* button. An
        *Import Folder* directory dialog opens in the current working directory; after a choice
        the status reads ``Folder selected: <folder name>``. No files are loaded and nothing is
        recorded. To process every file of a folder, use Advanced Mode > *Run Sequence*
        (:meth:`run_bulk_workflow`).
        """
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Import Folder", str(Path.cwd()))
        if folder:
            self.status.set_message(f"Folder selected: {Path(folder).name}")

    def export_data(self) -> None:
        """Export the current dataset, sequence, fit and plot to a folder.

        Triggered by *File > Export Data...* (``Ctrl+E``) and Simple Mode's *Export Data*
        button. The table is first synced to the backend (:meth:`sync_table_to_backend`), then
        an *Export Data* directory dialog opens in the current working directory. For the chosen
        folder :meth:`physplot.PhysPlot.export` writes ``data.csv`` (the table),
        ``columns.csv`` (column metadata) and ``workflow.py`` (the protocol as a runnable
        sequence file), plus ``fit.json`` when a fit result exists and ``plot.png`` when a
        figure has been generated. The status then reads ``Exported``; errors are reported as
        "Export failed". The export is not recorded in the protocol.
        """
        self.sync_table_to_backend()
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Export Data", str(Path.cwd()))
        if not folder:
            return
        try:
            self.state.pp.export(folder)
            self.status.set_message("Exported")
        except Exception as exc:
            self._error("Export failed", exc)

    @reports_data_warnings
    def generate_plot(self) -> None:
        """Plot the X and Y columns as a Basic Plotter scatter plot in a PhysPlot plot window.

        Triggered by *Plot > Generate Plot* (``Ctrl+G``). The table is synced to the backend,
        then :meth:`physplot.PhysPlot.plot_with_module` draws ``("basic", "scatter")`` from the
        X and Y role columns and records a ``PlotModuleStep``. The Template selected in Simple
        Mode (:meth:`_selected_style_module`) is applied to the figure, which then opens in a
        new tab of the Figure Editor plot window (:meth:`_show_module_figure`). A *Generate Plot* row with the
        details ``Create <mode> plot`` (``Single`` in Simple Mode, ``Sequence`` in Advanced
        Mode; see :meth:`_current_plot_mode`) and the target ``X vs Y`` is linked to the
        recorded step, the status reads ``Plot generated`` and the window is refreshed.

        Errors, such as missing X/Y roles or a Figure Editor that is not installed, are reported
        as "Plot failed". If the error happens after the backend call, the ``PlotModuleStep`` is
        already in ``pp.workflow`` but no protocol row is added for it.
        """
        self.sync_table_to_backend()
        try:
            figure = self.state.pp.plot_with_module("basic", "scatter")
            workflow_index = len(self.state.pp.workflow) - 1 if self.state.pp.workflow else None
            apply_style_module(figure, self._selected_style_module())
            self._show_module_figure(figure, "basic: scatter")
            self._remember_live(figure, "basic", "scatter", {})
            self._append_sequence(
                "Generate Plot",
                f"Create {self._current_plot_mode()} plot",
                "X vs Y",
                workflow_index=workflow_index,
            )
            self.status.set_message("Plot generated")
            self._refresh_all()
        except Exception as exc:
            self._error("Plot failed", exc)

    def generate_integrated_plot(self) -> None:
        """Refresh the panels' plot controls and log a display-only protocol row.

        Triggered by *Plot > Update Integrated Preview*. The table is synced to the backend and
        ``ModeManager.refresh_plots`` runs (Simple Mode rebuilds its plotter, plot type and
        template lists; the Advanced panel's ``refresh_plot`` does nothing). A *Generate Plot*
        row with the details ``Create <mode> integrated plot`` and the target ``Plot Preview``
        is added through :meth:`_record`; it has no backend step, so it is not replayed. The
        status reads ``Plot preview updated``. No figure is drawn, and because
        :meth:`_refresh_all` is not called the new row shows in Build Protocol at the next full
        refresh. Errors are reported as "Plot failed".
        """
        self.sync_table_to_backend()
        try:
            self.mode_manager.refresh_plots()
            self._record("Generate Plot", f"Create {self._current_plot_mode()} integrated plot", "Plot Preview")
            self.status.set_message("Plot preview updated")
            self.status.update_state(self.state)
        except Exception as exc:
            self._error("Plot failed", exc)

    def _open_figure_editor(self, figure, plot_canvas=None, title=None):
        """Show a Matplotlib figure in PhysPlot's Figure Editor window, one tab per figure.

        The Figure Editor (``physplot_gui.figure_editor``, PhysPlot's copy of FigureForge on
        the same Python, PyQt6 and Matplotlib) is PhysPlot's plot window: every plot opens
        here, with the Figure Explorer and Property Inspector beside it, the plugins in the
        *Figure Editor* menu and *Export Figure* / *Export Style* in the toolbar. It edits
        the figure object itself, so *Export Plot*, templates and the protocol see the edits.

        1. PhysPlot's plugins are made available (:meth:`_install_figure_editor_plugins`) and
           hidden placeholder artists added (:meth:`_prepare_figure_editor_figure`).
        2. The first figure opens the window; later figures open as new tabs in it. A figure
           already shown just has its tab selected.
        3. ``plot_canvas``, when given, is another canvas showing the figure: it is redrawn
           after each edit and takes the figure back when the tab's window closes.

        :param figure: The Matplotlib figure to show and edit.
        :param plot_canvas: Another canvas showing ``figure``, or ``None``.
        :param title: Tab title, for example ``"basic: scatter"``.
        :returns: The editor window.
        """
        from physplot_gui.figure_editor.gui import MainWindow as FigureEditorWindow
        from physplot_gui.figure_editor.main import create_splash

        self._figure_editors = getattr(self, "_figure_editors", {})
        editor = getattr(self, "_plot_editor", None)
        try:
            alive = editor is not None and editor.isVisible() is not None
        except RuntimeError:  # the window was deleted
            alive = False
        self._install_figure_editor_plugins()
        self._prepare_figure_editor_figure(figure)
        title = title or "Figure"
        if alive:
            manager = editor.manager_for(figure)
            if manager is None:
                manager = editor.add_figure_tab(figure, title)
            else:
                editor.tab_widget.setCurrentIndex(editor.figure_managers.index(manager))
        else:
            splash = create_splash()
            editor = FigureEditorWindow(splash, figure)
            splash.finish(editor)
            manager = editor.fm
            editor.linked_managers.add(manager)
            editor.tab_widget.setTabText(0, title)
            editor.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
            editor.plugin_menu.setTitle("Figure Editor")
            from physplot_gui.widgets.accessibility import style_window as _style_window

            _style_window(editor, APP_STYLESHEET)
            editor.setWindowTitle(f"PhysPlot Plots - {self.windowTitle() or 'PhysPlot'}")
            if LOGO_ICON.exists():
                editor.setWindowIcon(QtGui.QIcon(str(LOGO_ICON)))
            if not self.plots_docked():
                fit_window_to_screen(editor, 1300, 820, center=True)

            def forget_editor():
                try:
                    _forget_editor()
                except RuntimeError:
                    pass  # PhysPlot's own window is already gone (application exit)

            def _forget_editor():
                if getattr(self, "_plot_editor", None) not in (None, editor):
                    return  # an older plot window going away after a newer one opened
                self._plot_editor = None
                self._plots_closed()
                for figure_id, window in list(self._figure_editors.items()):
                    if window is editor:
                        self._figure_editors.pop(figure_id, None)
                for other_canvas, other_figure in list(getattr(self, "_linked_canvases", {}).values()):
                    try:
                        other_figure.set_canvas(other_canvas)
                        other_canvas.draw_idle()
                    except RuntimeError:
                        pass
                self._linked_canvases = {}

            editor.destroyed.connect(forget_editor)
            from physplot_gui.widgets.plot_pane import CloseWatcher

            def closed_in_place():
                forget_editor()
                editor.deleteLater()

            editor._close_watcher = CloseWatcher(editor, closed_in_place)
            self._plot_editor = editor
            if self.plots_docked():
                self.dock_plots(editor)  # the plots live in the main window, right of the table
            else:
                self._add_dock_action(editor).setVisible(True)
        self._figure_editors[id(figure)] = editor
        if plot_canvas is not None:
            self._linked_canvases = getattr(self, "_linked_canvases", {})
            self._linked_canvases[id(figure)] = (plot_canvas, figure)
            syncing = {"busy": False}

            def redraw_other_canvas(_event=None):
                if syncing["busy"]:
                    return
                syncing["busy"] = True
                try:
                    plot_canvas.draw()
                except RuntimeError:
                    pass  # that canvas was closed
                finally:
                    syncing["busy"] = False

            manager.canvas.mpl_connect("draw_event", redraw_other_canvas)
        pane = getattr(self, "plot_pane", None)
        if pane is not None and pane.editor is editor:
            from physplot_gui.widgets.plot_pane import compact_toolbars

            compact_toolbars(editor, True)  # a new tab's toolbar too
            if not pane.isVisible():
                pane.show()
                self._fit_top_split()
            editor.show()
        else:
            editor.show()
            editor.raise_()
        return editor

    @staticmethod
    def _install_figure_editor_plugins() -> None:
        """Point the Figure Editor at its built-in plugins before it starts.

        PhysPlot's own plugins are not copied: the editor loads them in place from the
        folders of :func:`figureforge_plugin_dirs`, passed to it in the
        ``PHYSPLOT_FIGURE_EDITOR_PLUGIN_DIRS`` environment variable (a per-user file replaces a
        bundled file of the same name). FigureForge's preferences are pointed at the
        ``plugins`` folder of PhysPlot's FigureForge copy
        (:meth:`_point_figure_editor_at_plugin_dir`). Runs each time a figure is opened.

        :raises RuntimeError: When none of the plugin folders exists (the message names
            ``FIGUREFORGE_PLUGIN_DIR``).
        """
        if not any(directory.exists() for directory in figureforge_plugin_dirs()):
            raise RuntimeError(f"PhysPlot Figure Editor plugin directory is missing: {FIGUREFORGE_PLUGIN_DIR}")
        os.environ["PHYSPLOT_FIGURE_EDITOR_PLUGIN_DIRS"] = os.pathsep.join(
            str(directory) for directory in figureforge_plugin_dirs() if directory.exists()
        )
        plugin_dir = FIGURE_EDITOR_PACKAGE_DIR / "plugins"
        MainWindow._point_figure_editor_at_plugin_dir(plugin_dir)

    @staticmethod
    def _point_figure_editor_at_plugin_dir(plugin_dir: Path) -> None:
        """Write the Figure Editor's ``preferences.json`` so it loads plugins from ``plugin_dir``.

        The file lives in ``appdirs.user_config_dir("FigureEditor", "PhysLab")``, which is created when missing. Existing preferences are read (an
        unreadable JSON file is treated as empty) and updated: ``plugin_directory`` is set to
        ``plugin_dir`` and ``plugin_requirements`` to ``plugin_dir / "requirements.txt"``,
        while ``theme``, ``debug``, ``show_welcome``, ``recent_files``, ``check_for_updates``
        and ``last_export_path`` keep their current values or get the defaults ``"light"``,
        ``False``, ``False``, ``[]``, ``False`` and ``""``. Other keys are kept.

        :param plugin_dir: The Figure Editor's built-in plugin folder.
        """
        config_dir = Path(user_config_dir("FigureEditor", "PhysLab"))
        config_dir.mkdir(parents=True, exist_ok=True)
        preferences_path = config_dir / "preferences.json"
        if preferences_path.exists():
            try:
                preferences = json.loads(preferences_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                preferences = {}
        else:
            preferences = {}
        preferences.update(
            {
                "plugin_directory": str(plugin_dir),
                "plugin_requirements": str(plugin_dir / "requirements.txt"),
                "theme": preferences.get("theme", "light"),
                "debug": preferences.get("debug", False),
                "show_welcome": preferences.get("show_welcome", False),
                "recent_files": preferences.get("recent_files", []),
                "check_for_updates": preferences.get("check_for_updates", False),
                "last_export_path": preferences.get("last_export_path", ""),
            }
        )
        preferences_path.write_text(json.dumps(preferences, indent=4), encoding="utf-8")

    @staticmethod
    def _prepare_figure_editor_figure(figure) -> None:
        """Add hidden placeholder artists to every axes of a figure before editing.

        For each axes that lacks one, this adds an empty invisible line labelled
        ``_physplot_template_line``, an empty invisible scatter labelled
        ``_physplot_template_scatter``, an empty hidden legend and an empty invisible annotation
        labelled ``_physplot_template_annotation``. Axes that already have an artist of a kind
        are left alone for that kind. :mod:`physplot_gui.plot_styles` recognises the
        ``_physplot_template`` label prefix and leaves the placeholder line and scatter out
        when it saves a template. The figure is changed in place.

        :param figure: The Matplotlib figure that will be opened in the Figure Editor.
        """
        for axes in figure.get_axes():
            if not any(child.__class__.__name__ == "Line2D" for child in axes.get_children()):
                axes.plot([], [], label="_physplot_template_line", visible=False)
            if not any(child.__class__.__name__ == "PathCollection" for child in axes.get_children()):
                axes.scatter([], [], label="_physplot_template_scatter", visible=False)
            if axes.get_legend() is None:
                legend = axes.legend([], [])
                legend.set_visible(False)
            if not any(child.__class__.__name__ == "Annotation" for child in axes.get_children()):
                axes.annotate(
                    "",
                    xy=(0.5, 0.5),
                    xytext=(0.5, 0.5),
                    xycoords="axes fraction",
                    textcoords="axes fraction",
                    annotation_clip=False,
                    label="_physplot_template_annotation",
                    visible=False,
                )

    def set_column_role(self, column: str, role: str) -> None:
        """Apply a role picked in a column's dropdown and record it.

        Connected to ``CentralTable.role_changed``. The role is set on the backend dataset
        (the backend moves a single-use role such as X or Y away from the column that had it,
        which then becomes Ignore). For every role except ``Ignore`` a row is recorded with the
        action ``Set <role>``, the details ``Set column as <role>``, the column as target and a
        ``SetRoleStep`` such as ``SetRoleStep({"x": "Time"})`` (role names are converted by
        :meth:`_role_key`). Choosing ``Ignore`` for a column that had a role records a
        *Clear Role* row with ``SetRoleStep({"ignore": column})`` so a replay ends with the
        same roles; for a column that was already Ignore nothing is recorded. The
        role dropdowns are then redrawn from the backend roles and the status bar counts
        updated; :meth:`_refresh_all` is not called, so the new row shows in Build Protocol at
        the next full refresh.

        Errors, for example a column that the backend dataset does not contain, are reported
        as "Role update failed".

        :param column: Name of the column whose dropdown changed.
        :param role: The chosen role label, for example ``"X"`` or ``"Y Error"``.
        """
        try:
            previous = self.state.roles.get(column, "Ignore")
            self.state.set_role(column, role)
            if role != "Ignore":
                key = self._role_key(role)
                self._append_sequence(
                    f"Set {role}",
                    f"Set column as {role}",
                    column,
                    workflow_step=SetRoleStep({key: column}),
                )
            elif previous != "Ignore":
                # Clearing a role is recorded too, so a replay ends with the same roles.
                self._append_sequence(
                    "Clear Role",
                    f"Clear {previous} (set column to Ignore)",
                    column,
                    workflow_step=SetRoleStep({"ignore": column}),
                )
            self.central_table.set_roles(self.state.roles)
            self.status.update_state(self.state)
        except Exception as exc:
            self._error("Role update failed", exc)

    def group_column(self) -> str | None:
        """The column with the Group role, or ``None``."""
        return next((column for column, role in self.state.roles.items() if role == "Group"), None)

    def open_group_setup(self, then=None) -> bool:
        """Show *Group Setup* beside the table; *Apply Groups* applies the chosen grouping.

        Groups come from an existing column (it gets the Group role) or from row ranges,
        which write a *Group* column. Either way one *Set Groups* protocol row is recorded,
        holding the cell edits and the role, so the grouping replays with the sequence.
        ``then`` is called after the groups are applied (for example to draw the plot that
        needed them). Returns ``True`` when the panel was shown.
        """
        self.sync_table_to_backend()
        frame = self.state.dataframe
        if frame.empty:
            self.status.set_message("Enter or import data before setting up groups")
            return False

        def apply(spec):
            try:
                self.apply_group_spec(spec)
            except Exception as exc:
                self._error("Group setup failed", exc)
                return
            if then is not None:
                then()

        self._group_setup = GroupSetupDialog(frame, self.group_column(), self, roles=self.state.roles,
                                             on_apply=apply)
        self.show_side_panel(self._group_setup)
        self.status.set_message("Choose the groups in the panel beside the table")
        return True

    def apply_group_spec(self, spec: dict) -> None:
        """Apply a :meth:`GroupSetupDialog.result_spec` and record it as one protocol row.

        Group may be held by several columns and plotters use the first, so every other
        column that has the Group role is cleared first (recorded too). Row ranges are
        recorded as one ``AssignGroupsStep`` (``"A: 1-4; B: 5-end"``), not one step per cell.
        """
        steps = []
        if spec["mode"] == "column":
            column = spec["column"]
            details = f"Group rows by the values in '{column}'"
        else:
            existing = self.group_column()
            column = existing if existing and existing.startswith("Group") else "Group"
            number = 2
            while column != existing and column in self.state.dataframe.columns:
                column, number = f"Group {number}", number + 1
            step = AssignGroupsStep(column, spec["ranges"])
            step.apply(self.state.pp)
            steps.append(step)
            details = f"Groups by rows: {step.groups}"
        for other, role in list(self.state.roles.items()):
            if role == "Group" and other != column:
                self.state.set_role(other, "Ignore")
                steps.append(SetRoleStep({"ignore": other}))
        self.state.set_role(column, "Group")
        steps.append(SetRoleStep({"group": column}))
        self._append_sequence("Set Groups", details, column, workflow_steps=steps)
        self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
        self.status.set_message(f"Groups set from '{column}'")
        self._refresh_all()

    def rename_column(self, old_name: str, new_name: str) -> None:
        """Rename a column in the backend and record a ``RenameColumnStep``.

        Connected to ``CentralTable.column_renamed``, emitted after the user renames a column
        (double-click on the header, or *Rename Column* in the header's context menu) and the
        table has already changed its header. When the backend dataset has a column called
        ``old_name``, its 1-based column number is looked up and the column is renamed there
        with :meth:`physplot.PhysPlot.rename_column`; otherwise the number is taken from a
        default name such as ``Column 4`` (or left as ``None``) and the backend is not
        changed. In both cases a *Rename Column* row (``old -> new``, target the new name) is
        recorded with ``RenameColumnStep(old_name, new_name, old_column_number=<number>)``, so
        a replay can fall back to the column number when no column has the old name. The
        window is refreshed.
        Errors are reported as "Column rename failed".

        :param old_name: The column's previous name.
        :param new_name: The column's new name.
        """
        try:
            old_number = self._column_number_from_name(old_name)
            if self.state.pp.dataset is not None and old_name in self.state.pp.dataset.dataframe.columns:
                old_number = self.state.pp.dataset.get_column_number(old_name)
                self.state.pp.rename_column(old_name, new_name)
            self._append_sequence(
                "Rename Column",
                f"{old_name} -> {new_name}",
                new_name,
                workflow_step=RenameColumnStep(old_name, new_name, old_column_number=old_number),
            )
            self._refresh_all()
        except Exception as exc:
            self._error("Column rename failed", exc)

    def record_cell_edit(self, row_index: int, column: str, value: str, column_number: int) -> None:
        """Record one edited cell as a ``SetCellValueStep``.

        Connected to ``CentralTable.cell_value_changed``, which fires for each cell the user
        types into and for each cell filled by a paste. Adds an *Edit Cell* row with the
        details ``Row <row>, <column>`` and the new value as target, linked to
        ``SetCellValueStep(row_index, column, value, column_number=column_number)``. The new
        value itself reaches the backend through :meth:`sync_table_to_backend`, which runs on
        the ``table_edited`` signal. The window is not refreshed here.

        :param row_index: 1-based data row number, as shown in the row header.
        :param column: Name of the edited column.
        :param value: The cell's new text.
        :param column_number: 1-based column position, used on replay when the name is not
            found.
        """
        self._append_sequence(
            "Edit Cell",
            f"Row {row_index}, {column}",
            value,
            workflow_step=SetCellValueStep(row_index, column, value, column_number=column_number),
        )

    def record_row_delete(self, row_indices: list[int]) -> None:
        """Record deleted table rows as a ``DeleteRowsStep``.

        Connected to ``CentralTable.rows_deleted`` (*Delete Row* in the row-number context
        menu). Adds a *Delete Rows* row with the details ``Rows 3, 4`` and the target
        ``Table``, linked to ``DeleteRowsStep(row_indices)``. The rows have already been
        removed from the table; the backend dataset follows through
        :meth:`sync_table_to_backend`. The window is not refreshed here.

        :param row_indices: 1-based data row numbers that were deleted, in ascending order.
        """
        self._append_sequence(
            "Delete Rows",
            f"Rows {', '.join(str(row) for row in row_indices)}",
            "Table",
            workflow_step=DeleteRowsStep(row_indices),
        )

    def record_column_delete(self, columns: list[str], column_numbers: list[int]) -> None:
        """Record deleted table columns as a ``DeleteColumnsStep``.

        Connected to ``CentralTable.columns_deleted`` (*Delete Column* in the header context
        menu). Adds a *Delete Columns* row with the column names as details and the target
        ``Table``, linked to ``DeleteColumnsStep(columns, column_numbers=column_numbers)``.
        The columns have already been removed from the table; the backend dataset follows
        through :meth:`sync_table_to_backend`. The window is not refreshed here.

        :param columns: Names of the deleted columns.
        :param column_numbers: Their 1-based positions before the deletion.
        """
        self._append_sequence(
            "Delete Columns",
            ", ".join(columns),
            "Table",
            workflow_step=DeleteColumnsStep(columns, column_numbers=column_numbers),
        )

    @reports_data_warnings
    def apply_simple_transform(self, input_column: str, output: str, function_name: str | dict, multiplier: float, offset: float):
        """Apply a built-in or plugin transformation to a column, as Simple Mode's *Apply* does.

        Does nothing when ``input_column`` is empty. When the input column has no non-blank
        cell in the table, the status reads ``Enter or import data before applying a
        transformation`` and nothing else happens. An empty ``output`` means "overwrite the
        input column".

        A plugin entry (a dict with a ``module``) is handed to :meth:`_apply_function_plugin`,
        which passes ``multiplier`` and ``offset`` to the plugin. Built-in functions are mapped
        to backend parameters:

        * ``identity`` runs the backend ``multiply`` with ``factor=multiplier`` (so the
          protocol shows ``multiply``);
        * ``multiply`` uses ``factor=multiplier``;
        * ``add`` and ``subtract`` use ``value=offset``;
        * ``divide`` uses ``divisor=multiplier`` (``1`` when the multiplier is 0);
        * every other function runs without parameters.

        Each call goes through :meth:`_apply_transform`. For any built-in function other than
        ``add`` and ``subtract``, a non-zero ``offset`` is then applied by a second ``add``
        transformation on the output column, which is recorded as a separate protocol row.

        :param input_column: Name of the source column.
        :param output: Name of the output column; a new name adds a column and an existing
            name overwrites that column.
        :param function_name: A backend function name, or a plugin entry from
            :meth:`simple_function_entries`.
        :param multiplier: Factor for ``identity``, ``multiply`` and ``divide``; passed to
            plugins.
        :param offset: Value added to the result; used directly by ``add`` and ``subtract``.
        """
        if not input_column:
            return
        if not self._column_has_values(input_column):
            self.status.set_message("Enter or import data before applying a transformation")
            return
        output = output or input_column
        if isinstance(function_name, dict) and function_name.get("module") is not None:
            self._apply_function_plugin(input_column, output, function_name, multiplier, offset)
            return
        params = {}
        function_to_run = function_name
        if function_name == "identity":
            function_to_run = "multiply"
            params["factor"] = multiplier
        elif function_name == "multiply":
            params["factor"] = multiplier
        elif function_name in {"add", "subtract"}:
            params["value"] = offset
        elif function_name == "divide":
            params["divisor"] = multiplier or 1
        self._apply_transform({"input": input_column, "function": function_to_run, "params": params, "output": output})
        if function_name not in {"add", "subtract"} and offset:
            self._apply_transform({"input": output, "function": "add", "params": {"value": offset}, "output": output})

    def apply_backend_transform(
        self,
        input_column: str,
        function_entry: str | dict,
        multiplier: float,
        offset: float,
        output: str,
    ) -> None:
        """Run the transformation configured in Simple Mode's *Mathematical Transformation*.

        Called by the panel's *Apply* button with the *Input* column, the selected *Function*
        entry, a multiplier of ``1.0``, the ``+`` offset and the *Output* text. Does nothing
        when no input column is selected. The function name is read from the entry's
        ``function_name`` (built-in functions) or ``display_name`` (plugins); plugin entries
        are passed on whole so the plugin module can be used. An empty output defaults to
        ``<input>_<function name>``. The work is done by :meth:`apply_simple_transform`.

        :param input_column: Name of the source column.
        :param function_entry: An entry from :meth:`simple_function_entries`, or a function
            name.
        :param multiplier: Factor passed on to :meth:`apply_simple_transform`.
        :param offset: Offset passed on to :meth:`apply_simple_transform`.
        :param output: Name of the output column, or an empty string for the default name.
        """
        if not input_column:
            return
        if isinstance(function_entry, dict):
            function_name = function_entry.get("function_name") or function_entry.get("display_name", "")
            function_to_run = function_entry if function_entry.get("module") is not None else function_name
        else:
            function_name = str(function_entry)
            function_to_run = function_name
        output = output or f"{input_column}_{function_name}"
        self.apply_simple_transform(input_column, output, function_to_run, multiplier, offset)

    def _column_has_values(self, column_name: str) -> bool:
        """Return whether a table column contains at least one non-blank cell.

        Reads the whole central table (without trimming), so it reflects what the user sees
        rather than the backend dataset.

        :param column_name: Column name as shown in the table.
        :returns: ``False`` when the column does not exist or all its cells are empty or
            whitespace.
        """
        df = self.central_table.to_dataframe(trim_empty=False)
        if column_name not in df.columns:
            return False
        return df[column_name].astype(str).str.strip().ne("").any()

    def _apply_function_plugin(self, input_column: str, output_column: str, entry: dict, multiplier: float, offset: float) -> None:
        """Apply a transformation plugin from ``config/transformations``.

        Runs :meth:`_apply_transform` with the plugin's file stem (``entry["name"]``) as the
        backend function name, ``multiplier`` and ``offset`` as parameters and the plugin's
        ``display_name`` as the label shown in the protocol row's details.

        :param input_column: Name of the source column.
        :param output_column: Name of the output column.
        :param entry: The plugin entry (keys ``name`` and ``display_name`` are used).
        :param multiplier: Passed to the plugin as ``multiplier``.
        :param offset: Passed to the plugin as ``offset``.
        """
        # The backend resolves the plugin by file stem, so the recorded
        # TransformColumnStep replays in sequences, exports and bulk runs.
        self._apply_transform(
            {
                "input": input_column,
                "function": entry["name"],
                "params": {"multiplier": multiplier, "offset": offset},
                "output": output_column,
                "label": entry["display_name"],
            }
        )

    def add_pipeline_step(self, payload: dict) -> None:
        """Apply a pipeline-style transformation; same as :meth:`apply_pipeline_step`.

        :param payload: See :meth:`apply_pipeline_step`.
        """
        self.apply_pipeline_step(payload)

    def apply_pipeline_step(self, payload: dict) -> None:
        """Apply a transformation described by a pipeline-style payload.

        The payload's ``params`` text, such as ``"factor=2, value=0.5"``, is parsed by
        :meth:`_parse_params` (numbers become floats). The function defaults to ``multiply``
        and the output to ``<input>_<function>``. The transformation then runs through
        :meth:`_apply_transform`, which records it. No control in the bundled panels calls this
        method.

        :param payload: A dict with the keys ``input``, ``function``, ``params`` (text) and
            ``output`` (optional).
        """
        params = self._parse_params(payload.get("params", ""))
        step = {
            "input": payload.get("input", ""),
            "function": payload.get("function", "multiply"),
            "params": self._format_params(params),
            "output": payload.get("output") or f"{payload.get('input')}_{payload.get('function')}",
        }
        self._apply_transform({**step, "params": params})

    def _apply_transform(self, step: dict) -> None:
        """Run one column transformation in the backend and record it.

        This is where every GUI transformation ends up. The table is synced to the backend
        first, then :meth:`physplot.PhysPlot.transform` computes the output column (adding it,
        or overwriting an existing column of that name) and records a
        ``TransformColumnStep`` in ``pp.workflow``. A display entry (with the parameters
        formatted by :meth:`_format_params`) is appended to ``state.transformations``, the
        table is redrawn from the backend dataset, and a *Transform* protocol row is added
        with the label (or function name) as details and ``<input> -> <output>`` as target,
        linked to the step the backend recorded. The status then reads ``Transformation
        applied`` and the window is refreshed.

        Errors are reported as "Transformation failed". When the backend call itself fails
        (for example an input column without numeric values or an unknown function), nothing
        is recorded.

        :param step: A dict with the keys ``input``, ``function``, ``output``, ``params`` (a
            dict of keyword arguments for the function, optional) and ``label`` (optional text
            for the protocol row).
        """
        self.sync_table_to_backend()
        try:
            self.state.pp.transform(step["input"], step["function"], output=step["output"], **step.get("params", {}))
            workflow_index = len(self.state.pp.workflow) - 1 if self.state.pp.workflow else None
            display_step = {
                "input": step["input"],
                "function": step["function"],
                "params": self._format_params(step.get("params", {})),
                "output": step["output"],
            }
            self.state.transformations.append(display_step)
            self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
            self._append_sequence(
                "Transform",
                step.get("label") or step["function"],
                f"{step['input']} -> {step['output']}",
                workflow_index=workflow_index,
            )
            self.status.set_message("Transformation applied")
            self._refresh_all()
        except Exception as exc:
            self._error("Transformation failed", exc)

    def generate_module_plot(self, plotter_id: str, plot_type: str, style_module=None, fit_config=None) -> None:
        """Draw a plot with the selected plotter module, as Simple Mode's *Generate Plot* does.

        Does nothing when no plotter is selected. The table is synced to the backend first. A
        ``fit_config`` is passed to the backend as ``lsq_fit=fit_config`` so a least-squares
        fit is overlaid. Then, by plotter:

        * ``"basic"`` (Basic Plotter): :meth:`physplot.PhysPlot.plot_with_module` draws the
          figure and records a ``PlotModuleStep`` (including the fit settings); the Template is
          applied and the figure is shown in a PhysPlot plot dialog (:meth:`_show_module_figure`).
        * A loader-declared callable plotter (id ``"loader:<name>"``): run by
          :meth:`_run_custom_plotter`; no backend step is recorded, so the protocol row is
          display-only. Asking for an LSQ fit raises "LSQ fit from Simple Mode is available for
          backend plotter modules.". The Template is applied and the figure is shown in a
          PhysPlot plot dialog (:meth:`_show_module_figure`).
        * Any other backend plotter: drawn, recorded and shown like the Basic Plotter.

        Every dialog is titled ``PhysPlot - <plotter>: <plot type>`` and its *Advanced
        Styling…* button opens the figure in the Figure Editor.

        The Template is applied to the figure after the backend call and is not part of the
        recorded step. A *Generate Plot* row with the details ``Create <plotter> <plot type>``
        and the target ``Plotter Module`` is added, the status reads ``Plot generated`` and the
        window is refreshed. Errors are reported as "Plot failed"; if the error happens after
        the backend call, the ``PlotModuleStep`` is already recorded in ``pp.workflow`` but has
        no protocol row.

        :param plotter_id: Id from :meth:`plotter_entries`, for example ``"basic"``.
        :param plot_type: Plot type from :meth:`plot_type_entries`, for example ``"scatter"``.
        :param style_module: Path of the template JSON file, or ``None`` for no template.
        :param fit_config: The panel's LSQ fit settings (``enabled``, ``expression``,
            ``parameters``, ``initial``, ``label``, ``line_style``, ``line_width``,
            ``show_legend``), or ``None`` when *LSQ fit* is not ticked.
        """
        if not plotter_id:
            return
        self.sync_table_to_backend()
        try:
            plot_config = {"lsq_fit": fit_config} if fit_config else {}
            if plotter_id == "basic":
                figure = self.state.pp.plot_with_module(plotter_id, plot_type, **plot_config)
                workflow_index = len(self.state.pp.workflow) - 1 if self.state.pp.workflow else None
                apply_style_module(figure, style_module)
                figure._physplot_workflow_index = workflow_index
                self._show_module_figure(figure, f"{plotter_id}: {plot_type}")
                self._remember_live(figure, plotter_id, plot_type, plot_config)
            elif plotter_id in self._custom_plotters:
                if fit_config:
                    raise ValueError("LSQ fit from Simple Mode is available for backend plotter modules.")
                figure = self._run_custom_plotter(plotter_id, plot_type)
                workflow_index = None
                apply_style_module(figure, style_module)
                self._show_module_figure(figure, f"{plotter_id}: {plot_type}")
            else:
                figure = self.state.pp.plot_with_module(plotter_id, plot_type, **plot_config)
                workflow_index = len(self.state.pp.workflow) - 1 if self.state.pp.workflow else None
                apply_style_module(figure, style_module)
                figure._physplot_workflow_index = workflow_index
                self._show_module_figure(figure, f"{plotter_id}: {plot_type}")
                self._remember_live(figure, plotter_id, plot_type, plot_config)
            self._append_sequence(
                "Generate Plot",
                plot_details(plotter_id, plot_type, fit_config),
                "Plotter Module",
                workflow_index=workflow_index,
            )
            self.status.set_message("Plot generated")
            self._refresh_all()
        except Exception as exc:
            self._error("Plot failed", exc)

    def _run_custom_plotter(self, plotter_id: str, plot_type: str):
        """Call a plotter function declared by a loader plugin and return its figure.

        The function is tried with these call forms, in order, moving on only when a call
        raises ``TypeError``:

        1. ``function(dataset, plot_type=plot_type, config=config)``
        2. ``function(dataset, plot_type)``
        3. ``function(dataset)``
        4. ``function(dataframe, roles=column_roles, metadata=metadata, plot_type=plot_type)``
        5. ``function(dataframe)``

        When every form raises ``TypeError``, ``function(dataset)`` is called once more and its
        error propagates. A ``TypeError`` raised inside the plotter itself is treated the same
        way as a signature mismatch. ``config`` is a copy of the entry's declared ``config``.
        The figure is stored as ``state.pp.last_figure`` so *Export Plot* can save it.

        :param plotter_id: A ``"loader:<name>"`` id present in ``self._custom_plotters``.
        :param plot_type: The selected plot type.
        :returns: The figure returned by the plotter function.
        """
        entry = self._custom_plotters[plotter_id]
        function = entry["callable"]
        dataset = self.state.pp.get_active_dataset()
        config = dict(entry.get("config") or {})
        for call in (
            lambda: function(dataset, plot_type=plot_type, config=config),
            lambda: function(dataset, plot_type),
            lambda: function(dataset),
            lambda: function(dataset.dataframe, roles=dataset.column_roles, metadata=dataset.metadata, plot_type=plot_type),
            lambda: function(dataset.dataframe),
        ):
            try:
                figure = call()
                break
            except TypeError:
                continue
        else:
            figure = function(dataset)
        self.state.pp.last_figure = figure
        return figure

    def export_module_plot(self) -> None:
        """Save the most recently generated plot to an image file.

        Triggered by Simple Mode's *Export Plot* button. Uses ``state.pp.last_figure``; when no
        plot has been generated yet, "Export plot failed" is reported with "Generate a plot
        before exporting.". Otherwise an *Export Plot* save dialog opens with the suggested
        file ``physplot_plot.png`` in the current working directory and the filters PNG, PDF,
        SVG and All Files, and the figure is saved at 300 dpi. The status then reads ``Plot
        exported``; errors are reported as "Export plot failed". Changes made in the Figure
        Editor are included: it edits this same figure in PhysPlot's process. Nothing is
        recorded in the protocol.
        """
        figure = getattr(self.state.pp, "last_figure", None)
        if figure is None:
            self._error("Export plot failed", RuntimeError("Generate a plot before exporting."))
            return
        from physplot_gui.figure_editor.dialogs.physplot_export import ExportFigureDialog

        name = re.sub(r"[^\w\-]+", "_", f"{self.sheets[self._sheet_index]['name']}_plot").strip("_") or "plot"
        try:
            # the same window as the plot's own Save plot button: format, size (width x height), file name
            ExportFigureDialog(figure, None, self, start_dir=Path.cwd(), start_name=name).exec()
        except Exception as exc:
            self._error("Export plot failed", exc)

    def _show_module_figure(self, figure, title: str) -> None:
        """Show a plot in PhysPlot's plot window: a new tab of the Figure Editor.

        Every plot PhysPlot draws opens here (:meth:`_open_figure_editor`). In the tab the
        user clicks a part to edit it in the Property Inspector, and double-clicks a title,
        axis label or legend entry to type new text in place
        (:class:`~physplot_gui.widgets.inline_text_edit.InlineTextEditor`); edited titles and
        axis labels are recorded in the plot's protocol step (:meth:`_record_plot_text`).
        The canvases are kept in ``self._plot_canvases`` (newest last).

        :param figure: The Matplotlib figure to show.
        :param title: The tab title; callers pass ``"<plotter id>: <plot type>"``.
        """
        figure._physplot_state = self.state  # edits later find their step in the table that drew it
        try:
            # axis labels and ticks stay inside the picture, also when the plot area is narrow
            def _tighten(_event=None, fig=figure):
                try:
                    fig.tight_layout()
                except Exception:
                    pass

            _tighten()
            if getattr(figure.canvas, "mpl_connect", None) and not getattr(figure, "_physplot_tight", False):
                figure._physplot_tight = True
                figure.canvas.mpl_connect("resize_event", _tighten)
        except Exception:
            pass
        editor = self._open_figure_editor(figure)
        if editor is None:  # replaced in tests
            return
        manager = editor.manager_for(figure)
        if manager is None:
            return
        index = editor.figure_managers.index(manager)
        editor.tab_widget.setTabText(index, title)
        canvas = manager.canvas
        if getattr(canvas, "inline_text_editor", None) is None:
            canvas.inline_text_editor = InlineTextEditor(
                canvas,
                on_change=lambda text, value: self._text_edited_in_place(manager, figure, text, value),
                on_error=lambda message: editor.statusBar().showMessage(message, 8000),
            )
        step = self._plot_step_of(figure)
        manager.stored_edits = dict((step.config or {}).get("edits") or {}) if step is not None else {}
        manager.record_edits = lambda edits: self._style_edited(figure, edits)
        canvas.draw_idle()
        self._plot_canvases = getattr(self, "_plot_canvases", [])
        self._plot_canvases.append(canvas)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt name)
        """Close the plot window (the Figure Editor) with PhysPlot, as the plot dialogs did."""
        editor = getattr(self, "_plot_editor", None)
        if editor is not None:
            try:
                editor.close()
            except RuntimeError:
                pass
        builder = getattr(self, "_pipeline_editor", None)
        if builder is not None:
            builder.hide()
        super().closeEvent(event)

    def plot_canvas(self, index: int = -1):
        """The canvas of an open plot tab (``-1``: the newest), or ``None``."""
        canvases = getattr(self, "_plot_canvases", [])
        try:
            return canvases[index]
        except IndexError:
            return None

    def _plot_step_of(self, figure):
        """The ``PlotModuleStep`` that drew ``figure``, or ``None``."""
        index = getattr(figure, "_physplot_workflow_index", None)
        workflow = getattr(figure, "_physplot_state", self.state).pp.workflow
        if not isinstance(index, int) or not 0 <= index < len(workflow):
            return None
        step = workflow[index]
        return step if isinstance(step, PlotModuleStep) else None

    def _style_edited(self, figure, edits: dict) -> None:
        """Store the colour, thickness, range, hide... changes of a plot in its step (``edits``)."""
        step = self._plot_step_of(figure)
        if step is None:
            return
        current = dict((step.config or {}).get("edits") or {})
        if current == edits:
            return
        step.config = dict(step.config or {})
        if edits:
            step.config["edits"] = dict(edits)
        else:
            step.config.pop("edits", None)
        index = figure._physplot_workflow_index
        for row in getattr(figure, "_physplot_state", self.state).timeline:
            if index in (row.get("workflow_indices") or []):
                row["code"] = self._sequence_code_for_indices(row["workflow_indices"])
        self._schedule_timeline_refresh()
        self.status.set_message("Change recorded in the protocol")

    def _text_edited_in_place(self, manager, figure, text, value: str) -> None:
        """Record an in-place text edit and bring the plot window's side panels up to date.

        The Figure Explorer names a part by its text and the Property Inspector shows its text,
        so both would still show the old words after a double-click edit. They are rebuilt with
        the edited part selected.
        """
        self._record_plot_text(figure, text, value)
        editor = getattr(manager.canvas, "inline_text_editor", None)
        if editor is not None:
            old_text, old_source = editor.last_change
            new_text, new_source = text.get_text(), getattr(text, "_physplot_source", None)

            def put(shown, source, written):
                text.set_text(shown)
                text._physplot_source = source
                self._record_plot_text(figure, text, written)

            manager.history.record(
                "Edit text",
                lambda: put(new_text, new_source, value),
                lambda: put(old_text, old_source, old_source or old_text),
            )
        try:
            manager.refresh_selection(text)
        except Exception:  # a stale side panel must never break the edit that was just kept
            pass

    def _record_plot_text(self, figure, text, value: str) -> None:
        """Store a title or axis label edited in the plot window in the figure's plot step.

        The edit goes into the ``PlotModuleStep``'s ``text`` setting (``{"0.title": ...}``),
        so replays, exported sequences and Run Sequence draw the same text. Legend entries
        are changed on screen only.
        """
        from physplot.core.units import text_key

        key = text_key(figure, text)
        index = getattr(figure, "_physplot_workflow_index", None)
        workflow = getattr(figure, "_physplot_state", self.state).pp.workflow
        if key is None or not isinstance(index, int) or not 0 <= index < len(workflow):
            self.status.set_message("Text changed in this plot (not recorded in the protocol)")
            return
        step = workflow[index]
        if not isinstance(step, PlotModuleStep):
            return
        step.config = dict(step.config or {})
        step.config["text"] = {**(step.config.get("text") or {}), key: value}
        for row in self.state.timeline:
            if index in (row.get("workflow_indices") or []):
                row["code"] = self._sequence_code_for_indices(row["workflow_indices"])
        self._schedule_timeline_refresh()
        self.status.set_message(f"Plot text changed and recorded ({key})")

    def delete_pipeline_step(self, index: int) -> None:
        """Remove one entry from the display list of applied transformations.

        Only ``state.transformations`` changes: the column the transformation created, the
        backend sequence and the protocol rows stay as they are. Out-of-range indices are
        ignored. No control in the bundled panels calls this method.

        :param index: Position of the entry in ``state.transformations``.
        """
        if 0 <= index < len(self.state.transformations):
            self.state.transformations.pop(index)
            self._refresh_all()

    def clear_pipeline(self) -> None:
        """Empty the display list of applied transformations.

        Only ``state.transformations`` is cleared; table data, the backend sequence and the
        protocol rows are unchanged. No control in the bundled panels calls this method.
        """
        self.state.transformations.clear()
        self._refresh_all()

    def import_pipeline(self) -> None:
        """Load the display list of transformations from a pipeline JSON file.

        An *Import Pipeline* dialog opens in the writable ``config/pipelines`` folder. The
        chosen file's JSON content replaces ``state.transformations``; the transformations are
        not applied to the data and nothing is recorded in the protocol. Errors are reported
        as "Import pipeline failed". No control in the bundled panels calls this method.
        """
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Import Pipeline",
            str(writable_plugin_dir("pipelines")),
            "JSON Files (*.json)",
        )
        if not path:
            return
        try:
            self.state.transformations = json.loads(Path(path).read_text(encoding="utf-8"))
            self._refresh_all()
        except Exception as exc:
            self._error("Import pipeline failed", exc)

    def export_pipeline(self) -> None:
        """Save the display list of applied transformations as a pipeline JSON file.

        An *Export Pipeline* save dialog suggests ``pipeline.json`` in the writable
        ``config/pipelines`` folder. ``state.transformations`` (one ``{"input", "function",
        "params", "output"}`` entry per applied transformation, with ``params`` as display
        text) is written as indented JSON and the status reads ``Pipeline exported``. Write
        errors are not caught here. No control in the bundled panels calls this method.
        """
        default_path = writable_plugin_dir("pipelines") / "pipeline.json"
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Export Pipeline", str(default_path), "JSON Files (*.json)")
        if path:
            Path(path).write_text(json.dumps(self.state.transformations, indent=2), encoding="utf-8")
            self.status.set_message("Pipeline exported")

    def fit_model(self) -> None:
        """Fit a straight line to the X and Y role columns in the backend.

        Syncs the table, then calls :meth:`physplot.PhysPlot.fit` with ``"linear"``, which
        stores the slope and intercept in ``state.pp.fit_result`` (see
        :meth:`show_fit_results`). The status reads ``Fit complete`` and the window is
        refreshed. The fit is not recorded in the protocol. Errors, such as a missing X or Y
        role, are reported as "Fit failed". No control in the bundled panels calls this
        method; Simple Mode fits through the *LSQ fit* option of :meth:`generate_module_plot`.
        """
        try:
            self.sync_table_to_backend()
            self.state.pp.fit("linear")
            self.status.set_message("Fit complete")
            self._refresh_all()
        except Exception as exc:
            self._error("Fit failed", exc)

    def show_fit_results(self) -> None:
        """Show the backend's last fit result in a *Fit Results* message box.

        Each entry of ``state.pp.fit_result`` is shown on its own ``key: value`` line (for a
        linear fit: kind, x, y, slope and intercept; for an LSQ fit from a plot: method,
        expression and parameters). Without a result the box reads "No fit result yet.". No
        control in the bundled panels calls this method.
        """
        result = self.state.pp.fit_result
        text = "No fit result yet."
        if result:
            text = "\n".join(f"{key}: {value}" for key, value in result.items())
        QtWidgets.QMessageBox.information(self, "Fit Results", text)

    def start_recording(self) -> None:
        """Set the backend's recording flag and log a display-only *Start Tracking* row.

        Calls :meth:`physplot.PhysPlot.start_recording` and adds a row reading "Sequence
        tracking is always on" with the target ``Advanced``; it has no backend step. The GUI
        records every action regardless of this flag. No control in the bundled panels calls
        this method.
        """
        self.state.pp.start_recording()
        self._append_sequence("Start Tracking", "Sequence tracking is always on", "Advanced")
        self._refresh_all()

    def stop_recording(self) -> None:
        """Log a display-only *Tracking* row and clear the backend's recording flag.

        Adds a row reading "Sequence tracking stays on" with the target ``Advanced`` (no
        backend step), then calls :meth:`physplot.PhysPlot.stop_recording`. The GUI keeps
        recording every action regardless of this flag. No control in the bundled panels
        calls this method.
        """
        self._append_sequence("Tracking", "Sequence tracking stays on", "Advanced")
        self.state.pp.stop_recording()
        self._refresh_all()

    def save_workflow(self) -> None:
        """Save the protocol as a runnable ``Sequence.py`` file.

        Triggered by *Protocol > Export Sequence.py...* (``Ctrl+S``) and the *Export
        Sequence.py* button of Build Protocol. A *Save Sequence.py* dialog suggests
        ``sequence.py`` in the writable ``config/sequences`` folder. The backend writes the
        same Python source that *Copy Sequence Code* produces
        (:meth:`physplot.PhysPlot.save_workflow`): a ``WORKFLOW_STEPS`` list plus
        ``build_workflow()`` and ``run()`` helpers, usable from notebooks, scripts or
        ``physplot run-workflow``. The file becomes ``state.workflow_file`` (shown as
        ``Workflow:`` in the Advanced Mode status bar), the status reads ``Sequence saved``
        and the window is refreshed. Errors are reported as "Save workflow failed".
        """
        default_path = writable_plugin_dir("sequences") / "sequence.py"
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self,
            "Save Sequence.py",
            str(default_path),
            "Python Files (*.py)",
        )
        if not path:
            return
        try:
            self.state.pp.save_workflow(path)
            self.state.workflow_file = Path(path)
            self.status.set_message("Sequence saved")
            self._refresh_all()
        except Exception as exc:
            self._error("Save workflow failed", exc)

    def open_workflow(self) -> None:
        """Replace the protocol with the steps of a ``Sequence.py`` file.

        Triggered by *Protocol > Import Sequence.py...* and the *Import Sequence.py* button of
        Build Protocol. A *Load Sequence.py* dialog opens in the writable
        ``config/sequences`` folder. The chosen file is executed as Python by
        :meth:`physplot.PhysPlot.load_workflow` and must define ``WORKFLOW_STEPS`` or
        ``build_workflow()``. Its steps replace ``pp.workflow``, the protocol rows are rebuilt
        from them (:meth:`_sequence_rows_from_steps`), the file becomes
        ``state.workflow_file`` and the status reads ``Sequence loaded``. The steps are not run
        and the table is not changed; use *Apply This Sequence* to replay them. Errors are
        reported as "Load sequence failed" and leave the protocol as it was. The window is
        refreshed whenever a file was chosen.
        """
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Load Sequence.py",
            str(writable_plugin_dir("sequences")),
            "Python Files (*.py)",
        )
        if path:
            try:
                steps = self.state.pp.load_workflow(path)
                self._push_steps_undo()
                self.state.pp.workflow = list(steps)
                self.state.timeline = self._sequence_rows_from_steps(steps)
                self.state.workflow_file = Path(path)
                self.status.set_message("Sequence loaded")
            except Exception as exc:
                self._error("Load sequence failed", exc)
            self._refresh_all()

    def run_workflow(self) -> None:
        """Replay the current protocol; same as :meth:`apply_current_sequence`."""
        self.apply_current_sequence()

    def apply_current_sequence(self) -> None:
        """Replay the whole protocol on the table and show each row's status.

        Triggered by *Protocol > Apply This Sequence* (``Ctrl+R``) and the *Apply This
        Sequence* button of Build Protocol. With an empty protocol, "Apply sequence failed" is
        reported with "Build or import a protocol sequence first.". Otherwise
        :meth:`_run_current_sequence` replays every step from the first one, redraws the table
        and fills the Status column (OK, Failed or Skipped), and the status reads
        ``Sequence complete``.

        When a step fails, the replay stops there, later steps are Skipped and the table keeps
        the state reached before the failure. The failure is reported as "Apply sequence
        failed" with the text ``Row N failed (<StepName>): <error>`` (a dialog, or stderr on
        the offscreen platform), and the status bar keeps that text. An exception raised by the
        run itself (outside the per-step results) is also reported as "Apply sequence failed".
        """
        if not self.state.pp.workflow:
            self._error("Apply sequence failed", RuntimeError("Build or import a protocol sequence first."))
            return
        try:
            failure = self._run_current_sequence("Sequence complete")
        except Exception as exc:
            self._error("Apply sequence failed", exc)
            return
        if failure is not None:
            message = self._failure_message(failure)
            self._error("Apply sequence failed", RuntimeError(message))
            self.status.set_message(message)

    def _run_current_sequence(self, status_message: str):
        """Replay the whole sequence on the table and report per-step status.

        Returns the failing ``StepResult`` or ``None``. The table always shows
        the state reached before the failure, and the Status column shows
        which rows ran, failed, or were skipped.

        The table is synced to the backend first, then a copy of ``pp.workflow`` runs from its
        first step through :meth:`physplot.PhysPlot.run_workflow_detailed` with
        ``allow_column_number_fallback=True`` (a step whose column name is missing may use the
        recorded column number instead). A ``LoadDataStep`` at the start reads its file from
        disk again. The run saves state snapshots before the steps (the backend keeps a limited
        number), which :meth:`rerun_from_timeline_step` can resume from. Step failures do not
        raise; they are returned. The results are shown by :meth:`_show_sequence_results`,
        which also sets the status bar to ``status_message`` or to the failure text.

        Used by :meth:`apply_current_sequence` and by ``delete_timeline_step`` (with the
        message ``Sequence updated``).

        :param status_message: Status bar text to show when every step succeeds.
        :returns: The first failed :class:`physplot.execution.StepResult`, or ``None``.
        """
        self.sync_table_to_backend()
        steps = list(self.state.pp.workflow)
        results = self.state.pp.run_workflow_detailed(steps, allow_column_number_fallback=True)
        return self._show_sequence_results(results, status_message)

    def rerun_from_timeline_step(self, row_index: int) -> None:
        """Resume the sequence at a table row without replaying earlier rows.

        Triggered by *Rerun from this step* in the context menu of a Build Protocol row. The
        backend restores the state it saved before the row's first step during an earlier run
        (:meth:`physplot.PhysPlot.rerun_from`; when that snapshot is no longer kept, the latest
        valid earlier one is used) and runs from there to the end, so edits to that step or
        later ones take effect. Steps before the resume point are reported as OK. The results
        are shown like a full run
        (:meth:`_show_sequence_results`) with the status ``Reran from row N``, or the failure
        text when a step fails.

        Out-of-range rows are ignored. A row without backend steps (a display-only row) only
        sets the status to ``Row N has no replayable step``. When no saved state is usable
        (for example no full run yet, or earlier steps changed since that run), the backend's
        error is reported as "Rerun failed".

        :param row_index: 0-based row index in the protocol table.
        """
        if not 0 <= row_index < len(self.state.timeline):
            return
        indices = self._row_workflow_indices(self.state.timeline[row_index])
        if not indices:
            self.status.set_message(f"Row {row_index + 1} has no replayable step")
            return
        try:
            results = self.state.pp.rerun_from(min(indices), allow_column_number_fallback=True)
        except Exception as exc:
            if "No saved state" not in str(exc):
                self._error("Rerun failed", exc)
                return
            # nothing saved before this step (the first step, or earlier steps changed): run everything again
            try:
                failure = self._run_current_sequence(f"Ran all steps again (no saved state before row {row_index + 1})")
            except Exception as exc2:
                self._error("Rerun failed", exc2)
                return
            if failure is not None:
                message = self._failure_message(failure)
                self._error("Rerun failed", RuntimeError(message))
                self.status.set_message(message)
            return
        self._show_sequence_results(results, f"Reran from row {row_index + 1}")

    def _show_sequence_results(self, results, status_message: str):
        """Show the outcome of a sequence run in the table, status bar and protocol table.

        Redraws the central table from the backend dataset (when there is one) and makes the
        dataset's source file, if any, the status bar's *File*. Sets the status to the
        failure text from :meth:`_failure_message`, or to ``status_message`` when every step
        succeeded, and runs :meth:`_refresh_all`, which fills the Status column from
        ``pp.last_results``. No dialog is shown here.

        :param results: The ``StepResult`` list returned by the backend run.
        :param status_message: Status bar text for a fully successful run.
        :returns: The first failed ``StepResult``, or ``None``.
        """
        failure = first_failure(results)
        if self.state.pp.dataset is not None:
            self.central_table.set_dataframe(self.state.dataframe, self.state.roles)
            source_path = self.state.pp.dataset.source_path
            if source_path:
                # A replayed File Loader step reloads its file; show that file as current.
                self.state.current_file = Path(source_path)
        self.status.set_message(self._failure_message(failure) if failure is not None else status_message)
        self._refresh_all()
        return failure

    def _failure_message(self, failure) -> str:
        """Describe a failed step in terms of the protocol table.

        :param failure: The failed ``StepResult``.
        :returns: ``"Row N failed (<StepName>): <error>"``, where N is the 1-based protocol row
            that holds the step, or ``"Step N failed ..."`` with the 1-based step number when
            no row links to it.
        """
        row = self._timeline_row_for_step(failure.index)
        where = f"Row {row + 1}" if row is not None else f"Step {failure.index + 1}"
        return f"{where} failed ({failure.step_name}): {failure.error}"

    def _timeline_row_for_step(self, step_index: int) -> int | None:
        """Find the protocol row that contains a backend step.

        :param step_index: 0-based index into ``pp.workflow``.
        :returns: The 0-based index of the first row of ``state.timeline`` linked to that
            step, or ``None`` when no row is.
        """
        for row_index, row in enumerate(self.state.timeline):
            if step_index in self._row_workflow_indices(row):
                return row_index
        return None

    @staticmethod
    def _row_workflow_indices(row: dict) -> list[int]:
        """Return the backend step indices a protocol row stands for.

        Uses the row's ``workflow_indices`` list when present; otherwise its single
        ``workflow_index`` when that is an integer. Non-integer values are dropped.

        :param row: A ``state.timeline`` row dict.
        :returns: Sorted, unique 0-based indices into ``pp.workflow``; empty for a
            display-only row.
        """
        workflow_indices = row.get("workflow_indices")
        if workflow_indices is None:
            workflow_index = row.get("workflow_index")
            workflow_indices = [workflow_index] if isinstance(workflow_index, int) else []
        return sorted({index for index in workflow_indices if isinstance(index, int)})

    def _current_step_results(self) -> dict:
        """Map step index to its latest result, ignoring results for edited steps.

        Reads ``state.pp.last_results`` from the most recent run. A result is kept only while
        the step object at its index in ``pp.workflow`` is still the very same object that
        ran, so rows whose steps were replaced (for example by *Apply Code to Table* or
        *Import Sequence.py*) or shifted show no status until the next run. Used by
        ``timeline_row_status`` to fill the Build Protocol Status column.

        :returns: A dict from 0-based step index to its ``StepResult``.
        """
        workflow = self.state.pp.workflow
        current = {}
        for result in getattr(self.state.pp, "last_results", None) or []:
            if 0 <= result.index < len(workflow) and workflow[result.index] is result.step:
                current[result.index] = result
        return current

    def timeline_row_status(self, row: dict) -> tuple[str | None, str | None]:
        """Return ``(status, tooltip)`` for a Build Protocol row."""
        results = self._current_step_results()
        row_results = [results[index] for index in self._row_workflow_indices(row) if index in results]
        if not row_results:
            return None, None
        failed = [result for result in row_results if result.status == STATUS_FAILED]
        if failed:
            return STATUS_FAILED, failed[0].error
        if all(result.skip_reason == SKIP_DISABLED for result in row_results):
            return STATUS_SKIPPED, "Disabled: kept in the sequence but not run."
        if any(result.status == STATUS_SKIPPED for result in row_results):
            failure = first_failure(list(results.values()))
            if failure is not None:
                row = self._timeline_row_for_step(failure.index)
                where = f"row {row + 1}" if row is not None else f"step {failure.index + 1}"
                return STATUS_SKIPPED, f"Not run because {where} failed."
            return STATUS_SKIPPED, "Not run."
        duration = sum(result.duration_s for result in row_results)
        return STATUS_OK, f"Completed in {duration * 1000:.0f} ms"

    # -- Undo for changes to the recorded steps ----------------------------
    #
    # Every change that rewrites the step list (delete, move, edit, switch off/on, code, clear,
    # open a recipe) first saves a copy of the steps and their rows; Undo puts the copy back and
    # runs the steps again. Twenty changes are kept.

    _UNDO_LIMIT = 20

    def _push_steps_undo(self) -> None:
        stack = self.__dict__.setdefault("_steps_undo", [])
        stack.append((copy.deepcopy(list(self.state.pp.workflow)), copy.deepcopy(list(self.state.timeline)), id(self.state)))
        del stack[: -self._UNDO_LIMIT]

    def can_undo_steps(self) -> bool:
        return any(entry[2] == id(self.state) for entry in self.__dict__.get("_steps_undo", []))

    def undo_steps(self) -> bool:
        """Put the steps back as they were before the last change; returns False when there is nothing to undo."""
        stack = self.__dict__.get("_steps_undo", [])
        while stack and stack[-1][2] != id(self.state):
            stack.pop()  # belongs to another table
        if not stack:
            self.status.set_message("Nothing to undo")
            return False
        workflow, timeline, _ = stack.pop()
        self.state.pp.workflow[:] = workflow
        self.state.timeline[:] = timeline
        if workflow:
            self._run_current_sequence("Change undone")
        else:
            self.status.set_message("Change undone")
            self._refresh_all()
        return True

    def apply_sequence_code(self, source: str) -> None:
        steps = load_workflow_source(source, name="physplot_sequence_editor")
        self._push_steps_undo()
        self.state.pp.workflow = list(steps)
        self.state.timeline = self._sequence_rows_from_steps(steps)
        self.status.set_message("Sequence code applied")
        self._refresh_all()

    def workflow_manager(self) -> None:
        QtWidgets.QMessageBox.information(self, "Sequence Manager", "Sequence actions are available in the Advanced panel.")

    def copy_workflow_script(self) -> None:
        QtWidgets.QApplication.clipboard().setText(self.sequence_code_text())
        self.status.set_message("Sequence script copied")

    def sequence_code_text(self) -> str:
        return self.state.pp.workflow_script()

    def clear_recording(self) -> None:
        self._push_steps_undo()
        self.state.timeline.clear()
        self.state.pp.workflow.clear()
        self._refresh_all()

    # -- Editing the protocol sequence -------------------------------------
    #
    # Rows and steps are edited together: ``_timeline_step_pairs`` pairs each
    # table row with its step objects, an edit rearranges those pairs, and
    # ``_commit_timeline`` rebuilds ``pp.workflow`` and the row indices from
    # them. The sequence then resumes from the first affected step with
    # ``PhysPlot.rerun_from`` (Phase 1 snapshots), falling back to a full
    # replay when no saved state applies. Failures are reported in the Status
    # column and status bar, never in a modal dialog.

    def timeline_row_enabled(self, row: dict) -> bool | None:
        """Return whether a row's steps run, or ``None`` if it has no steps."""
        steps = self._steps_for_row(row)
        if not steps:
            return None
        return all(getattr(step, "enabled", True) for step in steps)

    def _steps_for_row(self, row: dict) -> list:
        workflow = self.state.pp.workflow
        return [workflow[index] for index in self._row_workflow_indices(row) if 0 <= index < len(workflow)]

    def _timeline_step_pairs(self) -> list[tuple[dict, list]]:
        """Pair each row with its steps, rebuilding rows if they drifted.

        Row operations need every step owned by exactly one row, in sequence
        order. If rows no longer describe the sequence that way (for example
        a step was recorded without a row), the rows are rebuilt from the
        steps; rows without steps are dropped in that case.
        """
        workflow = self.state.pp.workflow
        owned = [index for row in self.state.timeline for index in self._row_workflow_indices(row)]
        if owned != list(range(len(workflow))):
            self.state.timeline = self._sequence_rows_from_steps(workflow)
        return [(row, self._steps_for_row(row)) for row in self.state.timeline]

    def _pairs_and_row(self, row_index: int | None) -> tuple[list[tuple[dict, list]], int | None]:
        """Return normalized pairs and ``row_index`` mapped onto them."""
        if row_index is None or not 0 <= row_index < len(self.state.timeline):
            return self._timeline_step_pairs(), None
        anchor = self._steps_for_row(self.state.timeline[row_index])
        pairs = self._timeline_step_pairs()
        if row_index < len(pairs) and pairs[row_index][1] == anchor:
            return pairs, row_index
        for index, (_, steps) in enumerate(pairs):
            if anchor and steps and steps[0] is anchor[0]:
                return pairs, index
        return pairs, None

    def _commit_timeline(self, pairs: list[tuple[dict, list]]) -> None:
        workflow = []
        timeline = []
        for row, steps in pairs:
            row = dict(row)
            indices = []
            for step in steps:
                workflow.append(step)
                indices.append(len(workflow) - 1)
            row["workflow_indices"] = indices or None
            row["workflow_index"] = indices[-1] if indices else None
            if steps:
                row["code"] = self._sequence_code_for_steps(steps)
            timeline.append(row)
        self.state.pp.workflow[:] = workflow
        self.state.timeline[:] = timeline

    def _relabel_row(self, row: dict, steps: list) -> dict:
        generated = self._sequence_rows_from_steps(steps)
        if len(generated) == 1:
            row = dict(row)
            for key in ("action", "details", "target"):
                row[key] = generated[0][key]
        return row

    def _step_position(self, step) -> int | None:
        for index, candidate in enumerate(self.state.pp.workflow):
            if candidate is step:
                return index
        return None

    def _resume_from_step(self, step_index: int | None, message: str):
        """Replay from ``step_index`` after an edit; returns the failing result."""
        if step_index is None or not self.state.pp.workflow:
            self.status.set_message(message)
            self._refresh_all()
            return None
        try:
            results = self.state.pp.rerun_from(step_index, allow_column_number_fallback=True)
        except RuntimeError:
            return self._run_current_sequence(message)
        return self._show_sequence_results(results, message)

    def _selected_timeline_row(self) -> int | None:
        if self.state.mode != "Advanced":
            return None
        table = self.mode_manager.panels["Advanced"].sequence_builder.timeline
        rows = {index.row() for index in table.selectionModel().selectedRows()}
        return min(rows) if rows else None

    def _table_columns(self) -> list[str]:
        return list(self.central_table.column_names())

    def edit_timeline_step(self, row_index: int) -> None:
        """Open the step editor for a row and apply the result."""
        if not 0 <= row_index < len(self.state.timeline):
            return
        steps = self._steps_for_row(self.state.timeline[row_index])
        if not steps:
            self.status.set_message(f"Row {row_index + 1} has no editable step")
            return
        dialog = StepEditorDialog(steps, self._table_columns(), self, title=f"Edit Row {row_index + 1}")
        if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted or dialog.result_values is None:
            return
        self.apply_step_edits(row_index, dialog.result_values)

    def apply_step_edits(self, row_index: int, values: list[dict]):
        """Update a row's steps with edited field values and replay from it.

        ``values`` holds one field mapping per step in the row, as returned by
        ``StepEditorDialog.validated_values()``. All steps are validated
        before any is changed.
        """
        pairs, row_index = self._pairs_and_row(row_index)
        if row_index is None:
            return None
        row, steps = pairs[row_index]
        if len(values) != len(steps):
            raise ValueError(f"Row {row_index + 1} has {len(steps)} step(s) but {len(values)} value set(s) were given.")
        validated = [step.validate(**fields) for step, fields in zip(steps, values)]
        self._push_steps_undo()
        for step, fields in zip(steps, validated):
            step.update(**fields)
        pairs[row_index] = (self._relabel_row(row, steps), steps)
        self._commit_timeline(pairs)
        return self._resume_from_step(self._step_position(steps[0]), f"Row {row_index + 1} updated")

    def set_timeline_row_enabled(self, row_index: int, enabled: bool):
        """Enable or disable every step in a row and replay from it."""
        pairs, row_index = self._pairs_and_row(row_index)
        if row_index is None or not pairs[row_index][1]:
            return None
        steps = pairs[row_index][1]
        self._push_steps_undo()
        for step in steps:
            step.enabled = bool(enabled)
        self._commit_timeline(pairs)
        state = "enabled" if enabled else "disabled"
        return self._resume_from_step(self._step_position(steps[0]), f"Row {row_index + 1} {state}")

    @staticmethod
    def _is_pinned(steps: list) -> bool:
        return any(isinstance(step, LoadDataStep) for step in steps)

    def can_move_timeline_row(self, row_index: int, delta: int) -> bool:
        """Rows that load data stay first; nothing moves above them."""
        target = row_index + delta
        if delta not in (-1, 1) or not 0 <= row_index < len(self.state.timeline) or not 0 <= target < len(self.state.timeline):
            return False
        return not (
            self._is_pinned(self._steps_for_row(self.state.timeline[row_index]))
            or self._is_pinned(self._steps_for_row(self.state.timeline[target]))
        )

    def move_timeline_row(self, row_index: int, delta: int):
        """Swap a row with its neighbour and replay from the earlier one."""
        if not self.can_move_timeline_row(row_index, delta):
            return None
        pairs, row_index = self._pairs_and_row(row_index)
        target = None if row_index is None else row_index + delta
        if target is None or not 0 <= target < len(pairs):
            return None
        self._push_steps_undo()
        pairs[row_index], pairs[target] = pairs[target], pairs[row_index]
        self._commit_timeline(pairs)
        self._select_timeline_row(target)
        moved_steps = pairs[min(row_index, target)][1] or pairs[max(row_index, target)][1]
        first = self._step_position(moved_steps[0]) if moved_steps else None
        direction = "up" if delta < 0 else "down"
        return self._resume_from_step(first, f"Row {row_index + 1} moved {direction}")

    def _select_timeline_row(self, row_index: int) -> None:
        panel = self.mode_manager.panels["Advanced"].sequence_builder
        self._refresh_all()
        panel.timeline.selectRow(row_index)

    def insert_step_dialog(self, after_row: int | None = None) -> None:
        """Ask for a step type, edit its fields, and insert it after ``after_row``."""
        step_type = choose_step_type(self, STEP_TYPES)
        if step_type is None:
            return
        columns = self._table_columns()
        step = step_type.template(columns)
        dialog = StepEditorDialog([step], columns, self, title=f"Insert {step_type.step_label()}")
        if dialog.exec() != QtWidgets.QDialog.DialogCode.Accepted or dialog.result_values is None:
            return
        step.update(**dialog.result_values[0])
        self.insert_steps([step], after_row=after_row, message=f"Inserted {step_type.step_label()}")

    def insert_steps(self, steps: list, after_row: int | None = None, message: str = "Steps inserted"):
        """Insert steps as new rows after ``after_row`` (``None`` appends).

        New rows never go above the leading rows that load data.
        """
        steps = list(steps)
        if not steps:
            return None
        pairs, after_row = self._pairs_and_row(after_row)
        position = len(pairs) if after_row is None else after_row + 1
        pinned = 0
        while pinned < len(pairs) and self._is_pinned(pairs[pinned][1]):
            pinned += 1
        if not self._is_pinned(steps):
            position = max(position, pinned)
        new_pairs = [
            (row, [steps[index] for index in self._row_workflow_indices(row)])
            for row in self._sequence_rows_from_steps(steps)
        ]
        pairs[position:position] = new_pairs
        self._commit_timeline(pairs)
        return self._resume_from_step(self._step_position(steps[0]), message)

    def delete_timeline_step(self, index: int) -> None:
        if 0 <= index < len(self.state.timeline):
            self._push_steps_undo()
            row = self.state.timeline.pop(index)
            removed = sorted(self._row_workflow_indices(row), reverse=True)
            for workflow_index in removed:
                if 0 <= workflow_index < len(self.state.pp.workflow):
                    self.state.pp.workflow.pop(workflow_index)
            if removed:
                self._reindex_sequence_rows_after_delete(set(removed))
            if self.state.pp.workflow:
                try:
                    self._run_current_sequence("Sequence updated")
                except Exception as exc:
                    self._error("Apply revised sequence failed", exc)
                    self._refresh_all()
                # A failing step is reported in the Status column and status
                # bar rather than a modal dialog so the user can keep editing.
            else:
                self.status.set_message("Sequence cleared")
                self._refresh_all()

    def browse_input_folder(self, field: QtWidgets.QLineEdit) -> None:
        """Pick the bulk-run input folder (Run Sequence, *Input Folder* > *Browse*).

        Opens an *Input Folder* directory dialog in the current working directory and writes
        the chosen path into ``field``. Cancelling leaves the field unchanged.

        :param field: The *Input Folder* line edit of the Bulk Run panel.
        """
        self._browse_folder(field, "Input Folder")

    def browse_output_folder(self, field: QtWidgets.QLineEdit) -> None:
        """Pick the bulk-run output folder (Run Sequence, *Output Folder* > *Browse*).

        Opens an *Output Folder* directory dialog in the current working directory and writes
        the chosen path into ``field``. Cancelling leaves the field unchanged.

        :param field: The *Output Folder* line edit of the Bulk Run panel.
        """
        self._browse_folder(field, "Output Folder")

    def browse_workflow_file(self, field: QtWidgets.QLineEdit) -> None:
        """Pick a sequence file for a bulk run (Run Sequence, *Sequence File* > *Browse*).

        Opens a *Sequence File* dialog in the writable ``config/sequences`` folder, filtered to
        Python files, and writes the chosen path into ``field``. Cancelling leaves the field
        unchanged. When the field stays empty, the bulk run uses the current protocol.

        :param field: The *Sequence File* line edit of the Bulk Run panel.
        """
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Sequence File",
            str(writable_plugin_dir("sequences")),
            "Python Files (*.py)",
        )
        if path:
            field.setText(path)

    def run_bulk_workflow(self, payload: dict) -> None:
        """Run a sequence over every matching file of a folder and export each result.

        Triggered by *Run Bulk Workflow* on the Advanced Mode *Run Sequence* tab. The sequence
        is the *Sequence File* when one is given (the backend loads it), otherwise a copy of
        the current protocol, including its load step, whose loader plugin is reused for every
        file; an empty protocol raises "Build or import a protocol sequence before running bulk
        automation.". :meth:`physplot.PhysPlot.run_bulk` (:func:`physplot.bulk.run_folder`)
        then processes each matching file of the input folder in name order with a fresh
        backend, replays the sequence with ``allow_column_number_fallback=True`` and exports
        the result to ``<output folder>/<file stem>/`` (``data.csv``, ``columns.csv``,
        ``workflow.py`` and, when present, ``fit.json`` and ``plot.png``). Which files match
        depends on the sequence's load step: a plugin format limits the run to that file
        extension, otherwise the built-in table formats are used.

        On success the status reads ``Bulk complete: N outputs``. The run happens in the GUI
        thread, so the window does not respond until it ends. The first failing file stops the
        run; the error is reported as "Bulk run failed" with the message ``Bulk run stopped at
        <file name>: <error>`` and a note that files before it were exported and later files
        were not run. Other errors are reported as "Bulk run failed" as they are. The folder
        texts are passed to the backend without checks here. The table and the protocol are
        not changed.

        :param payload: The Bulk Run panel's fields: ``input_folder``, ``workflow_file`` (may
            be empty) and ``output_folder``.
        """
        try:
            workflow_file = payload.get("workflow_file")
            workflow = workflow_file
            if not workflow:
                if not self.state.pp.workflow:
                    raise RuntimeError("Build or import a protocol sequence before running bulk automation.")
                # Keep the load step: bulk runs reuse its loader plugin for every file.
                workflow = list(self.state.pp.workflow)
            outputs = self.state.pp.run_bulk(
                workflow,
                payload["input_folder"],
                payload["output_folder"],
                allow_column_number_fallback=True,
            )
            self.status.set_message(f"Bulk complete: {len(outputs)} outputs")
        except Exception as exc:
            input_path = getattr(exc, "input_path", None)
            if input_path is not None:
                exc = RuntimeError(
                    f"Bulk run stopped at {Path(input_path).name}: {exc}\n\n"
                    "Files before it in the input folder were exported; later files were not run."
                )
            self._error("Bulk run failed", exc)

    def _browse_folder(self, field: QtWidgets.QLineEdit, title: str) -> None:
        """Ask for a folder and put its path into a line edit.

        :param field: The line edit that receives the chosen path.
        :param title: Title of the directory dialog, which opens in the current working
            directory. Cancelling leaves the field unchanged.
        """
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, title, str(Path.cwd()))
        if folder:
            field.setText(folder)

    def _append_sequence(
        self,
        action: str,
        details: str,
        target: str,
        workflow_step=None,
        workflow_steps: list | None = None,
        workflow_index=None,
    ) -> None:
        """Record one protocol row and, when given, its backend steps.

        This is the single place where the GUI adds rows to the protocol:

        1. Each step in ``workflow_steps`` is appended to ``state.pp.workflow`` and its index
           remembered.
        2. ``workflow_step``, when given, is appended as well and becomes the row's
           ``workflow_index``.
        3. Otherwise an integer ``workflow_index`` links the row to a step that the backend
           already recorded (transformations and plots).

        A row dict with the keys ``action``, ``details``, ``target``, ``workflow_index``,
        ``workflow_indices`` (``None`` when no step is linked) and ``code`` (a one-line code
        preview of the linked steps from :meth:`_sequence_code_for_indices`) is appended to
        ``state.timeline``. Without any step the row is display-only and is skipped by
        replays. The widgets are not refreshed here; callers do that.

        :param action: The *Operation* column text, for example ``"Transform"``.
        :param details: The *Details* column text.
        :param target: The *Target/File/Column* column text.
        :param workflow_step: One new step object to append to the backend sequence.
        :param workflow_steps: Several new step objects to append, in order (used for a load
            step followed by its role step).
        :param workflow_index: Index of a step already in ``pp.workflow``; ignored when
            ``workflow_step`` is given.
        """
        workflow_indices = []
        if workflow_steps:
            for step in workflow_steps:
                self.state.pp.workflow.append(step)
                workflow_indices.append(len(self.state.pp.workflow) - 1)
        if workflow_step is not None:
            self.state.pp.workflow.append(workflow_step)
            workflow_index = len(self.state.pp.workflow) - 1
            workflow_indices.append(workflow_index)
        elif isinstance(workflow_index, int):
            workflow_indices.append(workflow_index)
        code = self._sequence_code_for_indices(workflow_indices)
        self.state.timeline.append(
            {
                "action": action,
                "details": details,
                "target": target,
                "workflow_index": workflow_index,
                "workflow_indices": workflow_indices or None,
                "code": code,
            }
        )
        self._schedule_timeline_refresh()

    def _schedule_timeline_refresh(self) -> None:
        """Show newly recorded rows in Build Protocol once control returns to the event loop.

        Role changes, cell edits and row or column deletions record a step without a full
        :meth:`_refresh_all`, so without this their rows would appear only after the next
        refresh. The update is batched: a paste that records one *Edit Cell* step per cell
        rebuilds the protocol table once, not once per cell.
        """
        if getattr(self, "_timeline_refresh_pending", False) or not hasattr(self, "mode_manager"):
            return
        self._timeline_refresh_pending = True
        QtCore.QTimer.singleShot(0, self._flush_timeline_refresh)

    def _flush_timeline_refresh(self) -> None:
        """Redraw the protocol table and status bar after :meth:`_schedule_timeline_refresh`."""
        self._timeline_refresh_pending = False
        self.mode_manager.refresh_timeline(self.state.timeline)
        self.status.update_state(self.state)

    def _record(self, action: str, details: str, target: str) -> None:
        """Add a display-only protocol row that is not linked to any backend step.

        :param action: The *Operation* column text.
        :param details: The *Details* column text.
        :param target: The *Target/File/Column* column text.
        """
        self._append_sequence(action, details, target)

    def _append_role_sequence_steps(self) -> None:
        """Record all current non-Ignore column roles as one *Column Roles* row.

        Adds a row with the details "Apply selected column roles" and the target "Role setup",
        linked to the ``SetRoleStep`` from :meth:`_role_step_from_current_roles`. Nothing is
        recorded when every column is Ignore. Nothing in the current GUI calls this method.
        """
        role_step = self._role_step_from_current_roles()
        if role_step is not None:
            self._append_sequence("Column Roles", "Apply selected column roles", "Role setup", workflow_step=role_step)

    def _role_step_from_current_roles(self):
        """Build a ``SetRoleStep`` from the backend's current column roles.

        Every column whose role is not Ignore contributes ``<role key>: <column>`` (keys from
        :meth:`_role_key`, for example ``{"x": "Time", "y": "Voltage"}``). When several
        columns share a role, the last one wins. Used by :meth:`import_data` to record the
        roles a loader set up.

        :returns: The ``SetRoleStep``, or ``None`` when every column is Ignore.
        """
        roles = {}
        for column, role in self.state.roles.items():
            if role == "Ignore":
                continue
            roles[self._role_key(role)] = column
        return SetRoleStep(roles) if roles else None

    def _reindex_sequence_rows_after_delete(self, removed: set[int]) -> None:
        """Fix the step links of all protocol rows after steps were removed.

        Called by ``delete_timeline_step`` after the deleted row's steps were popped from
        ``pp.workflow``. For every remaining row, each linked index is shifted down by the
        number of removed indices before it, links to removed steps are dropped (a
        ``workflow_index`` pointing at a removed step becomes ``None``), and the row's
        ``code`` preview is regenerated from the new links.

        :param removed: The 0-based indices, in the old numbering, of the removed steps.
        """
        def adjust(index):
            """Return ``index`` in the new numbering, or ``None`` if it was removed or invalid."""
            if not isinstance(index, int) or index in removed:
                return None
            return index - sum(1 for removed_index in removed if removed_index < index)

        for row in self.state.timeline:
            if isinstance(row.get("workflow_index"), int):
                row["workflow_index"] = adjust(row["workflow_index"])
            if row.get("workflow_indices"):
                row["workflow_indices"] = [
                    adjusted for adjusted in (adjust(index) for index in row["workflow_indices"]) if adjusted is not None
                ]
            row["code"] = self._sequence_code_for_indices(row.get("workflow_indices") or [row.get("workflow_index")])

    @staticmethod
    def _role_key(role: str) -> str:
        """Convert a role label from the dropdown into a ``SetRoleStep`` keyword.

        ``X`` -> ``x``, ``Y`` -> ``y``, ``X Error`` -> ``xerr``, ``Y Error`` -> ``yerr``,
        ``Group`` -> ``group``, ``Label`` -> ``label``, ``Batch Key`` -> ``batch_key`` and
        ``Fit Weight`` -> ``fit_weight``; the same keywords :meth:`physplot.PhysPlot.set_roles`
        accepts. Any other text is returned unchanged.

        :param role: The role label, for example ``"Y Error"``.
        :returns: The keyword, for example ``"yerr"``.
        """
        return {
            "X": "x",
            "Y": "y",
            "X Error": "xerr",
            "Y Error": "yerr",
            "Group": "group",
            "Label": "label",
            "Batch Key": "batch_key",
            "Fit Weight": "fit_weight",
            "Y2": "y2",
            "Z": "z",
            "U": "u",
            "V": "v",
            "W": "w",
            "Ignore": "ignore",
        }.get(role, role)

    @staticmethod
    def _sequence_rows_from_steps(steps: list) -> list[dict]:
        """Build protocol table rows for a list of backend steps.

        Used when a whole step list arrives at once: *Import Sequence.py*
        (:meth:`open_workflow`), *Apply Code to Table* (``apply_sequence_code``) and *Insert
        Protocol Module* (``insert_protocol_module``). Each row links to the step's position
        in ``steps`` (``workflow_index`` and ``workflow_indices``) and carries a one-line
        ``code`` preview. Row texts by step type (*Operation*, *Details*, *Target*):

        * ``LoadDataStep``: "File Loader", ``"<loader label> (...)"`` (see
          :func:`loader_label`), and the file name. When the next step is a ``SetRoleStep``,
          it joins this row and the details end in "(column names and role setup)";
          otherwise "(column names)".
        * ``SetRoleStep`` with one role: "Set <Role>", "Set column as <Role>", the column
          (``{"ignore": column}``: "Clear Role", "Clear role (set column to Ignore)").
          With several roles: "Set Roles", ``<Role>: <column>`` pairs, "Table".
        * ``TransformColumnStep``: "Transform", :func:`transform_label`, ``<input> -> <output>``.
        * ``CalculateColumnStep``: "Calculate", the formula as written, the output column.
        * ``PlotModuleStep``: "Generate Plot", :func:`plot_details`, "Plotter Module".
        * ``RenameColumnStep``: "Rename Column", ``<old> -> <new>``, the new name.
        * ``SetCellValueStep``: "Edit Cell", ``Row <row>, <column>``, the value.
        * ``DeleteRowsStep`` / ``DeleteColumnsStep``: "Delete Rows" / "Delete Columns",
          ``Rows <rows>`` or the column names, "Table".
        * Any other step: its class name, with empty details and target.

        These are the texts the live actions record, so a reopened sequence reads the same as
        it did while it was being recorded.

        :param steps: The ordered step objects.
        :returns: The row dicts, in order.
        """
        rows = []
        index = 0
        while index < len(steps):
            step = steps[index]
            if isinstance(step, LoadDataStep):
                workflow_indices = [index]
                has_role_setup = index + 1 < len(steps) and isinstance(steps[index + 1], SetRoleStep)
                if has_role_setup:
                    workflow_indices.append(index + 1)
                setup_note = "column names and role setup" if has_role_setup else "column names"
                row = {
                    "action": "File Loader",
                    "details": f"{loader_label(step)} ({setup_note})",
                    "target": Path(str(step.path)).name if step.path else "",
                    "workflow_index": index,
                    "workflow_indices": workflow_indices,
                }
                row["code"] = MainWindow._sequence_code_for_steps([steps[i] for i in workflow_indices])
                rows.append(row)
                index += 2 if has_role_setup else 1
                continue
            elif isinstance(step, SetRoleStep):
                roles = {ROLE_LABELS.get(key, key): column for key, column in (step.roles or {}).items()}
                if len(roles) == 1:
                    (role, column), = roles.items()
                    if role == "Ignore":
                        row = {"action": "Clear Role", "details": "Clear role (set column to Ignore)", "target": str(column)}
                    else:
                        row = {"action": f"Set {role}", "details": f"Set column as {role}", "target": str(column)}
                else:
                    pairs = ", ".join(f"{role}: {column}" for role, column in roles.items())
                    row = {"action": "Set Roles", "details": pairs, "target": "Table"}
            elif isinstance(step, TransformColumnStep):
                row = {
                    "action": "Transform",
                    "details": transform_label(step.function_name),
                    "target": f"{step.input_column} -> {step.output}",
                }
            elif isinstance(step, CalculateColumnStep):
                row = {"action": "Calculate", "details": step.formula_original, "target": step.output}
            elif isinstance(step, PlotModuleStep):
                lsq_fit = step.config.get("lsq_fit") if isinstance(step.config, dict) else None
                row = {
                    "action": "Generate Plot",
                    "details": plot_details(step.plotter_id, step.plot_type, lsq_fit),
                    "target": "Plotter Module",
                }
            elif isinstance(step, RenameColumnStep):
                row = {
                    "action": "Rename Column",
                    "details": f"{step.old_column} -> {step.new_column}",
                    "target": step.new_column,
                }
            elif isinstance(step, AssignGroupsStep):
                row = {"action": "Set Groups", "details": step.groups, "target": step.column}
            elif isinstance(step, SetCellValueStep):
                row = {
                    "action": "Edit Cell",
                    "details": f"Row {step.row_index}, {step.column}",
                    "target": str(step.value),
                }
            elif isinstance(step, DeleteRowsStep):
                row = {"action": "Delete Rows", "details": f"Rows {', '.join(map(str, step.row_indices))}", "target": "Table"}
            elif isinstance(step, DeleteColumnsStep):
                row = {"action": "Delete Columns", "details": ", ".join(step.columns), "target": "Table"}
            else:
                row = {"action": step.__class__.__name__, "details": "", "target": ""}
            row["workflow_index"] = index
            row["workflow_indices"] = [index]
            row["code"] = MainWindow._sequence_code_for_steps([step])
            rows.append(row)
            index += 1
        return rows

    def _sequence_code_for_indices(self, indices) -> str:
        """Return the one-line code preview for steps of the current sequence.

        :param indices: Indices into ``pp.workflow``; non-integers and out-of-range values
            are skipped. ``None`` is treated as empty.
        :returns: The joined preview from :meth:`_sequence_code_for_steps`, or ``""``.
        """
        indices = [index for index in (indices or []) if isinstance(index, int)]
        steps = [self.state.pp.workflow[index] for index in indices if 0 <= index < len(self.state.pp.workflow)]
        return self._sequence_code_for_steps(steps)

    @staticmethod
    def _sequence_code_for_steps(steps: list) -> str:
        """Return a one-line code preview for a group of steps.

        The previews of the individual steps (:meth:`_step_code_line`) are joined with
        ``"; "``. The result is stored as a protocol row's ``code``; the Build Protocol
        *Code* view itself shows the full script from ``sequence_code_text``.

        :param steps: The step objects of one protocol row.
        :returns: The joined preview, or ``""`` for no steps.
        """
        lines = [MainWindow._step_code_line(step) for step in steps]
        return "; ".join(line for line in lines if line)

    @staticmethod
    def _step_code_line(step) -> str:
        """Return a single line of Python-like code that describes one step.

        Examples: ``pp.transform('Intensity', 'normalize_max', output='Intensity_norm')``,
        ``pp.set_roles(x='Angle', y='Intensity')``,
        ``pp.plot_with_module('basic', 'scatter')`` and, for a load step,
        ``LoadDataStep(path=..., loader=..., dataset_name=..., loader_plugin=...).apply(pp)``.
        Calculations, renames, cell edits and row or column deletions map to the matching
        ``pp`` methods. Other step types give ``# <ClassName>``. This preview is separate
        from the runnable script that *Export Sequence.py* writes.

        :param step: A backend workflow step.
        :returns: The code line.
        """
        if isinstance(step, LoadDataStep):
            return (
                "LoadDataStep("
                f"path={step.path!r}, loader={step.loader!r}, dataset_name={step.dataset_name!r}, "
                f"loader_plugin={step.loader_plugin!r}).apply(pp)"
            )
        if isinstance(step, SetRoleStep):
            return f"pp.set_roles({MainWindow._kwargs_code(step.roles)})"
        if isinstance(step, TransformColumnStep):
            params = dict(step.params)
            params_code = MainWindow._kwargs_code(params)
            suffix = f", {params_code}" if params_code else ""
            return f"pp.transform({step.input_column!r}, {step.function_name!r}, output={step.output!r}{suffix})"
        if isinstance(step, CalculateColumnStep):
            return f"pp.calculate({step.formula_original!r}, output={step.output!r})"
        if isinstance(step, PlotModuleStep):
            config_code = MainWindow._kwargs_code(step.config)
            suffix = f", {config_code}" if config_code else ""
            return f"pp.plot_with_module({step.plotter_id!r}, {step.plot_type!r}{suffix})"
        if isinstance(step, RenameColumnStep):
            return f"pp.rename_column({step.old_column!r}, {step.new_column!r})"
        if isinstance(step, AssignGroupsStep):
            return f"AssignGroupsStep({step.column!r}, {step.groups!r}).apply(pp)"
        if isinstance(step, SetCellValueStep):
            return f"pp.set_cell_value({step.row_index!r}, {step.column!r}, {step.value!r})"
        if isinstance(step, DeleteRowsStep):
            return f"pp.delete_rows({step.row_indices!r})"
        if isinstance(step, DeleteColumnsStep):
            return f"pp.delete_columns({step.columns!r})"
        return f"# {step.__class__.__name__}"

    @staticmethod
    def _kwargs_code(values: dict) -> str:
        """Format a dict as keyword arguments, for example ``factor=2.0, value='a'``.

        :param values: Argument names and values; values are written with ``repr``.
        :returns: The comma-separated arguments, or ``""`` for an empty dict.
        """
        return ", ".join(f"{key}={value!r}" for key, value in values.items())

    @staticmethod
    def _column_number_from_name(name: str) -> int | None:
        """Return N for a default column name ``Column N``.

        Matching ignores case and surrounding spaces. Used by :meth:`rename_column` for
        columns the backend dataset does not contain.

        :param name: A column name.
        :returns: The number, or ``None`` when the name is not of the form ``Column N``.
        """
        text = str(name or "").strip().lower()
        if text.startswith("column "):
            try:
                return int(text.split(None, 1)[1])
            except (IndexError, ValueError):
                return None
        return None

    def _current_plot_mode(self) -> str:
        """Return a short label for the active mode, used in *Generate Plot* row details.

        Asks the active panel for ``current_plot_mode()`` (the Advanced panel returns
        ``"Sequence"``), then for a ``plot_preview`` widget's mode, and falls back to
        ``"Single"``, which is what Simple Mode gives.

        :returns: The label, for example ``"Single"`` or ``"Sequence"``.
        """
        panel = self.mode_manager.panels.get(self.state.mode)
        if hasattr(panel, "current_plot_mode"):
            return panel.current_plot_mode()
        preview = getattr(panel, "plot_preview", None)
        return preview.current_plot_mode() if preview else "Single"

    @staticmethod
    def _parse_params(text: str) -> dict:
        """Parse parameter text such as ``"factor=2, label=raw"`` into a dict.

        The text is split at commas; parts without ``=`` are ignored. Keys and values are
        stripped, and values that can be read as numbers become floats.

        :param text: The parameter text; empty text gives an empty dict.
        :returns: For the example, ``{"factor": 2.0, "label": "raw"}``.
        """
        params = {}
        if not text:
            return params
        for part in text.split(","):
            if "=" not in part:
                continue
            key, value = part.split("=", 1)
            key = key.strip()
            value = value.strip()
            try:
                params[key] = float(value)
            except ValueError:
                params[key] = value
        return params

    @staticmethod
    def _format_params(params: dict) -> str:
        """Format transformation parameters for display, for example ``factor=2, value=0.5``.

        Floats use the compact ``g`` format; other values are written as text.

        :param params: Parameter names and values.
        :returns: The formatted text, or ``"-"`` when there are no parameters.
        """
        if not params:
            return "-"
        return ", ".join(f"{key}={value:g}" if isinstance(value, float) else f"{key}={value}" for key, value in params.items())

    def _show_data_warnings(self, messages: list[str]) -> None:
        """Tell the user which cells or results PhysPlot could not use as numbers.

        ``messages`` are the :class:`~physplot.core.data_warnings.DataWarning` texts of the
        last action. They are stored in ``self.data_warnings`` (empty when there were none),
        the status bar says how many there were, and one warning dialog lists them. Headless
        (``offscreen``) they go to stderr instead, like :meth:`_error`.
        """
        self.data_warnings = list(messages)
        if not messages:
            return
        first = messages[0].split(".")[0].strip()
        more = f" (and {len(messages) - 1} more)" if len(messages) > 1 else ""
        self.status.set_message(f"Check your data: {first}{more}")
        text = "\n\n".join(messages)
        if QtGui.QGuiApplication.platformName() == "offscreen":
            print(f"Data warning: {text}", file=sys.stderr)
            return
        QtWidgets.QMessageBox.warning(self, "Data warning", text)

    def _error(self, title: str, exc: Exception) -> None:
        """Report an error in the status bar and in a warning dialog (stderr when headless).

        Action methods catch their exceptions and call this, so a failed action leaves the
        window open and usable. The status bar shows ``title`` and ``self.last_error`` is set
        to ``(title, exc)``.
        When the Qt platform is ``offscreen`` (headless smoke tests and CI, where no one can
        dismiss a modal dialog), ``<title>: <exc>`` is printed to stderr instead of showing a
        dialog. Otherwise a modal warning box with ``title`` as its title and the exception
        text as its message is shown until the user closes it. Nothing is logged to a file.

        :param title: A short description of what failed, for example ``"Import failed"``.
        :param exc: The exception; its text is shown to the user.
        """
        self.status.set_message(title)
        self.last_error = (title, exc)
        if QtGui.QGuiApplication.platformName() == "offscreen":
            # Headless smoke tests and CI cannot dismiss a modal dialog.
            print(f"{title}: {exc}", file=sys.stderr)
            return
        from physplot_gui.widgets.plain_errors import explain

        what, advice = explain(exc)
        box = QtWidgets.QMessageBox(QtWidgets.QMessageBox.Icon.Warning, title, what, parent=self)
        box.setInformativeText(f"What to try: {advice}")
        box.setDetailedText(str(exc))  # the technical text sits behind "Show Details..."
        box.exec()
