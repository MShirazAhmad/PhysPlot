from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402
from physplot_gui.widgets import accessibility  # noqa: E402

_APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_text_size_contrast_and_help_text(monkeypatch, tmp_path):
    store = {}

    class FakeSettings:
        def __init__(self, *a):
            pass

        def value(self, key, default=None):
            return store.get(key, default)

        def setValue(self, key, value):
            store[key] = value

    monkeypatch.setattr(accessibility, "QtCore", type("Q", (), {"QSettings": FakeSettings}))
    accessibility._STATE.update(base=None, font=None)
    _APP.setStyleSheet("QLabel { font-size: 10px; } QPushButton { font-size: 12pt; }")
    assert accessibility.set_text_scale(+1) == 1.15
    assert "font-size: 11.5px" in _APP.styleSheet() and "font-size: 13.8pt" in _APP.styleSheet()
    assert accessibility.set_text_scale(+9) == 1.5
    assert accessibility.set_text_scale(-9) == 0.9
    accessibility.set_high_contrast(True)
    assert "#000000" in _APP.styleSheet() and accessibility.is_high_contrast()
    accessibility.set_high_contrast(False)
    store.clear()
    accessibility.apply_accessibility()
    assert "font-size: 10px" in _APP.styleSheet() and "13.8" not in _APP.styleSheet()

    box = QtWidgets.QWidget()
    button = QtWidgets.QPushButton("Go", box)
    button.setToolTip("Draws the plot.")
    assert accessibility.copy_tooltips_to_help(box) == 1 and button.whatsThis() == "Draws the plot."


def test_main_window_has_help_mode_and_view_items():
    from physplot_gui.app.main_window import MainWindow

    window = MainWindow()
    help_titles = [a.text() for a in window.help_menu.actions()]
    assert help_titles[0].startswith("What does this do?")
    view_titles = [a.text() for a in window.view_menu.actions()]
    assert {"Bigger text", "Smaller text", "High contrast"} <= set(view_titles)
    window.close()


def test_first_time_banner_shows_until_dismissed(monkeypatch):
    store = {}

    class FakeSettings:
        def __init__(self, *a):
            pass

        def value(self, key, default=None):
            return store.get(key, default)

        def setValue(self, key, value):
            store[key] = value

    import PyQt6.QtCore as qtcore

    monkeypatch.setattr(qtcore, "QSettings", FakeSettings)
    import matplotlib.pyplot as plt

    from physplot_gui.app.main_window import MainWindow

    window = MainWindow()
    figure, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    editor = window._open_figure_editor(figure)
    assert editor.first_time_banner is not None
    editor.first_time_banner.findChildren(QtWidgets.QPushButton)[0].click()
    assert store["tour/seen"] == "true"
    editor.close()
    plt.close(figure)
    window.close()


def test_plot_window_has_help_mode(monkeypatch):
    import matplotlib.pyplot as plt

    from physplot_gui.app.main_window import MainWindow

    window = MainWindow()
    figure, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    editor = window._open_figure_editor(figure)
    entered = []
    from PyQt6.QtWidgets import QWhatsThis
    monkeypatch.setattr(QWhatsThis, "enterWhatsThisMode", staticmethod(lambda: entered.append(True)))
    editor.enter_help_mode()
    assert entered and "Click a line" in editor.fm.canvas.whatsThis()
    editor.close()
    plt.close(figure)
    window.close()
