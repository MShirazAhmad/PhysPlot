"""*Plot > Plot Gallery...*: pick a plot the way Origin does.

A category list on the left (Lines & bars, Statistics, ...), and on the right a grid of big
pictures with their names. Clicking a picture draws that plot at once and closes the window.
The categories and pictures are the ones of the Simple Mode gallery, so plugin plotters appear
too.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.plot_gallery import SHORT_CATEGORY_NAMES, plot_type_icon

ICON = QtCore.QSize(96, 72)


class PlotChooser(QtWidgets.QDialog):
    """Two-pane plot picker. ``panel`` is the Simple Mode panel, which draws the chosen plot."""

    def __init__(self, panel, parent=None):
        super().__init__(parent)
        self.panel = panel
        self.setWindowTitle("Plot Gallery")
        self.resize(900, 520)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.categories = QtWidgets.QListWidget()
        self.categories.setFixedWidth(210)
        self.categories.setIconSize(QtCore.QSize(28, 28))
        self.categories.setStyleSheet(
            "QListWidget{border:none;background:#f3f4f6;font-size:14px;}"
            "QListWidget::item{padding:9px 8px;}"
            "QListWidget::item:selected{background:#4f81bd;color:white;}")
        self.grid = QtWidgets.QListWidget()
        self.grid.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.grid.setIconSize(ICON)
        self.grid.setGridSize(QtCore.QSize(ICON.width() + 36, ICON.height() + 58))
        self.grid.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.grid.setMovement(QtWidgets.QListView.Movement.Static)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(4)
        self.grid.setStyleSheet("QListWidget{border:none;background:white;}"
                                "QListWidget::item:hover{background:#e6f0fb;}"
                                "QListWidget::item:selected{background:#cfe0f5;color:black;}")
        layout.addWidget(self.categories)
        layout.addWidget(self.grid, 1)
        self.groups = list(panel.gallery._groups)
        for group in self.groups:
            name = SHORT_CATEGORY_NAMES.get(group["name"], group["name"])
            first = group["types"][0]["id"] if group["types"] else ""
            self.categories.addItem(QtWidgets.QListWidgetItem(plot_type_icon(group["plotter_id"], first), name))
        self.categories.currentRowChanged.connect(self.show_group)
        self.grid.itemClicked.connect(self.choose)
        if self.groups:
            self.categories.setCurrentRow(0)

    def show_group(self, row: int) -> None:
        self.grid.clear()
        if not 0 <= row < len(self.groups):
            return
        group = self.groups[row]
        for entry in group["types"]:
            label = str(entry.get("label") or entry["id"]).replace("_", " ")
            item = QtWidgets.QListWidgetItem(plot_type_icon(group["plotter_id"], entry["id"]), label)
            item.setData(QtCore.Qt.ItemDataRole.UserRole, (group["plotter_id"], entry["id"]))
            item.setToolTip(str(entry.get("description") or label))
            item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter | QtCore.Qt.AlignmentFlag.AlignTop)
            self.grid.addItem(item)

    def choose(self, item) -> None:
        plotter_id, plot_type = item.data(QtCore.Qt.ItemDataRole.UserRole)
        self.accept()
        self.panel._gallery_plot_chosen(plotter_id, plot_type)
