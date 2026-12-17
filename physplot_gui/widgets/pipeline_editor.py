"""*Transform > Pipeline Builder...*: join columns and modules with wires, then run them all.

Left: the data's columns and every module (built-in, plugin, several-column), double-click to put
one on the canvas. Canvas: drag from a round output dot on the right of a box to an input dot on
the left of another to wire them; the wire shows the first value passing through. Select a box to
set its value or the names of its new columns; Delete removes the selected box or wire. *Run* adds
one new column per module output (the in-between columns are kept and named after their module)
and records ordinary protocol steps. The model is :mod:`physplot.core.pipeline`.
"""

from __future__ import annotations

from physplot.core.pipeline import VALUE_PARAMS, Pipeline, find_spec, module_specs
from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.transform_chooser import FRIENDLY, numeric_columns

BOX_W, BOX_H, PORT_R, ROW = 150, 46, 7, 22
COLORS = {"column": "#4a4a4a", "module": "#3b3586"}
PORT_COLORS = ["#4a8ad8", "#4aa07a", "#d8643a", "#b88a30", "#9a6ad8"]


def nice_label(spec) -> str:
    return FRIENDLY.get(spec.name, FRIENDLY.get(spec.label, spec.label))


class PortItem(QtWidgets.QGraphicsEllipseItem):
    def __init__(self, node, index: int, is_output: bool, color: str):
        super().__init__(-PORT_R, -PORT_R, 2 * PORT_R, 2 * PORT_R, node)
        self.node, self.index, self.is_output = node, index, is_output
        self.setBrush(QtGui.QColor(color))
        self.setPen(QtGui.QPen(QtGui.QColor("#ffffff"), 1.2))
        self.setZValue(3)
        self.setCursor(QtCore.Qt.CursorShape.CrossCursor)

    def center(self) -> QtCore.QPointF:
        return self.scenePos()


class NodeItem(QtWidgets.QGraphicsRectItem):
    """A box: a column (outputs only) or a module (inputs on the left, outputs on the right)."""

    def __init__(self, editor, node_id: int):
        self.editor, self.node_id = editor, node_id
        node = editor.pipeline.nodes[node_id]
        inputs, outputs = editor.pipeline.inputs_of(node_id), editor.pipeline.outputs_of(node_id)
        rows = max(len(inputs), len(outputs), 1)
        super().__init__(0, 0, BOX_W, 44 + rows * ROW - 6)
        self.setBrush(QtGui.QColor(COLORS[node["kind"]]))
        self.setPen(QtGui.QPen(QtGui.QColor("#9aa0b8"), 1.2))
        self.setFlags(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setPos(*node["pos"])
        self.setZValue(2)  # boxes (and their dots) above the wires so a wired dot can still be grabbed
        if node["kind"] == "column":
            title, sub = node["column"], "column"
        else:
            spec = find_spec(node["name"])
            title, sub = nice_label(spec), spec.help or spec.label
        self.title = QtWidgets.QGraphicsSimpleTextItem(title, self)
        self.title.setBrush(QtGui.QColor("#f2f2f2"))
        font = self.title.font()
        font.setBold(True)
        self.title.setFont(font)
        self.title.setPos(10, 4)
        self.subtitle = QtWidgets.QGraphicsSimpleTextItem(self._subtitle(sub), self)
        self.subtitle.setBrush(QtGui.QColor("#c3c6dd"))
        self.subtitle.setPos(10, 22)
        self.subtitle.setVisible(len(inputs) <= 1)  # two-input boxes show their input names there instead
        self.in_ports = [PortItem(self, i, False, PORT_COLORS[i % 5]) for i in range(len(inputs))]
        self.out_ports = [PortItem(self, i, True, PORT_COLORS[(i + 1) % 5]) for i in range(len(outputs))]
        for i, port in enumerate(self.in_ports):
            port.setPos(0, 32 + i * ROW)
            label = QtWidgets.QGraphicsSimpleTextItem(inputs[i], self)
            label.setBrush(QtGui.QColor("#c3c6dd"))
            label.setScale(0.8)
            label.setPos(10, 24 + i * ROW)
        for i, port in enumerate(self.out_ports):
            port.setPos(BOX_W, 32 + i * ROW)
        self.setToolTip(self._tip(node))

    def _subtitle(self, sub: str) -> str:
        node = self.editor.pipeline.nodes[self.node_id]
        if node["kind"] == "module" and node.get("value") is not None:
            return f"{VALUE_PARAMS[node['name']][0]} = {node['value']:g}"
        return sub[:22]

    def _tip(self, node) -> str:
        return "Column of the data" if node["kind"] == "column" else (find_spec(node["name"]).help or "Module")

    def refresh_text(self) -> None:
        node = self.editor.pipeline.nodes[self.node_id]
        if node["kind"] == "module":
            spec = find_spec(node["name"])
            self.subtitle.setText(self._subtitle(spec.help or spec.label))

    def itemChange(self, change, value):  # noqa: N802 (Qt name)
        if change == QtWidgets.QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self.editor.pipeline.nodes[self.node_id]["pos"] = [self.pos().x(), self.pos().y()]
            self.editor.update_wires()
        return super().itemChange(change, value)


class WireItem(QtWidgets.QGraphicsPathItem):
    def __init__(self, edge, source: PortItem, target: PortItem | None):
        super().__init__()
        self.edge, self.source, self.target = edge, source, target
        self.setZValue(1)
        color = PORT_COLORS[source.index % 5 if not source.is_output else (source.index + 1) % 5]
        self.setPen(QtGui.QPen(QtGui.QColor(color), 3))
        self.setFlag(QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.label = QtWidgets.QGraphicsSimpleTextItem("", self)
        self.label.setBrush(QtGui.QColor("#f2f2f2"))
        self.label.setScale(0.85)
        self.label.setZValue(2)
        if target is not None:  # a wire still being dragged has no end yet
            self.update_path()

    def update_path(self, end: QtCore.QPointF | None = None) -> None:
        a = self.source.center()
        b = end if end is not None else self.target.center()
        dx = max(40.0, abs(b.x() - a.x()) / 2)
        path = QtGui.QPainterPath(a)
        path.cubicTo(a.x() + dx, a.y(), b.x() - dx, b.y(), b.x(), b.y())
        self.setPath(path)
        mid = path.pointAtPercent(0.5)
        self.label.setPos(mid.x() - self.label.boundingRect().width() * 0.42, mid.y() - 18)


class PipelineScene(QtWidgets.QGraphicsScene):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.drag: WireItem | None = None
        self.setBackgroundBrush(QtGui.QColor("#23252b"))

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
    """Pipeline canvas. ``window`` is the main window, which runs the finished pipeline."""

    def __init__(self, window, parent=None):
        super().__init__(parent or window)
        self.window_ = window
        self.pipeline = Pipeline()
        self.node_items: dict[int, NodeItem] = {}
        self.wires: list[WireItem] = []
        self.setWindowTitle("Pipeline Builder")
        self.resize(1100, 640)
        outer = QtWidgets.QHBoxLayout(self)
        left = QtWidgets.QVBoxLayout()
        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Search modules and columns")
        self.search.setClearButtonEnabled(True)
        self.palette = QtWidgets.QTreeWidget()
        self.palette.setHeaderHidden(True)
        self.palette.setFixedWidth(240)
        left.addWidget(QtWidgets.QLabel("Double-click to add to the canvas:"))
        left.addWidget(self.search)
        left.addWidget(self.palette, 1)
        self.props = QtWidgets.QGroupBox("Selected box")
        self.props_form = QtWidgets.QFormLayout(self.props)
        left.addWidget(self.props)
        outer.addLayout(left)
        right = QtWidgets.QVBoxLayout()
        self.scene = PipelineScene(self)
        self.view = QtWidgets.QGraphicsView(self.scene)
        self.view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QtWidgets.QGraphicsView.DragMode.RubberBandDrag)
        right.addWidget(self.view, 1)
        self.message = QtWidgets.QLabel("Drag from a round dot on the right of a box to a dot on the left of another.")
        self.message.setWordWrap(True)
        right.addWidget(self.message)
        self.keep = QtWidgets.QCheckBox("Keep the in-between columns")
        self.keep.setChecked(True)
        self.keep.setToolTip("Untick to keep only the final results; the columns that only feed another module are removed.")
        right.addWidget(self.keep)
        row = QtWidgets.QHBoxLayout()
        for text, slot in (("Save...", self.save_dialog), ("Open...", self.open_dialog), ("Clear", self.clear)):
            button = QtWidgets.QPushButton(text)
            button.clicked.connect(slot)
            row.addWidget(button)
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
        self.palette.itemDoubleClicked.connect(self._palette_chosen)
        self.search.textChanged.connect(self.fill_palette)
        self.scene.selectionChanged.connect(self.show_properties)
        self.fill_palette()

    # palette ---------------------------------------------------------------------------------

    def fill_palette(self, text: str = "") -> None:
        self.palette.clear()
        words = text.lower().split()
        frame = self.window_.state.dataframe
        columns = numeric_columns(frame)
        groups: dict[str, list] = {"Columns of the data": [("column", c, c, "") for c in columns]}
        for spec in module_specs():
            groups.setdefault(spec.category, []).append(("module", spec.name, nice_label(spec), spec.help))
        for name, entries in groups.items():
            shown = [e for e in entries if all(w in f"{e[2]} {e[3]} {name}".lower() for w in words)]
            if not shown:
                continue
            parent = QtWidgets.QTreeWidgetItem([name])
            self.palette.addTopLevelItem(parent)
            for kind, key, label, tip in shown:
                child = QtWidgets.QTreeWidgetItem([label])
                child.setData(0, QtCore.Qt.ItemDataRole.UserRole, (kind, key))
                child.setToolTip(0, tip or label)
                parent.addChild(child)
            parent.setExpanded(True if words or name == "Columns of the data" else False)

    def _palette_chosen(self, item, _column=0) -> None:
        data = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        if data:
            self.add_node(*data)

    # nodes and wires -------------------------------------------------------------------------

    def _free_position(self, kind: str) -> tuple[float, float]:
        count = sum(1 for n in self.pipeline.nodes.values() if n["kind"] == kind)
        return (20.0, 20.0 + 70 * count) if kind == "column" else (260.0 + 40 * (count % 5), 20.0 + 90 * count % 420)

    def add_node(self, kind: str, key: str) -> int:
        pos = self._free_position(kind)
        node_id = self.pipeline.add_column(key, pos) if kind == "column" else self.pipeline.add_module(key, pos)
        self._add_item(node_id)
        self.refresh()
        return node_id

    def _add_item(self, node_id: int) -> None:
        item = NodeItem(self, node_id)
        self.scene.addItem(item)
        self.node_items[node_id] = item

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
                and not isinstance(self.focusWidget(), QtWidgets.QLineEdit):
            self.remove_selected()
            return
        super().keyPressEvent(event)

    def clear(self) -> None:
        self.pipeline = Pipeline()
        self.scene.clear()
        self.node_items, self.wires = {}, []
        self.scene.drag = None
        self.refresh()

    # live values and status ------------------------------------------------------------------

    def refresh(self) -> None:
        """Show the first value on every wire and say what is still missing."""
        frame = self.window_.state.dataframe
        values, error = self.pipeline.preview(frame) if frame is not None else ({}, "Load data first.")
        for wire in self.wires:
            array = values.get((wire.edge[0], wire.edge[1]))
            wire.label.setText(f"{array[0]:.6g}" if array is not None and len(array) else "")
            wire.update_path()
        problems = self.pipeline.problems()
        lines = self.pipeline.formulas()
        for node_id, item in self.node_items.items():
            node = self.pipeline.nodes[node_id]
            if node["kind"] == "module":
                item.setToolTip(f"{self.pipeline.expression(node_id, 0)}")
        if problems:
            text = " ".join(problems)
        elif error:
            text = error
        else:
            text = "Ready: press Run pipeline.\n" + "\n".join(lines)
        self.message.setText(text)
        self.message.setStyleSheet("color:#b42318;" if (error or problems) else "")
        self.run_button.setEnabled(not problems and not error)

    def show_properties(self) -> None:
        while self.props_form.rowCount():
            self.props_form.removeRow(0)
        selected = [i for i in self.scene.selectedItems() if isinstance(i, NodeItem)]
        if len(selected) != 1:
            return
        item = selected[0]
        node = self.pipeline.nodes[item.node_id]
        if node["kind"] != "module":
            self.props_form.addRow(QtWidgets.QLabel("A column of your data."))
            return
        spec = find_spec(node["name"])
        if node["name"] in VALUE_PARAMS:
            box = QtWidgets.QDoubleSpinBox()
            box.setRange(-1e12, 1e12)
            box.setDecimals(6)
            box.setValue(node["value"])
            box.valueChanged.connect(lambda v, n=node, it=item: (n.__setitem__("value", v), it.refresh_text(), self.refresh()))
            self.props_form.addRow("Value:", box)
        names = self.pipeline.output_names(self.window_.state.dataframe.columns)
        for port, label in enumerate(spec.outputs):
            edit = QtWidgets.QLineEdit(node["outputs"][port] or "")
            edit.setPlaceholderText(names.get((item.node_id, port), ""))
            edit.textChanged.connect(lambda text, n=node, p=port: n["outputs"].__setitem__(p, text.strip() or None))
            self.props_form.addRow(f"New column ({label}):" if len(spec.outputs) > 1 else "New column name:", edit)

    # run, save, open ------------------------------------------------------------------------

    def run(self) -> None:
        added = self.window_.apply_pipeline(self.pipeline, keep_intermediate=self.keep.isChecked())
        if added:
            self.message.setText(f"Added {len(added)} column(s): {', '.join(added)}")
            self.refresh()

    def load(self, pipeline: Pipeline) -> None:
        self.clear()
        self.pipeline = pipeline
        for node_id in pipeline.nodes:
            self._add_item(node_id)
        self.rebuild_wires()
        self.refresh()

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
