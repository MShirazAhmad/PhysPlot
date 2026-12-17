"""*Transform > Pipeline Builder*: build a calculation (or a whole workflow) out of blocks.

The builder is part of the main window, not a separate window: it opens **below the table**, in
place of the lower panels (``MainWindow.show_pipeline_builder``), so the results appear in the
same table you are looking at. Its parts, all in the app's own look:

* a slim **title row** with the tools (*Tidy up*, *Open…*, *Save…*, *Clear*, *Save as my
  transformation…*) and the close button (× or *Escape*; the diagram is kept until you clear it);
* left, a narrow **library**: a search box over a list of blocks grouped by category.
  Double-click a block, or select it and press *Enter*, to add it to the canvas;
* right, the **canvas**. Every block is a card you edit in place:

  - **inputs**: click the field on the card to pick a column from a menu, or drag from another
    block's output dot to this block's input dot;
  - **outputs**: type the name of the new column, or drag the output dot to the next block;
  - a **Number** block holds a fixed value, **Import data** reads a file, **Plot** (optional)
    draws two columns, **Export data** saves the table;

* a slim **bottom strip**: the whole calculation printed as an equation (with *Copy* and
  *LaTeX* buttons), what is still missing (or "Ready"), *Keep the in-between columns* and *Run*.

*Run* imports, calculates, plots and exports in that order. *Save as my transformation* turns the
diagram into one new block in the library, usable inside later diagrams. The divider positions are
remembered. The model is :mod:`physplot.core.pipeline`.
"""

from __future__ import annotations

import json

from physplot.core import pipeline as pl
from physplot.core import pipeline_code as pcode
from physplot.core.pipeline import VALUE_PARAMS, Pipeline, find_spec, module_specs
from physplot.qt_compat import QtCore, QtGui, QtWidgets, Signal
from physplot_gui.style.theme import BLUE, GREEN
from physplot_gui.widgets.side_panel import SidePanel, tool_button
from physplot_gui.widgets.transform_chooser import FRIENDLY, category_of, numeric_columns

LIB_ORDER = ["Sources", "Arithmetic", "Powers and logs", "Trigonometry", "Rounding", "Totals and extremes", "Calculus",
             "Coordinates", "Scaling and cleaning", "Special numbers", "XRD", "Plugins", "My transformations", "Outputs"]
PLOT_TYPES = [("scatter_line", "Points joined by a line"), ("line", "A line"), ("scatter", "Dots only")]
TITLES = {"sum_columns": "Add", "difference_columns": "Subtract", "product_columns": "Multiply",
          "ratio_columns": "Divide", "power_columns": "Power", "derivative": "Slope (dy/dx)",
          "integral": "Area under the curve", "polar_to_xy": "Polar to x, y", "xy_to_polar": "x, y to polar"}
FACES = {"identity": "copy", "normalize_max": "÷max", "multiply": "×k", "divide": "÷k", "add": "+k",
         "subtract": "−k", "baseline_subtract": "−first", "log": "ln", "log10": "log₁₀"}
PINS = {"derivative": ("y", "x"), "integral": ("y", "x"), "polar_to_xy": ("r", "θ"), "xy_to_polar": ("x", "y")}
VALUE_LABELS = {"multiply": "multiply by", "divide": "divide by", "add": "add", "subtract": "subtract"}
#: Accent of each kind of block (the strip on the card's left and its dots): the app's blue for
#: calculations, the status bar's green for data in and out, calm tints for the rest.
ACCENTS = {"math": BLUE, "plugin": "#0d9488", "mine": "#7c3aed", "source": "#64748b", "data": GREEN,
           "plot": "#ea580c"}
#: The app's theme colours (see :mod:`physplot_gui.style.theme`).
INK, MUTED, LINE, HEADER, CANVAS, DOTS = "#111111", "#666666", "#dddddd", "#f5f5f5", "#ffffff", "#e3e3e3"
CARD_W, HEADER_H, ROW_H, PAD, FIELD_H, MAX_W, LABEL_W = 280, 30, 32, 8, 24, 420, 150

#: Style of the few real widgets on a card (name boxes, number boxes, Browse). They live in the
#: scene, outside the window's style sheet, so they get the same rules here.
FIELD_CSS = ("QLineEdit,QDoubleSpinBox,QPushButton{background:#ffffff;border:1px solid #d7d7d7;border-radius:4px;"
             "padding:1px 6px;font-size:13px;color:#111111;min-height:20px;}"
             "QLineEdit:disabled{background:#f3f3f3;color:#8a8a8a;}"
             "QLineEdit:focus,QDoubleSpinBox:focus{border-color:#0b65d8;}"
             "QPushButton:hover{background:#f3f6fb;}")


def card_font(size: int = 13, bold: bool = False) -> QtGui.QFont:
    font = QtGui.QFont()
    font.setFamilies(["Helvetica Neue", "Arial"])
    font.setPixelSize(size)
    font.setBold(bold)
    return font


def pin_names(name: str, count: int) -> tuple:
    """The letters a built-in block's formula uses for its inputs (``u ÷ v``)."""
    return PINS.get(name) or ("u", "v", "w", "z")[:count]


def pin_labels(spec) -> tuple:
    """What is written beside each input dot: the plugin's or saved block's own input names
    (for example "2θ (deg)", "Intensity"); the formula letters for built-in blocks."""
    if spec.category == "Plugins" or pl.is_plugin(spec.name) or spec.name.startswith(pl.CUSTOM_PREFIX):
        return tuple(str(label) for label in spec.inputs)
    return pin_names(spec.name, len(spec.inputs))


def face_of(spec, params: dict | None = None) -> str:
    """What is written on a block's chip: its function of the pins, e.g. ``u ÷ v`` or ``ln(u)``."""
    from physplot.core.formulas import render

    if not spec.name.startswith(pl.CUSTOM_PREFIX):
        pins = pin_names(spec.name, len(spec.inputs))
        text = render(spec.name, [(p, True) for p in pins], params or {}, spec.label, 0, False, spec.outputs)[0]
        if len(spec.outputs) == 1 and len(text) <= 12 and "?" not in text:
            return text
    return (FACES.get(spec.name) or spec.label).replace("^2", "²").replace("^3", "³")[:9]


def chip_of(spec, params: dict | None = None) -> str:
    """The chip on a card's header: the formula, but nothing when it would only be a cut-off name."""
    face = face_of(spec, params)
    cut = (FACES.get(spec.name) or spec.label)
    return "" if len(cut) > 9 and face == cut[:9] else face


def nice_label(spec) -> str:
    return TITLES.get(spec.name) or FRIENDLY.get(spec.name, FRIENDLY.get(spec.label, spec.label))


def library_category(spec) -> str:
    return category_of(spec.name, spec.label) if spec.category == "Basic" and not spec.multi else spec.category


def accent_of(node: dict) -> str:
    kind = node["kind"]
    if kind == "module":
        if node["name"].startswith(pl.CUSTOM_PREFIX):
            return ACCENTS["mine"]
        return ACCENTS["plugin"] if pl.is_plugin(node["name"]) else ACCENTS["math"]
    return {"import": ACCENTS["data"], "export": ACCENTS["data"], "plot": ACCENTS["plot"]}.get(kind, ACCENTS["source"])


def block_icon(face: str, accent: str = ACCENTS["math"], width: int = 40, height: int = 26) -> QtGui.QIcon:
    """A library picture: a small card with the block's accent strip and its face."""
    scale = 2
    pixmap = QtGui.QPixmap(width * scale, height * scale)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    rect = QtCore.QRectF(2, 2, width * scale - 4, height * scale - 4)
    painter.setPen(QtGui.QPen(QtGui.QColor("#cfcfcf"), 2))
    painter.setBrush(QtGui.QColor("white"))
    painter.drawRoundedRect(rect, 8, 8)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(QtGui.QColor(accent))
    painter.drawRoundedRect(QtCore.QRectF(rect.left(), rect.top(), 8, rect.height()), 4, 4)
    painter.setPen(QtGui.QColor(INK))
    font = card_font(26 if len(face) <= 4 else 18, True)
    painter.setFont(font)
    text = QtGui.QFontMetrics(font).elidedText(face, QtCore.Qt.TextElideMode.ElideRight, int(rect.width() - 16))
    painter.drawText(rect.adjusted(10, 0, -2, 0), int(QtCore.Qt.AlignmentFlag.AlignCenter), text)
    painter.end()
    return QtGui.QIcon(pixmap)


class PortItem(QtWidgets.QGraphicsEllipseItem):
    def __init__(self, node, index: int, is_output: bool, accent: str):
        super().__init__(-6, -6, 12, 12, node)
        self.node, self.index, self.is_output = node, index, is_output
        self.setBrush(QtGui.QColor("white"))
        self.setPen(QtGui.QPen(QtGui.QColor(accent), 2.5))
        self.setZValue(3)
        self.setCursor(QtCore.Qt.CursorShape.CrossCursor)
        self.setAcceptHoverEvents(True)
        self.setToolTip("Drag from here to an input dot" if is_output else "Drop a wire here; click to pick it up")
        self.arrow = False  # a compact block draws its ports as arrows pointing the way the data flows

    def paint(self, painter, option, widget=None):  # noqa: N802
        if not self.arrow:
            return super().paint(painter, option, widget)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        color = self.pen().color()
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(-6, -6), QtCore.QPointF(7, 0), QtCore.QPointF(-6, 6)]))

    def hoverEnterEvent(self, event):  # noqa: N802
        self.setBrush(QtGui.QColor(self.pen().color()))

    def hoverLeaveEvent(self, event):  # noqa: N802
        self.setBrush(QtGui.QColor("white"))

    def center(self) -> QtCore.QPointF:
        return self.scenePos()


class ChoiceField(QtWidgets.QGraphicsObject):
    """A drop-down drawn in the scene. Clicking it (or *Enter*/*Space* when it has focus) opens a
    real menu window, so the choices never render as a black box the way a ``QComboBox`` popup
    inside a ``QGraphicsProxyWidget`` does.

    ``choices`` are ``(text, data)`` pairs; ``on_pick(data)`` is called when one is chosen.
    """

    def __init__(self, parent, width: float, on_pick, placeholder: str = "choose…"):
        super().__init__(parent)
        self.width_ = width
        self.on_pick = on_pick
        self.placeholder = placeholder
        self.choices: list[tuple[str, object]] = []
        self.data = None
        self.override = ""  # text shown instead of the choice (e.g. "← from a block")
        self.setFlag(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsFocusable)
        self.setAcceptHoverEvents(True)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self._hover = False
        self.setZValue(3)

    # data ---------------------------------------------------------------------------------------

    def set_choices(self, choices, data=None) -> None:
        self.choices = list(choices)
        self.data = data
        self.update()

    def text(self) -> str:
        if self.override:
            return self.override
        return next((t for t, d in self.choices if d == self.data and d not in (None, "")), "")

    def current_data(self):
        return self.data

    def choose(self, data) -> None:
        """Pick ``data`` as if it was clicked in the menu."""
        self.data = data
        self.update()
        self.on_pick(data)

    def menu(self, parent=None) -> QtWidgets.QMenu:
        menu = QtWidgets.QMenu(parent)
        for text, data in self.choices:
            action = menu.addAction(text)
            action.setCheckable(True)
            action.setChecked(data == self.data and data not in (None, ""))
            action.triggered.connect(lambda _c=False, d=data: self.choose(d))
        return menu

    def open_menu(self, wait: bool = True):
        """Show the menu just under the field (``wait=False`` returns it open, for pictures and tests)."""
        scene = self.scene()
        views = scene.views() if scene is not None else []
        if not views or not self.choices:
            return None
        view = views[0]
        point = view.viewport().mapToGlobal(view.mapFromScene(self.mapToScene(QtCore.QPointF(0, FIELD_H + 2))))
        menu = self.menu(view)
        menu.setMinimumWidth(int(self.width_ * view.transform().m11()))
        if wait:
            menu.exec(point)
            return None
        menu.popup(point)
        return menu

    # drawing and events -------------------------------------------------------------------------

    def boundingRect(self) -> QtCore.QRectF:  # noqa: N802
        return QtCore.QRectF(-1, -1, self.width_ + 2, FIELD_H + 2)

    def paint(self, painter, option, widget=None):  # noqa: N802
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        rect = QtCore.QRectF(0.5, 0.5, self.width_ - 1, FIELD_H - 1)
        enabled = self.isEnabled()
        focus = self.hasFocus() or (self._hover and enabled)
        painter.setPen(QtGui.QPen(QtGui.QColor(BLUE if focus else "#d7d7d7"), 1.4 if focus else 1))
        painter.setBrush(QtGui.QColor("#ffffff" if enabled else "#f3f3f3"))
        painter.drawRoundedRect(rect, 4, 4)
        text = self.text()
        painter.setFont(card_font(13))
        painter.setPen(QtGui.QColor(INK if (text and enabled) else "#8a8a8a"))
        shown = QtGui.QFontMetrics(painter.font()).elidedText(text or self.placeholder,
                                                              QtCore.Qt.TextElideMode.ElideRight,
                                                              int(self.width_ - 26))
        painter.drawText(rect.adjusted(7, 0, -18, 0),
                         int(QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft), shown)
        if enabled:  # the chevron
            painter.setPen(QtGui.QPen(QtGui.QColor(MUTED), 1.4))
            x, y = rect.right() - 11, rect.center().y()
            painter.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(x - 3.5, y - 2), QtCore.QPointF(x, y + 2),
                                                  QtCore.QPointF(x + 3.5, y - 2)]))

    def hoverEnterEvent(self, event):  # noqa: N802
        self._hover = True
        self.update()

    def hoverLeaveEvent(self, event):  # noqa: N802
        self._hover = False
        self.update()

    def focusInEvent(self, event):  # noqa: N802
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event):  # noqa: N802
        self.update()
        super().focusOutEvent(event)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == QtCore.Qt.MouseButton.LeftButton and self.isEnabled():
            self.setFocus()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == QtCore.Qt.MouseButton.LeftButton and self.isEnabled():
            event.accept()
            self.open_menu()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):  # noqa: N802
        if event.key() in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter, QtCore.Qt.Key.Key_Space,
                           QtCore.Qt.Key.Key_Down):
            self.open_menu()
            return
        super().keyPressEvent(event)


class NodeItem(QtWidgets.QGraphicsRectItem):
    """One block drawn as a card: a header (name + formula chip) and one row per input, output or setting.

    Input rows: dot, the input's name, a column field. Output rows: a name box, the output's name,
    dot. The card is as wide as its name needs (up to a limit; longer names are cut with "…" and
    shown whole in the tooltip).
    """

    def __init__(self, editor, node_id: int):
        self.editor, self.node_id = editor, node_id
        node = editor.pipeline.nodes[node_id]
        self.kind = kind = node["kind"]
        self.accent = accent_of(node)
        inputs, outputs = editor.pipeline.inputs_of(node_id), editor.pipeline.outputs_of(node_id)
        self.spec = find_spec(node["name"]) if kind == "module" else None
        self.full_title, chip = self._title_and_chip(node)
        self.card_width = self._width_for(self.full_title, chip)
        # the rows: inputs first, then outputs (a column block's only row holds its field and its dot)
        if kind == "column":
            self.input_rows, self.output_rows, extra = [], [0], 0
            rows = 1
        elif kind == "constant":
            self.input_rows, self.output_rows, extra = [], [0], 0
            rows = 2
        else:
            self.input_rows = list(range(len(inputs)))
            self.output_rows = [len(inputs) + i for i in range(len(outputs))] if kind == "module" else []
            has_value = kind == "module" and node["name"] in VALUE_PARAMS
            extra = (1 if has_value else 0) + (1 if kind in ("plot", "import", "export") else 0)
            rows = len(inputs) + len(self.output_rows) + extra
        super().__init__(0, 0, self.card_width, HEADER_H + PAD + max(rows, 1) * ROW_H + PAD / 2)
        self.setBrush(QtGui.QColor("white"))
        self.setPen(QtGui.QPen(QtGui.QColor(LINE), 1))
        self.setFlags(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setPos(*node["pos"])
        self.setZValue(2)  # cards (and their dots) above the wires so a wired dot can still be grabbed
        self.title = QtWidgets.QGraphicsSimpleTextItem("", self)
        self.title.setFont(card_font(13, True))
        self.title.setBrush(QtGui.QColor("#0f172a"))
        self.face = QtWidgets.QGraphicsSimpleTextItem("", self)  # the formula chip in the header
        self.face.setFont(card_font(13, True))
        self.face.setBrush(QtGui.QColor(self.accent))
        self.in_ports = [PortItem(self, i, False, self.accent) for i in range(len(inputs))]
        self.out_ports = [PortItem(self, i, True, self.accent) for i in range(len(outputs))]
        for i, port in enumerate(self.in_ports):
            port.setPos(0, self.row_y(self.input_rows[i]))
        for i, port in enumerate(self.out_ports):
            port.setPos(self.card_width, self.row_y(self.output_rows[i]))
        self.proxies: list[QtWidgets.QGraphicsProxyWidget] = []
        self.compact = False
        self.pinned_full = False  # double-click keeps a block open
        self._full_rect = QtCore.QRectF(self.rect())
        self.in_boxes: list[ChoiceField] = []
        self.out_edits: list[QtWidgets.QLineEdit] = []
        self.pin_labels: list[QtWidgets.QGraphicsSimpleTextItem] = []
        self.value_box: QtWidgets.QDoubleSpinBox | None = None
        self.column_box: ChoiceField | None = None
        self.type_box: ChoiceField | None = None
        self._build_widgets(node, inputs, outputs, extra)
        self.compact_label = QtWidgets.QGraphicsSimpleTextItem("", self)
        self.compact_label.setFont(card_font(13, True))
        self.compact_label.setBrush(QtGui.QColor("#0f172a"))
        self.compact_label.hide()
        self.refresh_text()

    # layout --------------------------------------------------------------------------------

    def _title_and_chip(self, node) -> tuple[str, str]:
        if node["kind"] == "module":
            return nice_label(self.spec), chip_of(self.spec, self.editor.pipeline._params(node))
        return {"column": "Column", "constant": "Number", "import": "Import data", "export": "Export data",
                "plot": "Plot"}[node["kind"]], ""

    def _width_for(self, title: str, chip: str) -> int:
        base = {"constant": 220, "column": 220, "import": 300, "export": 300, "plot": 260}.get(self.kind, CARD_W)
        metrics = QtGui.QFontMetrics(card_font(13, True))
        need = 18 + metrics.horizontalAdvance(title) + (16 + metrics.horizontalAdvance(chip) if chip else 0) + 14
        if self.spec is not None:  # room for the input names beside their fields, and the output names
            small = QtGui.QFontMetrics(card_font(12))
            longest = max((small.horizontalAdvance(p) for p in pin_labels(self.spec)), default=0)
            need = max(need, 14 + min(longest, LABEL_W) + 8 + 150 + 14)
            if tuple(self.spec.outputs) != ("Result",):
                out = max((small.horizontalAdvance(str(o)) for o in self.spec.outputs), default=0)
                need = max(need, 14 + 130 + 8 + min(out, LABEL_W) + 14)
        return int(min(MAX_W, max(base, need)))

    def row_y(self, row: int) -> float:
        return HEADER_H + PAD + row * ROW_H + ROW_H / 2

    def _place(self, widget: QtWidgets.QWidget, x: float, y: float, width: float) -> None:
        widget.setFixedWidth(int(width))
        widget.setFixedHeight(FIELD_H)
        widget.setStyleSheet(FIELD_CSS)
        widget.setFont(card_font(13))
        proxy = QtWidgets.QGraphicsProxyWidget(self)
        proxy.setWidget(widget)
        proxy.setZValue(3)
        proxy.setPos(x, y - FIELD_H / 2)
        self.proxies.append(proxy)

    def _field(self, x: float, row: int, width: float, on_pick, placeholder: str = "choose…") -> ChoiceField:
        field = ChoiceField(self, width, on_pick, placeholder)
        field.setPos(x, self.row_y(row) - FIELD_H / 2)
        return field

    def _label(self, text: str, row: int, x: float = 14, right: float | None = None,
               width: float = LABEL_W) -> QtWidgets.QGraphicsSimpleTextItem:
        font = card_font(12)
        shown = QtGui.QFontMetrics(font).elidedText(text, QtCore.Qt.TextElideMode.ElideRight, int(width))
        tag = QtWidgets.QGraphicsSimpleTextItem(shown, self)
        tag.setFont(font)
        tag.setBrush(QtGui.QColor(MUTED))
        tag.setToolTip(text)
        bounds = tag.boundingRect()
        tag.setPos((right - bounds.width()) if right is not None else x, self.row_y(row) - bounds.height() / 2)
        self.pin_labels.append(tag)
        return tag

    def _build_widgets(self, node, inputs, outputs, extra: int) -> None:
        kind, width = self.kind, self.card_width
        if kind in ("module", "plot"):
            names = pin_labels(self.spec) if kind == "module" else ("X", "Y")
            label_w = min(LABEL_W, 2 + max((QtGui.QFontMetrics(card_font(12)).horizontalAdvance(n) for n in names),
                                            default=0))
            x = 14 + label_w + 8
            for i in range(len(inputs)):
                self._label(names[i], self.input_rows[i], width=label_w)
                box = self._field(x, self.input_rows[i], width - x - 14, lambda data, p=i: self._column_picked(p, data),
                                  "choose a column…")
                box.setToolTip(f"Click to pick the column for “{inputs[i]}”, "
                               "or drag a block's output dot onto the dot on the left")
                self.in_boxes.append(box)
        if kind == "module":
            show_names = tuple(outputs) != ("Result",)
            metrics = QtGui.QFontMetrics(card_font(12))
            out_w = min(LABEL_W, 2 + max((metrics.horizontalAdvance(str(o)) for o in outputs), default=0)) \
                if show_names else 0
            for i, row in enumerate(self.output_rows):
                edit = QtWidgets.QLineEdit()
                edit.setToolTip(f"Name of the new column “{outputs[i]}” makes (empty = automatic name). "
                                "Or drag the output dot onto the next block.")
                edit.setAccessibleName(f"Name of the output {outputs[i]}")
                edit.textEdited.connect(lambda text, p=i: self._output_named(p, text))
                right = width - 14
                if show_names:
                    self._label(str(outputs[i]), row, right=right, width=out_w)
                    right -= out_w + 8
                self._place(edit, 14, self.row_y(row), right - 14)
                self.out_edits.append(edit)
            if node["name"] in VALUE_PARAMS:
                row = len(self.input_rows) + len(self.output_rows)
                self._label(VALUE_LABELS.get(node["name"], "value"), row)
                self._spin(node, "value", row, 104, width - 104 - 14)
        elif kind == "plot":
            self.type_box = self._field(14, len(inputs), width - 28, lambda data: self._set("plot_type", data))
            self.type_box.set_choices([(label, key) for key, label in PLOT_TYPES], node["plot_type"])
            self.type_box.setToolTip("What kind of plot to draw")
        elif kind == "constant":
            self._label("value", 0)
            self._spin(node, "value", 0, 60, width - 60 - 28)
            self._label("name", 1)
            name = QtWidgets.QLineEdit(node["label"])
            name.setPlaceholderText("name")
            name.setAccessibleName("Name of the number")
            name.textEdited.connect(lambda t: self._set("label", t.strip() or "n"))
            self._place(name, 60, self.row_y(1), width - 60 - 28)
        elif kind == "column":
            self.column_box = self._field(14, 0, width - 28 - 8,
                                          lambda data: self._set("column", data or node["column"]))
            self.column_box.setToolTip("Which column of the table this block gives")
        elif kind in ("import", "export"):
            edit = QtWidgets.QLineEdit(node["path"])
            edit.setPlaceholderText("Choose a file…")
            edit.setAccessibleName("File")
            edit.textEdited.connect(lambda text: self._set("path", text.strip()))
            self._place(edit, 14, self.row_y(0), width - 28 - 80)
            button = QtWidgets.QPushButton("Browse…")
            button.clicked.connect(lambda: self._browse(edit))
            self._place(button, width - 14 - 74, self.row_y(0), 74)

    def _spin(self, node, key: str, row: int, x: float, width: float) -> None:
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

    def _column_picked(self, port: int, data) -> None:
        if data == "__wired__":
            return
        self.editor.pipeline.set_input_column(self.node_id, port, data or None)
        self.editor.after_input_change()

    def _output_named(self, port: int, text: str) -> None:
        self.editor.pipeline.nodes[self.node_id]["outputs"][port] = text.strip() or None
        self.editor.refresh(keep_boxes=True)

    def sync_io(self) -> None:
        """Bring the fields and name boxes in line with the pipeline (wired inputs and outputs are greyed)."""
        pipeline, node = self.editor.pipeline, self.editor.pipeline.nodes[self.node_id]
        columns = self.editor.columns()
        if self.column_box is not None:
            choices = [(c, c) for c in columns]
            if node["column"] not in columns:
                choices.append((node["column"], node["column"]))
            self.column_box.set_choices(choices, node["column"])
        for port, box in enumerate(self.in_boxes):
            source = pipeline.source_of(self.node_id, port)
            picked = pipeline.input_column(self.node_id, port)
            choices = [("(none)", "")] + [(c, c) for c in columns]
            if source is not None and picked is None:
                box.override = "← from a block"
                box.set_choices(choices, "__wired__")
                box.setEnabled(False)
            else:
                box.override = ""
                box.setEnabled(True)
                if picked and picked not in columns:
                    choices.append((picked, picked))
                box.set_choices(choices, picked or "")
        names = pipeline.output_names(self.editor.window_.state.dataframe.columns) if self.out_edits else {}
        used = {(e[0], e[1]) for e in pipeline.edges if pipeline.nodes[e[2]]["kind"] in ("module", "plot")}
        for port, edit in enumerate(self.out_edits):
            wired = (self.node_id, port) in used
            edit.setEnabled(not wired)
            if not edit.hasFocus():
                edit.setText(node["outputs"][port] or "")
            edit.setPlaceholderText("→ next block" if wired else (names.get((self.node_id, port), "") or "new column"))
        self._update_compact()

    # compact form: once every input and output is wired the block is just its function name ---------

    def function_title(self) -> str:
        """The function's name in CamelCase, as it is written in the code line (``RemoveBackground``)."""
        name = pcode.function_names().get(self.spec.name, self.spec.name)
        return "".join(part[:1].upper() + part[1:] for part in name.split("_") if part)

    def _should_be_compact(self) -> bool:
        if self.kind != "module" or self.pinned_full or self.spec.name in VALUE_PARAMS:
            return False
        pipeline = self.editor.pipeline
        for port in range(len(self.in_ports)):
            if pipeline.source_of(self.node_id, port) is None or pipeline.input_column(self.node_id, port) is not None:
                return False
        used = {(e[0], e[1]) for e in pipeline.edges if pipeline.nodes[e[2]]["kind"] in ("module", "plot")}
        return all((self.node_id, port) in used for port in range(len(self.out_ports)))

    def _update_compact(self) -> None:
        want = self._should_be_compact()
        if want == self.compact:
            return
        self.compact = want
        for item in [self.title, self.face, *self.in_boxes, *self.pin_labels, *self.proxies]:
            item.setVisible(not want)
        self.compact_label.setVisible(want)
        if want:
            text = self.function_title()
            width = max(110, QtGui.QFontMetrics(card_font(13, True)).horizontalAdvance(text) + 36)
            count = max(len(self.in_ports), len(self.out_ports), 1)
            height = max(44, 26 * count + 14)
            self.setRect(0, 0, width, height)
            self.compact_label.setText(text)
            bounds = self.compact_label.boundingRect()
            self.compact_label.setPos((width - bounds.width()) / 2, (height - bounds.height()) / 2)
            for ports, x in ((self.in_ports, 0), (self.out_ports, width)):
                for i, port in enumerate(ports):
                    port.arrow = True
                    port.setPos(x, height * (i + 1) / (len(ports) + 1))
        else:
            self.setRect(self._full_rect)
            for i, port in enumerate(self.in_ports):
                port.arrow = False
                port.setPos(0, self.row_y(self.input_rows[i]))
            for i, port in enumerate(self.out_ports):
                port.arrow = False
                port.setPos(self.card_width, self.row_y(self.output_rows[i]))
        for port in (*self.in_ports, *self.out_ports):
            port.update()
        self.update()
        self.editor.update_wires()

    def mouseDoubleClickEvent(self, event):  # noqa: N802 (Qt name)
        """Double-click opens a compact block (to change its settings) or folds it again."""
        if self.kind == "module" and self.spec.name not in VALUE_PARAMS:
            self.pinned_full = not self.pinned_full
            self._update_compact()
            if not self.compact:
                self.sync_io()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def refresh_text(self) -> None:
        node = self.editor.pipeline.nodes[self.node_id]
        title, chip = self._title_and_chip(node)
        tip = (self.spec.help or self.spec.label) if self.spec is not None else \
            {"column": "A column of the data", "constant": "A fixed number"}.get(self.kind, "")
        metrics = QtGui.QFontMetrics(card_font(13, True))
        chip_w = metrics.horizontalAdvance(chip) if chip else 0
        room = self.card_width - 18 - 14 - (chip_w + 16 if chip else 0)
        if metrics.horizontalAdvance(title) > room and chip:  # the name matters more than the chip
            chip, chip_w, room = "", 0, self.card_width - 18 - 14
        self.title.setText(metrics.elidedText(title, QtCore.Qt.TextElideMode.ElideRight, int(room)))
        self.title.setPos(18, (HEADER_H - self.title.boundingRect().height()) / 2)
        self.face.setText(chip)
        self.face.setPos(self.card_width - 14 - chip_w, (HEADER_H - self.face.boundingRect().height()) / 2)
        self.setToolTip(f"{title}\n{tip}" if tip and tip != title else title)
        if self.spec is not None:
            self.setToolTip(f"{pcode.signature(self.spec)}\n{title}" + (f"\n{tip}" if tip and tip != title else "")
                            + "\nDouble-click to open or fold this block")

    # painting ------------------------------------------------------------------------------

    def boundingRect(self) -> QtCore.QRectF:  # noqa: N802
        return self.rect().adjusted(-8, -6, 10, 12)  # room for the soft shadow and the dots

    def shape(self) -> QtGui.QPainterPath:
        path = QtGui.QPainterPath()
        path.addRoundedRect(self.rect(), 6, 6)
        return path

    def paint(self, painter, option, widget=None):  # noqa: N802
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        if self.compact:
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(QtGui.QColor(15, 23, 42, 14))
            painter.drawRoundedRect(rect.adjusted(-1, 2, 1, 4), 9, 9)
            painter.setBrush(QtGui.QColor("#f6f8fc"))
            painter.setPen(QtGui.QPen(QtGui.QColor(BLUE if self.isSelected() else self.accent), 2 if self.isSelected() else 1.6))
            painter.drawRoundedRect(rect, 9, 9)
            return
        for grow, alpha in ((4, 8), (2, 14)):  # a faint shadow
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(QtGui.QColor(15, 23, 42, alpha))
            painter.drawRoundedRect(rect.adjusted(-grow + 1, -grow + 3, grow + 1, grow + 3), 6 + grow, 6 + grow)
        clip = QtGui.QPainterPath()
        clip.addRoundedRect(rect, 6, 6)
        painter.save()
        painter.setClipPath(clip)
        painter.fillRect(rect, QtGui.QColor("white"))
        painter.fillRect(QtCore.QRectF(rect.left(), rect.top(), rect.width(), HEADER_H), QtGui.QColor(HEADER))
        painter.fillRect(QtCore.QRectF(rect.left(), rect.top(), 4, rect.height()), QtGui.QColor(self.accent))
        painter.setPen(QtGui.QPen(QtGui.QColor(LINE), 1))
        painter.drawLine(QtCore.QPointF(rect.left(), HEADER_H), QtCore.QPointF(rect.right(), HEADER_H))
        painter.restore()
        selected = self.isSelected()
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.setPen(QtGui.QPen(QtGui.QColor(BLUE if selected else "#d0d0d0"), 2 if selected else 1))
        painter.drawRoundedRect(rect, 6, 6)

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
        self.setPen(QtGui.QPen(QtGui.QColor(source.pen().color()), 2.2, QtCore.Qt.PenStyle.SolidLine,
                               QtCore.Qt.PenCapStyle.RoundCap))
        self.setFlag(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.tag_background = QtWidgets.QGraphicsRectItem(self)
        self.tag_background.setBrush(QtGui.QColor("white"))
        self.tag_background.setPen(QtGui.QPen(QtGui.QColor(LINE), 1))
        self.label = QtWidgets.QGraphicsSimpleTextItem("", self)
        self.label.setFont(card_font(11))
        self.label.setBrush(QtGui.QColor(MUTED))
        self.tag_background.setZValue(2)
        self.label.setZValue(3)
        if target is not None:  # a wire still being dragged has no end yet
            self.update_path()

    def update_path(self, end: QtCore.QPointF | None = None) -> None:
        a = self.source.center()
        b = end if end is not None else self.target.center()
        reach = max(50.0, abs(b.x() - a.x()) / 2)
        path = QtGui.QPainterPath(a)
        path.cubicTo(a.x() + reach, a.y(), b.x() - reach, b.y(), b.x(), b.y())
        self.setPath(path)
        middle = path.pointAtPercent(0.5)
        text = self.label.text()
        self.label.setVisible(bool(text))
        self.tag_background.setVisible(bool(text))
        bounds = self.label.boundingRect()
        self.label.setPos(middle.x() - bounds.width() / 2, middle.y() - bounds.height() / 2)
        self.tag_background.setRect(middle.x() - bounds.width() / 2 - 5, middle.y() - bounds.height() / 2 - 2,
                                    bounds.width() + 10, bounds.height() + 4)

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
        painter.setPen(QtGui.QPen(QtGui.QColor(DOTS), 2))
        step = 20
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


class PipelineEditor(SidePanel):
    """Library, canvas and bottom strip, built into the main window below the table.

    ``window`` is the main window, which runs the finished pipeline. :attr:`closed` is emitted by
    the close button; the window then hides the builder (the diagram is kept).
    """

    saved = Signal()  # a saved transformation was changed (the gallery refreshes)

    def __init__(self, window, parent=None):
        super().__init__(window, "Transformation Builder", parent)
        self.pipeline = Pipeline()
        self.edit_slug: str | None = None  # set while a saved transformation is being edited
        self.node_items: dict[int, NodeItem] = {}
        self.wires: list[WireItem] = []
        self.entries: list[dict] = []
        # tools in the title row --------------------------------------------------------------------
        tools = [tool_button("Tidy up", "Lay the blocks out left to right", self.tidy),
                 tool_button("Open…", "Open a saved pipeline (.json)", self.open_dialog),
                 tool_button("Save…", "Save this pipeline (.json)", self.save_dialog),
                 tool_button("Clear", "Remove every block", self.clear)]
        self.save_block = tool_button("Save as my transformation…", "Turn this diagram into one new block in the library",
                                      self.save_transformation_dialog)
        self.header_row_buttons = tools[1:]  # Open, Save, Clear: not while editing a saved block
        position = self.header_row.indexOf(self.close_button)
        for offset, button in enumerate(tools + [self.save_block]):
            self.header_row.insertWidget(position + offset, button)
        self.header_row.insertSpacing(position + len(tools), 8)
        # library | canvas --------------------------------------------------------------------------
        library = QtWidgets.QWidget()
        left = QtWidgets.QVBoxLayout(library)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(4)
        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Search blocks…")
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName("Search blocks")
        self.library = QtWidgets.QTreeWidget()
        self.library.setObjectName("SideList")
        self.library.setHeaderHidden(True)
        self.library.setIndentation(10)
        self.library.setIconSize(QtCore.QSize(40, 26))
        self.library.setRootIsDecorated(True)
        self.library.setAccessibleName("Blocks")
        self.library.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        hint = QtWidgets.QLabel("Double-click or Enter adds a block.")
        hint.setObjectName("Muted")
        left.addWidget(self.search)
        left.addWidget(self.library, 1)
        left.addWidget(hint)
        library.setMinimumWidth(170)
        self.scene = PipelineScene(self)
        self.view = QtWidgets.QGraphicsView(self.scene)
        self.view.setObjectName("Canvas")
        self.view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QtWidgets.QGraphicsView.DragMode.RubberBandDrag)
        self.view.setAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignTop)
        self.view.setAccessibleName("Pipeline canvas")
        self.split = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
        self.split.setChildrenCollapsible(False)
        self.split.addWidget(library)
        self.split.addWidget(self.view)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes([230, 900])
        state = self._settings().value("pipeline/split")
        if state is not None:
            self.split.restoreState(state)
        self.split.splitterMoved.connect(lambda *_a: self._settings().setValue("pipeline/split", self.split.saveState()))
        self.body.addWidget(self.split, 1)
        # code line: the same sequence as function calls, editable --------------------------------------
        code_row = QtWidgets.QHBoxLayout()
        code_row.setSpacing(6)
        code_label = QtWidgets.QLabel("Code")
        code_label.setObjectName("Muted")
        code_label.setToolTip("The sequence as function calls. Edit it here and press Apply code, or edit the "
                              "diagram: each one changes the other.")
        self.code_box = QtWidgets.QPlainTextEdit()
        self.code_box.setObjectName("Formula")
        self.code_box.setFixedHeight(52)
        self.code_box.setPlaceholderText('Write the sequence as calls, for example  plot(x, normalize(y))')
        self.code_box.setAccessibleName("Code")
        self.code_box.setToolTip("One call per line: plot(x, normalize(y))   d = derivative(y, x)\n"
                                 "x and y are the columns with those roles; other columns by name (in quotes if "
                                 "the name has spaces).")
        self.apply_code_button = tool_button("Apply code", "Rebuild the diagram from this code (Ctrl+Shift+Return)",
                                             self.apply_code)
        self._code_dirty = False
        self._setting_code = False
        self.code_box.textChanged.connect(self._code_typed)
        code_row.addWidget(code_label)
        code_row.addWidget(self.code_box, 1)
        code_row.addWidget(self.apply_code_button)
        self.body.addLayout(code_row)
        apply_key = QtGui.QShortcut(QtGui.QKeySequence("Ctrl+Shift+Return"), self.code_box)
        apply_key.setContext(QtCore.Qt.ShortcutContext.WidgetShortcut)
        apply_key.activated.connect(self.apply_code)
        # bottom strip: equation, copy, status, keep, run ---------------------------------------------
        strip = QtWidgets.QHBoxLayout()
        strip.setSpacing(6)
        self.formula_box = QtWidgets.QPlainTextEdit()
        self.formula_box.setObjectName("Formula")
        self.formula_box.setReadOnly(True)
        self.formula_box.setFixedHeight(48)
        self.formula_box.setPlaceholderText("The calculation will be written here as an equation.")
        self.formula_box.setAccessibleName("Equation")
        strip.addWidget(self.formula_box, 3)
        copies = QtWidgets.QVBoxLayout()
        copies.setSpacing(2)
        for text, latex, tip in (("Copy", False, "Copy the equation"), ("LaTeX", True, "Copy the equation as LaTeX")):
            copies.addWidget(tool_button(text, tip, lambda latex=latex: self.copy_formula(latex)))
        strip.addLayout(copies)
        self.message = QtWidgets.QLabel("Add a block from the library to begin.")
        self.message.setObjectName("StatusChip")
        self.message.setWordWrap(True)
        self.message.setFixedHeight(48)
        self.message.setAlignment(QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft)
        strip.addWidget(self.message, 2)
        run_box = QtWidgets.QVBoxLayout()
        run_box.setSpacing(2)
        self.keep = QtWidgets.QCheckBox("Keep in-between columns")
        self.keep.setChecked(True)
        self.keep.setToolTip("Untick to keep only the final results; numbers and columns that only feed another "
                             "block are removed.")
        self.run_button = QtWidgets.QPushButton("Run")
        self.run_button.setProperty("primary", True)
        self.run_button.setToolTip("Import, calculate, plot and export (Ctrl+Return)")
        self.run_button.clicked.connect(self.run)
        run_box.addWidget(self.keep)
        run_box.addWidget(self.run_button)
        strip.addLayout(run_box)
        self.body.addLayout(strip)
        run_key = QtGui.QShortcut(QtGui.QKeySequence("Ctrl+Return"), self)
        run_key.setContext(QtCore.Qt.ShortcutContext.WidgetWithChildrenShortcut)
        run_key.activated.connect(lambda: self.run() if self.run_button.isEnabled() else None)
        self.library.itemActivated.connect(self._block_chosen)
        self.library.customContextMenuRequested.connect(self._library_menu)
        self.library.itemExpanded.connect(lambda _i: self._remember_open())
        self.library.itemCollapsed.connect(lambda _i: self._remember_open())
        self.search.textChanged.connect(self._search_changed)
        self.search.installEventFilter(self)
        self.fill_library()
        self.refresh()

    def _settings(self) -> QtCore.QSettings:
        return QtCore.QSettings("PhysLab", "PhysPlot")

    def done(self, result=0) -> None:
        """The close button: hide the builder (the window brings the lower panels back)."""
        self.closed.emit()
        self.hide()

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
                        "tip": "Read the data from a file when the pipeline runs", "face": "In",
                        "accent": ACCENTS["data"]})
        for spec in module_specs():
            accent = ACCENTS["mine"] if spec.name.startswith(pl.CUSTOM_PREFIX) else (
                ACCENTS["plugin"] if (spec.category == "Plugins" or pl.is_plugin(spec.name)) else ACCENTS["math"])
            entries.append({"category": library_category(spec), "kind": "module", "key": spec.name,
                            "label": nice_label(spec), "tip": f"{pcode.signature(spec)}\n{spec.help or spec.label}", "face": face_of(spec),
                            "accent": accent})
        if self.edit_slug:  # a saved block keeps its defined inputs and outputs: no data, plot or export blocks
            entries = [e for e in entries if e["kind"] not in ("column", "import", "plot", "export")]
            return entries
        entries.append({"category": "Outputs", "kind": "plot", "key": "", "label": "Plot (optional)",
                        "tip": "Draw one column against another", "face": "Plot", "accent": ACCENTS["plot"]})
        entries.append({"category": "Outputs", "kind": "export", "key": "", "label": "Export data",
                        "tip": "Save the table to a file", "face": "Out", "accent": ACCENTS["data"]})
        return entries

    def category_names(self) -> list[str]:
        """The library's categories, top to bottom."""
        return [self.library.topLevelItem(i).text(0) for i in range(self.library.topLevelItemCount())]

    def _open_categories(self) -> set[str]:
        value = self._settings().value("pipeline/open", None)
        if value is None:
            return {"Sources"}
        if isinstance(value, str):
            value = [value] if value else []
        return {str(v) for v in value}

    def _remember_open(self) -> None:
        if self.search.text().strip():
            return  # a search opens every category; that is not a choice to remember
        opened = [self.library.topLevelItem(i).text(0) for i in range(self.library.topLevelItemCount())
                  if self.library.topLevelItem(i).isExpanded()]
        self._settings().setValue("pipeline/open", opened)

    def fill_library(self) -> None:
        self.entries = self.library_entries()
        present = {e["category"] for e in self.entries}
        names = [c for c in LIB_ORDER if c in present] + sorted(present - set(LIB_ORDER))
        opened = self._open_categories()
        self.library.blockSignals(True)
        self.library.clear()
        for name in names:
            group = QtWidgets.QTreeWidgetItem([name])
            font = group.font(0)
            font.setBold(True)
            group.setFont(0, font)
            group.setFlags(QtCore.Qt.ItemFlag.ItemIsEnabled)
            self.library.addTopLevelItem(group)
            for entry in (e for e in self.entries if e["category"] == name):
                item = QtWidgets.QTreeWidgetItem([entry["label"]])
                item.setIcon(0, block_icon(entry["face"], entry["accent"]))
                item.setData(0, QtCore.Qt.ItemDataRole.UserRole, entry)
                item.setToolTip(0, f"{entry['label']}\n{entry['tip']}" if entry["tip"] != entry["label"] else entry["tip"])
                group.addChild(item)
            group.setExpanded(name in opened)
        self.library.blockSignals(False)
        if self.search.text().strip():
            self._search_changed(self.search.text())

    def _search_changed(self, text: str) -> None:
        words = text.lower().split()
        opened = self._open_categories()
        for i in range(self.library.topLevelItemCount()):
            group = self.library.topLevelItem(i)
            shown = 0
            for j in range(group.childCount()):
                child = group.child(j)
                entry = child.data(0, QtCore.Qt.ItemDataRole.UserRole)
                hit = all(w in f"{entry['label']} {entry['tip']} {entry['category']}".lower() for w in words)
                child.setHidden(not hit)
                shown += hit
            group.setHidden(shown == 0)
            self.library.blockSignals(True)
            group.setExpanded(bool(words) or group.text(0) in opened)
            self.library.blockSignals(False)

    def visible_entries(self) -> list[dict]:
        """The blocks the library shows now (after the search)."""
        found = []
        for i in range(self.library.topLevelItemCount()):
            group = self.library.topLevelItem(i)
            for j in range(group.childCount()):
                if not group.isHidden() and not group.child(j).isHidden():
                    found.append(group.child(j).data(0, QtCore.Qt.ItemDataRole.UserRole))
        return found

    def eventFilter(self, watched, event):  # noqa: N802 (Qt name)
        if watched is getattr(self, "search", None) and event.type() == QtCore.QEvent.Type.KeyPress:
            if event.key() == QtCore.Qt.Key.Key_Down:
                self.library.setFocus()
                first = next((self.library.topLevelItem(i).child(j) for i in range(self.library.topLevelItemCount())
                              for j in range(self.library.topLevelItem(i).childCount())
                              if not self.library.topLevelItem(i).isHidden()
                              and not self.library.topLevelItem(i).child(j).isHidden()), None)
                if first is not None:
                    self.library.setCurrentItem(first)
                return True
            if event.key() in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter) and self.search.text().strip():
                found = self.visible_entries()
                if found:
                    self.add_block(found[0]["kind"], found[0]["key"])
                return True
        return super().eventFilter(watched, event)

    def _block_chosen(self, item, _column=0) -> None:
        entry = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        if entry:
            self.add_block(entry["kind"], entry["key"])

    def _library_menu(self, point) -> None:
        item = self.library.itemAt(point)
        entry = item.data(0, QtCore.Qt.ItemDataRole.UserRole) if item is not None else None
        if not entry or not str(entry["key"]).startswith(pl.CUSTOM_PREFIX):
            return
        menu = QtWidgets.QMenu(self)
        action = menu.addAction(f"Delete “{entry['label']}” from my transformations")
        action.triggered.connect(lambda _c=False: self.delete_transformation(entry["key"]))
        menu.exec(self.library.viewport().mapToGlobal(point))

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
        item = self.node_items.get(node_id)
        if item is not None:
            self.view.ensureVisible(item, 20, 20)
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
        shown = [n for n in pipeline.nodes if not pipeline.nodes[n].get("hidden")]
        widths: dict[int, float] = {}
        for node_id in shown:
            item = self.node_items.get(node_id)
            level = depth.get(node_id, 0)
            widths[level] = max(widths.get(level, 0.0), item.card_width if item else CARD_W)
        lefts, x = {}, 24.0
        for level in sorted(widths):
            lefts[level] = x
            x += widths[level] + 80
        stacks: dict[int, float] = {}
        for node_id in sorted(shown, key=lambda n: (depth.get(n, 0), n)):
            level = depth.get(node_id, 0)
            y = stacks.get(level, 20.0)
            item = self.node_items.get(node_id)
            stacks[level] = y + (item.rect().height() if item else 120) + 24
            pipeline.nodes[node_id]["pos"] = [lefts[level], y]
            if item is not None:
                item.setPos(lefts[level], y)
        self.update_wires()
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-20, -20, 40, 40))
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
                continue  # from a picked column: shown in the field, not as a wire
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
        self._code_dirty = False
        self.pipeline = Pipeline()
        self.scene.clear()
        self.node_items, self.wires = {}, []
        self.scene.drag = None
        self.refresh()

    # live values and status ----------------------------------------------------------------

    def _say(self, text: str, ok: bool = True, full: str = "") -> None:
        self.message.setText(text)
        self.message.setToolTip(full or text)
        self.message.setProperty("ok", "true" if ok else "false")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)

    def refresh(self, keep_boxes: bool = False) -> None:
        """Show the first value on every wire, the printed equation, and what is still missing."""
        for item in self.node_items.values():
            item.sync_io()
        frame = self.window_.state.dataframe
        if self.edit_slug:  # no table: show the values of a few sample numbers on the wires
            import pandas as pd

            names = [self.pipeline.nodes[n]["column"] for n in self.pipeline.input_nodes()]
            frame = pd.DataFrame({name: [float(i + 1) * (k + 1) for i in range(5)] for k, name in enumerate(names)})
        values, error = self.pipeline.preview(frame) if frame is not None else ({}, "Load data first.")
        for wire in self.wires:
            array = values.get((wire.edge[0], wire.edge[1]))
            wire.label.setText(f"{array[0]:.6g}" if array is not None and len(array) else "")
            wire.update_path()
        problems = self.pipeline.problems()
        if not self.pipeline.nodes:
            self._say("Add a block from the library to begin.")
        elif problems:
            more = f" (+{len(problems) - 1} more; hover to read them)" if len(problems) > 1 else ""
            self._say(problems[0] + more, ok=False, full="\n".join(problems))
        elif error:
            self._say(error, ok=False)
        elif self.edit_slug:
            self._say("Ready. Press Save changes.")
        else:
            self._say("Ready. Press Run.")
        self.formula_box.setPlainText("\n".join(self.formula_lines()) if not problems else "")
        self.show_code()
        self.run_button.setEnabled(bool(self.pipeline.nodes) and not problems and not error)
        self.save_block.setEnabled(not problems and not error and bool(self.pipeline.results()))

    # the code line ---------------------------------------------------------------------------------

    def _roles(self) -> dict[str, str]:
        """``{'x': column, 'y': column ...}`` from the table's column roles."""
        try:
            return {str(role).lower(): column for column, role in self.window_.state.roles.items()
                    if role and str(role).lower() not in ("ignore", "")}
        except Exception:
            return {}

    def _all_columns(self) -> list[str]:
        frame = self.window_.state.dataframe
        return [str(c) for c in frame.columns] if frame is not None else []

    def code_text(self) -> str:
        try:
            return pcode.to_code(self.pipeline, self._all_columns(), self._roles())
        except Exception:
            return ""

    def show_code(self) -> None:
        """Write the diagram as code, unless the user has typed changes that are not applied yet."""
        if self._code_dirty:
            return
        text = self.code_text()
        if text != self.code_box.toPlainText():
            self._setting_code = True
            self.code_box.setPlainText(text)
            self._setting_code = False

    def _code_typed(self) -> None:
        if not self._setting_code:
            self._code_dirty = True
            self.apply_code_button.setProperty("primary", True)
            self.apply_code_button.style().unpolish(self.apply_code_button)
            self.apply_code_button.style().polish(self.apply_code_button)

    def apply_code(self) -> bool:
        """Rebuild the diagram from the code line. On a mistake nothing changes and the message says what to fix."""
        text = self.code_box.toPlainText()
        try:
            pipeline = pcode.from_code(text, self._all_columns(), self._roles())
        except pcode.CodeError as exc:
            self._say(str(exc), ok=False)
            return False
        self._code_dirty = False
        self.apply_code_button.setProperty("primary", False)
        self.apply_code_button.style().unpolish(self.apply_code_button)
        self.apply_code_button.style().polish(self.apply_code_button)
        self.load(pipeline)
        return True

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
            self.fill_library()
            names = ", ".join(added) if added else "none"
            self._say(f"Done. {len(added)} new column(s); hover to read their names." if len(added) > 1
                      else f"Done. New columns: {names}", full=f"New columns: {names}")

    def save_transformation(self, name: str, help: str = "") -> str:
        """Save the diagram as the block ``name``; it appears in the library at once."""
        module = pl.save_custom(self.pipeline, name, help)
        self.fill_library()
        return module

    def edit_custom(self, item: dict) -> None:
        """Open the saved transformation ``item`` for editing: its inputs and outputs stay as defined.

        There is no data, plot or export here; *Save changes* writes it back under the same name.
        """
        self.edit_slug = item["slug"]
        self.edit_name = item["name"]
        self.edit_help = item.get("help", "")
        self.load(Pipeline.from_json(json.dumps(item["pipeline"]), check_modules=False))
        title = f"Edit transformation: {item['name']}"
        self.setWindowTitle(title)
        self.title_label.setText(title)
        for widget in (self.run_button, self.keep, *self.header_row_buttons):
            widget.hide()
        self.save_block.setText("Save changes")
        self.save_block.setToolTip("Write the changes back to this transformation (everywhere it is used)")
        self.fill_library()
        self.refresh()
        self._say("Change the blocks between the inputs and the results, then press Save changes.")

    def save_changes(self) -> bool:
        try:
            pl.save_custom(self.pipeline, self.edit_name, self.edit_help)
        except ValueError as exc:
            self._say(str(exc), ok=False)
            return False
        self._say(f"Saved. “{self.edit_name}” is updated.")
        self.saved.emit()
        return True

    def save_transformation_dialog(self) -> None:
        if self.edit_slug:
            self.save_changes()
            return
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
