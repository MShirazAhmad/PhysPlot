"""Column header with a units row under each column name.

The central table's header shows two rows: the column name on top and, under a thin line,
its unit written the mathematical way (``\\mu A`` → μA, ``cm^-1`` → cm⁻¹; see
:mod:`physplot.core.units`). The unit is the text in brackets at the end of the column
name, so ``Current (\\mu A)`` shows *Current* over *μA*, plots label their axes with it, and
renaming or setting the unit is recorded in the protocol like any rename.

Double-clicking the units row emits :attr:`UnitHeaderView.unit_double_clicked`; the name
row keeps its double-click-to-rename behaviour.
"""

from __future__ import annotations

from physplot.core.units import unit_html
from physplot.qt_compat import QtCore, QtGui, QtWidgets, Signal

UNIT_PLACEHOLDER = "unit"


class UnitHeaderView(QtWidgets.QHeaderView):
    """Horizontal header that paints a units row below each column name."""

    unit_double_clicked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(QtCore.Qt.Orientation.Horizontal, parent)
        self._units: list[str | None] = []
        self._placeholders: list[bool] = []
        self.setSectionsClickable(True)
        self.setHighlightSections(True)
        self.setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter | QtCore.Qt.AlignmentFlag.AlignTop)

    def set_units(self, units: list[str | None], placeholders: list[bool] | None = None) -> None:
        """Set the unit of each column (``None`` for none) and repaint.

        :param placeholders: Per column, whether to show a faint *unit* hint when it has no
            unit (named columns), so the units row reads as a row people can fill in.
        """
        self._units = list(units)
        self._placeholders = list(placeholders or [False] * len(self._units))
        self.updateGeometries()
        self.viewport().update()

    def unit(self, section: int) -> str | None:
        return self._units[section] if 0 <= section < len(self._units) else None

    def _unit_document(self, section: int) -> QtGui.QTextDocument:
        document = QtGui.QTextDocument()
        document.setDocumentMargin(0)
        font = QtGui.QFont(self.font())
        font.setBold(False)
        document.setDefaultFont(font)
        unit = self.unit(section)
        if unit:
            document.setHtml(f"<span>{unit_html(unit)}</span>")
        elif 0 <= section < len(self._placeholders) and self._placeholders[section]:
            document.setHtml(f"<span style='color:#cbd5e1;'><i>{UNIT_PLACEHOLDER}</i></span>")
        return document

    def _name_height(self) -> int:
        return self.fontMetrics().height() + 10

    def sectionSizeFromContents(self, logical_index: int) -> QtCore.QSize:  # noqa: N802 (Qt name)
        size = super().sectionSizeFromContents(logical_index)
        unit_width = int(self._unit_document(logical_index).idealWidth()) + 16
        height = self._name_height() + self.fontMetrics().height() + 8
        return QtCore.QSize(max(size.width(), unit_width), max(size.height(), height))

    def paintSection(self, painter: QtGui.QPainter, rect: QtCore.QRect, logical_index: int) -> None:  # noqa: N802
        painter.save()
        super().paintSection(painter, rect, logical_index)
        painter.restore()
        if not rect.isValid():
            return
        top = rect.top() + self._name_height()
        painter.save()
        painter.setPen(QtGui.QPen(QtGui.QColor("#e2e8f0")))
        painter.drawLine(rect.left() + 3, top, rect.right() - 3, top)
        document = self._unit_document(logical_index)
        if not document.isEmpty():
            width = document.idealWidth()
            height = document.size().height()
            x = rect.left() + max(2, (rect.width() - width) / 2)
            y = top + max(1, (rect.bottom() - top - height) / 2)
            painter.setClipRect(rect.adjusted(1, 0, -1, 0))
            painter.translate(x, y)
            document.drawContents(painter)
        painter.restore()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt name)
        position = event.position().toPoint() if hasattr(event, "position") else event.pos()
        section = self.logicalIndexAt(position)
        if section >= 0 and position.y() > self._name_height():
            self.unit_double_clicked.emit(section)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
