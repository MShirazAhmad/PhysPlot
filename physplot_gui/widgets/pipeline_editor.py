"""*Transform > Pipeline Builder...*: build a calculation (or a whole workflow) out of blocks.

Left, a **library** (search, categories, block cards). Right, the **canvas**: double-click a block in
the library to add it. Every block is a card you edit in place:

* **inputs**: pick a column from the drop-down on the card, or drag from another block's output dot
  to this block's input dot;
* **outputs**: type the name of the new column, or drag the output dot to the next block;
* a **Number** block holds a fixed value, **Import data** reads a file, **Plot** (optional) draws two
  columns, **Export data** saves the table.

Below the canvas the whole calculation is printed as one equation, with copy buttons. *Run* imports,
calculates, plots and exports in that order. *Save as my transformation* turns the diagram into one
new block in the library, usable inside later diagrams. The model is :mod:`physplot.core.pipeline`.
"""

from __future__ import annotations

from physplot.core import pipeline as pl
from physplot.core.pipeline import VALUE_PARAMS, Pipeline, find_spec, module_specs
from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.transform_chooser import FRIENDLY, category_of, numeric_columns

LIB_ORDER = ["Sources", "Basic", "Logs and powers", "Trigonometry", "Calculate", "Calculus", "Coordinates",
             "Plugins", "My transformations", "Outputs"]
PLOT_TYPES = [("scatter_line", "Points joined by a line"), ("line", "A line"), ("scatter", "Dots only")]
TITLES = {"sum_columns": "Add", "difference_columns": "Subtract", "product_columns": "Multiply",
          "ratio_columns": "Divide", "power_columns": "Power", "derivative": "Slope (dy/dx)",
          "integral": "Area under the curve", "polar_to_xy": "Polar to x, y", "xy_to_polar": "x, y to polar"}
FACES = {"identity": "copy", "normalize_max": "÷max", "multiply": "×k", "divide": "÷k", "add": "+k",
         "subtract": "−k", "baseline_subtract": "−first", "log": "ln", "log10": "log₁₀"}
PINS = {"derivative": ("y", "x"), "integral": ("y", "x"), "polar_to_xy": ("r", "θ"), "xy_to_polar": ("x", "y")}
VALUE_LABELS = {"multiply": "multiply by", "divide": "divide by", "add": "add", "subtract": "subtract"}
#: Card colours: a calm accent per kind of block.
ACCENTS = {"math": "#2563eb", "plugin": "#0d9488", "mine": "#7c3aed", "source": "#475569", "data": "#16a34a",
           "plot": "#ea580c"}
INK, MUTED, LINE, CANVAS = "#111827", "#6b7280", "#d9dee7", "#f4f6fa"
CARD_W, HEADER_H, ROW_H, PAD = 260, 34, 38, 10

BOX_CSS = ("QComboBox,QLineEdit,QDoubleSpinBox{background:white;border:1px solid #cfd6e2;border-radius:7px;"
           "padding:3px 8px;font-size:13px;color:#111827;min-height:22px;}"
           "QComboBox:disabled,QLineEdit:disabled{background:#eef1f6;color:#8a93a3;}"
           "QPushButton{background:#eef2ff;border:1px solid #c7d2fe;border-radius:7px;padding:3px 10px;color:#1d4ed8;}")


def pin_names(name: str, count: int) -> tuple:
    return PINS.get(name) or ("u", "v", "w", "z")[:count]


def face_of(spec, params: dict | None = None) -> str:
    """What is written on a block's header chip: its function of the pins, e.g. ``u ÷ v`` or ``ln(u)``."""
    from physplot.core.formulas import render

    if not spec.name.startswith(pl.CUSTOM_PREFIX):
        pins = pin_names(spec.name, len(spec.inputs))
        text = render(spec.name, [(p, True) for p in pins], params or {}, spec.label, 0, False, spec.outputs)[0]
        if len(spec.outputs) == 1 and len(text) <= 12 and "?" not in text:
            return text
    return (FACES.get(spec.name) or spec.label).replace("^2", "²").replace("^3", "³")[:9]


def nice_label(spec) -> str:
    return TITLES.get(spec.name) or FRIENDLY.get(spec.name, FRIENDLY.get(spec.label, spec.label))


def library_category(spec) -> str:
    return category_of(spec.name, spec.label) if spec.category == "Basic" and not spec.multi else spec.category


def accent_of(node: dict) -> str:
    kind = node["kind"]
    if kind == "module":
        if node["name"].startswith(pl.CUSTOM_PREFIX):
            return ACCENTS["mine"]
        return ACCENTS["plugin"] if find_spec(node["name"]).category == "Plugins" else ACCENTS["math"]
    return {"import": ACCENTS["data"], "export": ACCENTS["data"], "plot": ACCENTS["plot"]}.get(kind, ACCENTS["source"])


def block_icon(face: str, accent: str = ACCENTS["math"], width: int = 72, height: int = 52) -> QtGui.QIcon:
    """A library picture: a small card with a coloured header and the block's face."""
    scale = 2
    pixmap = QtGui.QPixmap(width * scale, height * scale)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    rect = QtCore.QRectF(6, 6, width * scale - 12, height * scale - 12)
    painter.setPen(QtGui.QPen(QtGui.QColor(LINE), 2))
    painter.setBrush(QtGui.QColor("white"))
    painter.drawRoundedRect(rect, 14, 14)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(accent))
    painter.drawRoundedRect(QtCore.QRectF(rect.left(), rect.top(), rect.width(), 22), 14, 14)
    painter.drawRect(QtCore.QRectF(rect.left(), rect.top() + 12, rect.width(), 10))
    painter.setPen(QtGui.QColor(INK))
    font = painter.font()
    font.setPointSize(19 if len(face) <= 5 else 13)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(QtCore.QRectF(rect.left(), rect.top() + 22, rect.width(), rect.height() - 22),
                     int(QtCore.Qt.AlignmentFlag.AlignCenter), face)
    painter.end()
    return QtGui.QIcon(pixmap)


class PortItem(QtWidgets.QGraphicsEllipseItem):
    def __init__(self, node, index: int, is_output: bool, accent: str):
        super().__init__(-7, -7, 14, 14, node)
        self.node, self.index, self.is_output = node, index, is_output
        self.setBrush(QtGui.QColor("white"))
        self.setPen(QtGui.QPen(QtGui.QColor(accent), 3))
        self.setZValue(3)
        self.setCursor(QtCore.Qt.CursorShape.CrossCursor)
        self.setAcceptHoverEvents(True)

    def hoverEnterEvent(self, event):  # noqa: N802
        self.setBrush(QtGui.QColor(self.pen().color()))

    def hoverLeaveEvent(self, event):  # noqa: N802
        self.setBrush(QtGui.QColor("white"))

    def center(self) -> QtCore.QPointF:
        return self.scenePos()


class NodeItem(QtWidgets.QGraphicsRectItem):
    """One block drawn as a card: coloured header (name + formula chip), rows with the pins and the editors."""

    def __init__(self, editor, node_id: int):
        self.editor, self.node_id = editor, node_id
        node = editor.pipeline.nodes[node_id]
        self.kind = kind = node["kind"]
        self.accent = accent_of(node)
        inputs, outputs = editor.pipeline.inputs_of(node_id), editor.pipeline.outputs_of(node_id)
        rows = max(len(inputs), len(outputs), 1)
        has_value = kind == "module" and node["name"] in VALUE_PARAMS
        extra = (1 if has_value else 0) + {"plot": 1, "constant": 1}.get(kind, 0)
        self.card_width = {"constant": 200, "column": 210, "import": 290, "export": 290}.get(kind, CARD_W)
        super().__init__(0, 0, self.card_width, HEADER_H + PAD + (rows + extra) * ROW_H + PAD)
        self.setBrush(QtGui.QColor("white"))
        self.setPen(QtGui.QPen(QtGui.QColor(LINE), 1.2))
        self.setFlags(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setPos(*node["pos"])
        self.setZValue(2)  # cards (and their dots) above the wires so a wired dot can still be grabbed
        self.title = QtWidgets.QGraphicsSimpleTextItem("", self)
        font = self.title.font()
        font.setBold(True)
        font.setPointSize(13)
        self.title.setFont(font)
        self.title.setBrush(QtGui.QColor("white"))
        self.title.setPos(14, 6)
        self.face = QtWidgets.QGraphicsSimpleTextItem("", self)  # the formula chip in the header
        chip_font = self.face.font()
        chip_font.setPointSize(13)
        self.face.setFont(chip_font)
        self.face.setBrush(QtGui.QColor("white"))
        self.in_ports = [PortItem(self, i, False, self.accent) for i in range(len(inputs))]
        self.out_ports = [PortItem(self, i, True, self.accent) for i in range(len(outputs))]
        for i, port in enumerate(self.in_ports):
            port.setPos(0, self.row_y(i))
        for i, port in enumerate(self.out_ports):
            port.setPos(self.card_width, self.row_y(i))
        self.in_boxes: list[QtWidgets.QComboBox] = []
        self.out_edits: list[QtWidgets.QLineEdit] = []
        self.pin_labels: list[QtWidgets.QGraphicsSimpleTextItem] = []
        self.value_box: QtWidgets.QDoubleSpinBox | None = None
        self.column_box: QtWidgets.QComboBox | None = None
        self._build_widgets(node, inputs, outputs, rows)
        self.refresh_text()

    # layout --------------------------------------------------------------------------------

    def row_y(self, row: int) -> float:
        return HEADER_H + PAD + row * ROW_H + ROW_H / 2

    def _place(self, widget: QtWidgets.QWidget, x: float, y: float, width: int) -> None:
        widget.setFixedWidth(width)
        widget.setStyleSheet(BOX_CSS)
        proxy = QtWidgets.QGraphicsProxyWidget(self)
        proxy.setWidget(widget)
        proxy.setPos(x, y - widget.sizeHint().height() / 2)

    def _label(self, text: str, row: int) -> None:
        tag = QtWidgets.QGraphicsSimpleTextItem(text, self)
        tag.setBrush(QtGui.QColor(MUTED))
        tag.setPos(14, self.row_y(row) - 9)
        self.pin_labels.append(tag)

    def _build_widgets(self, node, inputs, outputs, rows: int) -> None:
        kind, width = self.kind, self.card_width
        if kind in ("module", "plot"):
            names = pin_names(node.get("name", ""), len(inputs)) if kind == "module" else ("X", "Y")
            for i in range(len(inputs)):
                self._label(names[i], i)
                box = QtWidgets.QComboBox()
                box.setToolTip(f"Pick the column for “{inputs[i]}”, or drag a block's output dot onto the dot on the left")
                box.currentIndexChanged.connect(lambda _i, p=i, b=box: self._column_picked(p, b))
                self._place(box, 32, self.row_y(i), 112)
                self.in_boxes.append(box)
        if kind == "module":
            for i in range(len(outputs)):
                edit = QtWidgets.QLineEdit()
                edit.setToolTip("Name of the new column this output makes (empty = automatic name). "
                                "Or drag the output dot onto the next block.")
                edit.textEdited.connect(lambda text, p=i: self._output_named(p, text))
                self._place(edit, width - 14 - 104, self.row_y(i), 104)
                self.out_edits.append(edit)
            if node["name"] in VALUE_PARAMS:
                self._label(VALUE_LABELS.get(node["name"], "value"), rows)
                self._spin(node, "value", rows, 116, 120)
        elif kind == "plot":
            combo = QtWidgets.QComboBox()
            for key, label in PLOT_TYPES:
                combo.addItem(label, key)
            combo.setCurrentIndex(max(0, combo.findData(node["plot_type"])))
            combo.currentIndexChanged.connect(lambda _i: self._set("plot_type", combo.currentData()))
            self._place(combo, 14, self.row_y(rows), width - 28)
        elif kind == "constant":
            self._spin(node, "value", 0, 14, 120)
            name = QtWidgets.QLineEdit(node["label"])
            name.setPlaceholderText("name")
            name.textEdited.connect(lambda t: self._set("label", t.strip() or "n"))
            self._place(name, 14, self.row_y(1), 120)
        elif kind == "column":
            self.column_box = QtWidgets.QComboBox()
            self.column_box.currentIndexChanged.connect(
                lambda _i: self._set("column", self.column_box.currentData() or node["column"]))
            self._place(self.column_box, 14, self.row_y(0), width - 28)
        elif kind in ("import", "export"):
            edit = QtWidgets.QLineEdit(node["path"])
            edit.setPlaceholderText("Choose a file…")
            edit.textEdited.connect(lambda text: self._set("path", text.strip()))
            self._place(edit, 14, self.row_y(0), width - 28 - 84)
            button = QtWidgets.QPushButton("Browse…")
            button.clicked.connect(lambda: self._browse(edit))
            self._place(button, width - 14 - 76, self.row_y(0), 76)

    def _spin(self, node, key: str, row: int, x: float, width: int) -> None:
        box = QtWidgets.QDoubleSpinBox()
        box.setRange(-1e12, 1e12)
        box.setDecimals(6)
        box.setValue(float(node.get(key) if node.get(key) is not None else 0.0))
        box.valueChanged.connect(lambda v: self._set(key, v))
        self.value_box = box
        self._place(box, x, self.row_y(row), width)

    def _browse(self, edit: QtWidgets.QLineEdit) -> None:
        getter = QtWidgets.QFileDialog.getOpenFileName if self.kind == "import" else QtWidgets.QFileDialog.getSaveFileName
        chosen, _ = getter(self.editor, "Choose the file")
        if chosen:
            edit.setText(chosen)
            self._set("path", chosen)

    def _set(self, key: str, value) -> None:
        self.editor.pipeline.nodes[self.node_id][key] = value
        self.refresh_text()
        self.editor.refresh(keep_boxes=True)

    # edits ---------------------------------------------------------------------------------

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
        if self.column_box is not None:
            self.column_box.blockSignals(True)
            self.column_box.clear()
            for column in columns:
                self.column_box.addItem(column, column)
            self.column_box.setCurrentIndex(max(0, self.column_box.findData(node["column"])))
            self.column_box.blockSignals(False)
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
            edit.setPlaceholderText("→ next block" if wired else (names.get((self.node_id, port), "")[:16] or "new column"))

    def refresh_text(self) -> None:
        node = self.editor.pipeline.nodes[self.node_id]
        kind = node["kind"]
        chip = ""
        if kind == "module":
            spec = find_spec(node["name"])
            title = nice_label(spec)
            chip = face_of(spec, self.editor.pipeline._params(node))
            tip = spec.help or spec.label
        else:
            title = {"column": "Column", "constant": "Number", "import": "Import data", "export": "Export data",
                     "plot": "Plot"}[kind]
            tip = {"column": "A column of the data", "constant": "A fixed number"}.get(kind, "")
        self.title.setText(title)
        self.face.setText(chip)
        self.face.setPos(self.rect().width() - 14 - self.face.boundingRect().width(), 6)
        self.setToolTip(tip)

    # painting ------------------------------------------------------------------------------

    def boundingRect(self) -> QtCore.QRectF:  # noqa: N802
        return self.rect().adjusted(-8, -6, 10, 14)  # room for the soft shadow

    def shape(self) -> QtGui.QPainterPath:
        path = QtGui.QPainterPath()
        path.addRoundedRect(self.rect(), 14, 14)
        return path

    def paint(self, painter, option, widget=None):  # noqa: N802
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        for grow, alpha in ((7, 10), (5, 14), (3, 20)):  # a soft shadow made of three translucent layers
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(QtGui.QColor(15, 23, 42, alpha))
            painter.drawRoundedRect(rect.adjusted(-grow + 2, -grow + 5, grow + 2, grow + 5), 14 + grow, 14 + grow)
        painter.setBrush(QtGui.QColor("white"))
        painter.setPen(QtGui.QPen(QtGui.QColor("#2563eb" if self.isSelected() else LINE), 2 if self.isSelected() else 1.2))
        painter.drawRoundedRect(rect, 14, 14)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor(self.accent))
        painter.drawRoundedRect(QtCore.QRectF(rect.left(), rect.top(), rect.width(), HEADER_H), 14, 14)
        painter.drawRect(QtCore.QRectF(rect.left(), rect.top() + HEADER_H - 14, rect.width(), 14))

    def itemChange(self, change, value):  # noqa: N802 (Qt name)
        if change == QtWidgets.QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self.editor.pipeline.nodes[self.node_id]["pos"] = [self.pos().x(), self.pos().y()]
            self.editor.update_wires()
        return super().itemChange(change, value)


class WireItem(QtWidgets.QGraphicsPathItem):
    """A smooth curved wire in the colour of its source, with a small tag showing the first value."""

    def __init__(self, edge, source: PortItem, target: PortItem | None):
        super().__init__()
        self.edge, self.source, self.target = edge, source, target
        self.setZValue(1)
        self.setPen(QtGui.QPen(QtGui.QColor(source.pen().color()), 2.8, QtCore.Qt.PenStyle.SolidLine,
                               QtCore.Qt.PenCapStyle.RoundCap))
        self.setFlag(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.tag_background = QtWidgets.QGraphicsRectItem(self)
        self.tag_background.setBrush(QtGui.QColor("white"))
        self.tag_background.setPen(QtGui.QPen(QtGui.QColor(LINE), 1))
        self.label = QtWidgets.QGraphicsSimpleTextItem("", self)
        self.label.setBrush(QtGui.QColor(MUTED))
        self.tag_background.setZValue(2)
        self.label.setZValue(3)
        if target is not None:  # a wire still being dragged has no end yet
            self.update_path()

    def update_path(self, end: QtCore.QPointF | None = None) -> None:
        a = self.source.center()
        b = end if end is not None else self.target.center()
        reach = max(60.0, abs(b.x() - a.x()) / 2)
        path = QtGui.QPainterPath(a)
        path.cubicTo(a.x() + reach, a.y(), b.x() - reach, b.y(), b.x(), b.y())
        self.setPath(path)
        middle = path.pointAtPercent(0.5)
        text = self.label.text()
        self.label.setVisible(bool(text))
        self.tag_background.setVisible(bool(text))
        width = self.label.boundingRect().width()
        self.label.setPos(middle.x() - width / 2, middle.y() - 9)
        self.tag_background.setRect(middle.x() - width / 2 - 6, middle.y() - 11, width + 12, 22)

    def shape(self) -> QtGui.QPainterPath:
        stroker = QtGui.QPainterPathStroker()
        stroker.setWidth(14)
        return stroker.createStroke(self.path())


class PipelineScene(QtWidgets.QGraphicsScene):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.drag: WireItem | None = None

    def drawBackground(self, painter, rect):  # noqa: N802
        painter.fillRect(rect, QtGui.QColor(CANVAS))
        painter.setPen(QtGui.QPen(QtGui.QColor("#d3d9e4"), 2))
        step = 26
        left, top = int(rect.left()) - int(rect.left()) % step, int(rect.top()) - int(rect.top()) % step
        for x in range(left, int(rect.right()) + step, step):
            for y in range(top, int(rect.bottom()) + step, step):
                painter.drawPoint(x, y)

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


STYLE = """
QDialog{background:#ffffff;}
QLineEdit#search{border:1px solid #d0d7e2;border-radius:10px;padding:9px 14px;font-size:14px;background:#f8fafc;}
QListWidget#categories{border:none;background:transparent;font-size:14px;outline:0;}
QListWidget#categories::item{padding:8px 12px;border-radius:8px;color:#374151;}
QListWidget#categories::item:selected{background:#e0e9ff;color:#1d4ed8;font-weight:600;}
QListWidget#grid{border:1px solid #e5e9f0;border-radius:12px;background:#fbfcfe;outline:0;}
QListWidget#grid::item{border-radius:10px;padding:4px;color:#1f2937;}
QListWidget#grid::item:hover{background:#eaf0ff;}
QLabel#libtitle{font-size:18px;font-weight:700;color:#111827;}
QLabel#hint{color:#6b7280;font-size:12px;}
QGraphicsView{border:1px solid #e5e9f0;border-radius:14px;background:#f4f6fa;}
QPlainTextEdit#formula{border:1px solid #e5e9f0;border-radius:12px;background:#fbfcfe;font-size:18px;padding:8px 12px;
  color:#111827;}
QLabel#status{border-radius:10px;padding:8px 14px;font-size:13px;}
QPushButton{border:1px solid #d0d7e2;border-radius:10px;padding:8px 16px;background:white;font-size:13px;color:#1f2937;}
QPushButton:hover{background:#f3f6fb;}
QPushButton:disabled{color:#9ca3af;background:#f3f4f6;}
QPushButton#run{background:#2563eb;border:none;color:white;font-weight:600;font-size:15px;padding:10px 26px;}
QPushButton#run:hover{background:#1d4ed8;}
QPushButton#run:disabled{background:#b6c4e6;}
QPushButton#save{background:#f5f3ff;border:1px solid #ddd6fe;color:#6d28d9;}
QCheckBox{font-size:13px;color:#374151;}
"""
OK_CSS = "background:#e8f7ee;color:#136c3a;"
BAD_CSS = "background:#fdecec;color:#b42318;"


class PipelineEditor(QtWidgets.QDialog):
    """Library and canvas. ``window`` is the main window, which runs the finished pipeline."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window_ = window
        self.pipeline = Pipeline()
        self.node_items: dict[int, NodeItem] = {}
        self.wires: list[WireItem] = []
        self.setWindowTitle("Pipeline Builder")
        self.setStyleSheet(STYLE)
        self.resize(1360, 780)
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(16)
        # library -----------------------------------------------------------------------------
        left = QtWidgets.QVBoxLayout()
        left.setSpacing(10)
        title = QtWidgets.QLabel("Blocks")
        title.setObjectName("libtitle")
        self.search = QtWidgets.QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText("Search blocks…")
        self.search.setClearButtonEnabled(True)
        self.categories = QtWidgets.QListWidget()
        self.categories.setObjectName("categories")
        self.categories.setMaximumHeight(188)
        self.grid = QtWidgets.QListWidget()
        self.grid.setObjectName("grid")
        self.grid.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.grid.setIconSize(QtCore.QSize(72, 52))
        self.grid.setGridSize(QtCore.QSize(100, 92))
        self.grid.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.grid.setMovement(QtWidgets.QListView.Movement.Static)
        self.grid.setWordWrap(True)
        self.grid.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        hint = QtWidgets.QLabel("Double-click a block to add it to the canvas.")
        hint.setObjectName("hint")
        left.addWidget(title)
        left.addWidget(self.search)
        left.addWidget(self.categories)
        left.addWidget(self.grid, 1)
        left.addWidget(hint)
        holder = QtWidgets.QWidget()
        holder.setLayout(left)
        holder.setFixedWidth(330)
        outer.addWidget(holder)
        # canvas ------------------------------------------------------------------------------
        right = QtWidgets.QVBoxLayout()
        right.setSpacing(10)
        bar = QtWidgets.QHBoxLayout()
        for text, slot in (("Tidy up", self.tidy), ("Open…", self.open_dialog), ("Save…", self.save_dialog),
                           ("Clear", self.clear)):
            button = QtWidgets.QPushButton(text)
            button.clicked.connect(slot)
            bar.addWidget(button)
        bar.addStretch(1)
        self.save_block = QtWidgets.QPushButton("Save as my transformation…")
        self.save_block.setObjectName("save")
        self.save_block.setToolTip("Turn this diagram into one new block in the library.")
        self.save_block.clicked.connect(self.save_transformation_dialog)
        bar.addWidget(self.save_block)
        right.addLayout(bar)
        self.scene = PipelineScene(self)
        self.view = QtWidgets.QGraphicsView(self.scene)
        self.view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QtWidgets.QGraphicsView.DragMode.RubberBandDrag)
        self.view.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        right.addWidget(self.view, 1)
        self.message = QtWidgets.QLabel("Add a block from the library to begin.")
        self.message.setObjectName("status")
        self.message.setWordWrap(True)
        right.addWidget(self.message)
        formula_row = QtWidgets.QHBoxLayout()
        self.formula_box = QtWidgets.QPlainTextEdit()
        self.formula_box.setObjectName("formula")
        self.formula_box.setReadOnly(True)
        self.formula_box.setMaximumHeight(78)
        self.formula_box.setPlaceholderText("The calculation will be written here as an equation.")
        formula_row.addWidget(self.formula_box, 1)
        copy_buttons = QtWidgets.QVBoxLayout()
        for text, latex in (("Copy equation", False), ("Copy as LaTeX", True)):
            button = QtWidgets.QPushButton(text)
            button.clicked.connect(lambda _c=False, latex=latex: self.copy_formula(latex))
            copy_buttons.addWidget(button)
        formula_row.addLayout(copy_buttons)
        right.addLayout(formula_row)
        foot = QtWidgets.QHBoxLayout()
        self.keep = QtWidgets.QCheckBox("Keep the in-between columns")
        self.keep.setChecked(True)
        self.keep.setToolTip("Untick to keep only the final results; numbers and columns that only feed another block are removed.")
        foot.addWidget(self.keep)
        foot.addStretch(1)
        close = QtWidgets.QPushButton("Close")
        close.clicked.connect(self.close)
        self.run_button = QtWidgets.QPushButton("Run")
        self.run_button.setObjectName("run")
        self.run_button.setDefault(True)
        self.run_button.clicked.connect(self.run)
        foot.addWidget(close)
        foot.addWidget(self.run_button)
        right.addLayout(foot)
        outer.addLayout(right, 1)
        self.categories.currentTextChanged.connect(self._category_changed)
        self.grid.itemDoubleClicked.connect(self._block_chosen)
        self.grid.customContextMenuRequested.connect(self._library_menu)
        self.search.textChanged.connect(self._search_changed)
        self.fill_library()
        self.refresh()

    # library ---------------------------------------------------------------------------------

    def library_entries(self) -> list[dict]:
        """Every block the library offers: ``{category, kind, key, label, tip, face, accent}``."""
        entries = []
        frame = self.window_.state.dataframe
        for column in numeric_columns(frame):
            entries.append({"category": "Sources", "kind": "column", "key": column, "label": column,
                            "tip": "A column of the data", "face": column[:6], "accent": ACCENTS["source"]})
        entries.append({"category": "Sources", "kind": "constant", "key": "", "label": "Number",
                        "tip": "A fixed number, for example the 3 in u³", "face": "1", "accent": ACCENTS["source"]})
        entries.append({"category": "Sources", "kind": "import", "key": "", "label": "Import data",
                        "tip": "Read the data from a file when the pipeline runs", "face": "Import",
                        "accent": ACCENTS["data"]})
        for spec in module_specs():
            accent = ACCENTS["mine"] if spec.name.startswith(pl.CUSTOM_PREFIX) else (
                ACCENTS["plugin"] if spec.category == "Plugins" else ACCENTS["math"])
            entries.append({"category": library_category(spec), "kind": "module", "key": spec.name,
                            "label": nice_label(spec), "tip": spec.help or spec.label, "face": face_of(spec),
                            "accent": accent})
        entries.append({"category": "Outputs", "kind": "plot", "key": "", "label": "Plot (optional)",
                        "tip": "Draw one column against another", "face": "Plot", "accent": ACCENTS["plot"]})
        entries.append({"category": "Outputs", "kind": "export", "key": "", "label": "Export data",
                        "tip": "Save the table to a file", "face": "Export", "accent": ACCENTS["data"]})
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
            item = QtWidgets.QListWidgetItem(block_icon(entry["face"], entry["accent"]), entry["label"])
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
        stacks: dict[int, float] = {}
        for node_id in sorted((n for n in pipeline.nodes if not pipeline.nodes[n].get("hidden")),
                              key=lambda n: (depth.get(n, 0), n)):
            level = depth.get(node_id, 0)
            y = stacks.get(level, 30.0)
            item = self.node_items.get(node_id)
            stacks[level] = y + (item.rect().height() if item else 120) + 34
            pipeline.nodes[node_id]["pos"] = [40 + 330 * level, y]
            if item is not None:
                item.setPos(40 + 330 * level, y)
        self.update_wires()
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-40, -40, 80, 80))
        self.refresh()

    def wire(self, source: PortItem, target: PortItem) -> bool:
        try:
            self.pipeline.connect(source.node.node_id, source.index, target.node.node_id, target.index)
        except ValueError as exc:
            self._say(str(exc), ok=False)
            return False
        self.rebuild_wires()
        self.tidy()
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
        self.tidy()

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

    def _say(self, text: str, ok: bool = True) -> None:
        self.message.setText(text)
        self.message.setStyleSheet(OK_CSS if ok else BAD_CSS)

    def refresh(self, keep_boxes: bool = False) -> None:
        """Show the first value on every wire, the printed equation, and what is still missing."""
        for item in self.node_items.values():
            item.sync_io()
        frame = self.window_.state.dataframe
        values, error = self.pipeline.preview(frame) if frame is not None else ({}, "Load data first.")
        for wire in self.wires:
            array = values.get((wire.edge[0], wire.edge[1]))
            wire.label.setText(f"{array[0]:.6g}" if array is not None and len(array) else "")
            wire.update_path()
        problems = self.pipeline.problems()
        if not self.pipeline.nodes:
            self._say("Add a block from the library to begin.")
        elif problems:
            self._say(" ".join(problems), ok=False)
        elif error:
            self._say(error, ok=False)
        else:
            self._say("Ready. Press Run.")
        self.formula_box.setPlainText("\n".join(self.formula_lines()) if not problems else "")
        self.run_button.setEnabled(bool(self.pipeline.nodes) and not problems and not error)
        self.save_block.setEnabled(not problems and not error and bool(self.pipeline.results()))

    def formula_lines(self, latex: bool = False) -> list[str]:
        try:
            return self.pipeline.formulas_text(latex)
        except Exception:
            return []

    def copy_formula(self, latex: bool = False) -> None:
        QtWidgets.QApplication.clipboard().setText("\n".join(self.formula_lines(latex)))

    # run, save, open --------------------------------------------------------------------------

    def run(self) -> None:
        added = self.window_.apply_pipeline(self.pipeline, keep_intermediate=self.keep.isChecked())
        if added is not None:
            self._say(f"Done. New columns: {', '.join(added) if added else 'none'}")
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
                self._say(str(exc), ok=False)
                return
            self._say(f"Saved. “{name.strip()}” is now in the library under My transformations.")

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
                self._say(f"Could not open that file: {exc}", ok=False)
