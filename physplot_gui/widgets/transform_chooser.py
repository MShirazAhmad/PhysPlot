"""*Transform > Transformation Gallery...*: pick a calculation the way the Plot Gallery picks a plot.

A panel beside the table (see :mod:`gallery_base` for search, recents and favourites). Clicking a
tile swaps the panel for a small *Apply* form (with *← Gallery* to go back) that asks for what
that calculation needs:

* one column in, one out: one or **several columns** to apply it to (tick them), and a value when
  the calculation uses one (multiply, add, ...);
* **two or more columns in** (A + B, dy/dx, ...): one picker per input, named in plain words;
* **two or more columns out** (r, θ → x, y): one name box per output.

Every form shows a before/after **preview** of the first rows, and *Cancel* changes nothing.
Tiles that need more number columns than the data has are greyed out and say so.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from physplot.core.multi_transforms import MultiTransform, all_multi_transforms, plugin_multi
from physplot.core.transformations import plugin_short_name
from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.gallery_base import GalleryBase, Tile
from physplot_gui.widgets.side_panel import SidePanel, tool_button

TILE = QtCore.QSize(96, 64)
VALUE_OPERATIONS = {"multiply": 1.0, "divide": 1.0, "add": 0.0, "subtract": 0.0}
PREVIEW_ROWS = 5

#: Folder of the hand-designed tile pictures, one ``<key>.svg`` per calculation (made by its ``build_icons.py``).
ICON_DIR = Path(__file__).resolve().parents[1] / "resources" / "transform_icons"

#: Category of each built-in operation, by its function name or label.
CATEGORIES = {
    "Scaling & cleaning": ["identity", "normalize_max", "baseline_subtract", "subtract first value", "x"],
    "Arithmetic": ["multiply", "divide", "add", "subtract"],
    "Powers and logs": ["log", "log10", "x^2", "x^3", "1/x", "e^x", "log10(x)", "ln(x)", "sqrt", "abs"],
    "Trigonometry": ["cos(x)", "sin(x)", "tan(x)", "arccos(x)", "arcsin(x)", "arctan(x)"],
}

#: The categories in the order the gallery and the sidebar list them.
CATEGORY_ORDER = ["Arithmetic", "Powers and logs", "Trigonometry", "Rounding", "Totals & extremes", "Calculus",
                  "Coordinates", "Scaling & cleaning", "Special numbers", "XRD", "My transformations"]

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

#: Two tiles for one calculation: the name on the left is left out when the tile on the right is there
#: (the one with the plainer name stays, and its tooltip gives the NumPy name).
SAME_AS = {
    "01_identity": "identity", "05_log10": "log10", "06_log": "log", "np_log": "log", "np_log10": "log10",
    "np_square": "02_square", "np_reciprocal": "04_reciprocal", "np_exp": "07_exponential", "np_cos": "08_cos",
    "np_sin": "09_sin", "np_tan": "10_tan", "np_arccos": "11_arccos", "np_arcsin": "12_arcsin",
    "np_arctan": "13_arctan", "np_add": "sum_columns", "np_subtract": "difference_columns",
    "np_multiply": "product_columns", "np_divide": "ratio_columns", "np_power": "power_columns",
    "np_float_power": "power_columns", "np_gradient": "derivative", "np_deg2rad": "np_radians",
    "np_rad2deg": "np_degrees", "np_ediff1d": "np_diff", "np_fabs": "np_absolute", "np_fix": "np_trunc",
}


def category_of(key: str, label: str) -> str:
    for name, members in CATEGORIES.items():
        if key in members or label in members:
            return name
    from physplot.core.transformations import plugin_category

    domain = plugin_category(label)  # "XRD: Peak Fit" belongs to the XRD category
    return domain if domain != "Plugins" else "Scaling & cleaning"


def without_twins(tiles: list[Tile]) -> list[Tile]:
    """``tiles`` with one tile per calculation (see :data:`SAME_AS`); the tile that stays names its twins."""
    present = {t.extra.get("name") for t in tiles}
    kept, twins = [], {}
    for tile in tiles:
        other = SAME_AS.get(tile.extra.get("name"))
        if other in present:
            twins.setdefault(other, []).append(tile.extra["name"])
        else:
            kept.append(tile)
    for tile in kept:
        names = [n[3:] for n in twins.get(tile.extra.get("name"), []) if n.startswith("np_")]
        if names:
            tile.tip += f"\nNumPy name: {', '.join(names)}"
    return kept


def svg_icon(name: str) -> QtGui.QIcon | None:
    """The hand-designed picture ``<name>.svg`` of a calculation, or ``None`` when there is no such file."""
    key = "svg|" + name
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    icon = None
    path = ICON_DIR / f"{name}.svg"
    if re.fullmatch(r"[A-Za-z0-9_\-]+", name or "") and path.is_file():
        from PyQt6 import QtSvg

        renderer = QtSvg.QSvgRenderer(str(path))
        if renderer.isValid():
            pixmap = QtGui.QPixmap(TILE * 2)
            pixmap.fill(QtCore.Qt.GlobalColor.transparent)
            painter = QtGui.QPainter(pixmap)
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            renderer.render(painter, QtCore.QRectF(pixmap.rect()))
            painter.end()
            icon = QtGui.QIcon(pixmap)
    _ICON_CACHE[key] = icon
    return icon


def tile_icon(text: str) -> QtGui.QIcon:
    """A rounded tile with the operation's symbol, like the pictures of the Plot Gallery."""
    pixmap = QtGui.QPixmap(TILE * 2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setPen(QtGui.QPen(QtGui.QColor("#cfcfcf"), 2))
    painter.setBrush(QtGui.QColor("#ffffff"))
    painter.drawRoundedRect(pixmap.rect().adjusted(3, 3, -3, -3), 16, 16)
    font = painter.font()
    font.setPointSize(26 if len(text) <= 9 else 18)
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QtGui.QColor("#0b65d8"))
    painter.drawText(pixmap.rect(), int(QtCore.Qt.AlignmentFlag.AlignCenter), text)
    painter.end()
    return QtGui.QIcon(pixmap)


_DOMAINS = ((0.05, 6.28), (-1.0, 1.0), (-3.0, 3.0))
_ICON_CACHE: dict[str, QtGui.QIcon | None] = {}


def _sample_curve(run, inputs: int):
    """``(x, y)`` of the function drawn over a sample range, or ``None`` when it makes no picture.

    The first input sweeps the range; the others are held at a constant. Functions that need a slope or
    an area (several inputs in the order y, x) get a sine for y and the sweep for x.
    """
    import numpy as np

    for low, high in _DOMAINS:
        x = np.linspace(low, high, 160)
        tries = [[x] + [np.full_like(x, 1.5 + k) for k in range(inputs - 1)]]
        if inputs >= 2:
            tries.append([np.sin(x), x] + [np.full_like(x, 1.5)] * (inputs - 2))
        else:
            tries.append([x * x])  # a straight line gives a flat difference: try a curve
        for args in tries:
            try:
                with np.errstate(all="ignore"):
                    y = np.asarray(run(*args), dtype=float)
            except Exception:
                continue
            if y.shape != x.shape:
                continue
            good = np.isfinite(y) & (np.abs(y) < 1e9)
            if good.mean() >= 0.7 and np.ptp(y[good]) > 1e-9:
                return x[good], y[good]
    return None


def curve_icon(run, inputs: int = 1, cache_key: str = "") -> QtGui.QIcon | None:
    """A tile that shows what the function does: the curve it draws over a sample range (like a plot thumbnail)."""
    if cache_key and cache_key in _ICON_CACHE:
        return _ICON_CACHE[cache_key]
    curve = _sample_curve(run, inputs)
    icon = None
    if curve is not None:
        import numpy as np

        x, y = curve
        pixmap = QtGui.QPixmap(TILE * 2)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor("#cfcfcf"), 2))
        painter.setBrush(QtGui.QColor("#ffffff"))
        box = pixmap.rect().adjusted(3, 3, -3, -3)
        painter.drawRoundedRect(box, 16, 16)
        inner = box.adjusted(18, 16, -18, -16)
        lo, hi = (float(v) for v in np.percentile(y, (2, 98)))  # a few huge values (tan) must not flatten the rest
        if hi - lo < 1e-9:
            lo, hi = float(np.min(y)), float(np.max(y))
        y = np.clip(y, lo, hi)
        span = (hi - lo) or 1.0

        def point(xv, yv):
            return QtCore.QPointF(inner.left() + (xv - x[0]) / ((x[-1] - x[0]) or 1.0) * inner.width(),
                                  inner.bottom() - (yv - lo) / span * inner.height())

        painter.setPen(QtGui.QPen(QtGui.QColor("#e3e8ef"), 2))  # the two axes through zero, when in range
        if lo <= 0 <= hi:
            painter.drawLine(point(x[0], 0), point(x[-1], 0))
        if x[0] <= 0 <= x[-1]:
            painter.drawLine(point(0, lo), point(0, hi))
        path = QtGui.QPainterPath()
        jump = 0.45 * span
        for i, (xv, yv) in enumerate(zip(x, y)):
            here = point(xv, yv)
            if i == 0 or abs(yv - y[i - 1]) > jump:  # a break in the curve (tan, floor ...): lift the pen
                path.moveTo(here)
            else:
                path.lineTo(here)
        pen = QtGui.QPen(QtGui.QColor("#0b65d8"), 4)
        pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.end()
        icon = QtGui.QIcon(pixmap)
    if cache_key:
        _ICON_CACHE[cache_key] = icon
    return icon


def _single_icon(key: str, label: str, short: str, name: str = "") -> QtGui.QIcon:
    """The picture of a one-column operation: its designed icon (``name``), else its curve, else its symbol."""
    import pandas as pd

    from physplot.core.transformations import get_transform

    designed = svg_icon(name or key)
    if designed is not None:
        return designed
    text_only = key in VALUE_OPERATIONS or ":" in label
    if not text_only:
        try:
            function = get_transform(key)
            icon = curve_icon(lambda x: function(pd.Series(x)).to_numpy(), 1, "one|" + key)
            if icon is not None:
                return icon
        except Exception:
            pass
    return tile_icon(short)


def numeric_columns(frame: pd.DataFrame | None) -> list[str]:
    if frame is None:
        return []
    return [str(c) for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c])]


def preview_single(entry: dict, series: pd.Series, value: float) -> pd.Series:
    """What operation ``entry`` (a Function-list entry) would give for ``series`` (no data is changed)."""
    from physplot.core.transformations import get_transform

    name = entry.get("function_name") or entry.get("display_name", "")
    numbers = pd.to_numeric(series, errors="coerce")
    if entry.get("module") is not None:
        return get_transform(entry.get("name") or name)(numbers)
    if name == "identity":
        return numbers.copy()
    if name == "multiply":
        return get_transform(name)(numbers, factor=value)
    if name == "divide":
        return get_transform(name)(numbers, divisor=value or 1)
    if name in ("add", "subtract"):
        return get_transform(name)(numbers, value=value)
    return get_transform(name)(numbers)


class ApplyDialog(SidePanel):
    """Asks for the columns, names and value one calculation needs, shows a preview, then applies it.

    A panel in the main window's side area. ``back`` (the gallery it was opened from) adds a
    *← Gallery* button; ``on_applied`` is called after a successful *Apply*.
    """

    def __init__(self, window, tile: Tile, parent=None, back=None, on_applied=None):
        super().__init__(window, tile.label, parent)
        self.tile = tile
        self.back = back
        self.on_applied = on_applied
        self.kind = tile.extra["kind"]  # "single" or "multi"
        self.frame = window.state.dataframe
        self.columns = numeric_columns(self.frame)
        if back is not None:
            button = tool_button("← Gallery", "Back to the list of calculations", self.go_back)
            self.header_row.insertWidget(0, button)
        layout = self.body
        about = QtWidgets.QLabel(tile.tip)
        about.setObjectName("Muted")
        about.setWordWrap(True)
        layout.addWidget(about)
        form = QtWidgets.QFormLayout()
        form.setRowWrapPolicy(QtWidgets.QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QtWidgets.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        layout.addLayout(form)
        self.value = None
        self.inputs: list[QtWidgets.QComboBox] = []
        self.outputs: list[QtWidgets.QLineEdit] = []
        self.checks: QtWidgets.QListWidget | None = None
        if self.kind == "multi":
            spec: MultiTransform = tile.payload
            guess = self._guess_columns(len(spec.inputs))
            for position, label in enumerate(spec.inputs):
                combo = QtWidgets.QComboBox()
                combo.addItems(self.columns)
                if guess:
                    combo.setCurrentText(guess[position])
                combo.currentTextChanged.connect(self._inputs_changed)
                self.inputs.append(combo)
                form.addRow(f"{label}:", combo)
            for label in spec.outputs:
                edit = QtWidgets.QLineEdit()
                edit.textChanged.connect(self._refresh)
                self.outputs.append(edit)
                form.addRow(f"Name of the new column ({label}):" if len(spec.outputs) > 1
                            else "Name of the new column:", edit)
            self._inputs_changed()
        else:
            self.checks = QtWidgets.QListWidget()
            self.checks.setMaximumHeight(130)
            chosen = window._selected_column_name()
            for name in self.columns:
                item = QtWidgets.QListWidgetItem(name)
                item.setFlags(item.flags() | QtCore.Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(QtCore.Qt.CheckState.Checked if name == chosen else QtCore.Qt.CheckState.Unchecked)
                self.checks.addItem(item)
            self.checks.itemChanged.connect(self._refresh)
            form.addRow("Apply to these columns (tick one or more):", self.checks)
            name = tile.extra["function_name"]
            if name in VALUE_OPERATIONS:
                self.value = QtWidgets.QDoubleSpinBox()
                self.value.setRange(-1e12, 1e12)
                self.value.setDecimals(6)
                self.value.setValue(VALUE_OPERATIONS[name])
                self.value.valueChanged.connect(self._refresh)
                form.addRow("Value:", self.value)
        layout.addWidget(QtWidgets.QLabel("Preview (first rows):"))
        self.preview = QtWidgets.QTableWidget()
        self.preview.setMaximumHeight(170)
        self.preview.verticalHeader().setDefaultSectionSize(22)
        self.preview.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.preview)
        self.message = QtWidgets.QLabel("")
        self.message.setObjectName("Problem")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        layout.addStretch(1)
        row = QtWidgets.QHBoxLayout()
        row.addStretch(1)
        cancel = QtWidgets.QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.apply_button = QtWidgets.QPushButton("Apply")
        self.apply_button.setProperty("primary", True)
        self.apply_button.setDefault(True)
        self.apply_button.clicked.connect(self.apply)
        row.addWidget(cancel)
        row.addWidget(self.apply_button)
        layout.addLayout(row)
        self._refresh()

    def go_back(self) -> None:
        if self.back is not None and hasattr(self.window_, "show_side_panel"):
            self.window_.show_side_panel(self.back)

    # --- input handling ---------------------------------------------------------------------

    def _guess_columns(self, count: int) -> list[str]:
        """First columns that differ, starting with the one the table cursor is in."""
        if len(self.columns) < count:
            return []
        start = self.window_._selected_column_name()
        order = ([start] if start in self.columns else []) + [c for c in self.columns if c != start]
        return order[:count]

    def _default_output_names(self) -> list[str]:
        spec: MultiTransform = self.tile.payload
        chosen = [c.currentText() for c in self.inputs]
        if len(spec.outputs) == 1:
            names = [f"{spec.label}: {' , '.join(chosen)}"]
            names = [f"{chosen[0]} {self._symbol(spec)} {chosen[1]}"] if self._symbol(spec) else names
        else:
            names = [f"{out} ({chosen[0]})" for out in spec.outputs]
        return [self.window_.unique_column_name(n) for n in names]

    @staticmethod
    def _symbol(spec: MultiTransform) -> str:
        return {"sum_columns": "+", "difference_columns": "−", "product_columns": "×", "ratio_columns": "÷"}.get(spec.name, "")

    def _inputs_changed(self, *_args) -> None:
        for edit, name in zip(self.outputs, self._default_output_names()):
            edit.blockSignals(True)
            edit.setText(name)
            edit.blockSignals(False)
        self._refresh()

    def checked_columns(self) -> list[str]:
        return [self.checks.item(i).text() for i in range(self.checks.count())
                if self.checks.item(i).checkState() == QtCore.Qt.CheckState.Checked]

    def _show_table(self, headers: list[str], columns: list[list]) -> None:
        self.preview.clear()
        self.preview.setColumnCount(len(headers))
        self.preview.setRowCount(PREVIEW_ROWS)
        self.preview.setHorizontalHeaderLabels(headers)
        for c, values in enumerate(columns):
            for r in range(PREVIEW_ROWS):
                text = ""
                if r < len(values):
                    v = values[r]
                    text = f"{v:.6g}" if isinstance(v, (int, float, np.floating)) and pd.notna(v) else str(v)
                self.preview.setItem(r, c, QtWidgets.QTableWidgetItem(text))

    def _refresh(self, *_args) -> None:
        if not hasattr(self, "message"):
            return  # still being built
        problem = ""
        try:
            if self.kind == "multi":
                spec: MultiTransform = self.tile.payload
                chosen = [c.currentText() for c in self.inputs]
                arrays = [pd.to_numeric(self.frame[c], errors="coerce").to_numpy(dtype=float)[:200] for c in chosen]
                results = spec.function(*arrays)
                names = [e.text().strip() for e in self.outputs]
                self._show_table(chosen + names, [list(a[:PREVIEW_ROWS]) for a in arrays]
                                 + [list(np.asarray(r)[:PREVIEW_ROWS]) for r in results])
                if len(set(chosen)) < len(chosen) and len(chosen) > 1:
                    problem = "Pick two different columns."
                elif any(not n for n in names) or len(set(names)) < len(names):
                    problem = "Give every new column its own name."
                elif any(n in self.frame.columns for n in names):
                    problem = "A column with that name already exists; choose another name."
            else:
                columns = self.checked_columns()
                if not columns:
                    problem = "Tick at least one column."
                    self._show_table([], [])
                else:
                    value = self.value.value() if self.value is not None else 0.0
                    heads, cols = [], []
                    for column in columns[:3]:
                        heads += [column, f"{column} (new)"]
                        cols += [list(pd.to_numeric(self.frame[column], errors="coerce").head(PREVIEW_ROWS)),
                                 list(preview_single(self.tile.extra["entry"], self.frame[column], value).head(PREVIEW_ROWS))]
                    self._show_table(heads, cols)
        except Exception as exc:
            problem = f"This cannot be calculated yet: {exc}"
        self.message.setText(problem)
        self.apply_button.setEnabled(not problem)

    # --- apply -------------------------------------------------------------------------------

    def apply(self) -> None:
        self.tile_applied = True
        self.accept()
        if self.kind == "multi":
            spec: MultiTransform = self.tile.payload
            self.window_.apply_multi_transform([c.currentText() for c in self.inputs], spec.name,
                                               [e.text().strip() for e in self.outputs])
        else:
            value = self.value.value() if self.value is not None else 0.0
            for column in self.checked_columns():
                self.window_.transform_selected_column(self.tile.extra["index"], column, value=value)
        if self.on_applied is not None:
            self.on_applied()


def _example(spec) -> str:
    """A worked example from sample numbers, for example ``sin(0.5) = 0.479426``."""
    import numpy as np

    try:
        args = [np.full(3, 0.5 + 0.5 * i) for i in range(len(spec.inputs))]
        result = spec.function(*args)
        shown = ", ".join(f"{float(r[0]):.6g}" for r in result)
        return f"{spec.label}({', '.join(f'{a[0]:g}' for a in args)}) = {shown}"
    except Exception:  # an example is a nicety; never break the gallery for it
        return ""


def multi_tile(spec: MultiTransform, numbers: int) -> Tile:
    """The gallery tile of a calculation with several input and/or output columns."""
    need = len(spec.inputs)
    tip = (f"{spec.label}: {spec.help}\nTakes {need} column(s): {', '.join(spec.inputs)}.\n"
           f"Gives {len(spec.outputs)} new column(s): {', '.join(spec.outputs)}.")
    example = _example(spec)
    if example:
        tip += f"\nExample: {example}"
    icon = svg_icon("_custom" if spec.name.startswith("my:") else spec.name)
    if icon is None and not spec.name.startswith(("my:",)) and spec.category != "XRD":
        icon = curve_icon(lambda *a: spec.function(*a)[0], need, spec.name)
    return Tile(f"multi|{spec.name}", spec.label, spec.category, icon or tile_icon(spec.label), tip, numbers >= need,
                f"needs {need} number columns; your data has {numbers}", payload=spec,
                extra={"kind": "multi", "name": spec.name})


class TransformChooser(GalleryBase):
    """Two-pane picker. ``window`` is the main window, which applies the chosen operation."""

    def __init__(self, window, parent=None):
        super().__init__("Transformation Gallery", "transform", parent, window=window)
        self.panel = window._simple_panel()
        row = QtWidgets.QHBoxLayout()
        self.create_button = QtWidgets.QPushButton("＋ Create")
        self.edit_button = QtWidgets.QPushButton("Edit")
        self.delete_button = QtWidgets.QPushButton("Delete")
        self.create_button.setToolTip("Build your own transformation from blocks (opens the Transformation Builder).")
        self.edit_button.setToolTip("Change the selected one of My transformations. Built-in tiles cannot be "
                                    "edited: right-click one and choose “Build my own version from this…”.")
        self.delete_button.setToolTip("Delete the selected one of My transformations (built-in tiles cannot be deleted).")
        self.create_button.clicked.connect(window.show_pipeline_builder)
        self.edit_button.clicked.connect(lambda: self._mine(window.edit_custom_transformation))
        self.delete_button.clicked.connect(lambda: self._mine(window.delete_custom_transformation))
        for button in (self.create_button, self.edit_button, self.delete_button):
            row.addWidget(button)
        row.addStretch(1)
        self.body.insertLayout(self.body.indexOf(self.hint), row)
        self.grid.currentItemChanged.connect(lambda *_a: self._enable_mine())
        self.build()
        self._enable_mine()

    def _selected_slug(self) -> str | None:
        item = self.grid.currentItem()
        tile = self.tile_for(item) if item is not None else None
        name = str(getattr(getattr(tile, "payload", None), "name", ""))
        return name[3:] if name.startswith("my:") else None

    def _enable_mine(self) -> None:
        on = self._selected_slug() is not None
        self.edit_button.setEnabled(on)
        self.delete_button.setEnabled(on)

    def _mine(self, action) -> None:
        slug = self._selected_slug()
        if slug:
            action(slug)

    def build(self) -> None:
        frame = self.window_.state.dataframe
        numbers = len(numeric_columns(frame))
        tiles = []
        panel = self.panel
        for index in range(panel.function.count()):
            label = panel.function.itemText(index)
            entry = panel.function.itemData(index) or {}
            key = entry.get("function_name", label) if isinstance(entry, dict) else label
            plugin = isinstance(entry, dict) and entry.get("module") is not None
            if plugin and plugin_multi(entry) is not None:
                continue  # a plugin with several columns in or out has its tile among the multi-column ones
            name = str(entry.get("name") or key) if plugin else key
            short = panel.OPERATION_LABELS.get(label, panel.OPERATION_LABELS.get(key, label))
            tip = str(panel.function.itemData(index, QtCore.Qt.ItemDataRole.ToolTipRole) or label)
            ok = numbers >= 1
            icon = _single_icon(key, label, short, name)
            tiles.append(Tile(f"one|{key}|{label}", FRIENDLY.get(label, FRIENDLY.get(key, plugin_short_name(label))),
                              category_of(key, label), icon, tip, ok,
                              "load a column of numbers first", payload=None,
                              extra={"kind": "single", "index": index, "function_name": key, "name": name,
                                     "entry": entry if isinstance(entry, dict) else {"function_name": key}}))
        tiles += [multi_tile(spec, numbers) for spec in all_multi_transforms()]
        tiles = without_twins(tiles)
        tiles.append(Tile("new|custom", "Create a transformation", "My transformations", tile_icon("＋"),
                          "Build your own transformation from blocks. It is saved here under My transformations.",
                          payload=None, extra={"kind": "new"}))
        self.set_tiles(tiles, pinned=CATEGORY_ORDER)

    def _tile_menu(self, point) -> None:
        item = self.grid.itemAt(point)
        tile = self.tile_for(item) if item is not None else None
        spec = tile.payload if tile is not None else None
        name = getattr(spec, "name", "")
        if not str(name).startswith("my:"):
            if tile is None or tile.key == "new|custom":
                super()._tile_menu(point)
                return
            menu = QtWidgets.QMenu(self)
            note = menu.addAction("Built-in: cannot be edited")
            note.setEnabled(False)
            menu.addAction("Build my own version from this…").triggered.connect(
                lambda _c=False: self._start_from(tile))
            menu.addSeparator()
            pinned = tile.key in self.favourites
            menu.addAction("Remove from favourites" if pinned else "Add to favourites").triggered.connect(
                lambda _c=False: self.toggle_favourite(tile.key))
            menu.exec(self.grid.viewport().mapToGlobal(point))
            return
        slug = name[3:]
        menu = QtWidgets.QMenu(self)
        menu.addAction("Edit this transformation…").triggered.connect(
            lambda _c=False: self.window_.edit_custom_transformation(slug))
        menu.addAction("Delete this transformation…").triggered.connect(
            lambda _c=False: self.window_.delete_custom_transformation(slug))
        menu.addSeparator()
        pinned = tile.key in self.favourites
        menu.addAction("Remove from favourites" if pinned else "Add to favourites").triggered.connect(
            lambda _c=False: self.toggle_favourite(tile.key))
        menu.exec(self.grid.viewport().mapToGlobal(point))

    def _start_from(self, tile: Tile) -> None:
        """Open the Transformation Builder with this built-in calculation already placed as a block."""
        self.window_.show_pipeline_builder()
        editor = self.window_._pipeline_editor
        key = (tile.extra or {}).get("name") or (tile.extra or {}).get("function_name") or ""
        try:
            if editor is not None and any(e.get("key") == key and e.get("kind") == "module" for e in editor.entries):
                editor.add_block("module", key)
                editor.refresh()
        except Exception:
            pass  # the empty builder is still a fine starting point

    def tile_chosen(self, tile: Tile) -> None:
        """Swap this panel for the *Apply* form of ``tile`` (its *← Gallery* button comes back here)."""
        if (tile.extra or {}).get("kind") == "new":
            self.window_.show_pipeline_builder()
            return
        dialog = ApplyDialog(self.window_, tile, back=self, on_applied=lambda: self.record_use(tile.key))
        self._apply_dialog = dialog
        if hasattr(self.window_, "show_side_panel"):
            self.window_.show_side_panel(dialog, keep=self)
