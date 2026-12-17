"""Build the protocol sequence table and the Advanced Mode **Run Sequence** tab.

PhysPlot records every user action as a row of the protocol: file imports (a
``LoadDataStep`` plus the column roles as a ``SetRoleStep``), role changes,
column renames, cell edits, row and column deletions, transformations and
plots. Each row is backed by one or more ``physplot.steps`` objects in the
backend ``PhysPlot.workflow`` list, so the protocol replays in the GUI, exports
as a normal Python file, and runs headlessly or over folders. This module holds
the widgets that show that protocol:

- :class:`SequenceTablePanel` -- the protocol viewer and editor. Advanced Mode
  uses it twice: fully editable on the **Build Protocol** tab (title
  *Protocol Sequence from Simple Mode*), which is the source of truth for the
  sequence, and read-only on the **Run Sequence** tab (title
  *Current Protocol Sequence*).
- :class:`RecorderModePanel` -- the **Run Sequence** tab: the
  :class:`~physplot_gui.panels.bulk_panel.BulkPanel` on the left and the
  read-only sequence table on the right.

The panels hold no protocol logic. Every command calls a method of ``actions``,
the :class:`~physplot_gui.app.main_window.MainWindow`, which updates the backend
workflow and its timeline rows and then refreshes both tables. The user
documentation describes these screens with screenshots in the
*GUI Walkthrough* (``docs/getting_started.rst``, *Building and Replaying the
Protocol Sequence*, and ``wiki/GUI-Walkthrough.md``) and in the
*UI Reference* wiki (``wiki/UI-Reference.md``, pages
``wiki/UI-Build-Protocol.md`` and ``wiki/UI-Run-Sequence.md``).

.. rubric:: Layout of the sequence table

**Table** view, as configured on **Build Protocol** (in the GUI the buttons
form a single row, and **Apply Code to Table** is hidden in this view)::

    +- Protocol Sequence from Simple Mode ---------------- [Table] [Code]  Tracking: ON -+
    | On | # | What this step does                                       | Status  | x |
    |----+---+-----------------------------------------------------------+---------+---|
    | [x]| 1 | Open the file “scan.xrdml” with the Auto Loader (colu...  | OK      | x |
    | [x]| 2 | Calculate “Y_norm” from “Y” (normalize_max)               | Failed  | x |
    | [x]| 3 | Draw the plot: basic scatter                              | Skipped | x |
    |                                                                                    |
    | [Import Sequence.py] [Export Sequence.py] [Apply This Sequence]                    |
    | [Apply Code to Table] [Copy as Script] [Clear Sequence]                            |
    +------------------------------------------------------------------------------------+

**Code** view of the same sequence (abridged)::

    +- Protocol Sequence from Simple Mode -------------------- [Table] [Code]  Tracking: ON -+
    | from physplot import PhysPlot                                                          |
    | ...                                                                                    |
    | WORKFLOW_STEPS = [                                                                     |
    |     LoadDataStep(path='scan.xrdml', loader='auto', ...),                               |
    |     SetRoleStep(roles={'x': 'Angle', 'y': 'Intensity'}),                               |
    |     TransformColumnStep(input_column='Intensity', function_name='normalize_max', ...), |
    | ]                                                                                      |
    | def build_workflow(): ...                                                              |
    | def run(input_path=None, output_dir='outputs/sequence_run', loader='auto'): ...        |
    |                                                                                        |
    | [Import Sequence.py] [Export Sequence.py] [Apply This Sequence]                        |
    | [Apply Code to Table] [Copy as Script] [Clear Sequence]                                |
    +----------------------------------------------------------------------------------------+

**Run Sequence** tab: :class:`RecorderModePanel` with the read-only table,
which has no buttons, no **Delete** buttons, no right-click menu and a
read-only **Code** view::

    +- Bulk Run ---------------------------+ +- Current Protocol Sequence -----------------+
    | Plot modules and formatting are read | |              [Table] [Code]  Tracking: ON   |
    | from the sequence.                   | | # | Operation   | ... | Status  | Delete    |
    | Input Folder:  [__________] [Browse] | |---+-------------+-----+---------+-----------|
    | Sequence File: [__________] [Browse] | | 1 | File Loader | ... | OK      |           |
    | Output Folder: [__________] [Browse] | | 2 | Transform   | ... | OK      |           |
    | [        Run Bulk Workflow         ] | |                                             |
    +--------------------------------------+ +---------------------------------------------+

.. rubric:: Header controls

**Table** / **Code** (two checkable push buttons in an exclusive button group)
    Switch between the timeline table and the Python code of the whole
    sequence. On **Build Protocol**, returning to **Table** with unapplied code
    edits first applies them exactly like **Apply Code to Table**; if that
    fails, the error is shown and the **Code** view stays open.

**Tracking: ON** (bold green label)
    Sequence tracking is always on: every action is recorded. The badge never
    changes to off.

.. rubric:: Timeline table (Table view)

A six-column :class:`QTableWidget` with read-only cells and no row header. The
**#** and **Status** columns fit their contents; the others share the rest of
the width. Column indices 4 and 5 are ``STATUS_COLUMN`` and ``DELETE_COLUMN``.

**#**
    One-based row number.
**Operation**
    What was done, for example *File Loader*, *Set X*, *Set Roles*,
    *Rename Column*, *Edit Cell*, *Delete Rows*, *Delete Columns*,
    *Transform*, *Calculate* or *Generate Plot*.
**Details**
    For example the loader name with *(column names and role setup)*, the
    transformation name, ``old -> new`` for a rename, or
    ``Create <plotter> <plot type>`` for a plot.
**Target/File/Column**
    The file, the column, ``input -> output`` for a transformation, the new
    value of an edited cell, *Plotter Module* or *Table*.
**Status**
    Result of the row's backend steps in the last run, from
    ``MainWindow.timeline_row_status`` and styled by ``STATUS_STYLES``:

    - **OK** in green (``#12823b``); tooltip *Completed in N ms*;
    - **Failed** in bold red (``#d21f2b``); tooltip is the error message;
    - **Skipped** in grey (``#94a3b8``); tooltip *Not run because row N
      failed.*;
    - blank when the row has not run since it was recorded or edited.

    Statuses are filled by **Apply This Sequence**, **Rerun from this step**
    and the replay that follows a **Delete**. After a failure the later rows
    are skipped and the central table keeps the state reached before it.
**Delete** (Build Protocol only)
    A **Delete** push button in every row. It calls
    ``MainWindow.delete_timeline_step`` on the top-level window, which removes
    the row and its backend steps without confirmation, renumbers the
    remaining rows' step references, and replays the remaining sequence on the
    central table (status *Sequence updated*; a failing step is reported in
    **Status** and the status bar instead of a dialog). When no step remains,
    the status bar shows *Sequence cleared*. On **Run Sequence** the column is
    left blank.

**Right-click a row > Rerun from this step** (Build Protocol only)
    Calls ``MainWindow.rerun_from_timeline_step``, which restores the state
    saved before that row's first step during the last run and replays from
    there, without replaying the earlier rows (status *Reran from row N*).
    A row without a backend step reports *Row N has no replayable step*. When
    no saved state exists (for example when the sequence has not been run, or
    earlier steps changed since), the *Rerun failed* warning asks to run the
    whole sequence first. The menu item is disabled when ``actions`` has no
    ``rerun_from_timeline_step`` method.

.. rubric:: Code view

A :class:`QPlainTextEdit` (object name ``CodeView``: dark background,
monospaced font) showing ``MainWindow.sequence_code_text()``, which is
``PhysPlot.workflow_script()``: a complete Python module with a
``WORKFLOW_STEPS`` list, ``build_workflow()`` and ``run()``. It is the same text
that **Export Sequence.py** writes and **Copy as Script** copies. The view is
editable only on **Build Protocol**. A timeline refresh rewrites the text,
except while the Build Protocol **Code** view is shown with unapplied edits.

.. rubric:: Buttons (Build Protocol only)

**Import Sequence.py**
    ``MainWindow.open_workflow``: opens a *Load Sequence.py* dialog in the
    ``config/sequences`` folder, loads the file's steps, and replaces the
    sequence and its rows (a load step followed by a role step forms one
    *File Loader* row). The status bar shows *Sequence loaded*; errors show
    *Load sequence failed*. The steps are not run until
    **Apply This Sequence**.
**Export Sequence.py**
    ``MainWindow.save_workflow``: opens a *Save Sequence.py* dialog (default
    ``config/sequences/sequence.py``) and writes the sequence as runnable
    Python. The status bar shows *Sequence saved*.
**Apply This Sequence** (primary)
    ``MainWindow.apply_current_sequence`` (also *Protocol > Apply This
    Sequence*, ``Ctrl+R``): syncs the table, then replays the whole sequence
    on it and fills **Status**. Success shows *Sequence complete*; a failure
    shows the *Apply sequence failed* warning with
    *Row N failed (<step>): <error>*. An empty sequence shows *Build or import
    a protocol sequence first.*
**Apply Code to Table** (visible only in the **Code** view)
    Parses the edited code with ``MainWindow.apply_sequence_code``, replaces
    the sequence and rebuilds the rows (status *Sequence code applied*). The
    steps are not run. Invalid code shows the *Apply code to table failed*
    warning; a Python syntax error names the line and its text and selects
    that line in the editor. The table and sequence are then left unchanged.
**Copy as Script**
    ``MainWindow.copy_workflow_script``: copies the sequence code to the
    clipboard (status *Sequence script copied*).
**Clear Sequence**
    ``MainWindow.clear_recording``: removes every row and backend step without
    confirmation. The data in the central table is not changed.
"""

from physplot.qt_compat import QtCore, QtGui, QtWidgets

from .bulk_panel import BulkPanel

ENABLED_COLUMN = 0
NUMBER_COLUMN = 1
TEXT_COLUMNS = (2, 3, 4)
STATUS_COLUMN = 5
DELETE_COLUMN = 6
#: The plain-language sentence of each step ("Use “Time (s)” as X, across the bottom").
#: The technical Operation / Details / Target columns stay in the table (hidden; shown in the
#: sentence's tooltip) so code and tests that read them keep working.
SENTENCE_COLUMN = 7
ROLE_WORDS = {"X": "X (across the bottom)", "Y": "Y (up the side)", "Y2": "the second Y axis",
              "X Error": "the X error bars", "Y Error": "the Y error bars", "Group": "the groups",
              "Label": "the point labels", "Batch Key": "the batch key", "Fit Weight": "the fit weights"}


def _pretty(text: str) -> str:
    """Units in brackets written with their symbols: ``Current (\\mu A)`` → ``Current (μA)``."""
    import re

    from physplot.core.units import _plain

    return re.sub(r"\(([^()]*)\)", lambda m: f"({_plain(m.group(1))})", str(text))


def plain_sentence(row: dict) -> str:
    """One sentence in plain words for a protocol row (what the step does to the data)."""
    action = str(row.get("action", ""))
    details = _pretty(row.get("details", ""))
    target = _pretty(row.get("target", ""))
    if action.startswith("Set ") and details.startswith("Set column as "):
        role = details[len("Set column as "):]
        return f"Use “{target}” as {ROLE_WORDS.get(role, role)}"
    if action == "Clear Role":
        return f"Stop using “{target}” in the plot"
    if action == "File Loader":
        return f"Open the file “{target}”" + (f" with the {details}" if details else "")
    if action == "Transform":
        source, _, result = target.partition(" -> ")
        if result:
            return f"Calculate “{result}” from “{source}” ({details})"
        return f"Calculate {details}"
    if action == "Generate Plot":
        what = details[len("Create "):] if details.startswith("Create ") else details
        return f"Draw the plot: {what}"
    if action == "Rename Column":
        old, _, new = details.partition(" -> ")
        return f"Rename the column “{old}” to “{new}”" if new else f"Rename a column ({details})"
    if action == "Edit Cell":
        return f"Type “{target}” into {details}"
    if action == "Delete Rows":
        return f"Delete {details.lower()}"
    if action in ("Delete Columns", "Delete columns"):
        return f"Delete the columns {details if action == 'Delete Columns' else target}"
    if action == "Set Groups":
        return details
    if action == "Column Roles":
        return "Set which column is X, Y and so on"
    parts = [action] + [part for part in (details, target) if part]
    return ": ".join(parts[:2]) + (f" ({parts[2]})" if len(parts) > 2 else "")
DISABLED_TEXT = "#94a3b8"
STATUS_STYLES = {
    "ok": ("OK", "#12823b"),
    "failed": ("Failed", "#d21f2b"),
    "skipped": ("Skipped", "#94a3b8"),
}


class SequenceTablePanel(QtWidgets.QFrame):
    """Show the protocol sequence as a timeline table or as Python code.

    A ``Panel``-styled frame used twice in Advanced Mode: on **Build Protocol**
    (``show_buttons=True``, ``editable_code=True``, ``show_delete=True``) as the
    editable source of truth, and on **Run Sequence** (all three ``False``) as a
    read-only mirror. The module docstring describes each control's end-to-end
    behaviour.

    .. rubric:: Layout

    - Header row: the title label, a stretch, the **Table** and **Code** toggle
      buttons, and the **Tracking: ON** badge.
    - A stacked widget: page 0 is the timeline table, page 1 the code editor.
    - Optional button row: **Import Sequence.py**, **Export Sequence.py**,
      **Apply This Sequence** (primary), **Apply Code to Table**,
      **Copy as Script** and **Clear Sequence**, then a stretch.

    .. rubric:: Public attributes

    ``actions``
        The object that performs every command, normally the
        :class:`~physplot_gui.app.main_window.MainWindow`.
    ``editable_code``, ``show_delete``
        The construction options (see the parameters).
    ``tracking_badge``
        :class:`QLabel` reading **Tracking: ON** in bold green (``#12823b``).
    ``table_button``, ``code_button``
        Checkable :class:`QPushButton` toggles **Table** (checked at start) and
        **Code**.
    ``view_buttons``
        The exclusive :class:`QButtonGroup` holding the toggles with ids 0
        (Table) and 1 (Code); a click switches the stacked page.
    ``stack``
        :class:`QStackedWidget` with the table (index 0) and the code editor
        (index 1).
    ``timeline``
        The six-column :class:`QTableWidget`: **#**, **Operation**,
        **Details**, **Target/File/Column**, **Status** (``STATUS_COLUMN``)
        and **Delete** (``DELETE_COLUMN``). Cells are read-only. With
        ``show_delete`` each row has a **Delete** button and right-clicking a
        row offers **Rerun from this step**; otherwise the column is blank and
        there is no context menu.
    ``code_view``
        :class:`QPlainTextEdit` (object name ``CodeView``) with the sequence's
        Python code; read-only unless ``editable_code``.
    ``apply_code_button``
        The **Apply Code to Table** button, or ``None`` without a button row.
        It is visible only when ``editable_code`` is true and the **Code** view
        is shown.

    .. rubric:: Public methods

    ``set_tracking(active=True)``
        Show **Tracking: ON** in green. The argument is ignored because
        tracking is always on.
    ``refresh_timeline(rows)``
        Rebuild the table from the main window's timeline rows (``dict`` with
        ``action``, ``details``, ``target`` and ``code`` keys, plus the step
        indices used for status): number, operation, details and target
        cells; a **Status** cell from ``actions.timeline_row_status(row)``
        coloured by ``STATUS_STYLES`` (**OK** green, **Failed** bold red,
        **Skipped** grey, with the message as tooltip); and a **Delete**
        button or a blank cell. The code view is then reloaded from
        ``actions.sequence_code_text()`` (or, without that method, one line per
        row from each row's ``code`` or a ``# Operation: details -> target``
        comment), unless the editable **Code** view is shown with unapplied
        edits.
    ``status_text(index)``
        Return the raw status key of a row (``"ok"``, ``"failed"``,
        ``"skipped"``) or ``""`` when it has none.

    .. rubric:: Interaction details

    - A **Delete** button calls ``delete_timeline_step(row)`` on the top-level
      window (``self.window()``), not on ``actions``.
    - **Rerun from this step** calls
      ``actions.rerun_from_timeline_step(row)``.
    - **Apply Code to Table**, and switching from **Code** back to **Table**
      with unapplied edits, call ``actions.apply_sequence_code(text)``. A
      failure opens an *Apply code to table failed* warning that explains the
      error in its message (macOS hides dialog titles); for a syntax error it
      gives the line number and text and selects that line in the editor.
      The sequence is left unchanged and the **Code** view stays open.
    - The other buttons call ``actions.open_workflow``,
      ``actions.save_workflow``, ``actions.apply_current_sequence``,
      ``actions.copy_workflow_script`` and ``actions.clear_recording``.

    The panel defines no Qt signals.

    :param actions: The main window (or a compatible object). Optional methods
        ``timeline_row_status``, ``sequence_code_text``,
        ``rerun_from_timeline_step`` and ``apply_sequence_code`` are used when
        present.
    :param title: Text of the title label, for example *Protocol Sequence from
        Simple Mode* or *Current Protocol Sequence*.
    :param show_buttons: Add the six-button row under the table.
    :param editable_code: Let the user edit the **Code** view and apply it.
    :param show_delete: Add a **Delete** button to every row and the
        right-click **Rerun from this step** menu.
    :param parent: Optional parent widget.
    """
    def __init__(
        self,
        actions,
        title: str = "Sequence",
        show_buttons: bool = True,
        editable_code: bool = False,
        show_delete: bool = True,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("Panel")
        self.actions = actions
        self.editable_code = editable_code
        self.show_delete = show_delete
        self._code_dirty = False
        self._updating_code = False
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        header = QtWidgets.QHBoxLayout()
        title_label = QtWidgets.QLabel(title)
        title_label.setObjectName("PanelTitle")
        self.tracking_badge = QtWidgets.QLabel("Tracking: ON")
        self.tracking_badge.setStyleSheet("color:#12823b;font-weight:700;")
        header.addWidget(title_label)
        header.addStretch(1)
        self.table_button = QtWidgets.QPushButton("Table")
        self.table_button.setCheckable(True)
        self.table_button.setChecked(True)
        self.code_button = QtWidgets.QPushButton("Code")
        self.code_button.setCheckable(True)
        self.view_buttons = QtWidgets.QButtonGroup(self)
        self.view_buttons.setExclusive(True)
        self.view_buttons.addButton(self.table_button, 0)
        self.view_buttons.addButton(self.code_button, 1)
        self.view_buttons.idClicked.connect(self._set_view_mode)
        header.addWidget(self.table_button)
        header.addWidget(self.code_button)
        header.addWidget(self.tracking_badge)
        layout.addLayout(header)
        self.stack = QtWidgets.QStackedWidget()
        self._populating = False
        self.timeline = QtWidgets.QTableWidget(0, 8)
        self.timeline.setHorizontalHeaderLabels(["On", "#", "Operation", "Details", "Target/File/Column", "Status",
                                                 "", "What this step does"])
        self.timeline.horizontalHeaderItem(ENABLED_COLUMN).setToolTip("Untick to keep a step in the sequence without running it.")
        self.timeline.horizontalHeaderItem(SENTENCE_COLUMN).setToolTip(
            "Each step in plain words, in the order it runs. Hover a step for its technical details.")
        header_view = self.timeline.horizontalHeader()
        header_view.setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(SENTENCE_COLUMN, QtWidgets.QHeaderView.Stretch)
        header_view.setStretchLastSection(False)
        header_view.moveSection(header_view.visualIndex(SENTENCE_COLUMN), 2)  # On | # | sentence | Status | x
        for column in TEXT_COLUMNS:  # the technical columns: in the sentence's tooltip instead
            self.timeline.setColumnHidden(column, True)
        self.timeline.setColumnHidden(DELETE_COLUMN, not show_delete)
        self.timeline.setWordWrap(False)
        self.timeline.setShowGrid(False)
        self.timeline.setAlternatingRowColors(True)
        self.timeline.verticalHeader().setDefaultSectionSize(26)
        self.timeline.cellClicked.connect(self._cell_clicked)
        self.timeline.verticalHeader().hide()
        self.timeline.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.timeline.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        if show_delete:
            self.timeline.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
            self.timeline.customContextMenuRequested.connect(self._show_row_menu)
            self.timeline.cellDoubleClicked.connect(self._row_double_clicked)
            self.timeline.itemChanged.connect(self._item_changed)
        self.code_view = QtWidgets.QPlainTextEdit()
        self.code_view.setReadOnly(not editable_code)
        self.code_view.setObjectName("CodeView")
        self.code_view.textChanged.connect(self._code_changed)
        self.stack.addWidget(self.timeline)
        self.stack.addWidget(self.code_view)
        layout.addWidget(self.stack, 1)
        self.apply_code_button = None
        if show_buttons:
            buttons = QtWidgets.QHBoxLayout()
            for text, callback in (
                ("Import Sequence.py", actions.open_workflow),
                ("Export Sequence.py", actions.save_workflow),
                ("Apply This Sequence", actions.apply_current_sequence),
                ("Apply Code to Table", self._apply_code_changes),
                ("Copy as Script", actions.copy_workflow_script),
                ("Clear Sequence", actions.clear_recording),
            ):
                button = QtWidgets.QPushButton(text)
                if text == "Apply This Sequence":
                    button.setProperty("primary", True)
                if text == "Apply Code to Table":
                    self.apply_code_button = button
                button.clicked.connect(callback)
                buttons.addWidget(button)
            buttons.addStretch(1)
            layout.addLayout(buttons)
        self._update_code_button_visibility()

    def set_tracking(self, active: bool = True) -> None:
        self.tracking_badge.setText("Tracking: ON")
        self.tracking_badge.setStyleSheet("color:#12823b;font-weight:700;")

    def refresh_timeline(self, rows: list[dict]) -> None:
        self._populating = True
        try:
            self._fill_rows(rows)
        finally:
            self._populating = False
        if not (self.editable_code and self._code_dirty and self.stack.currentIndex() == 1):
            if hasattr(self.actions, "sequence_code_text"):
                source = self.actions.sequence_code_text()
            else:
                source = "\n".join(row.get("code") or self._fallback_code_line(row) for row in rows)
            self._set_code_text(source)

    def _fill_rows(self, rows: list[dict]) -> None:
        self.timeline.setRowCount(len(rows))
        for index, row in enumerate(rows):
            enabled = self.actions.timeline_row_enabled(row) if hasattr(self.actions, "timeline_row_enabled") else None
            self.timeline.setItem(index, ENABLED_COLUMN, self._enabled_item(enabled))
            values = [
                str(index + 1),
                row.get("action", ""),
                row.get("details", ""),
                row.get("target", ""),
            ]
            for column, value in enumerate(values, start=NUMBER_COLUMN):
                item = QtWidgets.QTableWidgetItem(value)
                item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
                if enabled is False:
                    item.setForeground(QtGui.QBrush(QtGui.QColor(DISABLED_TEXT)))
                    font = item.font()
                    font.setItalic(True)
                    item.setFont(font)
                self.timeline.setItem(index, column, item)
            self.timeline.setItem(index, STATUS_COLUMN, self._status_item(row))
            sentence = QtWidgets.QTableWidgetItem(f"{plain_sentence(row)}")
            sentence.setFlags(sentence.flags() & ~QtCore.Qt.ItemIsEditable)
            sentence.setToolTip(f"{row.get('action', '')}: {row.get('details', '')}"
                                + (f"  →  {row.get('target')}" if row.get("target") else "")
                                + ("\nDouble-click to change this step." if self.show_delete else ""))
            if enabled is False:
                sentence.setForeground(QtGui.QBrush(QtGui.QColor(DISABLED_TEXT)))
                font = sentence.font()
                font.setItalic(True)
                sentence.setFont(font)
            self.timeline.setItem(index, SENTENCE_COLUMN, sentence)
            # A plain cell, not a button widget: cell widgets stayed behind as a stray
            # "Delete" button over the first row after the table was rebuilt.
            item = QtWidgets.QTableWidgetItem("×" if self.show_delete else "")
            item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
            item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            if self.show_delete:
                item.setForeground(QtGui.QBrush(QtGui.QColor("#d21f2b")))
                item.setToolTip(f"Delete step {index + 1}")
            self.timeline.setItem(index, DELETE_COLUMN, item)

    def _enabled_item(self, enabled: bool | None) -> QtWidgets.QTableWidgetItem:
        """Checkbox cell; rows without replayable steps get an empty cell."""
        item = QtWidgets.QTableWidgetItem("")
        flags = QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable
        item.setData(QtCore.Qt.ItemDataRole.UserRole, enabled is not None)
        if enabled is not None:
            if self.show_delete:
                flags |= QtCore.Qt.ItemFlag.ItemIsUserCheckable
            state = QtCore.Qt.CheckState.Checked if enabled else QtCore.Qt.CheckState.Unchecked
            item.setCheckState(state)
            item.setToolTip("Enabled" if enabled else "Disabled: kept in the sequence but not run")
        item.setFlags(flags)
        return item

    def enabled_state(self, index: int) -> bool | None:
        """Return the row's checkbox state, or ``None`` for rows without steps."""
        item = self.timeline.item(index, ENABLED_COLUMN)
        if item is None or not item.data(QtCore.Qt.ItemDataRole.UserRole):
            return None
        return item.checkState() == QtCore.Qt.CheckState.Checked

    def _item_changed(self, item: QtWidgets.QTableWidgetItem) -> None:
        if self._populating or item.column() != ENABLED_COLUMN:
            return
        if not hasattr(self.actions, "set_timeline_row_enabled"):
            return
        row = item.row()
        enabled = item.checkState() == QtCore.Qt.CheckState.Checked
        # Defer: the handler rebuilds this table, which must not happen while
        # Qt is still delivering the signal for one of its items.
        QtCore.QTimer.singleShot(0, lambda: self.actions.set_timeline_row_enabled(row, enabled))

    def _cell_clicked(self, row: int, column: int) -> None:
        if column == DELETE_COLUMN and self.show_delete:
            self._delete_row(row)

    def _row_double_clicked(self, row: int, column: int) -> None:
        if column in (ENABLED_COLUMN, DELETE_COLUMN):
            return
        if hasattr(self.actions, "edit_timeline_step"):
            self.actions.edit_timeline_step(row)

    def _set_view_mode(self, index: int) -> None:
        if index == 0 and self.editable_code and self._code_dirty:
            if not self._apply_code_changes():
                self.code_button.setChecked(True)
                return
        self.stack.setCurrentIndex(index)
        self._update_code_button_visibility()

    @staticmethod
    def _fallback_code_line(row: dict) -> str:
        return f"# {row.get('action', 'Step')}: {row.get('details', '')} -> {row.get('target', '')}"

    def _status_item(self, row: dict) -> QtWidgets.QTableWidgetItem:
        """Build the Status cell from the backend step results for ``row``."""
        status, message = (None, None)
        if hasattr(self.actions, "timeline_row_status"):
            status, message = self.actions.timeline_row_status(row)
        text, color = STATUS_STYLES.get(status, ("", None))
        item = QtWidgets.QTableWidgetItem(text)
        item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
        item.setData(QtCore.Qt.ItemDataRole.UserRole, status)
        if color:
            item.setForeground(QtGui.QBrush(QtGui.QColor(color)))
            font = item.font()
            font.setBold(status == "failed")
            item.setFont(font)
        if message:
            item.setToolTip(message)
        return item

    def status_text(self, index: int) -> str:
        item = self.timeline.item(index, STATUS_COLUMN)
        if item is None:
            return ""
        return item.data(QtCore.Qt.ItemDataRole.UserRole) or ""

    def _show_row_menu(self, position) -> None:
        index = self.timeline.rowAt(position.y())
        if index < 0:
            return
        self.timeline.selectRow(index)
        actions = self.actions
        has_steps = self.enabled_state(index) is not None
        menu = QtWidgets.QMenu(self.timeline)

        edit = menu.addAction("Edit step...")
        edit.setEnabled(has_steps and hasattr(actions, "edit_timeline_step"))
        edit.triggered.connect(lambda checked=False, i=index: actions.edit_timeline_step(i))

        enabled = self.enabled_state(index)
        toggle = menu.addAction("Disable step" if enabled is not False else "Enable step")
        toggle.setEnabled(has_steps and hasattr(actions, "set_timeline_row_enabled"))
        toggle.triggered.connect(lambda checked=False, i=index, on=not enabled: actions.set_timeline_row_enabled(i, on))

        menu.addSeparator()
        for label, delta in (("Move up", -1), ("Move down", 1)):
            move = menu.addAction(label)
            allowed = hasattr(actions, "can_move_timeline_row") and actions.can_move_timeline_row(index, delta)
            move.setEnabled(allowed)
            move.triggered.connect(lambda checked=False, i=index, d=delta: actions.move_timeline_row(i, d))

        menu.addSeparator()
        insert = menu.addAction("Insert step after...")
        insert.setEnabled(hasattr(actions, "insert_step_dialog"))
        insert.triggered.connect(lambda checked=False, i=index: actions.insert_step_dialog(after_row=i))

        menu.addSeparator()
        rerun = menu.addAction("Rerun from this step")
        rerun.setEnabled(has_steps and hasattr(actions, "rerun_from_timeline_step"))
        rerun.triggered.connect(lambda checked=False, i=index: actions.rerun_from_timeline_step(i))
        menu.exec(self.timeline.viewport().mapToGlobal(position))

    def _delete_row(self, index: int) -> None:
        window = self.window()
        if hasattr(window, "delete_timeline_step"):
            window.delete_timeline_step(index)

    def _set_code_text(self, source: str) -> None:
        self._updating_code = True
        try:
            self.code_view.setPlainText(source)
            self._code_dirty = False
        finally:
            self._updating_code = False

    def _code_changed(self) -> None:
        if not self._updating_code and self.editable_code:
            self._code_dirty = True

    def _apply_code_changes(self) -> bool:
        if not self.editable_code:
            return True
        if not hasattr(self.actions, "apply_sequence_code"):
            return False
        try:
            self.actions.apply_sequence_code(self.code_view.toPlainText())
            self._code_dirty = False
            return True
        except Exception as exc:
            self._show_code_error(exc)
            return False

    def _show_code_error(self, exc: Exception) -> None:
        """Explain a failed code apply in the message itself; macOS hides dialog titles."""
        if isinstance(exc, SyntaxError) and exc.lineno:
            detail = f"Python syntax error on line {exc.lineno}: {exc.msg}."
            if exc.text and exc.text.strip():
                detail += f"\n\n    {exc.text.strip()}"
            self._select_code_line(exc.lineno)
        else:
            detail = f"{type(exc).__name__}: {exc}"
        QtWidgets.QMessageBox.warning(
            self,
            "Apply code to table failed",
            f"The sequence code could not be applied.\n\n{detail}\n\nThe table and sequence were not changed.",
        )

    def _select_code_line(self, line: int) -> None:
        block = self.code_view.document().findBlockByLineNumber(max(0, line - 1))
        if block.isValid():
            cursor = QtGui.QTextCursor(block)
            cursor.select(QtGui.QTextCursor.SelectionType.LineUnderCursor)
            self.code_view.setTextCursor(cursor)
            self.code_view.setFocus()

    def _update_code_button_visibility(self) -> None:
        if self.apply_code_button is not None:
            self.apply_code_button.setVisible(self.editable_code and self.stack.currentIndex() == 1)


class RecorderModePanel(QtWidgets.QWidget):
    """Show the **Run Sequence** tab: bulk-run controls beside the current sequence.

    Advanced Mode adds this panel as its second tab. The user fills in the
    :class:`~physplot_gui.panels.bulk_panel.BulkPanel` on the left and clicks
    **Run Bulk Workflow** to apply a sequence to every file in a folder; the
    read-only table on the right shows the protocol that runs when
    **Sequence File** is left blank. The sequence is edited on
    **Build Protocol**, never here.

    .. rubric:: Layout

    A horizontal layout (margins 8, 6, 8, 8; spacing 8) with the bulk panel at
    stretch 3 on the left and the sequence table at stretch 6 on the right.

    .. rubric:: Public widget attributes

    ``bulk``
        The :class:`~physplot_gui.panels.bulk_panel.BulkPanel` (**Input
        Folder**, **Sequence File**, **Output Folder**, **Run Bulk Workflow**).
    ``sequence``
        A :class:`SequenceTablePanel` titled *Current Protocol Sequence*, with
        no button row, a read-only **Code** view, and no **Delete** buttons or
        right-click menu.

    The panel defines no Qt signals.

    :param actions: The main window (or a compatible object) passed to both
        child panels.
    :param parent: Optional parent widget.
    """
    def __init__(self, actions, parent=None):
        """Create the bulk-run panel and the read-only sequence table.

        :param actions: The main window (or a compatible object) that runs bulk
            workflows and provides the sequence rows' status and code.
        :param parent: Optional parent widget.
        """
        super().__init__(parent)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 8)
        layout.setSpacing(8)
        left = QtWidgets.QVBoxLayout()
        self.bulk = BulkPanel(actions)
        left.addWidget(self.bulk, 1)
        layout.addLayout(left, 3)
        self.sequence = SequenceTablePanel(
            actions,
            title="Current Protocol Sequence",
            show_buttons=False,
            editable_code=False,
            show_delete=False,
        )
        layout.addWidget(self.sequence, 6)

    def set_recording(self, active: bool) -> None:
        """Keep the table's badge at **Tracking: ON**.

        Tracking is always on, so ``active`` does not change what is shown.

        :param active: The backend's ``recording`` flag (ignored).
        """
        self.sequence.set_tracking(True)

    def refresh_timeline(self, rows: list[dict]) -> None:
        """Mirror the current protocol rows in the read-only table.

        Called through :meth:`AdvancedModePanel.refresh_timeline
        <physplot_gui.panels.advanced_mode_panel.AdvancedModePanel.refresh_timeline>`
        whenever the main window refreshes, so this tab always shows the same
        rows, statuses and code as **Build Protocol**.

        :param rows: The main window's timeline rows.
        """
        self.sequence.refresh_timeline(rows)

    def refresh_plot(self) -> None:
        """Do nothing; the Run Sequence tab has no plot preview.

        Kept so the panel offers the same refresh methods as the other mode
        panels.

        :returns: ``None``.
        """
        return None
