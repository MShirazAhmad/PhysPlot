"""*File > Export...* (Ctrl+E): one window that says plainly what can be saved and in what form.

Each choice is a big button with a title and one sentence: the open table as CSV/Excel/text, all tables in one
Excel file, the plot as a picture or PDF, the steps as a Python script, or everything in a folder. The buttons
call the existing save routines of the main window; the dialog closes first so a file dialog can open.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtWidgets

MODULE_ID = "physplot_gui.widgets.export_dialog"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"


def choices(window) -> list[tuple[str, str, str, object, bool, str]]:
    """``(group, title, sentence, action, enabled, reason)`` for every way of saving."""
    has_plot = getattr(window.state.pp, "last_figure", None) is not None
    has_table = window.state.dataframe is not None and len(window.state.dataframe.columns) > 0
    return [
        ("Data", "This table as a file", "Save the open table as CSV, Excel or tab-separated text.",
         lambda: window.export_sheet(window._sheet_index), has_table, "The table is empty."),
        ("Data", "All tables in one Excel file", "Every table (Table1, Table2 ...) becomes one sheet of one file.",
         window.export_all_tables, True, ""),
        ("Plot", "The plot as a picture or PDF", "Save the plot on screen as PNG, PDF or SVG for a paper or slide.",
         window.export_module_plot, has_plot, "Draw a plot first."),
        ("Steps", "The steps as a Python script", "Save every step you did (import, calculations, plot) so it can "
         "be run again on other data.", window.save_workflow, True, ""),
        ("Everything", "Everything to a folder", "Table, column details, steps script, fit result and plot "
         "picture, together in one folder.", window.export_data, has_table, "The table is empty."),
    ]


class ExportDialog(QtWidgets.QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle("Export")
        self.setMinimumWidth(460)
        self.picked = None
        outer = QtWidgets.QVBoxLayout(self)
        outer.setSpacing(6)
        heading = QtWidgets.QLabel("What do you want to save?")
        heading.setObjectName("Heading")
        outer.addWidget(heading)
        group = ""
        for name, title, sentence, action, enabled, reason in choices(window):
            if name != group:
                group = name
                label = QtWidgets.QLabel(name.upper())
                label.setObjectName("Muted")
                outer.addSpacing(4)
                outer.addWidget(label)
            button = QtWidgets.QPushButton(f"{title}\n{sentence}")
            button.setProperty("choice", True)
            button.setMinimumHeight(54)
            button.setEnabled(enabled)
            button.setToolTip(sentence if enabled else reason)
            button.clicked.connect(lambda _c=False, a=action: self._pick(a))
            outer.addWidget(button)
        close = QtWidgets.QPushButton("Cancel")
        close.clicked.connect(self.reject)
        outer.addSpacing(6)
        outer.addWidget(close, alignment=QtCore.Qt.AlignmentFlag.AlignRight)

    def _pick(self, action) -> None:
        self.picked = action
        self.accept()


def show_export_dialog(window) -> None:
    dialog = ExportDialog(window)
    if dialog.exec() and dialog.picked is not None:
        dialog.picked()
