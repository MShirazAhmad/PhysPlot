"""The plain-language right-click menu and Undo/Redo of the plot window."""

from __future__ import annotations

import matplotlib.colors as mcolors
from PyQt6.QtWidgets import QToolButton

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("QtAgg")
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QInputDialog  # noqa: E402

from physplot_gui.figure_editor.easy_menu import EditHistory, build_menu, plain_name  # noqa: E402
from physplot_gui.figure_editor.figure_manager import FigureManager  # noqa: E402


_APP = QApplication.instance() or QApplication([])  # kept alive for the whole module


@pytest.fixture()
def manager():
    from matplotlib.figure import Figure

    figure = Figure()
    ax = figure.add_subplot(111)
    x = np.linspace(1, 10, 20)
    ax.plot(x, x**2, label="data")
    ax.scatter(x, x)
    ax.set_xlabel("Time (s)")
    ax.set_title("Run 1")
    ax.legend()
    manager = FigureManager({}, figure)
    manager.canvas.draw()
    return manager


def _texts(menu):
    return [action.text() for action in menu.actions() if action.text()]


def _find(menu, text):
    for action in menu.actions():
        if action.text() == text:
            return action
        if action.menu() is not None:
            found = _find(action.menu(), text)
            if found is not None:
                return found
    return None


def test_history_undo_redo():
    seen = []
    state = {"v": 1}
    history = EditHistory(after=seen.append)
    history.do("one", lambda: state.update(v=2), lambda: state.update(v=1))
    history.do("two", lambda: state.update(v=3), lambda: state.update(v=2))
    assert history.undo() == "two" and state["v"] == 2
    assert history.undo() == "one" and state["v"] == 1
    assert history.undo() is None
    assert history.redo() == "one" and state["v"] == 2
    history.do("three", lambda: state.update(v=9), lambda: state.update(v=2))
    assert history.redo_label is None  # a new edit clears what could be redone


def test_line_menu_changes_are_undoable(manager):
    line = manager.figure.axes[0].lines[0]
    menu = build_menu(manager, line)
    assert "Change colour" in _texts(menu) and "Hide this line" in _texts(menu)
    _find(menu, "Red").trigger()
    assert matplotlib.colors.to_hex(line.get_color()) == "#d62728"
    build_menu(manager, line)  # menus are rebuilt for each right-click
    _find(build_menu(manager, line), "Very thick").trigger()
    assert line.get_linewidth() == 4.0
    _find(build_menu(manager, line), "Dashed").trigger()
    assert line.get_linestyle() == "--"
    manager.undo()
    assert line.get_linestyle() == "-"
    manager.undo()
    assert line.get_linewidth() == 1.5
    manager.redo()
    assert line.get_linewidth() == 4.0


def test_hide_and_show_everything_again(manager):
    ax = manager.figure.axes[0]
    line = ax.lines[0]
    _find(build_menu(manager, line), "Hide this line").trigger()
    assert not line.get_visible()
    area = build_menu(manager, ax)
    show_all = [t for t in _texts(area) if t.startswith("Show everything I hid")]
    assert show_all
    _find(area, show_all[0]).trigger()
    assert line.get_visible()


def test_text_axis_legend_and_area_menus(manager):
    ax = manager.figure.axes[0]
    assert "Edit text…" in _texts(build_menu(manager, ax.title))
    before = ax.title.get_fontsize()
    _find(build_menu(manager, ax.title), "Bigger").trigger()
    assert ax.title.get_fontsize() == before + 2
    manager.undo()
    assert ax.title.get_fontsize() == before

    axis_menu = build_menu(manager, ax.xaxis)
    _find(axis_menu, "Reverse direction").trigger()
    assert ax.xaxis_inverted()
    manager.undo()
    assert not ax.xaxis_inverted()
    _find(build_menu(manager, ax.xaxis), "Logarithmic (powers of ten)").trigger()
    assert ax.get_xscale() == "log"
    manager.undo()
    assert ax.get_xscale() == "linear"

    legend = ax.get_legend()
    _find(build_menu(manager, legend), "Bottom left").trigger()
    manager.canvas.draw()
    _find(build_menu(manager, legend), "Hide the legend").trigger()
    assert not legend.get_visible()

    area = build_menu(manager, ax)
    assert "Add a note here…" in _texts(area)
    assert "More options…" in _texts(area)


def test_set_range_and_note(manager, monkeypatch):
    ax = manager.figure.axes[0]
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("2, 5", True)))
    _find(build_menu(manager, ax.xaxis), "Set the range…").trigger()
    assert tuple(round(v, 6) for v in ax.get_xlim()) == (2.0, 5.0)
    manager.undo()
    assert ax.get_xlim()[0] < 2
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("hello", True)))
    before = len(ax.texts)
    _find(build_menu(manager, ax), "Add a note here…").trigger()
    assert len(ax.texts) == before + 1 and ax.texts[-1].get_text() == "hello"
    note_menu = build_menu(manager, ax.texts[-1])
    assert "Delete this note" in _texts(note_menu)
    _find(note_menu, "Delete this note").trigger()
    assert not ax.texts[-1].get_visible()


def test_bad_range_is_refused(manager, monkeypatch):
    ax = manager.figure.axes[0]
    messages = []
    manager.editError.connect(messages.append)
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("abc", True)))
    _find(build_menu(manager, ax.yaxis), "Set the range…").trigger()
    assert messages and "two numbers" in messages[0]


def test_plain_names(manager):
    ax = manager.figure.axes[0]
    assert plain_name(ax.lines[0]) == "Line “data”"
    assert plain_name(ax.title) == "Title"
    assert plain_name(ax.xaxis.label) == "Horizontal axis name"
    assert plain_name(ax.get_legend()) == "Legend"
    assert plain_name(ax.patch) == "Plot area"


def test_inspector_edits_can_be_undone(manager):
    ax = manager.figure.axes[0]
    manager.select_artist(ax.title)
    manager.on_property_changed("Text", "Changed title")
    assert ax.title.get_text() == "Changed title"
    manager.undo()
    assert ax.title.get_text() == "Run 1"


def test_legend_is_draggable(manager):
    legend = manager.figure.axes[0].get_legend()
    manager.canvas.draw()
    assert legend.get_draggable()


def test_floating_bar_follows_a_left_click_and_edits_undoably(manager):
    from matplotlib.backend_bases import MouseEvent

    ax = manager.figure.axes[0]
    manager.canvas.draw()
    x, y = ax.transData.transform((0.5, 0.5))
    manager.on_canvas_press(MouseEvent("button_press_event", manager.canvas, x, y, button=1))
    bar = manager.floating_bar
    assert bar.isVisibleTo(manager.canvas)
    buttons = {b.text(): b for b in bar.findChildren(QToolButton)}
    assert "Change colour" in buttons and "More ▾" in buttons
    assert "Hide this line" in [a.text() for a in buttons["More ▾"].menu().actions()]
    line = bar.artist
    shown = [a for a in buttons["Change colour"].menu().actions() if a.text() == "Red"]
    shown[0].trigger()
    assert mcolors.to_hex(line.get_color()) == mcolors.to_hex("#d62728") or line.get_color() != "#1f77b4"
    assert bar.isVisibleTo(manager.canvas)  # rebuilt, still there
    manager.undo()
    # a click on the picture background moves the bar to the whole picture; the cross closes it
    manager.on_canvas_press(MouseEvent("button_press_event", manager.canvas, 1, 1, button=1))
    assert bar.artist is not line and bar.isVisibleTo(manager.canvas)
    {b.text(): b for b in bar.findChildren(QToolButton)}["✕"].click()
    assert not bar.isVisibleTo(manager.canvas)


def _fresh_manager(y_of_x):
    from matplotlib.figure import Figure

    figure = Figure()
    ax = figure.add_subplot(111)
    x = np.linspace(0, 10, 60)
    ax.plot(x, y_of_x(x), label="data")
    manager = FigureManager({}, figure)
    manager.canvas.draw()
    return manager, ax, ax.lines[0]


def test_fits_peaks_average_and_look_are_undoable():
    from physplot_gui.figure_editor import extras

    manager, ax, line = _fresh_manager(lambda x: 3 * np.exp(-x / 2) + 1)
    n = len(ax.lines)
    said = extras.fit_curve(manager.history, line, "Falling or rising curve (exponential)")
    assert "half-way" in said and "1.39" in said  # ln2 * 2 = 1.386
    assert len(ax.lines) == n + 1 and ax.lines[-1].get_visible()
    manager.undo()
    assert not ax.lines[-1].get_visible()
    manager.redo()
    assert ax.lines[-1].get_visible()
    assert "falls" in extras.fit_curve(manager.history, line, "Straight line")

    manager, ax, line = _fresh_manager(lambda x: np.exp(-((x - 5) ** 2)) + 0.05)
    assert "Found 1 peak" in extras.find_peaks_on(manager.history, line)
    assert "Average" in extras.average_line(manager.history, line)
    said = extras.fit_curve(manager.history, line, "Peak (bell shape)")
    assert "Peak at x = 5" in said

    before = ax.xaxis.label.get_fontsize()
    extras.look_step(manager.history, manager.figure, "Poster")
    assert ax.xaxis.label.get_fontsize() == 22
    manager.undo()
    assert ax.xaxis.label.get_fontsize() == before
    extras.look_step(manager.history, manager.figure, "Colour-blind safe")
    assert ax.lines[0].get_color() == extras.OKABE_ITO[0]


def test_shade_mark_and_arrow_notes():
    from physplot_gui.figure_editor import extras

    manager, ax, line = _fresh_manager(lambda x: x)
    extras.shade_range(manager.history, ax, 5, 2)
    assert ax.patches[-1].get_width() == 3
    point = extras.nearest_point(line, 5.0, 5.0, ax)
    assert abs(point[0] - 5) < 0.2
    extras.mark_point(manager.history, ax, point)
    note = [c for c in ax.get_children() if getattr(c, "_easy_note", False)][-1]
    assert note.get_visible() and hasattr(note, "_easy_drag")
    manager.undo()
    assert not note.get_visible()
    extras.add_arrow_note(manager.history, ax, "look here", (3, 3))
    assert "arrow" in manager.history.undo_label.lower()


def test_menus_offer_the_new_choices(manager):
    line = manager.figure.axes[0].lines[0]
    texts = _texts(build_menu(manager, line))
    assert "Draw the best-fit curve" in texts and "Find the peaks" in texts and "Show the average" in texts
    area = build_menu(manager, manager.figure.axes[0])
    assert _find(area, "Poster") is not None and "Shade a range of x…" in _texts(area)


def test_go_back_to_an_earlier_step_and_autosave(manager, tmp_path, monkeypatch):
    from physplot_gui.figure_editor import extras

    monkeypatch.setattr(extras, "autosave_path", lambda: tmp_path / "last.pkl")
    line = manager.figure.axes[0].lines[0]
    _find(build_menu(manager, line), "Red").trigger()
    _find(build_menu(manager, line), "Very thick").trigger()
    _find(build_menu(manager, line), "Dashed").trigger()
    assert manager.history.done_labels()[0].startswith("Line colour")
    manager.history.go_back_to(1)
    assert line.get_linewidth() != 4.0 and line.get_linestyle() == "-"
    assert matplotlib.colors.to_hex(line.get_color()) == "#d62728"
    manager.history.go_back_to(0)
    assert matplotlib.colors.to_hex(line.get_color()) == "#1f77b4"
    manager.history.go_back_to(3)
    assert line.get_linestyle() == "--"
    recovered = extras.load_autosave()
    assert recovered is not None and recovered.axes[0].lines[0].get_linestyle() == "--"


def test_classic_mode_restores_the_original_click_manner(manager, monkeypatch):
    from matplotlib.backend_bases import MouseEvent

    monkeypatch.setattr(FigureManager, "classic_mode", staticmethod(lambda: True))
    shown = []
    monkeypatch.setattr("physplot_gui.figure_editor.figure_manager.exec_menu", lambda *a: shown.append(a))
    ax = manager.figure.axes[0]
    manager.canvas.draw()
    x, y = ax.transData.transform((5, 25))
    for button in (1, 3):
        manager.on_canvas_press(MouseEvent("button_press_event", manager.canvas, x, y, button=button))
    assert not shown and not manager.floating_bar.isVisibleTo(manager.canvas)
    assert manager.selected_obj is not None
