"""*Plot > Plot Gallery...*: pick a plot the way Origin does.

Categories on the left, big pictures on the right (see :mod:`gallery_base` for search, recents,
favourites and the remembered size). On top of that this window:

* puts **Suggested for your data** first (the plots that suit the loaded columns);
* **greys out** a plot whose columns the data cannot supply, and says why in its tooltip;
* can draw **the pictures from your own data** (tick *Show my data in the pictures*).

Clicking a picture draws that plot at once and closes the window.
"""

from __future__ import annotations

import pandas as pd

from physplot.qt_compat import QtCore, QtGui, QtWidgets
from physplot_gui.widgets.gallery_base import GalleryBase, Tile
from physplot_gui.widgets.plot_gallery import SHORT_CATEGORY_NAMES, plot_type_icon
from physplot_gui.widgets.start_here import suggest_plots

SUGGESTED = "Suggested for your data"
#: Roles whose columns must be numbers (the others are names or groups).
NUMERIC_ROLES = {"X", "Y", "Y2", "Z", "U", "V", "W", "X Error", "Y Error"}
THUMB = QtCore.QSize(96, 72)


def numeric_columns(frame: pd.DataFrame | None) -> list[str]:
    if frame is None:
        return []
    return [c for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c])]


def availability(info: dict | None, frame: pd.DataFrame | None) -> tuple[bool, str]:
    """Whether the data can supply the columns a plot needs, and if not, why."""
    if frame is None or not len(frame.columns):
        return False, "load some data first"
    if not info:
        return True, ""
    needed = [r for r in info["roles"] if r in NUMERIC_ROLES]
    have = len(numeric_columns(frame))
    if len(needed) > have:
        return False, f"needs {len(needed)} number columns ({', '.join(needed)}); your data has {have}"
    if any(r in ("Group", "Label", "Batch Key") for r in info["roles"]) and len(frame.columns) <= len(needed):
        return False, "needs an extra column of names or groups"
    return True, ""


class PlotChooser(GalleryBase):
    """``panel`` is the Simple Mode panel (it draws the chosen plot); ``window`` the main window."""

    def __init__(self, panel, parent=None):
        super().__init__("Plot Gallery", "plot", parent)
        self.panel = panel
        self.window_ = parent
        dataset = parent.state.pp.dataset if parent is not None else None
        self.frame = dataset.dataframe if dataset is not None else None
        self.live = QtWidgets.QCheckBox("Show my data in the pictures")
        self.live.setToolTip("Draw each picture with your own columns. Slower; the first pictures appear at once.")
        self.top_row.addWidget(self.live)
        self.live.toggled.connect(self._live_toggled)
        self._thumbs: dict[str, QtGui.QIcon] = {}
        self._queue: list[Tile] = []
        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._draw_next)
        self.build()

    def build(self) -> None:
        tiles = []
        suggested = {(p, t) for p, t, _title, _why in suggest_plots(self.frame)}
        for group in self.panel.gallery._groups:
            category = SHORT_CATEGORY_NAMES.get(group["name"], group["name"])
            for entry in group["types"]:
                plotter_id, plot_type = group["plotter_id"], entry["id"]
                label = str(entry.get("label") or plot_type).replace("_", " ")
                info = self.window_._plot_type_roles(plotter_id, plot_type) if self.window_ is not None else None
                ok, why = availability(info, self.frame)
                tip = str(entry.get("description") or label)
                if info:
                    tip += "\n" + self.window_._roles_hint(info)
                key = f"{plotter_id}|{plot_type}"
                tile = Tile(key, label, category, plot_type_icon(plotter_id, plot_type), tip, ok, why,
                            payload=(plotter_id, plot_type), extra={"info": info})
                tiles.append(tile)
                if (plotter_id, plot_type) in suggested and ok:
                    tiles.append(Tile(f"{key}|suggested", label, SUGGESTED, tile.icon, tip, True, "",
                                      payload=tile.payload, extra={"info": info}))
        self.set_tiles(tiles, pinned=[SUGGESTED])

    def tile_chosen(self, tile: Tile) -> None:
        plotter_id, plot_type = tile.payload
        self.record_use(f"{plotter_id}|{plot_type}")
        self.accept()
        self.panel._gallery_plot_chosen(plotter_id, plot_type)

    # pictures from the user's own data ----------------------------------------------------------

    def _live_toggled(self, on: bool) -> None:
        self._queue = []
        if on:
            self._queue = [t for t in self.tiles_of(self.categories.currentItem().text())
                           if t.enabled and t.key not in self._thumbs][:30] if self.categories.currentItem() else []
            self._timer.start(30)
        else:
            self._refill()

    def _refill(self) -> None:
        if self.search.text().strip():
            self._search_changed(self.search.text())
        elif self.categories.currentItem() is not None:
            self.fill_grid(self.tiles_of(self.categories.currentItem().text()))

    def fill_grid(self, tiles) -> None:
        if getattr(self, "live", None) is not None and self.live.isChecked():
            for tile in tiles:
                if tile.key in self._thumbs:
                    tile.icon = self._thumbs[tile.key]
        super().fill_grid(tiles)

    def _draw_next(self) -> None:
        if not self._queue or not self.live.isChecked():
            self._refill()
            return
        tile = self._queue.pop(0)
        icon = self._thumbnail(tile)
        if icon is not None:
            self._thumbs[tile.key] = icon
            tile.icon = icon
        self._refill() if not self._queue else None
        self._timer.start(10)

    def _thumbnail(self, tile: Tile) -> QtGui.QIcon | None:
        """The plot drawn from the user's columns in a small picture, or ``None`` when it cannot be drawn."""
        info = tile.extra.get("info")
        if not info or self.frame is None:
            return None
        try:
            from io import BytesIO

            import matplotlib.pyplot as plt

            from physplot import PhysPlot

            roles = [r for r in info["roles"] if r in NUMERIC_ROLES]
            if len(roles) != len(info["roles"]):
                return None
            columns = numeric_columns(self.frame)
            pp = PhysPlot()
            pp.load(self.frame.head(200).copy(), loader="dataframe", dataset_name="thumb")
            pp.set_roles(record=False, **{r.lower().replace(" ", ""): c for r, c in zip(roles, columns)})
            plotter_id, plot_type = tile.payload
            figure = pp.plot_with_module(plotter_id, plot_type, record=False)
            figure.set_size_inches(1.6, 1.2)
            for ax in figure.axes:
                ax.set_title("")
                ax.set_xlabel("")
                ax.set_ylabel("")
                ax.tick_params(labelbottom=False, labelleft=False, length=0)
                legend = ax.get_legend()
                if legend is not None:
                    legend.remove()
            buffer = BytesIO()
            figure.savefig(buffer, format="png", dpi=60)
            plt.close(figure)
            pixmap = QtGui.QPixmap()
            pixmap.loadFromData(buffer.getvalue(), "PNG")
            return QtGui.QIcon(pixmap)
        except Exception:
            return None
