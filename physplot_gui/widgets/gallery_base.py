"""What the Plot Gallery and the Transformation Gallery share.

Both look like Origin's picker: categories on the left, big pictures on the right. This base adds
the parts that make such a window quick to use for a beginner:

* a **search box** (type "log" and every matching tile, from every category, is shown);
* **Recently used** and **Favourites** categories (right-click a tile to pin it);
* tiles that are **greyed out with the reason** in their tooltip;
* the window **remembers its size and the last category**;
* **keyboard**: type to search, Down arrow into the tiles, Enter to choose.

Subclasses give the tiles (:meth:`set_tiles`) and say what a choice does (:meth:`tile_chosen`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from physplot.qt_compat import QtCore, QtGui, QtWidgets

FAVOURITES = "★ Favourites"
RECENT = "Recently used"
MAX_RECENT = 12


@dataclass
class Tile:
    key: str
    label: str
    category: str
    icon: QtGui.QIcon
    tip: str = ""
    enabled: bool = True
    reason: str = ""
    payload: object = None
    extra: dict = field(default_factory=dict)


class GalleryBase(QtWidgets.QDialog):
    """Two-pane picker with search, recents, favourites and remembered size. ``kind`` names its settings."""

    ICON = QtCore.QSize(96, 72)
    GRID_EXTRA = QtCore.QSize(36, 58)

    def __init__(self, title: str, kind: str, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setWindowTitle(title)
        self.resize(900, 560)
        self.tiles: list[Tile] = []
        self.pinned: list[str] = []  # categories subclasses show first (for example "Suggested")
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.categories = QtWidgets.QListWidget()
        self.categories.setFixedWidth(210)
        self.categories.setStyleSheet(
            "QListWidget{border:none;background:#f3f4f6;font-size:14px;}"
            "QListWidget::item{padding:9px 8px;}"
            "QListWidget::item:selected{background:#4f81bd;color:white;}")
        right = QtWidgets.QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        top = QtWidgets.QHBoxLayout()
        top.setContentsMargins(10, 8, 10, 4)
        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Search (for example: log, histogram, ratio)")
        self.search.setClearButtonEnabled(True)
        top.addWidget(self.search, 1)
        self.top_row = top
        right.addLayout(top)
        self.grid = QtWidgets.QListWidget()
        self.grid.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.grid.setIconSize(self.ICON)
        self.grid.setGridSize(QtCore.QSize(self.ICON.width() + self.GRID_EXTRA.width(),
                                           self.ICON.height() + self.GRID_EXTRA.height()))
        self.grid.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.grid.setMovement(QtWidgets.QListView.Movement.Static)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(4)
        self.grid.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        self.grid.setStyleSheet("QListWidget{border:none;background:white;}"
                                "QListWidget::item:hover{background:#e6f0fb;}"
                                "QListWidget::item:selected{background:#cfe0f5;color:black;}")
        right.addWidget(self.grid, 1)
        self.detail = QtWidgets.QFrame()
        self.detail.setStyleSheet("QFrame#detail{border-top:1px solid #d0d7de;background:#fafbfc;}")
        self.detail.setObjectName("detail")
        self.detail_layout = QtWidgets.QVBoxLayout(self.detail)
        self.detail.hide()
        right.addWidget(self.detail)
        outer.addWidget(self.categories)
        outer.addLayout(right, 1)

        self.categories.currentTextChanged.connect(self._category_changed)
        self.search.textChanged.connect(self._search_changed)
        self.search.installEventFilter(self)
        self.grid.itemClicked.connect(self._item_chosen)
        self.grid.itemActivated.connect(self._item_chosen)
        self.grid.customContextMenuRequested.connect(self._tile_menu)
        geometry = self._settings().value(f"gallery/{kind}/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)

    # settings --------------------------------------------------------------------------------

    def _settings(self) -> QtCore.QSettings:
        return QtCore.QSettings("PhysLab", "PhysPlot")

    def _list(self, name: str) -> list[str]:
        value = self._settings().value(f"gallery/{self.kind}/{name}", [])
        if isinstance(value, str):
            value = [value] if value else []
        return [str(v) for v in (value or [])]

    def _store(self, name: str, values: list[str]) -> None:
        self._settings().setValue(f"gallery/{self.kind}/{name}", values)

    @property
    def favourites(self) -> list[str]:
        return self._list("favourites")

    @property
    def recent(self) -> list[str]:
        return self._list("recent")

    def record_use(self, key: str) -> None:
        recent = [k for k in self.recent if k != key]
        self._store("recent", ([key] + recent)[:MAX_RECENT])

    def toggle_favourite(self, key: str) -> None:
        favourites = self.favourites
        favourites = [k for k in favourites if k != key] if key in favourites else favourites + [key]
        self._store("favourites", favourites)
        self.rebuild_categories(keep=self.categories.currentItem().text() if self.categories.currentItem() else None)

    # tiles -----------------------------------------------------------------------------------

    def set_tiles(self, tiles: list[Tile], pinned: list[str] | None = None) -> None:
        self.tiles = list(tiles)
        self.pinned = list(pinned or [])
        remembered = self._settings().value(f"gallery/{self.kind}/category")
        self.rebuild_categories(keep=str(remembered) if remembered else None)

    def rebuild_categories(self, keep: str | None = None) -> None:
        self.categories.blockSignals(True)
        self.categories.clear()
        names = []
        if self.favourites:
            names.append(FAVOURITES)
        if self.recent:
            names.append(RECENT)
        names += [p for p in self.pinned if any(t.category == p for t in self.tiles)]
        for tile in self.tiles:
            if tile.category not in names:
                names.append(tile.category)
        for name in names:
            self.categories.addItem(name)
        self.categories.blockSignals(False)
        row = names.index(keep) if keep in names else 0
        if names:
            self.categories.setCurrentRow(row)
            self._category_changed(names[row])

    def tiles_of(self, category: str) -> list[Tile]:
        by_key = {t.key: t for t in self.tiles}
        if category == FAVOURITES:
            return [by_key[k] for k in self.favourites if k in by_key]
        if category == RECENT:
            return [by_key[k] for k in self.recent if k in by_key]
        return [t for t in self.tiles if t.category == category]

    def _category_changed(self, name: str) -> None:
        if name and not self.search.text().strip():
            self._settings().setValue(f"gallery/{self.kind}/category", name)
            self.fill_grid(self.tiles_of(name))

    def matches(self, text: str) -> list[Tile]:
        words = text.lower().split()
        found = []
        for tile in self.tiles:
            haystack = f"{tile.label} {tile.tip} {tile.category}".lower()
            if all(word in haystack for word in words):
                found.append(tile)
        return found

    def _search_changed(self, text: str) -> None:
        if text.strip():
            self.fill_grid(self.matches(text))
        elif self.categories.currentItem() is not None:
            self.fill_grid(self.tiles_of(self.categories.currentItem().text()))

    def fill_grid(self, tiles: list[Tile]) -> None:
        self.grid.clear()
        favourites = set(self.favourites)
        for tile in tiles:
            text = ("★ " if tile.key in favourites else "") + tile.label
            item = QtWidgets.QListWidgetItem(tile.icon, text)
            item.setData(QtCore.Qt.ItemDataRole.UserRole, tile.key)
            tip = tile.tip or tile.label
            if not tile.enabled:
                tip = f"Not available: {tile.reason}\n{tip}" if tile.reason else f"Not available\n{tip}"
                item.setFlags(item.flags() & ~QtCore.Qt.ItemFlag.ItemIsEnabled)
            item.setToolTip(tip)
            item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter | QtCore.Qt.AlignmentFlag.AlignTop)
            self.grid.addItem(item)

    def tile_for(self, item) -> Tile | None:
        key = item.data(QtCore.Qt.ItemDataRole.UserRole)
        return next((t for t in self.tiles if t.key == key), None)

    def _item_chosen(self, item) -> None:
        tile = self.tile_for(item)
        if tile is not None and tile.enabled:
            self.tile_chosen(tile)

    def tile_chosen(self, tile: Tile) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def _tile_menu(self, point) -> None:
        item = self.grid.itemAt(point)
        tile = self.tile_for(item) if item is not None else None
        if tile is None:
            return
        menu = QtWidgets.QMenu(self)
        pinned = tile.key in self.favourites
        action = menu.addAction("Remove from favourites" if pinned else "Add to favourites")
        action.triggered.connect(lambda _c=False: self.toggle_favourite(tile.key))
        menu.exec(self.grid.viewport().mapToGlobal(point))

    # keyboard ---------------------------------------------------------------------------------

    def eventFilter(self, watched, event):  # noqa: N802 (Qt name)
        if watched is self.search and event.type() == QtCore.QEvent.Type.KeyPress:
            if event.key() == QtCore.Qt.Key.Key_Down and self.grid.count():
                self.grid.setFocus()
                self.grid.setCurrentRow(0)
                return True
            if event.key() in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter):
                for row in range(self.grid.count()):
                    item = self.grid.item(row)
                    if item.flags() & QtCore.Qt.ItemFlag.ItemIsEnabled:
                        self._item_chosen(item)
                        break
                return True
        return super().eventFilter(watched, event)

    def done(self, result) -> None:
        self._settings().setValue(f"gallery/{self.kind}/geometry", self.saveGeometry())
        super().done(result)
