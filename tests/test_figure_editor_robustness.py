"""The Figure Editor must not raise out of its Qt slots.

PhysPlot runs the Figure Editor in-process; with PyQt6 an exception that leaves a slot
aborts the whole application (tester report: "Figure Editor - PhysPlot (Not Responding)"
after editing in Advanced Mode). These tests drive the slots the explorer and the Property
Inspector call and check that nothing escapes and the figure still draws.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from matplotlib.figure import Figure
from PyQt6 import QtWidgets

from physplot_gui.figure_editor.figure_manager import FigureManager

APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # kept alive for all tests


def _manager():
    figure = Figure()
    axes = figure.add_subplot()
    axes.errorbar([1, 2, 3], [2, 4, 6], yerr=[0.1, 0.2, 0.3], fmt="o", label="data")
    axes.set_title("Voltage vs Time")
    axes.set_xlabel("Time")
    axes.legend()
    manager = FigureManager({"debug": False}, figure)
    errors = []
    manager.editError.connect(errors.append)
    return manager, axes, errors


def _tree_objects(manager):
    stack = [manager.fe.tree.topLevelItem(0)]
    while stack:
        item = stack.pop()
        yield item.reference
        stack.extend(item.child(i) for i in range(item.childCount()))


def _property_count(manager):
    return manager.pi.content_layout.count() - 2  # two header labels


def test_every_tree_item_can_be_selected():
    manager, _, _ = _manager()
    classes = set()
    for obj in _tree_objects(manager):
        manager.fe.itemSelected.emit(obj)  # must not raise (KeyError: 'XTick' before)
        classes.add(obj.__class__.__name__)
    assert {"XTick", "YTick", "FancyBboxPatch"} <= classes


def test_part_without_inspector_entry_shows_no_properties():
    manager, axes, _ = _manager()
    manager.fe.itemSelected.emit(axes.xaxis.get_major_ticks()[0])
    assert _property_count(manager) == 0
    manager.fe.itemSelected.emit(axes.legend_.legendPatch)
    assert _property_count(manager) == 0


def test_refused_value_is_reported_and_old_value_kept():
    manager, axes, errors = _manager()
    manager.on_item_selected(axes)
    manager.on_property_changed("Aspect Ratio", 0.0)  # Matplotlib: must be positive
    assert errors and "Aspect Ratio" in errors[-1]
    assert axes.get_aspect() == "auto"
    manager.on_item_selected(axes.yaxis)
    manager.on_property_changed("Label Position", "top")  # only left/right for a y axis
    assert axes.yaxis.get_label_position() == "left"
    manager.canvas.draw()


def test_half_typed_mathtext_does_not_break_the_figure():
    manager, axes, errors = _manager()
    manager.on_item_selected(axes.title)
    for text in ["$", "$x^$", "$x^2$"]:
        manager.on_property_changed("Text", text)
    assert axes.title.get_text() == "$x^2$"
    manager.on_property_changed("Text", "$\\frac{$")
    assert axes.title.get_text() == "$x^2$"
    assert errors
    manager.canvas.draw()  # the shared figure must still draw


def test_editing_after_delete_does_not_raise():
    manager, axes, _ = _manager()
    (fit,) = axes.plot([1, 3], [2, 6], label="fit")
    manager.on_item_selected(fit)
    manager.delete_obj()
    assert fit not in axes.lines
    assert manager.selected_obj is None
    assert _property_count(manager) == 0
    manager.on_property_changed("Line Width", 3.0)  # a stale field's late signal


def test_right_click_menu_choices_never_raise_out_of_the_menu():
    """Tester report (Advanced Mode): "Show the average" on a line that is not in a plot (found
    by trying every menu choice on every part) raised AttributeError out of the menu slot, which
    can end PhysPlot. Every choice now reports instead."""
    from matplotlib.lines import Line2D

    from physplot_gui.figure_editor.easy_menu import build_menu

    manager, axes, errors = _manager()
    loose = Line2D([1, 2], [3, 4])
    assert loose.axes is None
    menu = build_menu(manager, loose)
    texts = [a.text() for a in menu.actions()]
    assert "Show the average" not in texts  # a legend sample has no data to analyse

    def boom():
        raise RuntimeError("refused")

    from physplot_gui.figure_editor.easy_menu import _Builder

    builder = _Builder(manager, axes.lines[0], None, None)
    builder.act(builder.menu, "Try", boom).trigger()  # must not raise
    assert errors and "Try did not work: refused" in errors[-1]


def test_y_axis_label_position_offers_only_left_and_right():
    import json
    from pathlib import Path

    import physplot_gui.figure_editor as fe

    structure = json.loads((Path(fe.__file__).parent / "structure.json").read_text())
    assert structure["YAxis"]["attributes"]["Label Position"]["value_options"] == ["left", "right"]
    assert structure["XAxis"]["attributes"]["Label Position"]["value_options"] == ["top", "bottom"]
