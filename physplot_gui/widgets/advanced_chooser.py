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


class CodeDialog(QtWidgets.QDialog):
    """The recorded steps as Python, for people who want to read or change them."""

    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self.setWindowTitle("The steps as code")
        self.resize(640, 520)
        layout = QtWidgets.QVBoxLayout(self)
        note = QtWidgets.QLabel("This is the same list of steps, written as Python. Change it and press "
                                "<b>Use this code</b> to replace the steps.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.editor = QtWidgets.QPlainTextEdit(window.sequence_code_text())
        layout.addWidget(self.editor, 1)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.StandardButton.Close)
        use = buttons.addButton("Use this code", QtWidgets.QDialogButtonBox.ButtonRole.AcceptRole)
        use.clicked.connect(self._use)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _use(self) -> None:
        try:
            self.window_.apply_sequence_code(self.editor.toPlainText())
        except Exception as exc:
            self.window_._error("These steps could not be read", exc)
            return
        self.accept()


class AdvancedChooser(GalleryBase):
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
            ("clear", "Forget all steps", "Recipes", "clear", "Clear the recorded steps (the table stays as it is).",
             win.clear_recording),
            ("code", "Read or edit the code", "Code", "code", "The steps as Python, for people who want to change them.",
             lambda: CodeDialog(win).exec()),
        ]
        tiles = [Tile(f"adv|{key}", label, category, glyph_icon(icon), tip, payload=run)
                 for key, label, category, icon, tip, run in actions]
        for number, row in enumerate(win.state.timeline):
            detail = row.get("details") or ""
            tiles.append(Tile(f"step|{number}", f"{number + 1}. {row.get('action', '')}", "Steps so far",
                              glyph_icon(str(number + 1), "#0b8a5f"),
                              (detail + "\n\n" if detail else "") + (row.get("code") or "")
                              + "\n\nClick to run again from this step. Right-click to delete it.",
                              payload=lambda n=number: win.rerun_from_timeline_step(n)))
        self.set_tiles(tiles, pinned=ORDER)

    def _same_on_folder(self) -> None:
        win = self.window_
        source = QtWidgets.QFileDialog.getExistingDirectory(win, "Folder with the files to process")
        if not source:
            return
        target = QtWidgets.QFileDialog.getExistingDirectory(win, "Folder where the results go (one folder per file)")
        if target:
            win.run_bulk_workflow({"input_folder": source, "output_folder": target, "workflow_file": ""})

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
