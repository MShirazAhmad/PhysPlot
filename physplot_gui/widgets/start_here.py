"""*File > Start here*: a three-step helper for someone who has never used a plotting program.

1. **Where is your data?** Choose a file, or drop one on the window.
2. **What do you want to see?** Pictures of plots that suit the data, each with one sentence
   saying what it shows. A click draws it.
3. The plot opens in the plot window, where right-click and the floating bar change it.

:func:`suggest_plots` is separate from the dialog so it can be tested without a screen.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.plot_gallery import plot_type_icon


def suggest_plots(frame: pd.DataFrame | None) -> list[tuple[str, str, str, str]]:
    """Plots that suit ``frame``: ``(plotter id, plot type, title, one-sentence explanation)``."""
    if frame is None or frame.empty:
        return []
    numeric = [c for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c])]
    text = [c for c in frame.columns if c not in numeric]
    found: list[tuple[str, str, str, str]] = []
    if len(numeric) >= 2:
        x, y = numeric[0], numeric[1]
        found += [
            ("basic", "scatter_line", "Points joined by a line", f"How {y} changes with {x}; each measurement is a dot."),
            ("basic", "line", "A line", f"{y} against {x} as one smooth-looking line."),
            ("basic", "scatter", "Dots only", f"Every measurement of {y} against {x} as a separate dot, nothing joined."),
        ]
    if numeric:
        found.append(("basic", "hist", "How the values spread out", f"How often each size of {numeric[-1]} occurs."))
    if text and numeric:
        found.append(("basic", "bar_categorical", "Bars for each name",
                      f"One bar per {text[0]}, as tall as its {numeric[0]}."))
    return found[:4]


class StartHereDialog(QtWidgets.QDialog):
    """The helper window. ``window`` is the main window; it does the loading and plotting."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window = window
        self.setWindowTitle("Start here")
        self.setMinimumWidth(560)
        self.setAcceptDrops(True)
        self.layout_ = QtWidgets.QVBoxLayout(self)
        self.heading = QtWidgets.QLabel()
        self.heading.setWordWrap(True)
        self.heading.setStyleSheet("font-size:16px;font-weight:600;")
        self.layout_.addWidget(self.heading)
        self.body = QtWidgets.QVBoxLayout()
        self.layout_.addLayout(self.body)
        self.show_step_one()

    # steps -----------------------------------------------------------------------------------

    def _clear(self):
        while self.body.count():
            item = self.body.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

    def show_step_one(self):
        self._clear()
        self.heading.setText("Step 1 of 2: Where is your data?")
        note = QtWidgets.QLabel("Choose the file your instrument or spreadsheet saved (for example a .csv or "
                                ".xlsx file). You can also drop it on this window.")
        note.setWordWrap(True)
        button = QtWidgets.QPushButton("Choose my data file…")
        button.setMinimumHeight(44)
        button.clicked.connect(self.choose_file)
        self.body.addWidget(note)
        self.body.addWidget(button)

    def choose_file(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Choose your data file", str(Path.home()))
        if path:
            self.use_file(path)

    def use_file(self, path) -> bool:
        if not self.window.load_file(path, "auto"):
            return False
        self.show_step_two()
        return True

    def show_step_two(self):
        self._clear()
        dataset = self.window.state.pp.dataset
        frame = dataset.dataframe if dataset is not None else None
        suggestions = suggest_plots(frame)
        self.heading.setText("Step 2 of 2: What do you want to see?")
        if not suggestions:
            note = QtWidgets.QLabel("I could not find numbers to plot in that file. Check the table behind this "
                                    "window, or try another file.")
            note.setWordWrap(True)
            self.body.addWidget(note)
            return
        for plotter_id, plot_type, title, why in suggestions:
            button = QtWidgets.QPushButton(f"  {title}\n  {why}")
            button.setIcon(plot_type_icon(plotter_id, plot_type))
            button.setIconSize(QtCore.QSize(64, 48))
            button.setMinimumHeight(60)
            button.setStyleSheet("text-align:left;padding:4px 10px;")
            button.clicked.connect(lambda _c=False, p=plotter_id, t=plot_type: self.draw(p, t))
            self.body.addWidget(button)

    def draw(self, plotter_id: str, plot_type: str):
        panel = self.window.mode_manager.panels.get("Simple")
        self.accept()
        if panel is not None:
            panel._gallery_plot_chosen(plotter_id, plot_type)

    # drag and drop ---------------------------------------------------------------------------

    def dragEnterEvent(self, event):  # noqa: N802 (Qt name)
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):  # noqa: N802 (Qt name)
        for url in event.mimeData().urls():
            if url.isLocalFile() and self.use_file(url.toLocalFile()):
                break
