"""Help mode, bigger text and high contrast, for people who find small grey text hard to use.

* :func:`enable_help_mode`: *Help > What does this do?* (Shift+F1) turns the pointer into a
  question mark; clicking any button or box explains it. Every tooltip doubles as that
  explanation, so no text is written twice.
* :func:`set_text_scale`: *View > Bigger text / Smaller text* changes every size at once.
* :func:`set_high_contrast`: *View > High contrast* uses black on white with strong borders.

Settings are remembered between runs (``QSettings``: ``access/scale``, ``access/contrast``).
"""

from __future__ import annotations

import re

from physplot.qt_compat import QtCore, QtGui, QtWidgets

_STATE = {"base": None, "font": None}
SCALES = [0.9, 1.0, 1.15, 1.3, 1.5]

HIGH_CONTRAST = """
QWidget { color: #000000; background-color: #ffffff; }
QPushButton, QToolButton, QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox
    { border: 2px solid #000000; background: #ffffff; color: #000000; }
QPushButton:hover, QToolButton:hover { background: #ffee99; }
QHeaderView::section { background: #e0e0e0; color: #000000; border: 1px solid #000000; }
QTableView { gridline-color: #000000; selection-background-color: #003399; selection-color: #ffffff; }
QMenuBar::item:selected, QMenu::item:selected { background: #003399; color: #ffffff; }
"""


def _settings() -> QtCore.QSettings:
    return QtCore.QSettings("PhysLab", "PhysPlot")


def apply_accessibility(app=None) -> None:
    """Re-apply the saved text size and contrast on top of the normal theme."""
    app = app or QtWidgets.QApplication.instance()
    if app is None:
        return
    if _STATE["base"] is None:
        _STATE["base"] = app.styleSheet()
    settings = _settings()
    scale = float(settings.value("access/scale", 1.0))
    contrast = str(settings.value("access/contrast", "false")).lower() == "true"
    base = _STATE["base"]
    if abs(scale - 1.0) > 1e-6:
        # The theme names its own sizes, which beat a general rule, so each size is scaled in place.
        base = _scale_sheet(base, scale)
        if _STATE["font"] is None:
            _STATE["font"] = app.font()
        scaled = QtGui.QFont(_STATE["font"])
        scaled.setPointSizeF(_STATE["font"].pointSizeF() * scale)
        app.setFont(scaled)
    elif _STATE["font"] is not None:
        app.setFont(_STATE["font"])
    extra = HIGH_CONTRAST if contrast else ""
    app.setStyleSheet(base + extra)
    _restyle_windows(app)


def _scale_sheet(sheet: str, scale: float) -> str:
    if abs(scale - 1.0) < 1e-6:
        return sheet
    return re.sub(r"font-size:\s*(\d+(?:\.\d+)?)(px|pt)",
                  lambda m: f"font-size: {round(float(m.group(1)) * scale, 1)}{m.group(2)}", sheet)


def styled(sheet: str) -> str:
    """``sheet`` with the saved text size and contrast applied (for a window's own style sheet)."""
    settings = _settings()
    scale = float(settings.value("access/scale", 1.0))
    contrast = str(settings.value("access/contrast", "false")).lower() == "true"
    return _scale_sheet(sheet, scale) + (HIGH_CONTRAST if contrast else "")


def style_window(window, sheet: str) -> None:
    """Give ``window`` the theme ``sheet`` and remember it, so a later size change can redo it."""
    window.setProperty("_a11y_sheet", sheet)
    window.setStyleSheet(styled(sheet))


def _fit_size(widget) -> None:
    """Make a window as much bigger as the text, so panels are not cut off (never past the screen)."""
    if not widget.isVisible():
        return
    base = widget.property("_a11y_size")
    if base is None:
        base = (widget.width(), widget.height())
        widget.setProperty("_a11y_size", list(base))
    scale = float(_settings().value("access/scale", 1.0))
    screen = widget.screen()
    room = screen.availableGeometry() if screen is not None else None
    width, height = int(base[0] * scale), int(base[1] * scale)
    if room is not None:
        width, height = min(width, room.width() - 16), min(height, room.height() - 16)
    widget.resize(max(width, widget.minimumWidth()), max(height, widget.minimumHeight()))
    if room is not None:  # keep the whole window on the screen
        frame = widget.frameGeometry()
        x = min(max(frame.x(), room.left() + 8), max(room.left() + 8, room.right() - frame.width() - 8))
        y = min(max(frame.y(), room.top() + 8), max(room.top() + 8, room.bottom() - frame.height() - 8))
        widget.move(x, y)


def _restyle_windows(app) -> None:
    for widget in app.topLevelWidgets():
        original = widget.property("_a11y_sheet")
        if original:
            widget.setStyleSheet(styled(original))
            _fit_size(widget)


def set_text_scale(step: int, app=None) -> float:
    """Move the text size one step bigger (+1) or smaller (-1); return the new scale."""
    settings = _settings()
    current = float(settings.value("access/scale", 1.0))
    index = min(range(len(SCALES)), key=lambda i: abs(SCALES[i] - current))
    index = max(0, min(len(SCALES) - 1, index + step))
    settings.setValue("access/scale", SCALES[index])
    apply_accessibility(app)
    return SCALES[index]


def set_high_contrast(on: bool, app=None) -> None:
    _settings().setValue("access/contrast", "true" if on else "false")
    apply_accessibility(app)


def is_high_contrast() -> bool:
    return str(_settings().value("access/contrast", "false")).lower() == "true"


def copy_tooltips_to_help(root) -> int:
    """Use each widget's tooltip as its "What does this do?" text; return how many were set."""
    count = 0
    for widget in root.findChildren(QtWidgets.QWidget):
        if widget.toolTip() and not widget.whatsThis():
            widget.setWhatsThis(widget.toolTip())
            count += 1
    return count


def enable_help_mode(window) -> None:
    """Give ``window`` a *What does this do?* action (Shift+F1) in its Help menu."""
    from physplot.qt_compat import QtGui

    action = QtGui.QAction("What does this do? (then click a button)", window)
    action.setShortcut("Shift+F1")

    def enter():
        copy_tooltips_to_help(window)
        QtWidgets.QWhatsThis.enterWhatsThisMode()

    action.triggered.connect(enter)
    menu = getattr(window, "help_menu", None)
    if menu is not None:
        existing = menu.actions()
        if existing:
            menu.insertAction(existing[0], action)
            menu.insertSeparator(existing[0])
        else:
            menu.addAction(action)
    window._help_mode_action = action
