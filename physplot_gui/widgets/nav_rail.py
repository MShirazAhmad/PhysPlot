"""The left navigation rail: a dark, collapsible sidebar with icon rows that expand to sub-actions.

Each tool row is a press-in (checkable) button: pressed shows the tool, released hides it. A row can
have sub-actions that appear under it while it is pressed. The chevron at the top folds the whole rail
down to icons only (remembered between runs). The window decides what each button opens; this widget
only draws and reports.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui, QtWidgets, Signal

OPEN_WIDTH, FOLDED_WIDTH = 208, 62
ICON = 22

STYLE = """
QFrame#NavRail { background: #ffffff; border: 1px solid #d8dde6; border-radius: 12px; }
QFrame#NavRail QLabel { background: transparent; }
QLabel#NavTitle { color: #0f172a; font-weight: 700; font-size: 14px; }
QLabel#NavSub { color: #64748b; font-size: 11px; }
QLabel#NavSection { color: #94a3b8; font-size: 10px; font-weight: 700; letter-spacing: 1px; padding-left: 6px; }
QPushButton#NavItem { text-align: left; padding: 9px 10px 9px 12px; border: none; border-radius: 8px;
                      background: transparent; color: #334155; font-weight: 600; }
QPushButton#NavItem:hover { background: #f1f5f9; }
QPushButton#NavItem:checked { background: #e6f0fd; color: #0b65d8; }
QPushButton#NavSubItem { text-align: left; min-height: 28px; max-height: 28px; padding: 0 10px; border: none; border-radius: 6px;
                         background: transparent; color: #64748b; }
QPushButton#NavSubItem:hover { background: #f1f5f9; color: #0b65d8; }
QPushButton#NavSubItem[current="true"] { background: #e6f0fd; color: #0b65d8; font-weight: 600; }
QPushButton#NavSubItem[indent="true"] { margin-left: 12px; font-size: 12px; min-height: 22px; max-height: 22px; }
QWidget#NavBody, QWidget#NavSubsBody { background: transparent; }
QScrollArea#NavSubs > QWidget > QWidget { background: transparent; }
QScrollArea#NavSubs { border: none; border-left: 1px solid #d8dde6; margin-left: 20px; background: transparent; }
QFrame#NavCard { background: #f5f8fc; border: 1px solid #e2e8f0; border-radius: 10px; }
QLabel#NavCardTitle { color: #0f172a; font-weight: 700; font-size: 13px; }
QLabel#NavCardText { color: #64748b; font-size: 11px; }
QPushButton#NavCta { background: #0b65d8; color: white; border: none; border-radius: 8px; padding: 9px 8px;
                     font-weight: 700; }
QPushButton#NavCta:hover { background: #2f7df0; }
QToolButton#NavFold { background: #f1f5f9; color: #475569; border: 1px solid #d8dde6; border-radius: 11px; }
QToolButton#NavFold:hover { background: #0b65d8; color: white; border-color: #0b65d8; }
"""


def _icon(draw, normal: str = "#64748b", active: str = "#0b65d8") -> QtGui.QIcon:
    """A line icon drawn by ``draw(painter)`` in a 22x22 box, in two colours (normal, pressed)."""
    icon = QtGui.QIcon()
    for color, state in ((normal, QtGui.QIcon.State.Off), (active, QtGui.QIcon.State.On)):
        pixmap = QtGui.QPixmap(ICON * 2, ICON * 2)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        pen = QtGui.QPen(QtGui.QColor(color), 1.7)
        pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        draw(painter)
        painter.end()
        icon.addPixmap(pixmap, QtGui.QIcon.Mode.Normal, state)
        icon.addPixmap(pixmap, QtGui.QIcon.Mode.Active, state)
    return icon


def _poly(painter, points) -> None:
    painter.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(x, y) for x, y in points]))


def icon_import(p) -> None:
    _poly(p, [(11, 3.5), (11, 13.5)])
    _poly(p, [(7, 9.8), (11, 13.8), (15, 9.8)])
    _poly(p, [(3.8, 13.5), (3.8, 18.2), (18.2, 18.2), (18.2, 13.5)])


def icon_transform(p) -> None:
    font = QtGui.QFont("Georgia", 15)
    font.setItalic(True)
    p.setFont(font)
    p.drawText(QtCore.QRectF(0, 0, ICON, ICON), QtCore.Qt.AlignmentFlag.AlignCenter, "ƒx")


def icon_plot(p) -> None:
    _poly(p, [(4, 3.5), (4, 18), (18.5, 18)])
    _poly(p, [(7, 14.5), (10.5, 9.5), (13.5, 12), (18, 5.5)])


def icon_sequence(p) -> None:
    for x, y in ((5, 6), (5, 16), (17, 11)):
        p.drawEllipse(QtCore.QPointF(x, y), 2.6, 2.6)
    _poly(p, [(7.4, 6.8), (14.6, 10.2)])
    _poly(p, [(7.4, 15.2), (14.6, 11.8)])


class _SubList(QtWidgets.QScrollArea):
    """The sub-actions under one step: as tall as its rows need, scrolling by itself when the sidebar is short."""

    def __init__(self):
        super().__init__()
        self.setObjectName("NavSubs")
        self.setWidgetResizable(True)
        self.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QtWidgets.QWidget()
        body.setObjectName("NavSubsBody")
        self._rows = QtWidgets.QVBoxLayout(body)
        self._rows.setContentsMargins(8, 2, 0, 2)
        self._rows.setSpacing(1)
        self.setWidget(body)
        self.wanted = 0
        self.setMinimumHeight(60)

    def layout(self):  # the rows' layout, so callers can count and fill them
        return self._rows

    def sizeHint(self) -> QtCore.QSize:
        return QtCore.QSize(160, self.wanted)

    def minimumSizeHint(self) -> QtCore.QSize:
        return QtCore.QSize(100, min(self.wanted, 60))


class NavRail(QtWidgets.QFrame):
    """Dark collapsible sidebar. ``buttons`` maps a key to its press-in button."""

    folded_changed = Signal(bool)

    def __init__(self, title="PhysPlot", subtitle="Plotting made simple", logo_path=None, parent=None):
        super().__init__(parent)
        self.setObjectName("NavRail")
        self.setStyleSheet(STYLE)
        self.buttons: dict[str, QtWidgets.QPushButton] = {}
        self._subs: dict[str, QtWidgets.QFrame] = {}
        self._texts: dict[QtWidgets.QAbstractButton, str] = {}
        self._sections: list[QtWidgets.QLabel] = []
        self._adv_labels: list[QtWidgets.QLabel] = []  # the Advanced group: shown only in Advanced mode
        self._adv_keys: set[str] = set()
        self.advanced_on = False
        self.folded = False
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(10, 12, 10, 12)
        outer.setSpacing(4)
        self.outer = outer
        # header: logo, name, fold chevron --------------------------------------------------------------
        head = QtWidgets.QHBoxLayout()
        head.setSpacing(8)
        self.logo = QtWidgets.QLabel()
        if logo_path:
            pixmap = QtGui.QPixmap(str(logo_path))
            if not pixmap.isNull():
                self.logo.setPixmap(pixmap.scaled(34, 34, QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                                                  QtCore.Qt.TransformationMode.SmoothTransformation))
        self.logo.setFixedSize(36, 36)
        names = QtWidgets.QVBoxLayout()
        names.setSpacing(0)
        self.title = QtWidgets.QLabel(title)
        self.title.setObjectName("NavTitle")
        self.subtitle = QtWidgets.QLabel(subtitle)
        self.subtitle.setObjectName("NavSub")
        names.addWidget(self.title)
        names.addWidget(self.subtitle)
        self.fold = QtWidgets.QToolButton()
        self.fold.setObjectName("NavFold")
        self.fold.setFixedSize(22, 22)
        self.fold.setToolTip("Fold the sidebar to icons / open it")
        self.fold.clicked.connect(lambda _c=False: self.set_folded(not self.folded))
        head.addWidget(self.logo)
        head.addLayout(names, 1)
        head.addWidget(self.fold)
        self.head_names = names
        outer.addLayout(head)
        outer.addSpacing(10)
        body = QtWidgets.QWidget()
        body.setObjectName("NavBody")
        column = QtWidgets.QVBoxLayout(body)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(4)
        outer.addWidget(body, 1)
        self.column = column
        self.setFixedWidth(OPEN_WIDTH)
        self.set_folded(False)

    # building ------------------------------------------------------------------------------------------

    def add_section(self, text: str, advanced: bool = False) -> None:
        label = QtWidgets.QLabel(text.upper())
        label.setObjectName("NavSection")
        self._sections.append(label)
        if advanced:
            self._adv_labels.append(label)
            label.setVisible(False)
        self.column.addSpacing(6)
        self.column.addWidget(label)

    def add_tool(self, key: str, text: str, tip: str, draw, opener, closer, children=(), advanced: bool = False) -> QtWidgets.QPushButton:
        button = QtWidgets.QPushButton(text)
        button.setObjectName("NavItem")
        button.setCheckable(True)
        button.setIcon(_icon(draw))
        button.setIconSize(QtCore.QSize(ICON, ICON))
        button.setToolTip(f"{tip} (press again to hide it)")
        button.setAccessibleName(text)
        button.setMinimumHeight(38)
        button.toggled.connect(lambda checked: opener() if checked else closer())
        button.toggled.connect(lambda _c: self.refresh())
        self._texts[button] = text
        self.buttons[key] = button
        self.column.addWidget(button)
        frame = _SubList()
        frame.hide()
        self._subs[key] = frame
        self.column.addWidget(frame)
        self.set_children(key, children)
        if advanced:
            self._adv_keys.add(key)
            button.setVisible(False)
        return button

    def set_children(self, key: str, children) -> None:
        """Replace the sub-actions under row ``key``: ``(text, tip, slot[, current])`` tuples."""
        frame = self._subs[key]
        inner = frame.layout()
        while inner.count():
            item = inner.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        for entry in children:
            text, tip, slot = entry[:3]
            indent = len(entry) > 4 and entry[4]
            metrics = QtGui.QFontMetrics(self.font())
            shown = metrics.elidedText(text, QtCore.Qt.TextElideMode.ElideRight, 128 if indent else 146)
            sub = QtWidgets.QPushButton(shown.replace("&", "&&"))  # a lone & would underline the next letter
            sub.setObjectName("NavSubItem")
            sub.setToolTip(tip or text)
            sub.setFixedHeight(22 if indent else 28)
            if indent:
                sub.setProperty("indent", "true")
            sub.setProperty("current", "true" if len(entry) > 3 and entry[3] else "false")
            sub.clicked.connect(lambda _c=False, f=slot: f())
            inner.addWidget(sub)
        total = sum(inner.itemAt(i).widget().minimumHeight()
                    for i in range(inner.count())) + inner.spacing() * max(0, inner.count() - 1) + 8
        frame.wanted = total if inner.count() else 0  # as tall as the rows, less when the window is short
        frame.updateGeometry()
        self.refresh()

    def set_current_child(self, key: str, index: int) -> None:
        """Mark one sub-action as the current one (the open category)."""
        inner = self._subs[key].layout()
        for i in range(inner.count()):
            widget = inner.itemAt(i).widget()
            if widget is not None:
                widget.setProperty("current", "true" if i == index else "false")
                widget.style().unpolish(widget)
                widget.style().polish(widget)

    def add_stretch(self) -> None:
        self.column.addStretch(1)

    def add_card(self, title: str, text: str, button_text: str, slot) -> None:
        """The call-to-action card at the bottom (a single accent button when the rail is folded)."""
        self.card = QtWidgets.QFrame()
        self.card.setObjectName("NavCard")
        inner = QtWidgets.QVBoxLayout(self.card)
        inner.setContentsMargins(10, 10, 10, 10)
        inner.setSpacing(4)
        heading = QtWidgets.QLabel(title)
        heading.setObjectName("NavCardTitle")
        heading.setAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter)
        body = QtWidgets.QLabel(text)
        body.setObjectName("NavCardText")
        body.setWordWrap(True)
        body.setAlignment(QtCore.Qt.AlignmentFlag.AlignHCenter)
        self.cta = QtWidgets.QPushButton(button_text)
        self.cta.setObjectName("NavCta")
        self.cta.clicked.connect(lambda _c=False: slot())
        self._cta_text = button_text
        inner.addWidget(heading)
        inner.addWidget(body)
        inner.addSpacing(4)
        inner.addWidget(self.cta)
        self._card_parts = (heading, body)
        self.outer.addWidget(self.card)
        self.refresh()

    # state ---------------------------------------------------------------------------------------------

    def set_folded(self, folded: bool) -> None:
        self.folded = bool(folded)
        self.setFixedWidth(FOLDED_WIDTH if self.folded else OPEN_WIDTH)
        self.fold.setText("›" if self.folded else "‹")
        for widget in (self.title, self.subtitle):
            widget.setVisible(not self.folded)
        self.logo.setVisible(not self.folded)
        for label in self._sections:
            label.setVisible(not self.folded and (label not in self._adv_labels or self.advanced_on))
        for button, text in self._texts.items():
            button.setText("" if self.folded else text)
            button.setStyleSheet("padding: 9px 0px 9px 0px;" if self.folded else "")
        if hasattr(self, "card"):
            for part in self._card_parts:
                part.setVisible(not self.folded)
            self.cta.setText("＋" if self.folded else self._cta_text)
            self.card.setStyleSheet("QFrame#NavCard { background: transparent; border: none; }" if self.folded else "")
        self.refresh()
        self.folded_changed.emit(self.folded)

    def refresh(self) -> None:
        """Show the sub-actions of the pressed row (not while folded)."""
        for key, frame in self._subs.items():
            allowed = self.advanced_on or key not in self._adv_keys
            frame.setVisible(allowed and self.buttons[key].isChecked() and not self.folded and frame.layout().count() > 0)

    def set_advanced(self, on: bool) -> None:
        """Show or hide the Advanced group (the header's Advanced button)."""
        self.advanced_on = bool(on)
        for label in self._adv_labels:
            label.setVisible(self.advanced_on and not self.folded)
        for key in self._adv_keys:
            self.buttons[key].setVisible(self.advanced_on)
        self.refresh()
