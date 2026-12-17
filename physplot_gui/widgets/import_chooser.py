"""Step 1, *Import*: the same gallery as Transform and Plot, with categories.

Categories (shown in the sidebar under *1 Import*): **Open** (a file, a folder, a new table), **Text & sheets**
(CSV, TXT, Excel), **Instrument files** (XRD, nanoindentation ...), **Image analysis**, **Other formats** (plugins)
and **Export** (save the table, plot or steps). Clicking a tile starts that import or export at once.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui
from physplot_gui.widgets.gallery_base import GalleryBase, Tile
from physplot_gui.widgets.transform_chooser import TILE

MODULE_ID = "physplot_gui.widgets.import_chooser"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

ORDER = ["Open", "Text & sheets", "Instrument files", "Image analysis", "Other formats", "Export"]
#: Words in a loader's name -> its category.
KINDS = (("Text & sheets", ("csv", "txt", "excel", "text")),
         ("Image analysis", ("imagej", "image")),
         ("Instrument files", ("nano", "xrd", "rigaku", "jcamp", "oes", "ta instruments", "tga", "sem", "eds")))


def category_of_loader(name: str) -> str:
    low = name.lower()
    for category, words in KINDS:
        if any(word in low for word in words):
            return category
    return "Other formats"


def file_icon(tag: str, accent: str = "#0b65d8") -> QtGui.QIcon:
    """A page with a folded corner and the file type written on it."""
    pixmap = QtGui.QPixmap(TILE * 2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    p = QtGui.QPainter(pixmap)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    p.setPen(QtGui.QPen(QtGui.QColor("#cfcfcf"), 2))
    p.setBrush(QtGui.QColor("#ffffff"))
    p.drawRoundedRect(pixmap.rect().adjusted(3, 3, -3, -3), 16, 16)
    w, h = pixmap.width(), pixmap.height()
    page = QtCore.QRectF(w * 0.36, h * 0.14, w * 0.28, h * 0.72)
    fold = 14
    path = QtGui.QPainterPath()
    path.moveTo(page.left(), page.top())
    path.lineTo(page.right() - fold, page.top())
    path.lineTo(page.right(), page.top() + fold)
    path.lineTo(page.right(), page.bottom())
    path.lineTo(page.left(), page.bottom())
    path.closeSubpath()
    p.setPen(QtGui.QPen(QtGui.QColor(accent), 3))
    p.setBrush(QtGui.QColor("#f4f8ff"))
    p.drawPath(path)
    p.drawLine(QtCore.QPointF(page.right() - fold, page.top()), QtCore.QPointF(page.right() - fold, page.top() + fold))
    p.drawLine(QtCore.QPointF(page.right() - fold, page.top() + fold), QtCore.QPointF(page.right(), page.top() + fold))
    font = p.font()
    font.setBold(True)
    font.setPointSize(13 if len(tag) <= 4 else 10)
    p.setFont(font)
    p.setPen(QtGui.QColor(accent))
    p.drawText(page.adjusted(0, fold, 0, 0), int(QtCore.Qt.AlignmentFlag.AlignCenter), tag)
    p.end()
    return QtGui.QIcon(pixmap)


#: File types whose system icon is the real logo of the format (CSV grid, the Excel logo, text page). Other
#: types would show whatever program happens to own the extension, so they keep the drawn page with a tag.
SYSTEM_TYPES = {"csv", "txt", "xlsx", "xml"}
_SYSTEM_CACHE: dict[str, QtGui.QIcon | None] = {}
_TEMP: list = []


def system_icon(ext: str) -> QtGui.QIcon | None:
    """The tile for ``ext`` showing the operating system's own icon for that file type, or ``None``."""
    import os
    import tempfile

    from physplot.qt_compat import QtWidgets

    if ext not in SYSTEM_TYPES:
        return None
    if ext in _SYSTEM_CACHE:
        return _SYSTEM_CACHE[ext]
    icon = None
    try:
        if not _TEMP:
            _TEMP.append(tempfile.TemporaryDirectory(prefix="physplot_icons_"))
        path = os.path.join(_TEMP[0].name, f"example.{ext}")
        open(path, "w").close()  # the system gives the real type icon only for a file that exists
        found = QtWidgets.QFileIconProvider().icon(QtCore.QFileInfo(path))
        picture = found.pixmap(96, 96)
        if not picture.isNull():
            pixmap = QtGui.QPixmap(TILE * 2)
            pixmap.fill(QtCore.Qt.GlobalColor.transparent)
            p = QtGui.QPainter(pixmap)
            p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
            p.setPen(QtGui.QPen(QtGui.QColor("#cfcfcf"), 2))
            p.setBrush(QtGui.QColor("#ffffff"))
            p.drawRoundedRect(pixmap.rect().adjusted(3, 3, -3, -3), 16, 16)
            side = pixmap.height() - 22
            target = QtCore.QRectF((pixmap.width() - side) / 2, 11, side, side)
            p.drawPixmap(target, picture, QtCore.QRectF(picture.rect()))
            p.end()
            icon = QtGui.QIcon(pixmap)
    except Exception:
        icon = None
    _SYSTEM_CACHE[ext] = icon
    return icon


def _extension(name: str) -> str:
    low = name.lower()
    for word, ext in (("csv", "csv"), ("txt", "txt"), ("excel", "xlsx"), ("xrdml", "xml"), ("imagej", "csv")):
        if word in low:
            return ext
    return ""


def _tag(name: str) -> str:
    low = name.lower()
    for word, tag in (("csv", "CSV"), ("txt", "TXT"), ("excel", "XLSX"), ("xrdml", "XRDML"), ("rigaku", "RAS"),
                      ("xy", ".xy"), ("jcamp", "JDX"), ("nano", "Nano"), ("oes", "HRF"), ("imagej", "IJ"),
                      ("ta instruments", "TGA")):
        if word in low:
            return tag
    return name[:4].upper()


class ImportChooser(GalleryBase):
    """``window`` is the main window, which does the importing and saving."""

    def __init__(self, window, parent=None):
        super().__init__("File: import and export", "import", parent, window=window)
        self.search.setPlaceholderText("Search (csv, xrd, folder, excel…)")
        self.build()

    def build(self) -> None:
        win = self.window_
        actions = [
            ("open", "Open a data file", "Open", "OPEN", "Pick a file; PhysPlot chooses how to read it.",
             lambda: win.import_data("auto")),
            ("newtable", "Open into a new table", "Open", "NEW", "Open a file as a new table (Table2, Table3 ...).",
             win.import_into_new_table),
            ("folder", "Open a whole folder", "Open", "DIR", "Load every file of a folder, one after another.",
             win.import_folder),
            ("excel_tables", "Tables from an Excel file", "Open", "xlsx", "One table for every sheet of an Excel file.",
             win.import_tables_from_excel),
            ("save", "Save this table as a file", "Export", "csv", "CSV, Excel or text.",
             lambda: win.export_sheet(win._sheet_index)),
            ("save_all", "All tables in one Excel file", "Export", "xlsx", "Every table becomes one sheet.",
             win.export_all_tables),
            ("save_plot", "The plot as a picture", "Export", "PNG", "PNG, PDF or SVG of the plot on screen.",
             win.export_module_plot),
            ("save_steps", "The steps as a Python script", "Export", "PY", "Run the same steps again later.",
             win.save_workflow),
            ("save_folder", "Everything to a folder", "Export", "DIR",
             "Table, steps, fit and plot picture together.", win.export_data),
        ]
        tiles = [Tile(f"act|{key}", label, category,
                      system_icon(tag) or file_icon(tag, "#0b8a5f" if category == "Export" else "#0b65d8"),
                      tip, payload=run) for key, label, category, tag, tip, run in actions]
        for entry in win.backend_loader_entries():
            name = entry["display_name"]
            if not entry.get("enabled", True) or name.lower().startswith(("auto", "default", "dataframe")):
                continue
            short = name.replace(" Loader", "")
            tiles.append(Tile(f"loader|{name}", short, category_of_loader(name), system_icon(_extension(name)) or file_icon(_tag(name)),
                              f"Open a file and read it as: {name}.", payload=lambda e=entry: win.import_data(e)))
        self.set_tiles(tiles, pinned=ORDER)

    def tile_chosen(self, tile: Tile) -> None:
        self.record_use(tile.key)
        self.accept()
        tile.payload()
