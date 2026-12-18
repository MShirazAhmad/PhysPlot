"""The Advanced group of the sidebar, in the same gallery look as File, Transform and Plot.

Categories (in the sidebar under *Steps and repeat*): **Repeat** (run all steps again, do the same on a folder),
**Recipes** (save, open or clear the steps), **Steps so far** (one tile per recorded step; right-click to run
again from it or delete it) and **Code** (read or change the steps as Python). Each tile calls a routine of the
main window.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui, QtWidgets

from physplot_gui.widgets.gallery_base import GalleryBase, Tile
from physplot_gui.widgets.transform_chooser import TILE

MODULE_ID = "physplot_gui.widgets.advanced_chooser"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

ORDER = ["Repeat", "Recipes", "Steps so far", "Code"]


def glyph_icon(kind: str, accent: str = "#0b65d8") -> QtGui.QIcon:
    """A tile picture: a rounded card with a line drawing for the action."""
    pixmap = QtGui.QPixmap(TILE * 2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    p = QtGui.QPainter(pixmap)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    p.setPen(QtGui.QPen(QtGui.QColor("#cfcfcf"), 2))
    p.setBrush(QtGui.QColor("#ffffff"))
    p.drawRoundedRect(pixmap.rect().adjusted(3, 3, -3, -3), 16, 16)
    w, h = pixmap.width(), pixmap.height()
    pen = QtGui.QPen(QtGui.QColor(accent), 5)
    pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
    cx, cy = w / 2, h / 2
    pt = QtCore.QPointF

    def poly(points, closed=False):
        path = QtGui.QPainterPath(pt(*points[0]))
        for x, y in points[1:]:
            path.lineTo(x, y)
        if closed:
            path.closeSubpath()
        p.drawPath(path)

    if kind == "play":
        poly([(cx - 14, cy - 20), (cx + 22, cy), (cx - 14, cy + 20)], True)
    elif kind == "folder":
        poly([(cx - 30, cy - 18), (cx - 10, cy - 18), (cx - 4, cy - 10), (cx + 30, cy - 10), (cx + 30, cy + 22),
              (cx - 30, cy + 22)], True)
        poly([(cx - 4, cy + 2), (cx + 14, cy + 2)])
        poly([(cx + 8, cy - 4), (cx + 14, cy + 2), (cx + 8, cy + 8)])
    elif kind == "save":
        poly([(cx, cy - 24), (cx, cy + 8)])
        poly([(cx - 14, cy - 6), (cx, cy + 8), (cx + 14, cy - 6)])
        poly([(cx - 24, cy + 16), (cx - 24, cy + 26), (cx + 24, cy + 26), (cx + 24, cy + 16)])
    elif kind == "open":
        poly([(cx, cy + 14), (cx, cy - 18)])
        poly([(cx - 14, cy - 4), (cx, cy - 18), (cx + 14, cy - 4)])
        poly([(cx - 24, cy + 16), (cx - 24, cy + 26), (cx + 24, cy + 26), (cx + 24, cy + 16)])
    elif kind == "clear":
        poly([(cx - 18, cy - 18), (cx + 18, cy + 18)])
        poly([(cx + 18, cy - 18), (cx - 18, cy + 18)])
    elif kind == "code":
        poly([(cx - 8, cy - 18), (cx - 26, cy), (cx - 8, cy + 18)])
        poly([(cx + 8, cy - 18), (cx + 26, cy), (cx + 8, cy + 18)])
    else:  # a numbered step
        p.drawEllipse(pt(cx, cy), 26, 26)
        font = p.font()
        font.setBold(True)
        font.setPixelSize(34)
        p.setFont(font)
        p.drawText(QtCore.QRectF(cx - 26, cy - 26, 52, 52), int(QtCore.Qt.AlignmentFlag.AlignCenter), kind)
    p.end()
    return QtGui.QIcon(pixmap)


def step_title(number: int, row: dict, limit: int = 24) -> str:
    """A short name for step ``number`` (1-based): what it does, and to which column. The rest is in the hint."""
    action = str(row.get("action") or "Step").strip()
    detail = str(row.get("details") or "").strip()
    target = str(row.get("target") or "").strip()
    short = detail if detail and detail.lower() != action.lower() and len(detail) <= 24 else action
    if action == "File Loader":
        text = "Open file"
    elif action == "Generate Plot":
        text = detail.replace("Create ", "", 1) if detail and len(detail) <= 30 else action
    elif "->" in target:
        text = f"{short} {target.split('->')[0].strip()}"
    elif target and target not in ("Table", "Plotter Module") and target.lower() != short.lower():
        text = f"{short} {target}"
    else:
        text = short
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return f"{number}. {text}"


class CodeDialog(QtWidgets.QDialog):
    """The recorded steps, as blocks (edit, move, delete) or as Python code; one switch flips between them."""

    def __init__(self, window, mode: str = "blocks"):
        super().__init__(window)
        self.window_ = window
        self.setWindowTitle("Edit the steps")
        self.resize(660, 540)
        layout = QtWidgets.QVBoxLayout(self)
        switch = QtWidgets.QHBoxLayout()
        self.blocks_button = QtWidgets.QPushButton("Blocks")
        self.code_button = QtWidgets.QPushButton("Code")
        for button in (self.blocks_button, self.code_button):
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.setMinimumHeight(30)
            button.setStyleSheet("QPushButton:checked{background:#0b5fd9;color:white;border-color:#0b5fd9;font-weight:600;}")
            switch.addWidget(button)
        switch.addStretch(1)
        layout.addLayout(switch)
        self.blocks_button.setToolTip("See each step as a block: change its settings, move it or delete it.")
        self.code_button.setToolTip("The same steps written as Python, for people who want to type changes.")
        self.note = QtWidgets.QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.stack = QtWidgets.QStackedWidget()
        layout.addWidget(self.stack, 1)

        blocks = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(blocks)
        row.setContentsMargins(0, 0, 0, 0)
        self.block_list = QtWidgets.QListWidget()
        self.block_list.itemDoubleClicked.connect(lambda _item: self._edit())
        row.addWidget(self.block_list, 1)
        side = QtWidgets.QVBoxLayout()
        self.edit_button = QtWidgets.QPushButton("Change settings…")
        self.up_button = QtWidgets.QPushButton("Move up")
        self.down_button = QtWidgets.QPushButton("Move down")
        self.delete_button = QtWidgets.QPushButton("Delete")
        self.toggle_button = QtWidgets.QPushButton("Turn off")
        self.undo_button = QtWidgets.QPushButton("Undo")
        self.toggle_button.setToolTip("Skip this step when the steps run, without deleting it. Turn it on again any time.")
        self.undo_button.setToolTip("Put the steps back as they were before the last change.")
        self.edit_button.clicked.connect(self._edit)
        self.up_button.clicked.connect(lambda: self._move(-1))
        self.down_button.clicked.connect(lambda: self._move(1))
        self.delete_button.clicked.connect(self._delete)
        self.toggle_button.clicked.connect(self._toggle)
        self.undo_button.clicked.connect(self._undo)
        for button in (self.edit_button, self.up_button, self.down_button, self.toggle_button, self.delete_button,
                       self.undo_button):
            side.addWidget(button)
        side.addStretch(1)
        row.addLayout(side)
        self.stack.addWidget(blocks)

        self.editor = QtWidgets.QPlainTextEdit()
        self.stack.addWidget(self.editor)

        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Close)
        self.use_button = buttons.addButton("Use this code", QtWidgets.QDialogButtonBox.ButtonRole.AcceptRole)
        self.use_button.clicked.connect(self._use)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.blocks_button.clicked.connect(lambda: self.set_mode("blocks"))
        self.code_button.clicked.connect(lambda: self.set_mode("code"))
        self.block_list.currentRowChanged.connect(lambda _row: self._enable())
        self._mode = None
        self.set_mode(mode)

    def set_mode(self, mode: str) -> None:
        if self._mode == "code" and mode == "blocks" and self.editor.document().isModified():
            try:
                self.window_.apply_sequence_code(self.editor.toPlainText())
            except Exception as exc:
                self.window_._error("These steps could not be read", exc)
                self.code_button.setChecked(True)
                return
        self._mode = mode
        (self.code_button if mode == "code" else self.blocks_button).setChecked(True)
        if mode == "code":
            self.editor.setPlainText(self.window_.sequence_code_text())
            self.editor.document().setModified(False)
            self.stack.setCurrentWidget(self.editor)
            self.note.setText("The same steps, written as Python. Change it and press <b>Use this code</b> to replace the steps.")
        else:
            self.fill_blocks()
            self.stack.setCurrentIndex(0)
            self.note.setText("Each block is one step. Double-click a block to change its settings; "
                              "moving or deleting a block runs the steps again.")
        self.use_button.setVisible(mode == "code")

    def fill_blocks(self, select: int = 0) -> None:
        self.block_list.clear()
        for number, row in enumerate(self.window_.state.timeline):
            detail = row.get("details") or ""
            off = self.window_.timeline_row_enabled(row) is False
            target = row.get("target") or ""
            item = QtWidgets.QListWidgetItem(f"{number + 1}.  {row.get('action', '')}" + (f"  -  {detail}" if detail else "")
                                             + (f"   [{target}]" if target and target not in ("Table", "Plotter Module") else "")
                                             + ("   (turned off)" if off else ""))
            if off:
                item.setForeground(QtGui.QColor("#8a94a6"))
                font = item.font()
                font.setStrikeOut(True)
                item.setFont(font)
            self.block_list.addItem(item)
        if self.block_list.count():
            self.block_list.setCurrentRow(min(select, self.block_list.count() - 1))
        self._enable()

    def _enable(self) -> None:
        n, count = self.block_list.currentRow(), self.block_list.count()
        has = 0 <= n < count
        self.edit_button.setEnabled(has)
        self.delete_button.setEnabled(has)
        enabled = self.window_.timeline_row_enabled(self.window_.state.timeline[n]) if has else None
        self.toggle_button.setEnabled(enabled is not None)
        self.toggle_button.setText("Turn on" if enabled is False else "Turn off")
        self.undo_button.setEnabled(self.window_.can_undo_steps())
        self.up_button.setEnabled(has and self.window_.can_move_timeline_row(n, -1))
        self.down_button.setEnabled(has and self.window_.can_move_timeline_row(n, 1))

    def _edit(self) -> None:
        n = self.block_list.currentRow()
        if n >= 0:
            self.window_.edit_timeline_step(n)
            self.fill_blocks(n)

    def _move(self, delta: int) -> None:
        n = self.block_list.currentRow()
        if n >= 0:
            self.window_.move_timeline_row(n, delta)
            self.fill_blocks(n + delta)

    def _toggle(self) -> None:
        n = self.block_list.currentRow()
        if n >= 0:
            row = self.window_.state.timeline[n]
            self.window_.set_timeline_row_enabled(n, self.window_.timeline_row_enabled(row) is False)
            self.fill_blocks(n)

    def _undo(self) -> None:
        if self.window_.undo_steps():
            self.fill_blocks(self.block_list.currentRow())

    def _delete(self) -> None:
        n = self.block_list.currentRow()
        if n >= 0:
            self.window_.delete_timeline_step(n)
            self.fill_blocks(n)

    def _use(self) -> None:
        try:
            self.window_.apply_sequence_code(self.editor.toPlainText())
        except Exception as exc:
            self.window_._error("These steps could not be read", exc)
            return
        self.editor.document().setModified(False)
        self.accept()


class AdvancedChooser(GalleryBase):
    GRID_EXTRA = QtCore.QSize(52, 66)  # room for three lines of label under the icon

    def __init__(self, window, parent=None):
        super().__init__("Steps and repeat", "recipe", parent, window=window)
        self.search.setPlaceholderText("Search (run, folder, save, code…)")
        self.build()

    def build(self) -> None:
        win = self.window_
        actions = [
            ("run", "Run all steps again", "Repeat", "play", "Do every recorded step again on the table, from the first.",
             win.apply_current_sequence),
            ("folder", "Do the same on a folder", "Repeat", "folder",
             "Pick a folder of files: every file gets the same steps and its own result folder.", self._same_on_folder),
            ("save", "Save these steps", "Recipes", "save", "Save the steps as a recipe file to use again later.",
             win.save_workflow),
            ("open", "Open a recipe", "Recipes", "open", "Load saved steps; they replace the ones recorded now.",
             win.open_workflow),
            ("undo", "Undo the last change", "Recipes", "clear", "Put the steps back as they were before the last change "
             "(delete, move, edit, turn off, code or forget).", win.undo_steps),
            ("clear", "Forget all steps", "Recipes", "clear", "Clear the recorded steps (the table stays as it is).",
             win.clear_recording),
            ("code", "Edit the steps (blocks or code)", "Code", "code",
             "Change, move or delete steps as blocks, or switch to the steps written as Python.",
             lambda: CodeDialog(win).exec()),
        ]
        tiles = [Tile(f"adv|{key}", label, category, glyph_icon(icon), tip,
                      enabled=(win.can_undo_steps() if key == "undo" else bool(win.state.pp.workflow) if key in ("run", "folder", "save", "clear") else True),
                      reason=("nothing to undo yet" if key == "undo" else "there are no recorded steps yet"),
                      payload=run)
                 for key, label, category, icon, tip, run in actions]
        for number, row in enumerate(win.state.timeline):
            detail = row.get("details") or ""
            tiles.append(Tile(f"step|{number}", step_title(number + 1, row), "Steps so far",
                              glyph_icon(str(number + 1), "#0b8a5f"),
                              (detail + "\n\n" if detail else "") + (row.get("code") or "")
                              + "\n\nClick to run again from this step. Right-click to delete it.",
                              payload=lambda n=number: win.rerun_from_timeline_step(n)))
        self.set_tiles(tiles, pinned=ORDER)

    def _same_on_folder(self) -> None:
        from physplot_gui.widgets.folder_run import FolderRunDialog

        dialog = FolderRunDialog(self.window_)
        self._folder_dialog = dialog
        dialog.show()

    def _tile_menu(self, point) -> None:
        item = self.grid.itemAt(point)
        tile = self.tile_for(item) if item is not None else None
        if tile is None or not tile.key.startswith("step|"):
            super()._tile_menu(point)
            return
        number = int(tile.key.split("|")[1])
        menu = QtWidgets.QMenu(self)
        menu.addAction("Run again from this step").triggered.connect(
            lambda _c=False: self.window_.rerun_from_timeline_step(number))
        menu.addAction("Delete this step").triggered.connect(
            lambda _c=False: self.window_.delete_timeline_step(number))
        menu.exec(self.grid.viewport().mapToGlobal(point))

    def tile_chosen(self, tile: Tile) -> None:
        self.record_use(tile.key)
        tile.payload()
