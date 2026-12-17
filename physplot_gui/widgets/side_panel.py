"""Panels that open inside the main window instead of as separate windows.

The galleries, the *Apply* form of a calculation and the *Help me* guides are :class:`SidePanel`
widgets. The main window shows one at a time in its side area, to the right of the table
(:meth:`MainWindow.show_side_panel`); the Pipeline Builder opens below the table. They take
the main window's theme (:mod:`physplot_gui.style.theme`), so they look like the rest of the app.

A side panel has a slim title row with a close button (also *Escape*). ``accept()``, ``reject()``
and ``done()`` close it, so code written for dialogs keeps working.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui, QtWidgets, Signal


def tool_button(text: str, tip: str = "", slot=None) -> QtWidgets.QToolButton:
    """A compact button in the app's look, for toolbars of panels."""
    button = QtWidgets.QToolButton()
    button.setObjectName("Tool")
    button.setText(text)
    button.setToolTip(tip)
    button.setAutoRaise(False)
    if slot is not None:
        button.clicked.connect(lambda _c=False: slot())
    return button


class SidePanel(QtWidgets.QFrame):
    """A titled panel for the side area. Fill :attr:`body` (a ``QVBoxLayout``)."""

    closed = Signal()

    def __init__(self, window, title: str, parent=None):
        super().__init__(parent)
        self.window_ = window
        self.setObjectName("SidePanel")
        self.setWindowTitle(title)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(8, 4, 8, 8)
        outer.setSpacing(6)
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(4)
        self.title_label = QtWidgets.QLabel(title)
        self.title_label.setObjectName("PanelTitle")
        top.addWidget(self.title_label, 1)
        self.header_row = top
        close = QtWidgets.QToolButton()
        close.setObjectName("PanelClose")
        close.setText("×")
        close.setToolTip("Close this panel (Esc)")
        close.setAccessibleName(f"Close {title}")
        close.clicked.connect(self.reject)
        top.addWidget(close)
        self.close_button = close
        outer.addLayout(top)
        self.body = QtWidgets.QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(6)
        outer.addLayout(self.body, 1)
        escape = QtGui.QShortcut(QtGui.QKeySequence("Escape"), self)
        escape.setContext(QtCore.Qt.ShortcutContext.WidgetWithChildrenShortcut)
        escape.activated.connect(self.reject)

    def setWindowTitle(self, title: str) -> None:  # noqa: N802 (Qt name)
        super().setWindowTitle(title)
        if hasattr(self, "title_label"):
            self.title_label.setText(title)

    # dialog-like ending -------------------------------------------------------------------------

    def done(self, result=0) -> None:
        self.closed.emit()
        window = self.window_
        if window is not None and hasattr(window, "side_panel") and window.side_panel() is self:
            window.close_side_panel()
        else:
            self.hide()

    def accept(self) -> None:
        self.done(1)

    def reject(self) -> None:
        self.done(0)
