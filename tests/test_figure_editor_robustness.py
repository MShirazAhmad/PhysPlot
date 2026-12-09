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
