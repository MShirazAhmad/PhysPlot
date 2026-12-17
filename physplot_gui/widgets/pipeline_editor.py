"""*Transform > Pipeline Builder...*: a block diagram of the whole workflow, drawn like a Simulink model.

Left, a **library browser** (categories, then big block pictures; search on top). Right, the
**diagram**: double-click a block in the library to put it on the canvas, then drag from the dot on
the right of a block to a dot on the left of another to wire them. Blocks:

* **Sources**: a column of the data, a fixed number (``num = 4``), and *Import data* (a file);
* **Math**: every transformation module (built in, plugin, several-column) and every
  transformation you saved;
* **Outputs**: *Plot* (optional) and *Export data*. A pipeline may have neither.

The wires show the first value passing through. *Run pipeline* imports, calculates, plots and
exports in that order. *Save as my transformation...* turns the diagram into one new block that
appears in the library (and in the other screens) and can be used inside later diagrams, so the
library grows with your work. The model is :mod:`physplot.core.pipeline`.
"""

from __future__ import annotations

from pathlib import Path

from physplot.core import pipeline as pl
from physplot.core.pipeline import VALUE_PARAMS, Pipeline, find_spec, module_specs
from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.transform_chooser import FRIENDLY, category_of, numeric_columns

LIB_ORDER = ["Sources", "Basic", "Logs and powers", "Trigonometry", "Calculate", "Calculus", "Coordinates",
             "Plugins", "My transformations", "Outputs"]
PLOT_TYPES = [("scatter_line", "Points joined by a line"), ("line", "A line"), ("scatter", "Dots only")]
#: Short faces and the symbols on the input pins, as on a Simulink block.
FACES = {"identity": "copy", "normalize_max": "÷max", "multiply": "×k", "divide": "÷k", "add": "+k",
         "subtract": "−k", "baseline_subtract": "−first", "log": "ln", "log10": "log₁₀", "sum_columns": "+",
         "difference_columns": "−", "product_columns": "×", "ratio_columns": "÷", "power_columns": "uᵛ",
         "derivative": "d/dx", "integral": "∫", "polar_to_xy": "r,θ→x,y", "xy_to_polar": "x,y→r,θ"}
PINS = {"derivative": ("y", "x"), "integral": ("y", "x"), "polar_to_xy": ("r", "θ"), "xy_to_polar": ("x", "y")}
LAVENDER, WHITE, INK = "#e8e6ff", "#ffffff", "#1a1a1a"


def pin_names(name: str, count: int) -> tuple:
    return PINS.get(name) or ("u", "v", "w", "z")[:count]


def face_of(spec, params: dict | None = None) -> str:
    """What is written on a block: its function of the pins, e.g. ``u ÷ v`` or ``ln(u)`` (short name if long)."""
    from physplot.core.formulas import render

    if not spec.name.startswith(pl.CUSTOM_PREFIX):
        pins = pin_names(spec.name, len(spec.inputs))
        text = render(spec.name, [(p, True) for p in pins], params or {}, spec.label, 0, False, spec.outputs)[0]
        if len(spec.outputs) == 1 and len(text) <= 10 and "?" not in text:
            return text
    return (FACES.get(spec.name) or spec.label).replace("^2", "²").replace("^3", "³")[:9]


def nice_label(spec) -> str:
    return FRIENDLY.get(spec.name, FRIENDLY.get(spec.label, spec.label))


def library_category(spec) -> str:
    return category_of(spec.name, spec.label) if spec.category == "Basic" and not spec.multi else spec.category


def block_icon(face: str, fill: str = WHITE, width: int = 64, height: int = 48) -> QtGui.QIcon:
    """A library picture: a block with its face, drawn like the Simulink Library Browser."""
    pixmap = QtGui.QPixmap(width * 2, height * 2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.setPen(QtGui.QPen(QtGui.QColor(INK), 3))
    painter.setBrush(QtGui.QColor(fill))
    painter.drawRect(14, 8, width * 2 - 28, height * 2 - 16)
    font = painter.font()
    font.setPointSize(22 if len(face) <= 5 else 15)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), int(QtCore.Qt.AlignmentFlag.AlignCenter), face)
    painter.end()
    return QtGui.QIcon(pixmap)


class PortItem(QtWidgets.QGraphicsEllipseItem):
    def __init__(self, node, index: int, is_output: bool):
        super().__init__(-4, -4, 8, 8, node)
        self.node, self.index, self.is_output = node, index, is_output
        self.setBrush(QtGui.QColor(INK))
        self.setPen(QtGui.QPen(QtGui.QColor(INK), 1))
        self.setCursor(QtCore.Qt.CursorShape.CrossCursor)

    def center(self) -> QtCore.QPointF:
        return self.scenePos()


class NodeItem(QtWidgets.QGraphicsRectItem):
    """One block. Kinds: column, constant (a number), module, import, export, plot."""

    def __init__(self, editor, node_id: int):
        self.editor, self.node_id = editor, node_id
        node = editor.pipeline.nodes[node_id]
        kind = node["kind"]
        inputs, outputs = editor.pipeline.inputs_of(node_id), editor.pipeline.outputs_of(node_id)
        rows = max(len(inputs), len(outputs), 1)
        width = 112 if kind in ("import", "export") else (84 if kind == "module" else 64)
        super().__init__(0, 0, width, max(56, 32 * rows + 16))
        fill = LAVENDER if (kind == "module" and node["name"].startswith(pl.CUSTOM_PREFIX)) else WHITE
        self.setBrush(QtGui.QColor(fill))
        self.setPen(QtGui.QPen(QtGui.QColor(INK), 1.6))
        self.setFlags(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setPos(*node["pos"])
        self.setZValue(2)  # blocks (and their dots) above the wires so a wired dot can still be grabbed
        self.face = QtWidgets.QGraphicsSimpleTextItem("", self)
        font = self.face.font()
        font.setBold(True)
        font.setPointSize(13)
        self.face.setFont(font)
        self.face.setBrush(QtGui.QColor(INK))
        self.caption = QtWidgets.QGraphicsSimpleTextItem("", self)
        self.caption.setBrush(QtGui.QColor(INK))
        self.in_ports = [PortItem(self, i, False) for i in range(len(inputs))]
        self.out_ports = [PortItem(self, i, True) for i in range(len(outputs))]
        height = self.rect().height()
        for i, port in enumerate(self.in_ports):
            port.setPos(0, height * (i + 1) / (len(inputs) + 1))
        for i, port in enumerate(self.out_ports):
            port.setPos(width, height * (i + 1) / (len(outputs) + 1))
        # inputs: pick a column right on the block (or wire another block in); outputs: name the new column
        # (or wire the output into the next block)
        self.in_boxes: list[QtWidgets.QComboBox] = []
        self.out_edits: list[QtWidgets.QLineEdit] = []
        self._proxies: list[QtWidgets.QGraphicsProxyWidget] = []
        if kind in ("module", "plot"):
            for i, port in enumerate(self.in_ports):
                box = QtWidgets.QComboBox()
                box.setFixedWidth(96)
                box.setToolTip(f"Pick the column for “{inputs[i]}”, or wire a block into the dot")
                box.currentIndexChanged.connect(lambda _i, p=i, b=box: self._column_picked(p, b))
                proxy = QtWidgets.QGraphicsProxyWidget(self)
                proxy.setWidget(box)
                proxy.setPos(-106, port.pos().y() - 12)
                self.in_boxes.append(box)
                self._proxies.append(proxy)
        if kind == "module":
            for i, port in enumerate(self.out_ports):
                edit = QtWidgets.QLineEdit()
                edit.setFixedWidth(116)
                edit.setToolTip("Name of the new column this output makes (leave empty for an automatic name). "
                                "Wire the output into another block to use it there instead.")
                edit.textEdited.connect(lambda text, p=i: self._output_named(p, text))
                proxy = QtWidgets.QGraphicsProxyWidget(self)
                proxy.setWidget(edit)
                proxy.setPos(width + 12, port.pos().y() - 12)
                self.out_edits.append(edit)
                self._proxies.append(proxy)
        self.pin_labels = []
        pins = pin_names(node.get("name", ""), len(inputs)) if node["kind"] == "module" else ("x", "y")
        for i, port in enumerate(self.in_ports):
            label = QtWidgets.QGraphicsSimpleTextItem(pins[i] if i < len(pins) else inputs[i][:1], self)
            label.setBrush(QtGui.QColor(INK))
            label.setToolTip(inputs[i])
            label.setPos(5, port.pos().y() - 9)
            self.pin_labels.append(label)
        self.refresh_text()

    def _column_picked(self, port: int, box: QtWidgets.QComboBox) -> None:
        data = box.currentData()
        if data == "__wired__":
            return
        self.editor.pipeline.set_input_column(self.node_id, port, data or None)
        self.editor.after_input_change()

    def _output_named(self, port: int, text: str) -> None:
        self.editor.pipeline.nodes[self.node_id]["outputs"][port] = text.strip() or None
        self.editor.refresh(keep_boxes=True)

    def sync_io(self) -> None:
        """Bring the drop-downs and name boxes in line with the pipeline (wired inputs and outputs are greyed)."""
        pipeline, node = self.editor.pipeline, self.editor.pipeline.nodes[self.node_id]
        columns = self.editor.columns()
        for port, box in enumerate(self.in_boxes):
            source = pipeline.source_of(self.node_id, port)
            picked = pipeline.input_column(self.node_id, port)
            box.blockSignals(True)
            box.clear()
            box.addItem("choose a column…", "")
            for column in columns:
                box.addItem(column, column)
            if source is not None and picked is None:
                box.addItem("← from a block", "__wired__")
                box.setCurrentIndex(box.count() - 1)
                box.setEnabled(False)
            else:
                box.setEnabled(True)
                if picked and picked not in columns:
                    box.addItem(picked, picked)
                box.setCurrentIndex(max(0, box.findData(picked or "")))
            box.blockSignals(False)
        names = pipeline.output_names(self.editor.window_.state.dataframe.columns) if self.out_edits else {}
        used = {(e[0], e[1]) for e in pipeline.edges if pipeline.nodes[e[2]]["kind"] in ("module", "plot")}
        for port, edit in enumerate(self.out_edits):
            wired = (self.node_id, port) in used
            edit.setEnabled(not wired)
            if not edit.hasFocus():
                edit.setText(node["outputs"][port] or "")
            edit.setPlaceholderText("→ next block" if wired else (names.get((self.node_id, port), "")[:18] or "new column"))

    def refresh_text(self) -> None:
        node = self.editor.pipeline.nodes[self.node_id]
        kind = node["kind"]
        if kind == "column":
            face, caption, tip = node["column"][:6], node["column"], "A column of the data"
        elif kind == "constant":
            face, caption, tip = f"{node['value']:g}", node["label"], "A fixed number"
        elif kind == "import":
            face, caption, tip = "Import", Path(node["path"]).name or "(choose a file)", node["path"] or "Data file"
        elif kind == "export":
            face, caption, tip = "Export", Path(node["path"]).name or "(choose a file)", node["path"] or "Save to"
        elif kind == "plot":
            face, caption, tip = "Plot", dict(PLOT_TYPES).get(node["plot_type"], node["plot_type"]), "Draws X against Y"
        else:
            spec = find_spec(node["name"])
            face, caption, tip = face_of(spec, self.editor.pipeline._params(node)), nice_label(spec), spec.help or spec.label
            if node.get("value") is not None:
                caption += f" ({VALUE_PARAMS[node['name']][0]} = {node['value']:g})"
        self.face.setText(face)
        box = self.rect()
        self.face.setPos((box.width() - self.face.boundingRect().width()) / 2 + (6 if self.in_ports else 0),
                         (box.height() - self.face.boundingRect().height()) / 2)
        self.caption.setText(caption)
        self.caption.setScale(0.9)
        self.caption.setPos((box.width() - self.caption.boundingRect().width() * 0.9) / 2, box.height() + 2)
        self.setToolTip(tip)

    def itemChange(self, change, value):  # noqa: N802 (Qt name)
        if change == QtWidgets.QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self.editor.pipeline.nodes[self.node_id]["pos"] = [self.pos().x(), self.pos().y()]
            self.editor.update_wires()
        return super().itemChange(change, value)


class WireItem(QtWidgets.QGraphicsPathItem):
    """A black wire with right-angle bends and an arrow into its target, labelled with the first value."""

    def __init__(self, edge, source: PortItem, target: PortItem | None):
        super().__init__()
        self.edge, self.source, self.target = edge, source, target
        self.setZValue(1)
        self.setPen(QtGui.QPen(QtGui.QColor(INK), 1.8))
        self.setFlag(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.arrow = QtWidgets.QGraphicsPolygonItem(self)
        self.arrow.setBrush(QtGui.QColor(INK))
        self.arrow.setPen(QtGui.QPen(QtCore.Qt.PenStyle.NoPen))
        self.label = QtWidgets.QGraphicsSimpleTextItem("", self)
        self.label.setBrush(QtGui.QColor("#555555"))
        self.label.setScale(0.8)
        if target is not None:  # a wire still being dragged has no end yet
            self.update_path()

    def update_path(self, end: QtCore.QPointF | None = None) -> None:
        a = self.source.center()
        b = end if end is not None else self.target.center()
        middle = a.x() + max(14.0, (b.x() - a.x()) / 2) if b.x() > a.x() else a.x() + 16
        path = QtGui.QPainterPath(a)
        if b.x() > a.x():
            path.lineTo(middle, a.y())
            path.lineTo(middle, b.y())
        else:  # going backwards: step out, down to the target's row, then back in
            path.lineTo(a.x() + 16, a.y())
            path.lineTo(a.x() + 16, (a.y() + b.y()) / 2)
            path.lineTo(b.x() - 16, (a.y() + b.y()) / 2)
            path.lineTo(b.x() - 16, b.y())
        path.lineTo(b)
        self.setPath(path)
        self.arrow.setPolygon(QtGui.QPolygonF([b, QtCore.QPointF(b.x() - 8, b.y() - 4), QtCore.QPointF(b.x() - 8, b.y() + 4)]))
        self.label.setPos(a.x() + 4, a.y() - 16)


class PipelineScene(QtWidgets.QGraphicsScene):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.drag: WireItem | None = None
        self.setBackgroundBrush(QtGui.QColor("#ffffff"))

    def mousePressEvent(self, event):  # noqa: N802
        item = self.itemAt(event.scenePos(), QtGui.QTransform())
        if isinstance(item, PortItem) and item.is_output and event.button() == QtCore.Qt.MouseButton.LeftButton:
            self.drag = WireItem((0, 0, 0, 0), item, None)
            self.addItem(self.drag)
            self.drag.update_path(event.scenePos())
            event.accept()
            return
        if isinstance(item, PortItem) and not item.is_output:
            self.editor.unplug(item)  # pick up the wire already on this input
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):  # noqa: N802
        if self.drag is not None:
            self.drag.update_path(event.scenePos())
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if self.drag is not None:
            wire, self.drag = self.drag, None
            self.removeItem(wire)
            target = next((i for i in self.items(event.scenePos()) if isinstance(i, PortItem) and not i.is_output), None)
            if target is not None:
                self.editor.wire(wire.source, target)
            return
        super().mouseReleaseEvent(event)


class PipelineEditor(QtWidgets.QDialog):
    """Library browser and diagram. ``window`` is the main window, which runs the finished pipeline."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window_ = window
        self.pipeline = Pipeline()
        self.node_items: dict[int, NodeItem] = {}
        self.wires: list[WireItem] = []
        self.setWindowTitle("Pipeline Builder")
        self.resize(1280, 720)
        outer = QtWidgets.QHBoxLayout(self)
        # library -----------------------------------------------------------------------------
        left = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel("Library")
        title.setStyleSheet("font-weight:600;font-size:14px;")
        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Search the library")
        self.search.setClearButtonEnabled(True)
        self.categories = QtWidgets.QListWidget()
        self.categories.setMaximumHeight(210)
        self.grid = QtWidgets.QListWidget()
        self.grid.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.grid.setIconSize(QtCore.QSize(64, 48))
        self.grid.setGridSize(QtCore.QSize(96, 86))
        self.grid.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.grid.setMovement(QtWidgets.QListView.Movement.Static)
        self.grid.setWordWrap(True)
        self.grid.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        left.addWidget(title)
        left.addWidget(self.search)
        left.addWidget(self.categories)
        left.addWidget(QtWidgets.QLabel("Double-click a block to add it:"))
        left.addWidget(self.grid, 1)
        self.props = QtWidgets.QGroupBox("Selected block")
        self.props_form = QtWidgets.QFormLayout(self.props)
        left.addWidget(self.props)
        holder = QtWidgets.QWidget()
        holder.setLayout(left)
        holder.setFixedWidth(330)
        outer.addWidget(holder)
        # diagram -----------------------------------------------------------------------------
        right = QtWidgets.QVBoxLayout()
        self.scene = PipelineScene(self)
        self.view = QtWidgets.QGraphicsView(self.scene)
        self.view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QtWidgets.QGraphicsView.DragMode.RubberBandDrag)
        right.addWidget(self.view, 1)
        self.message = QtWidgets.QLabel("Drag from the dot on the right of a block to a dot on the left of another.")
        self.message.setWordWrap(True)
        right.addWidget(self.message)
        formula_row = QtWidgets.QHBoxLayout()
        self.formula_box = QtWidgets.QPlainTextEdit()
        self.formula_box.setReadOnly(True)
        self.formula_box.setMaximumHeight(62)
        self.formula_box.setStyleSheet("font-size:15px;")
        formula_row.addWidget(self.formula_box, 1)
        copy_buttons = QtWidgets.QVBoxLayout()
        for text, latex in (("Copy formula", False), ("Copy as LaTeX", True)):
            button = QtWidgets.QPushButton(text)
            button.clicked.connect(lambda _c=False, latex=latex: self.copy_formula(latex))
            copy_buttons.addWidget(button)
        formula_row.addLayout(copy_buttons)
        right.addLayout(formula_row)
        self.keep = QtWidgets.QCheckBox("Keep the in-between columns")
        self.keep.setChecked(True)
        self.keep.setToolTip("Untick to keep only the final results; numbers and columns that only feed another block are removed.")
        right.addWidget(self.keep)
        row = QtWidgets.QHBoxLayout()
        for text, slot in (("Tidy up", self.tidy), ("Save...", self.save_dialog), ("Open...", self.open_dialog),
                           ("Clear", self.clear)):
            button = QtWidgets.QPushButton(text)
            button.clicked.connect(slot)
            row.addWidget(button)
        self.save_block = QtWidgets.QPushButton("Save as my transformation...")
        self.save_block.setToolTip("Turn this diagram into one new block in the library.")
        self.save_block.clicked.connect(self.save_transformation_dialog)
        row.addWidget(self.save_block)
        row.addStretch(1)
        self.run_button = QtWidgets.QPushButton("Run pipeline")
        self.run_button.setDefault(True)
        self.run_button.clicked.connect(self.run)
        row.addWidget(self.run_button)
        close = QtWidgets.QPushButton("Close")
        close.clicked.connect(self.close)
        row.addWidget(close)
        right.addLayout(row)
        outer.addLayout(right, 1)
        self.categories.currentTextChanged.connect(self._category_changed)
        self.grid.itemDoubleClicked.connect(self._block_chosen)
        self.grid.customContextMenuRequested.connect(self._library_menu)
        self.search.textChanged.connect(self._search_changed)
        self.scene.selectionChanged.connect(self.show_properties)
        self.fill_library()

    # library ---------------------------------------------------------------------------------

    def library_entries(self) -> list[dict]:
        """Every block the library offers: ``{category, kind, key, label, tip, face, fill}``."""
        entries = []
        frame = self.window_.state.dataframe
        for column in numeric_columns(frame):
            entries.append({"category": "Sources", "kind": "column", "key": column, "label": column,
                            "tip": "A column of the data", "face": column[:6], "fill": WHITE})
        entries.append({"category": "Sources", "kind": "constant", "key": "", "label": "Number",
                        "tip": "A fixed number, for example the 3 in u³", "face": "1", "fill": WHITE})
        entries.append({"category": "Sources", "kind": "import", "key": "", "label": "Import data",
                        "tip": "Read the data from a file when the pipeline runs", "face": "Import", "fill": WHITE})
        for spec in module_specs():
            entries.append({"category": library_category(spec), "kind": "module", "key": spec.name,
                            "label": nice_label(spec), "tip": spec.help or spec.label, "face": face_of(spec),
                            "fill": LAVENDER if spec.name.startswith(pl.CUSTOM_PREFIX) else WHITE})
        entries.append({"category": "Outputs", "kind": "plot", "key": "", "label": "Plot (optional)",
                        "tip": "Draw one column against another", "face": "Plot", "fill": WHITE})
        entries.append({"category": "Outputs", "kind": "export", "key": "", "label": "Export data",
                        "tip": "Save the table to a file", "face": "Export", "fill": WHITE})
        return entries

    def fill_library(self) -> None:
        self.entries = self.library_entries()
        present = {e["category"] for e in self.entries}
        names = [c for c in LIB_ORDER if c in present] + sorted(present - set(LIB_ORDER))
        current = self.categories.currentItem().text() if self.categories.currentItem() else None
        self.categories.blockSignals(True)
        self.categories.clear()
        self.categories.addItems(names)
        self.categories.blockSignals(False)
        row = names.index(current) if current in names else 0
        self.categories.setCurrentRow(row)
        self._category_changed(names[row])

    def _show(self, entries: list[dict]) -> None:
        self.grid.clear()
        for entry in entries:
            item = QtWidgets.QListWidgetItem(block_icon(entry["face"], entry["fill"]), entry["label"])
            item.setData(QtCore.Qt.ItemDataRole.UserRole, entry)
            item.setToolTip(entry["tip"])
            item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter | QtCore.Qt.AlignmentFlag.AlignTop)
            self.grid.addItem(item)

    def _category_changed(self, name: str) -> None:
        if name and not self.search.text().strip():
            self._show([e for e in self.entries if e["category"] == name])

    def _search_changed(self, text: str) -> None:
        words = text.lower().split()
        if words:
            self._show([e for e in self.entries if all(w in f"{e['label']} {e['tip']} {e['category']}".lower()
                                                        for w in words)])
        elif self.categories.currentItem() is not None:
            self._category_changed(self.categories.currentItem().text())

    def _block_chosen(self, item) -> None:
        entry = item.data(QtCore.Qt.ItemDataRole.UserRole)
        if entry:
            self.add_block(entry["kind"], entry["key"])

    def _library_menu(self, point) -> None:
        item = self.grid.itemAt(point)
        entry = item.data(QtCore.Qt.ItemDataRole.UserRole) if item is not None else None
        if not entry or not str(entry["key"]).startswith(pl.CUSTOM_PREFIX):
            return
        menu = QtWidgets.QMenu(self)
        action = menu.addAction(f"Delete “{entry['label']}” from my transformations")
        action.triggered.connect(lambda _c=False: self.delete_transformation(entry["key"]))
        menu.exec(self.grid.viewport().mapToGlobal(point))

    # blocks and wires ----------------------------------------------------------------------

    def add_block(self, kind: str, key: str = "") -> int:
        pipeline = self.pipeline
        if kind == "column":
            node_id = pipeline.add_column(key)
        elif kind == "constant":
            node_id = pipeline.add_constant(1.0, self._free_label())
        elif kind == "module":
            node_id = pipeline.add_module(key)
        elif kind == "import":
            node_id = pipeline.add_import()
        elif kind == "export":
            node_id = pipeline.add_export()
        else:
            node_id = pipeline.add_plot()
        self._add_item(node_id)
        self.tidy()
        return node_id

    add_node = add_block  # name used by earlier callers

    def _free_label(self) -> str:
        used = {n["label"] for n in self.pipeline.nodes.values() if n["kind"] == "constant"}
        for name in ("n", "k", "m", "p", "q"):
            if name not in used:
                return name
        return f"n{len(used) + 1}"

    def columns(self) -> list[str]:
        return numeric_columns(self.window_.state.dataframe)

    def after_input_change(self) -> None:
        self.rebuild_wires()
        self.tidy()

    def _add_item(self, node_id: int) -> None:
        if self.pipeline.nodes[node_id].get("hidden"):
            return  # a picked column is drawn on the block that uses it, not as a block of its own
        item = NodeItem(self, node_id)
        self.scene.addItem(item)
        self.node_items[node_id] = item

    def tidy(self) -> None:
        """Lay the blocks out left to right: sources, then each calculation after the blocks it reads."""
        pipeline = self.pipeline
        depth: dict[int, int] = {}
        try:
            for node_id in pipeline.order():
                sources = [e[0] for e in pipeline.edges if e[2] == node_id and not pipeline.nodes[e[0]].get("hidden")]
                depth[node_id] = 1 + max((depth[s] for s in sources), default=-1) if sources else 0
        except ValueError:
            return
        last = max(depth.values(), default=0)
        for node_id, node in pipeline.nodes.items():
            if node["kind"] in ("export", "plot"):
                depth[node_id] = last + 1 if depth.get(node_id, 0) <= last else depth[node_id]
        columns: dict[int, int] = {}
        for node_id in sorted((n for n in pipeline.nodes if not pipeline.nodes[n].get("hidden")),
                              key=lambda n: (depth.get(n, 0), n)):
            slot = columns.get(depth.get(node_id, 0), 0)
            columns[depth.get(node_id, 0)] = slot + 1
            node = pipeline.nodes[node_id]
            node["pos"] = [140 + 340 * depth.get(node_id, 0), 30 + 110 * slot]
            if node_id in self.node_items:
                self.node_items[node_id].setPos(*node["pos"])
        self.update_wires()
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-30, -30, 60, 60))
        self.refresh()

    def wire(self, source: PortItem, target: PortItem) -> bool:
        try:
            self.pipeline.connect(source.node.node_id, source.index, target.node.node_id, target.index)
        except ValueError as exc:
            self.message.setText(str(exc))
            return False
        self.rebuild_wires()
        self.refresh()
        return True

    def unplug(self, port: PortItem) -> None:
        self.pipeline.disconnect(port.node.node_id, port.index)
        self.rebuild_wires()
        self.refresh()

    def rebuild_wires(self) -> None:
        for wire in self.wires:
            self.scene.removeItem(wire)
        self.wires = []
        for edge in self.pipeline.edges:
            if edge[0] not in self.node_items or edge[2] not in self.node_items:
                continue  # from a picked column: shown in the drop-down, not as a wire
            source = self.node_items[edge[0]].out_ports[edge[1]]
            target = self.node_items[edge[2]].in_ports[edge[3]]
            wire = WireItem(edge, source, target)
            self.scene.addItem(wire)
            self.wires.append(wire)

    def update_wires(self) -> None:
        for wire in self.wires:
            wire.update_path()

    def remove_selected(self) -> None:
        for item in self.scene.selectedItems():
            if isinstance(item, NodeItem):
                self.pipeline.remove(item.node_id)
                self.scene.removeItem(item)
                self.node_items.pop(item.node_id, None)
            elif isinstance(item, WireItem):
                self.pipeline.disconnect(item.edge[2], item.edge[3])
        self.rebuild_wires()
        self.refresh()

    def keyPressEvent(self, event):  # noqa: N802
        if event.key() in (QtCore.Qt.Key.Key_Delete, QtCore.Qt.Key.Key_Backspace) \
                and not isinstance(self.focusWidget(), (QtWidgets.QLineEdit, QtWidgets.QDoubleSpinBox)):
            self.remove_selected()
            return
        super().keyPressEvent(event)

    def clear(self) -> None:
        self.pipeline = Pipeline()
        self.scene.clear()
        self.node_items, self.wires = {}, []
        self.scene.drag = None
        self.refresh()

    # live values and status ----------------------------------------------------------------

    def refresh(self, keep_boxes: bool = False) -> None:
        """Show the first value on every wire, the built function, and what is still missing."""
        for item in self.node_items.values():
            item.sync_io()
        frame = self.window_.state.dataframe
        values, error = self.pipeline.preview(frame) if frame is not None else ({}, "Load data first.")
        for wire in self.wires:
            array = values.get((wire.edge[0], wire.edge[1]))
            wire.label.setText(f"{array[0]:.6g}" if array is not None and len(array) else "")
            wire.update_path()
        problems = self.pipeline.problems()
        for node_id, item in self.node_items.items():
            node = self.pipeline.nodes[node_id]
            if node["kind"] == "module":
                item.setToolTip(f"{self.pipeline.formula(node_id, 0)[0]}")
        if problems:
            text = " ".join(problems)
        elif error:
            text = error
        else:
            text = "Ready: press Run pipeline."
        self.message.setText(text)
        self.formula_box.setPlainText("\n".join(self.formula_lines()) if not problems else "")
        self.message.setStyleSheet("color:#b42318;" if (error or problems) else "")
        self.run_button.setEnabled(not problems and not error)
        self.save_block.setEnabled(not problems and not error and bool(self.pipeline.results()))

    def formula_lines(self, latex: bool = False) -> list[str]:
        try:
            return self.pipeline.formulas_text(latex)
        except Exception:
            return []

    def copy_formula(self, latex: bool = False) -> None:
        QtWidgets.QApplication.clipboard().setText("\n".join(self.formula_lines(latex)))

    def show_properties(self) -> None:
        while self.props_form.rowCount():
            self.props_form.removeRow(0)
        selected = [i for i in self.scene.selectedItems() if isinstance(i, NodeItem)]
        if len(selected) != 1:
            return
        item = selected[0]
        node = self.pipeline.nodes[item.node_id]

        def changed(key, value):
            node[key] = value
            item.refresh_text()
            self.refresh()

        kind = node["kind"]
        if kind == "constant":
            value = QtWidgets.QDoubleSpinBox()
            value.setRange(-1e12, 1e12)
            value.setDecimals(6)
            value.setValue(node["value"])
            value.valueChanged.connect(lambda v: changed("value", v))
            name = QtWidgets.QLineEdit(node["label"])
            name.textChanged.connect(lambda t: changed("label", t.strip() or "n"))
            self.props_form.addRow("Number:", value)
            self.props_form.addRow("Name:", name)
        elif kind in ("import", "export"):
            path = QtWidgets.QLineEdit(node["path"])
            path.setPlaceholderText("/path/to/file.csv")
            path.textChanged.connect(lambda t: changed("path", t.strip()))
            browse = QtWidgets.QPushButton("Choose file...")

            def choose():
                getter = QtWidgets.QFileDialog.getOpenFileName if kind == "import" else QtWidgets.QFileDialog.getSaveFileName
                chosen, _ = getter(self, "Choose the file")
                if chosen:
                    path.setText(chosen)

            browse.clicked.connect(choose)
            self.props_form.addRow("File:", path)
            self.props_form.addRow("", browse)
        elif kind == "plot":
            combo = QtWidgets.QComboBox()
            for key, label in PLOT_TYPES:
                combo.addItem(label, key)
            combo.setCurrentIndex(max(0, combo.findData(node["plot_type"])))
            combo.currentIndexChanged.connect(lambda _i: changed("plot_type", combo.currentData()))
            self.props_form.addRow("Kind of plot:", combo)
        elif kind == "module":
            spec = find_spec(node["name"])
            if node["name"] in VALUE_PARAMS:
                box = QtWidgets.QDoubleSpinBox()
                box.setRange(-1e12, 1e12)
                box.setDecimals(6)
                box.setValue(node["value"])
                box.valueChanged.connect(lambda v: changed("value", v))
                self.props_form.addRow("Value:", box)
            names = self.pipeline.output_names(self.window_.state.dataframe.columns)
            for port, label in enumerate(spec.outputs):
                edit = QtWidgets.QLineEdit(node["outputs"][port] or "")
                edit.setPlaceholderText(names.get((item.node_id, port), ""))
                edit.textChanged.connect(lambda text, n=node, p=port: n["outputs"].__setitem__(p, text.strip() or None))
                self.props_form.addRow(f"New column ({label}):" if len(spec.outputs) > 1 else "New column name:", edit)

    # run, save, open --------------------------------------------------------------------------

    def run(self) -> None:
        added = self.window_.apply_pipeline(self.pipeline, keep_intermediate=self.keep.isChecked())
        if added is not None:
            self.message.setText(f"Done. New columns: {', '.join(added) if added else 'none'}")
            self.fill_library()

    def save_transformation(self, name: str, help: str = "") -> str:
        """Save the diagram as the block ``name``; it appears in the library at once."""
        module = pl.save_custom(self.pipeline, name, help)
        self.fill_library()
        return module

    def save_transformation_dialog(self) -> None:
        name, ok = QtWidgets.QInputDialog.getText(self, "Save as my transformation",
                                                  "What should this transformation be called?")
        if ok and name.strip():
            try:
                self.save_transformation(name)
            except ValueError as exc:
                self.message.setText(str(exc))
                return
            self.message.setText(f"Saved. “{name.strip()}” is now in the library under My transformations.")

    def delete_transformation(self, module: str) -> None:
        pl.delete_custom(module[len(pl.CUSTOM_PREFIX):])
        self.fill_library()

    def load(self, pipeline: Pipeline) -> None:
        self.clear()
        self.pipeline = pipeline
        for node_id in pipeline.nodes:
            self._add_item(node_id)
        self.rebuild_wires()
        self.tidy()

    def save_to(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(self.pipeline.to_json())

    def open_from(self, path: str) -> None:
        with open(path, encoding="utf-8") as handle:
            self.load(Pipeline.from_json(handle.read()))

    def save_dialog(self) -> None:
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save pipeline", "pipeline.json", "Pipeline (*.json)")
        if path:
            self.save_to(path)

    def open_dialog(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Open pipeline", "", "Pipeline (*.json)")
        if path:
            try:
                self.open_from(path)
            except Exception as exc:
                self.message.setText(f"Could not open that file: {exc}")
