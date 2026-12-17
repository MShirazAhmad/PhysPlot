"""*Transform > Transformation Gallery...*: pick a calculation the way the Plot Gallery picks a plot.

Categories on the left (Basic, Logs and powers, Trigonometry, Other), big labelled tiles on the
right, and a column box at the top saying which column the calculation is applied to. A click
applies it and closes the window. The operations are those of panel 2 (built-ins and plugins).
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui, QtWidgets

TILE = QtCore.QSize(96, 64)

#: Category of each built-in operation, by its menu label.
CATEGORIES = {
    "Basic": ["identity", "normalize_max", "multiply", "divide", "add", "subtract", "subtract first value", "baseline_subtract"],
    "Logs and powers": ["log", "log10", "x^2", "x^3", "1/x", "e^x", "log10(x)", "ln(x)", "sqrt", "abs"],
    "Trigonometry": ["cos(x)", "sin(x)", "tan(x)", "arccos(x)", "arcsin(x)", "arctan(x)"],
}


#: Plain names under the tiles for operations whose menu label is code-like.
FRIENDLY = {
    "identity": "Copy the column", "normalize_max": "Divide by the largest value", "multiply": "Multiply by a value",
    "divide": "Divide by a value", "add": "Add a value", "subtract": "Subtract a value",
    "subtract first value": "Subtract the first value", "baseline_subtract": "Subtract the first value",
    "log": "Natural log (ln)", "log10": "Log base 10", "x^2": "Square", "x^3": "Cube", "1/x": "One over x",
    "e^x": "e to the power x", "log10(x)": "Log base 10", "ln(x)": "Natural log (ln)",
    "cos(x)": "Cosine", "sin(x)": "Sine", "tan(x)": "Tangent", "arccos(x)": "Inverse cosine",
    "arcsin(x)": "Inverse sine", "arctan(x)": "Inverse tangent", "XRD: Baseline Remove": "Remove XRD background",
}


def category_of(key: str, label: str) -> str:
    for name, members in CATEGORIES.items():
        if key in members or label in members:
            return name
    return "Other"


def tile_icon(text: str) -> QtGui.QIcon:
    """A rounded tile with the operation's symbol, like the pictures of the Plot Gallery."""
    pixmap = QtGui.QPixmap(TILE * 2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setPen(QtGui.QPen(QtGui.QColor("#4f81bd"), 3))
    painter.setBrush(QtGui.QColor("#f5f9ff"))
    painter.drawRoundedRect(pixmap.rect().adjusted(3, 3, -3, -3), 16, 16)
    font = painter.font()
    font.setPointSize(30)
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QtGui.QColor("#1f3b66"))
    painter.drawText(pixmap.rect(), int(QtCore.Qt.AlignmentFlag.AlignCenter), text)
    painter.end()
    return QtGui.QIcon(pixmap)


class TransformChooser(QtWidgets.QDialog):
    """Two-pane picker. ``window`` is the main window, which applies the chosen operation."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window = window
        self.panel = window._simple_panel()
        self.setWindowTitle("Transformation Gallery")
        self.resize(820, 460)
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.categories = QtWidgets.QListWidget()
        self.categories.setFixedWidth(190)
        self.categories.setStyleSheet(
            "QListWidget{border:none;background:#f3f4f6;font-size:14px;}"
            "QListWidget::item{padding:10px 8px;}"
            "QListWidget::item:selected{background:#4f81bd;color:white;}")
        right = QtWidgets.QVBoxLayout()
        top = QtWidgets.QHBoxLayout()
        top.setContentsMargins(10, 8, 10, 0)
        top.addWidget(QtWidgets.QLabel("Apply to column:"))
        self.column = QtWidgets.QComboBox()
        top.addWidget(self.column, 1)
        right.addLayout(top)
        self.grid = QtWidgets.QListWidget()
        self.grid.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.grid.setIconSize(TILE)
        self.grid.setGridSize(QtCore.QSize(TILE.width() + 40, TILE.height() + 44))
        self.grid.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.grid.setMovement(QtWidgets.QListView.Movement.Static)
        self.grid.setWordWrap(True)
        self.grid.setStyleSheet("QListWidget{border:none;background:white;}"
                                "QListWidget::item:hover{background:#e6f0fb;}")
        right.addWidget(self.grid, 1)
        outer.addWidget(self.categories)
        outer.addLayout(right, 1)

        names = list(window.state.dataframe.columns) if window.state.dataframe is not None else []
        self.column.addItems([str(n) for n in names])
        chosen = window._selected_column_name()
        if chosen in names:
            self.column.setCurrentIndex(names.index(chosen))

        self.groups: dict[str, list[tuple[int, str, str, str]]] = {}
        for index in range(self.panel.function.count()):
            label = self.panel.function.itemText(index)
            entry = self.panel.function.itemData(index) or {}
            key = entry.get("function_name", label) if isinstance(entry, dict) else label
            short = self.panel.OPERATION_LABELS.get(label, self.panel.OPERATION_LABELS.get(key, label))
            tip = self.panel.function.itemData(index, QtCore.Qt.ItemDataRole.ToolTipRole) or label
            self.groups.setdefault(category_of(key, label), []).append((index, short, label, str(tip)))
        for name in [*CATEGORIES, "Other"]:
            if name in self.groups:
                self.categories.addItem(name)
        self.categories.currentTextChanged.connect(self.show_group)
        self.grid.itemClicked.connect(self.choose)
        if self.categories.count():
            self.categories.setCurrentRow(0)

    def show_group(self, name: str) -> None:
        self.grid.clear()
        for index, short, label, tip in self.groups.get(name, []):
            item = QtWidgets.QListWidgetItem(tile_icon(short), FRIENDLY.get(label, FRIENDLY.get(short, label)))
            item.setData(QtCore.Qt.ItemDataRole.UserRole, index)
            item.setToolTip(tip)
            item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter | QtCore.Qt.AlignmentFlag.AlignTop)
            self.grid.addItem(item)

    def choose(self, item) -> None:
        index = item.data(QtCore.Qt.ItemDataRole.UserRole)
        column = self.column.currentText() or None
        self.accept()
        self.window.transform_selected_column(index, column)
