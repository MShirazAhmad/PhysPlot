"""Every Figure Editor feature works inside PhysPlot's plot window, on PhysPlot's libraries.

The Figure Editor is PhysPlot's plot window (a tab per plot). These tests run each command
the way a user would, with every dialog accepted at its default values: all plugins
(built-in and PhysPlot's), Export Figure, Export Style, Copy Figure, Save / Open figure
files, Preferences, the plugin-requirements check, and that no other library is used.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6")

import matplotlib  # noqa: E402

from physplot.qt_compat import QtWidgets  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EDITOR = ROOT / "physplot_gui" / "figure_editor"
APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def plot(monkeypatch):
    """A PhysPlot window with one plot open in the Figure Editor; dialogs auto-accept."""
    from physplot_gui.app.main_window import MainWindow

    boxes = []
    monkeypatch.setattr(QtWidgets.QDialog, "exec", lambda self: QtWidgets.QDialog.DialogCode.Accepted)
    monkeypatch.setattr(
        QtWidgets.QMessageBox,
        "exec",
        lambda self: (boxes.append((self.windowTitle(), self.text(), self.informativeText())), QtWidgets.QMessageBox.StandardButton.Ok)[1],
    )
    for kind in ("information", "warning", "critical"):  # static boxes are modal too
        monkeypatch.setattr(
            QtWidgets.QMessageBox,
            kind,
            staticmethod(lambda parent, title, text, *a, **k: (boxes.append((title, text, "")), QtWidgets.QMessageBox.StandardButton.Ok)[1]),
        )
    window = MainWindow()
    window.last_error = None
    assert window.load_file(ROOT / "test_data" / "sample_linear.csv", "auto")
    window.set_column_role("Error", "Y Error")
    window.mode_manager.panels["Simple"].gallery.click("basic", "errorbar")
    editor = window._plot_editor
    yield window, editor, boxes
    editor.close()
    window.close()
    APP.processEvents()


def plugin_actions(editor) -> dict:
    actions = {}

    def walk(menu):
        for action in menu.actions():
            if action.menu():
                walk(action.menu())
            elif action.text():
                actions[action.text()] = action

    walk(editor.plugin_menu)
    return actions


def select(editor, kind: str):
    """Select the first Figure Explorer part of class ``kind`` (as a click would)."""
    tree = editor.fm.fe.tree
    stack = [tree.topLevelItem(0)]
    while stack:
        item = stack.pop(0)
        if type(item.reference).__name__ == kind:
            tree.setCurrentItem(item)
            tree.itemClicked.emit(item, 0)
            return item.reference
        stack.extend(item.child(i) for i in range(item.childCount()))
    raise AssertionError(f"no {kind} in the Figure Explorer")


PLUGINS = [
    ("Add Annotation", "Axes"),
    ("Add Legend", "Axes"),
    ("Add Minor Data Ticks", "Axes"),
    ("Reduce Tick Limits", "Axes"),
    ("Set Spine Bounds", "Axes"),
    ("Toggles spines", "Axes"),
    ("Add Fit Function", "Axes"),
]


@pytest.mark.parametrize("name,kind", PLUGINS)
def test_every_plugin_runs_in_the_plot_window(plot, name, kind):
    window, editor, boxes = plot
    actions = plugin_actions(editor)
    assert name in actions, sorted(actions)
    select(editor, kind)
    actions[name].trigger()
    APP.processEvents()
    failures = [box for box in boxes if box[0] == "Plugin Error"]
    assert not failures, failures
    editor.fm.canvas.draw()  # the figure still draws after the command


def test_save_as_template_plugin_writes_a_template(plot, tmp_path, monkeypatch):
    monkeypatch.setenv("PHYSPLOT_STYLE_DIR", str(tmp_path))
    _window, editor, boxes = plot
    select(editor, "Figure")
    plugin_actions(editor)["Save as Template"].trigger()
    assert list(tmp_path.glob("*.json")), boxes


def test_export_figure_and_style(plot, tmp_path, monkeypatch):
    from physplot_gui.figure_editor.dialogs import physplot_export

    window, editor, _boxes = plot
    out = physplot_export.render_export(editor.fm.figure, tmp_path / "plot.png", "png", 120, (4, 3), False)
    assert out.exists() and out.stat().st_size > 1000
    pdf = physplot_export.render_export(editor.fm.figure, tmp_path / "plot.pdf", "pdf", 120, (4, 3), True)
    assert pdf.read_bytes()[:4] == b"%PDF"
    monkeypatch.setenv("PHYSPLOT_STYLE_DIR", str(tmp_path))
    monkeypatch.setattr(physplot_export.QInputDialog, "getText", staticmethod(lambda *a, **k: ("Feature Test Style", True)))
    monkeypatch.setattr(
        physplot_export.QFileDialog,
        "getSaveFileName",
        staticmethod(lambda parent, title, suggested, *a, **k: (str(tmp_path / "feature_test_style.json"), "")),
    )
    written = physplot_export.export_style(editor.fm.figure, editor)
    assert written and Path(written).exists()


def test_copy_figure_puts_an_image_on_the_clipboard(plot):
    _window, editor, _boxes = plot
    editor.copy_figure()
    assert not QtWidgets.QApplication.clipboard().pixmap().isNull()


def test_save_and_open_a_figure_file_records_the_matplotlib_version(plot, tmp_path):
    import pickle

    _window, editor, _boxes = plot
    path = tmp_path / "figure.pkl"
    editor.fm.save_figure(str(path))
    data = pickle.loads(path.read_bytes())
    assert data["matplotlib"] == matplotlib.__version__
    editor.new_file()
    editor.fm.file_name = str(path)
    editor.fm.load_figure(str(path))
    assert editor.fm.figure.axes  # the plot came back


def test_preferences_dialog_opens_and_saves(plot):
    from physplot_gui.figure_editor.preferences import PreferencesDialog

    _window, editor, _boxes = plot
    dialog = PreferencesDialog(editor.preferences, editor)
    dialog.accept()


def test_plugin_requirements_are_checked_not_installed(tmp_path, monkeypatch):
    import subprocess

    from physplot_gui.figure_editor.gui import missing_requirements

    requirements = tmp_path / "requirements.txt"
    requirements.write_text("matplotlib>=3.0\nnumpy\n# a comment\nsurely-not-installed-package==1.0\n")
    calls = []
    monkeypatch.setattr(subprocess, "check_call", lambda *a, **k: calls.append(a))
    assert missing_requirements(requirements) == ["surely-not-installed-package"]
    assert not calls
    assert "subprocess" not in (EDITOR / "gui.py").read_text(encoding="utf-8")


def test_editor_uses_only_physplot_libraries():
    """The editor imports nothing outside PhysPlot's own dependencies and the standard library."""
    import sys

    allowed = {"PyQt6", "matplotlib", "numpy", "scipy", "appdirs", "physplot_gui", "physplot"}
    third_party = set()
    for path in EDITOR.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            for name in names:
                top = name.split(".")[0]
                if top not in sys.stdlib_module_names:
                    third_party.add(top)
    assert third_party <= allowed, third_party - allowed
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"requests' not in pyproject  # never used by the editor or PhysPlot


def test_plot_tabs_have_the_navigation_toolbar_and_pan_zoom_do_not_select(plot):
    from matplotlib.backend_bases import MouseEvent

    window, editor, _boxes = plot
    canvas = editor.fm.canvas
    toolbar = editor.fm.navigation_toolbar
    assert canvas.toolbar is toolbar
    names = {action.text() for action in toolbar.actions()}
    assert {"Home", "Pan", "Zoom", "Save"} <= names
    canvas.draw()
    ax = canvas.figure.axes[0]
    box = ax.title.get_window_extent(canvas.get_renderer())
    point = ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)
    toolbar.zoom()  # zoom mode on
    editor.fm.selected_obj = None
    editor.fm.on_canvas_press(MouseEvent("button_press_event", canvas, *point, button=1))
    assert editor.fm.selected_obj is None  # the click belonged to zoom
    toolbar.zoom()  # off again
    editor.fm.on_canvas_press(MouseEvent("button_press_event", canvas, *point, button=1))
    assert editor.fm.selected_obj is not None
