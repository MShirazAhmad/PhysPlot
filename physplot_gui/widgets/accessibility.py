"""Help mode, bigger text and high contrast, for people who find small grey text hard to use.

* :func:`enable_help_mode`: *Help > What does this do?* (Shift+F1) turns the pointer into a
  question mark; clicking any button or box explains it. Every tooltip doubles as that
  explanation, so no text is written twice.
* :func:`set_text_scale`: *View > Bigger text / Smaller text* changes every size at once.
* :func:`set_high_contrast`: *View > High contrast* uses black on white with strong borders.

Settings are remembered between runs (``QSettings``: ``access/scale``, ``access/contrast``).
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtWidgets

_STATE = {"base": None}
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
    extra = ""
    if abs(scale - 1.0) > 1e-6:
        size = round(10.0 * scale, 1)
        extra += f"\n* {{ font-size: {size}pt; }}"
    if contrast:
        extra += HIGH_CONTRAST
    app.setStyleSheet(_STATE["base"] + extra)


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
