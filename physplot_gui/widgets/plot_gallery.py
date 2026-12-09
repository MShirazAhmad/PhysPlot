"""Clickable plot-type gallery for Simple Mode's **3. Plotter Module** panel.

Replaces the *Plotter Module*, *Category* and *Plot Type* menus with one picture per plot
type, grouped on tabs: the Basic Plotter's gallery categories first (*Lines & bars*,
*Statistics*, ...), then one tab per other plotter module (*Overlay Plotter*, ...).
Clicking a picture emits :attr:`PlotGallery.plot_chosen` with the plotter id and plot
type; the panel then fills in the column roles and draws the plot straight away, so no
*Generate Plot* click is needed.

The pictures are the PNG files in ``physplot_gui/style/plot_icons/`` made by
``scripts/make_plot_type_icons.py`` (``<plotter_id>__<plot_type>.png``). A plot type
without one, for example from a personal plotter module, gets a plain placeholder.
"""

from __future__ import annotations

from pathlib import Path

from physplot.qt_compat import QtCore, QtGui, QtWidgets, Signal

ICON_DIR = Path(__file__).resolve().parents[1] / "style" / "plot_icons"
ICON_SIZE = QtCore.QSize(64, 48)

#: Short tab names for the Basic Plotter's gallery categories.
SHORT_CATEGORY_NAMES = {
    "Lines, bars and markers": "Lines & bars",
    "Statistics": "Statistics",
    "Images, contours and fields": "Images & contours",
    "Pie and polar charts": "Pie & polar",
    "3D plotting": "3D",
    "Specialty plots": "Specialty",
    "Presets": "Presets",
}


def plot_type_icon(plotter_id: str, plot_type: str) -> QtGui.QIcon:
    """Return the gallery picture for a plot type, or a placeholder with its name."""
    for name in (f"{plotter_id}__{plot_type}.png", f"basic__{plot_type}.png"):
        path = ICON_DIR / name
        if path.exists():
            return QtGui.QIcon(str(path))
    pixmap = QtGui.QPixmap(ICON_SIZE * 2)
    pixmap.fill(QtGui.QColor("#f8fafc"))
    painter = QtGui.QPainter(pixmap)
    painter.setPen(QtGui.QPen(QtGui.QColor("#94a3b8"), 2))
    painter.drawRect(pixmap.rect().adjusted(1, 1, -2, -2))
    font = painter.font()
    font.setPointSize(14)
    painter.setFont(font)
    painter.setPen(QtGui.QColor("#475569"))
    painter.drawText(
        pixmap.rect().adjusted(6, 6, -6, -6),
        int(QtCore.Qt.AlignmentFlag.AlignCenter) | int(QtCore.Qt.TextFlag.TextWordWrap),
        plot_type.replace("_", " "),
    )
    painter.end()
    return QtGui.QIcon(pixmap)


def display_name(plot_type: str) -> str:
    """Name shown under a picture: the plot-type id with spaces (``fill between``)."""
    return plot_type.replace("_", " ")


class PlotGallery(QtWidgets.QWidget):
    """Tabs of plot-type pictures; a click emits ``plot_chosen(plotter_id, plot_type)``.

    Fill it with :meth:`set_groups`. :meth:`set_current` highlights the plot type in use
    without emitting anything.
    """

    plot_chosen = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._groups: list[dict] = []
        self._current: tuple[str, str] | None = None
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        self.tabs = QtWidgets.QTabBar()
        self.tabs.setExpanding(False)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setDrawBase(False)
        self.tabs.setElideMode(QtCore.Qt.TextElideMode.ElideNone)
        self.tabs.currentChanged.connect(self._show_group)
        self.icons = QtWidgets.QListWidget()
        self.icons.setObjectName("PlotGallery")
        self.icons.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.icons.setFlow(QtWidgets.QListView.Flow.LeftToRight)
        self.icons.setWrapping(False)
        self.icons.setMovement(QtWidgets.QListView.Movement.Static)
        self.icons.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.icons.setIconSize(ICON_SIZE)
        self.icons.setGridSize(QtCore.QSize(ICON_SIZE.width() + 40, ICON_SIZE.height() + 30))
        self.icons.setWordWrap(True)
        self.icons.setUniformItemSizes(True)
        self.icons.setHorizontalScrollMode(QtWidgets.QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.icons.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.icons.setFixedHeight(ICON_SIZE.height() + 30 + 18)
        self.icons.itemClicked.connect(self._item_clicked)
        self.setMinimumWidth(285)
        layout.addWidget(self.tabs)
        layout.addWidget(self.icons)

    def set_groups(self, groups: list[dict]) -> None:
        """Show ``groups``: ``[{"name", "plotter_id", "types": [{"id", "label", "description"}]}]``.

        The open tab stays open when a tab of the same name still exists.
        """
        previous = self.tabs.tabText(self.tabs.currentIndex()) if self.tabs.count() else None
        self._groups = [group for group in groups if group.get("types")]
        self.tabs.blockSignals(True)
        while self.tabs.count():
            self.tabs.removeTab(0)
        for group in self._groups:
            index = self.tabs.addTab(SHORT_CATEGORY_NAMES.get(group["name"], group["name"]).replace("&", "&&"))
            self.tabs.setTabToolTip(index, group["name"])
        names = [self.tabs.tabText(i) for i in range(self.tabs.count())]
        self.tabs.setCurrentIndex(names.index(previous) if previous in names else 0)
        self.tabs.blockSignals(False)
        self._show_group(self.tabs.currentIndex())

    def groups(self) -> list[dict]:
        return list(self._groups)

    def set_current(self, plotter_id: str | None, plot_type: str | None) -> None:
        """Highlight ``plot_type`` of ``plotter_id`` when it is on the open tab."""
        self._current = (plotter_id, plot_type) if plotter_id and plot_type else None
        self._highlight()

    def show_plot_type(self, plotter_id: str, plot_type: str) -> bool:
        """Open the tab holding ``plot_type`` of ``plotter_id`` and highlight it."""
        for index, group in enumerate(self._groups):
            if group["plotter_id"] == plotter_id and any(t["id"] == plot_type for t in group["types"]):
                self.tabs.setCurrentIndex(index)
                self.set_current(plotter_id, plot_type)
                return True
        return False

    def click(self, plotter_id: str, plot_type: str) -> bool:
        """Act as if the user clicked ``plot_type`` (used by tests and menu commands)."""
        if not self.show_plot_type(plotter_id, plot_type):
            return False
        self.plot_chosen.emit(plotter_id, plot_type)
        return True

    def _show_group(self, index: int) -> None:
        self.icons.clear()
        if not 0 <= index < len(self._groups):
            return
        group = self._groups[index]
        for entry in group["types"]:
            item = QtWidgets.QListWidgetItem(plot_type_icon(group["plotter_id"], entry["id"]), display_name(entry["id"]))
            item.setData(QtCore.Qt.ItemDataRole.UserRole, (group["plotter_id"], entry["id"]))
            tip = [entry.get("label") or entry["id"]]
            if entry.get("description"):
                tip.append(entry["description"])
            if entry.get("hint"):
                tip.append(entry["hint"])
            tip.append("Click to draw this plot.")
            item.setToolTip("\n".join(tip))
            item.setTextAlignment(int(QtCore.Qt.AlignmentFlag.AlignHCenter | QtCore.Qt.AlignmentFlag.AlignTop))
            self.icons.addItem(item)
        self._highlight()

    def _highlight(self) -> None:
        self.icons.blockSignals(True)
        self.icons.clearSelection()
        for row in range(self.icons.count()):
            item = self.icons.item(row)
            if self._current and tuple(item.data(QtCore.Qt.ItemDataRole.UserRole)) == self._current:
                item.setSelected(True)
                self.icons.scrollToItem(item)
        self.icons.blockSignals(False)

    def _item_clicked(self, item: QtWidgets.QListWidgetItem) -> None:
        plotter_id, plot_type = item.data(QtCore.Qt.ItemDataRole.UserRole)
        self._current = (plotter_id, plot_type)
        self.plot_chosen.emit(plotter_id, plot_type)
