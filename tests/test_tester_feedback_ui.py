"""Tests for the Simple Mode changes from tester feedback (December 2026).

Plot gallery (click draws), units row and mathematical units, in-place plot text editing,
operation buttons with a real factor, Group Setup, and the Plot-menu template and fit styles.
"""

import os

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6")

from physplot.core.units import label_mathtext, unit_html, unit_mathtext  # noqa: E402
from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402


@pytest.fixture
def window():
    from physplot_gui.app.main_window import MainWindow

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    win = MainWindow()
    win.state.load_dataframe(pd.DataFrame({"Time (s)": [1, 2, 3, 4], "Current (\\mu A)": [2.0, 4.0, 6.0, 8.0]}), name="d")
    win.central_table.set_dataframe(win.state.dataframe, win.state.roles)
    win._refresh_all()
    win.set_column_role("Time (s)", "X")
    win.set_column_role("Current (\\mu A)", "Y")
    yield win
    editor = getattr(win, "_plot_editor", None)
    if editor is not None:
        editor.close()
    win.close()
    app.processEvents()


def test_units_are_written_the_mathematical_way():
    assert unit_html("\\mu A") == "μA"
    assert unit_html("cm^-1") == "cm<sup>−1</sup>"
    assert unit_html("T_0") == "T<sub>0</sub>"
    assert unit_html("\\circ C") == "°C"
    assert unit_html("ohm") == "Ω"
    assert unit_html("volts") == "volts"
    assert unit_mathtext("volts") == "volts"
    assert unit_mathtext("cm^-1") == "$\\mathregular{cm^{-1}}$"
    assert label_mathtext("Current (\\mu A) vs time (s)") == "Current ($\\mathregular{\\mu{}A}$) vs time (s)"
    assert label_mathtext("$x$ (\\mu)") == "$x$ (\\mu)"


def test_header_shows_name_and_units_row(window):
    header = window.central_table.table.horizontalHeader()
    assert window.central_table.table.horizontalHeaderItem(1).text() == "2: Current"
    assert header.unit(1) == "\\mu A"
    assert header.unit(0) == "s"
    assert header.unit(5) is None


def test_gallery_click_draws_the_plot_without_generate(window):
    panel = window.mode_manager.panels["Simple"]
    before = len(window.state.timeline)
    assert panel.gallery.click("basic", "scatter_line")
    assert window.state.timeline[-1]["details"].startswith("Create basic scatter_line")
    assert len(window.state.timeline) > before
    figure = window.state.pp.last_figure
    assert "\\mathregular" in figure.axes[0].get_ylabel()


def test_plot_window_edits_titles_in_place(window):
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
    from PyQt6.QtTest import QTest

    panel = window.mode_manager.panels["Simple"]
    panel.gallery.click("basic", "scatter")
    canvas = window.plot_canvas()
    canvas.draw()
    ax = canvas.figure.axes[0]
    box = ax.xaxis.label.get_window_extent(canvas.get_renderer())
    assert canvas.inline_text_editor.text_at((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2) is ax.xaxis.label
    editor = canvas.inline_text_editor.edit(ax.xaxis.label)
    editor.setText("Time (ms)")
    QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
    assert ax.get_xlabel() == "Time (ms)"
    editor = canvas.inline_text_editor.edit(ax.title)
    editor.setText("unchanged")
    QTest.keyClick(editor, QtCore.Qt.Key.Key_Escape)
    assert ax.get_title() != "unchanged"


def test_operation_buttons_and_factor(window):
    panel = window.mode_manager.panels["Simple"]
    assert len(panel.operation_buttons.buttons()) == panel.function.count()
    panel.operation_buttons.button(panel.function.findText("multiply")).click()
    assert panel.value_label.text() == "Factor:" and panel.offset.text() == "1"
    panel.offset.setText("1000")
    panel.input_column.setCurrentIndex(1)
    panel.output_column.setEditText("I (nA)")
    panel._apply()
    assert window.state.dataframe["I (nA)"].tolist() == [2000.0, 4000.0, 6000.0, 8000.0]
    panel.operation_buttons.button(panel.function.findText("add")).click()
    assert panel.value_label.text() == "Value:"


def test_group_setup_by_rows_is_one_protocol_row(window):
    window.apply_group_spec({"mode": "rows", "ranges": [("A", 1, 2), ("B", 3, None)]})
    assert window.state.dataframe["Group"].tolist() == ["A", "A", "B", "B"]
    assert window.state.roles["Group"] == "Group"
    row = window.state.timeline[-1]
    assert row["action"] == "Set Groups" and len(row["workflow_indices"]) == 2
    assert "AssignGroupsStep" in window.sequence_code_text()
    panel = window.mode_manager.panels["Simple"]
    assert panel.gallery.click("overlay", "overlay_by_group")
    assert [line.get_label() for line in window.state.pp.last_figure.axes[0].lines] == ["A", "B"]


def test_template_and_fit_style_live_in_plot_menu(window):
    panel = window.mode_manager.panels["Simple"]
    assert not hasattr(panel, "style_module") and not hasattr(panel, "fit_style_preset")
    names = [action.text() for action in window.template_menu.actions()]
    assert names[0] == "None" and "Reload Templates" in names
    window.apply_fit_style({"label": "fit", "line_style": ":", "line_width": 1.5, "show_legend": False})
    assert panel.fit_label.text() == "fit" and panel.fit_line_style.currentText() == ":"
    assert not panel.fit_show_legend.isChecked()


def test_rows_groups_take_over_from_an_earlier_group_column(window):
    window.state.pp.dataset.add_column("Batch", [1, 1, 2, 2], {"title": "Batch"})
    window.central_table.set_dataframe(window.state.dataframe, window.state.roles)
    window.apply_group_spec({"mode": "column", "column": "Batch"})
    window.apply_group_spec({"mode": "rows", "ranges": [("A", 1, 1), ("B", 2, 3), ("C", 4, None)]})
    assert [c for c, r in window.state.roles.items() if r == "Group"] == ["Group"]
    panel = window.mode_manager.panels["Simple"]
    panel.gallery.click("overlay", "overlay_by_group")
    assert [line.get_label() for line in window.state.pp.last_figure.axes[0].lines] == ["A", "B", "C"]
    # The sequence replays to the same groups, and "end" fits a longer file.
    from physplot import PhysPlot
    from physplot.steps import AssignGroupsStep

    replay = PhysPlot()
    replay.load(pd.DataFrame({"Time (s)": range(6), "Current (\\mu A)": range(6)}), loader="dataframe", dataset_name="r")
    AssignGroupsStep("Group", "A: 1-1; B: 2-3; C: 4-end").apply(replay)
    assert replay.dataset.dataframe["Group"].tolist() == ["A", "B", "B", "C", "C", "C"]


def test_group_dialog_requires_every_row_and_hides_plotted_columns():
    from physplot_gui.widgets.group_setup import GroupSetupDialog

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    frame = pd.DataFrame({"t": [1, 2, 3, 4], "v": [1, 2, 3, 4], "name": list("aabb")})
    dialog = GroupSetupDialog(frame, None, roles={"t": "X", "v": "Y"})
    assert [dialog.column.itemData(i) for i in range(dialog.column.count())] == ["name"]
    dialog.by_rows.setChecked(True)
    dialog.ranges.item(1, 1).setText("4")  # row 3 now in no group
    with pytest.raises(ValueError, match="no group"):
        dialog.result_spec()
    dialog.close()
    app.processEvents()


def test_group_dialog_refuses_names_the_protocol_cannot_store():
    from physplot_gui.widgets.group_setup import GroupSetupDialog

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    frame = pd.DataFrame({"t": [1, 2, 3, 4], "v": [1, 2, 3, 4]})
    dialog = GroupSetupDialog(frame, None, roles={"t": "X", "v": "Y"})
    dialog.by_rows.setChecked(True)
    for bad in ("A;B", "run: 1"):
        dialog.ranges.item(0, 0).setText(bad)
        with pytest.raises(ValueError, match="cannot contain"):
            dialog.result_spec()
    dialog.ranges.item(0, 0).setText("run 1")
    assert dialog.result_spec()["ranges"][0][0] == "run 1"
    dialog.close()
    app.processEvents()


def _plot_canvas(window, plotter="basic", plot_type="scatter"):
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

    window.mode_manager.panels["Simple"].gallery.click(plotter, plot_type)
    canvas = window.plot_canvas()
    canvas.draw()
    return canvas


def test_bad_mathtext_in_plot_window_is_refused(window):
    from PyQt6.QtTest import QTest

    canvas = _plot_canvas(window)
    ax = canvas.figure.axes[0]
    before = ax.get_xlabel()
    messages = []
    canvas.inline_text_editor.on_error = messages.append
    editor = canvas.inline_text_editor.edit(ax.xaxis.label)
    assert editor.text() == "Time (s)"
    editor.setText("$x^$")
    QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
    assert ax.get_xlabel() == before
    canvas.draw()  # still draws
    assert messages and messages[0].startswith("Text not changed")


def test_in_place_edit_refreshes_the_explorer_and_inspector(window):
    from PyQt6.QtTest import QTest

    canvas = _plot_canvas(window)
    ax = canvas.figure.axes[0]
    manager = window._plot_editor.manager_for(canvas.figure)
    manager.select_artist(ax.title)
    editor = canvas.inline_text_editor.edit(ax.title)
    editor.setText("Renamed title")
    QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
    tree = manager.fe.tree
    labels = []
    stack = [tree.topLevelItem(0)]
    while stack:
        item = stack.pop()
        labels.append(item.text(0))
        stack.extend(item.child(i) for i in range(item.childCount()))
    assert any("Renamed title" in label for label in labels)
    assert not any("Current" in label and "Title" in label for label in labels)
    assert manager.selected_obj is ax.title


def test_in_place_text_edit_can_be_undone_and_redone(window):
    from PyQt6.QtTest import QTest

    canvas = _plot_canvas(window)
    ax = canvas.figure.axes[0]
    manager = window._plot_editor.manager_for(canvas.figure)
    before = ax.title.get_text()
    written = getattr(ax.title, "_physplot_source", None) or before  # the text as typed (units unformatted)
    editor = canvas.inline_text_editor.edit(ax.title)
    editor.setText("Another title")
    QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
    assert ax.title.get_text() == "Another title"
    manager.undo()
    assert ax.title.get_text() == before
    step = window.state.pp.workflow[canvas.figure._physplot_workflow_index]
    assert step.config["text"]["0.title"] == written  # the protocol follows the undo
    manager.redo()
    assert ax.title.get_text() == "Another title"
    assert step.config["text"]["0.title"] == "Another title"


def test_plot_window_edits_are_recorded_and_replay(window):
    from PyQt6.QtTest import QTest
    from physplot import PhysPlot

    canvas = _plot_canvas(window)
    ax = canvas.figure.axes[0]
    editor = canvas.inline_text_editor.edit(ax.yaxis.label)
    assert editor.text() == "Current (\\mu A)"  # what was written, not the mathtext
    editor.setText("I (\\mu A)")
    QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
    step = window.state.pp.workflow[canvas.figure._physplot_workflow_index]
    assert step.config["text"] == {"0.ylabel": "I (\\mu A)"}
    assert "text=" in window.state.timeline[-1]["code"] or "0.ylabel" in window.sequence_code_text()
    replay = PhysPlot()
    replay.load(window.state.dataframe.copy(), loader="dataframe", dataset_name="r")
    replay.set_roles(x="Time (s)", y="Current (\\mu A)")
    figure = replay.plot_with_module(step.plotter_id, step.plot_type, **step.config)
    assert figure.axes[0].get_ylabel() == "I ($\\mathregular{\\mu{}A}$)"


def test_inline_editor_ignores_double_clicks_on_other_canvases(window):
    from matplotlib.backend_bases import MouseEvent
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

    canvas = _plot_canvas(window)
    other = FigureCanvasQTAgg(canvas.figure)  # e.g. the Figure Editor on the same figure
    box = canvas.figure.axes[0].xaxis.label.get_window_extent(canvas.get_renderer())
    event = MouseEvent("button_press_event", other, (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2, button=1, dblclick=True)
    canvas.inline_text_editor._on_press(event)
    assert canvas.inline_text_editor._editor is None


def test_divide_by_zero_is_refused_and_multiply_by_zero_works(window):
    panel = window.mode_manager.panels["Simple"]
    panel.input_column.setCurrentIndex(1)
    panel.operation_buttons.button(panel.function.findText("divide")).click()
    panel.offset.setText("0")
    panel.output_column.setEditText("div0")
    panel._apply()
    assert "div0" not in window.state.dataframe.columns
    panel.operation_buttons.button(panel.function.findText("multiply")).click()
    panel.offset.setText("0")
    panel.output_column.setEditText("zero")
    panel._apply()
    assert window.state.dataframe["zero"].tolist() == [0.0, 0.0, 0.0, 0.0]


def test_unit_edge_cases():
    assert unit_html("run_1") == "run_1"
    assert unit_html("$\\mu$A") == "μA"
    assert unit_html("V_{max}") == "V<sub>max</sub>"
    assert label_mathtext("Sample (run_1)") == "Sample (run_1)"
    # a degree sign written the LaTeX way, and indices after a Greek letter
    assert unit_html("^\\circ C") == "°C"
    assert unit_mathtext("^{\\circ}C") == "$\\mathregular{^{\\circ}C}$"
    assert unit_html("\\mu_0") == "μ<sub>0</sub>"
    assert unit_mathtext("\\mu_0") == "$\\mathregular{\\mu{}_{0}}$"


def test_deleting_a_column_keeps_placeholder_names_unique(window):
    table = window.central_table
    table.delete_columns([0])
    names = table.column_names()
    assert len(names) == len(set(names))
    table.to_dataframe()  # used to raise TypeError on duplicate names
    panel = window.mode_manager.panels["Simple"]
    panel._apply()


def test_every_style_change_is_recorded_and_replayed(window):
    from physplot.core.edits import apply_edits
    from physplot_gui.figure_editor.easy_menu import build_menu

    canvas = _plot_canvas(window, plot_type="scatter_line")
    figure = canvas.figure
    ax = figure.axes[0]
    manager = window._plot_editor.manager_for(figure)
    line = ax.lines[0]

    def pick(artist, *path):
        menu = build_menu(manager, artist)
        for name in path[:-1]:
            menu = next(a for a in menu.actions() if a.text() == name).menu()
        next(a for a in menu.actions() if a.text() == path[-1]).trigger()

    step = window.state.pp.workflow[figure._physplot_workflow_index]
    pick(line, "Change colour", "Red")
    assert step.config["edits"]["0.line.0|set_color"] == "#d62728"
    ax.set_xlim(0, 10)  # what "Set the range" does underneath
    manager.history.do("Set the range", lambda: ax.set_xlim(0, 10), lambda: ax.set_xlim(1, 4))
    assert step.config["edits"]["0.axes|set_xlim"] == [0.0, 10.0]
    pick(line, "Hide this line")
    assert step.config["edits"]["0.line.0|set_visible"] is False
    manager.undo()
    assert step.config["edits"].get("0.line.0|set_visible", True) is True
    manager.undo()
    manager.undo()
    assert "0.axes|set_xlim" not in step.config["edits"] or step.config["edits"]["0.axes|set_xlim"] != [0.0, 10.0]
    manager.redo(); manager.redo(); manager.redo()
    fresh = window.state.pp.plot_with_module(step.plotter_id, step.plot_type, record=False, **step.config)
    assert fresh.axes[0].lines[0].get_color() == "#d62728"
    assert tuple(fresh.axes[0].get_xlim()) == (0.0, 10.0) and not fresh.axes[0].lines[0].get_visible()  # the redone hide is replayed too
    assert apply_edits(fresh, {"0.line.0|__class__": 1, "9.line.0|set_color": "red", "0.line.0|set_color": "blue"}) == 1


def test_plain_keyboard_units_are_written_with_symbols():
    assert unit_html("deg") == "°" and unit_html("degC") == "°C"
    assert unit_html("um") == "μm" and unit_html("uA") == "μA" and unit_html("kOhm") == "kΩ"
    assert unit_html("Angstrom") == "Å"
    assert unit_html("mbar") == "mbar" and unit_html("mol") == "mol" and unit_html("counts") == "counts"
    assert unit_mathtext("um") == "$\\mathregular{\\mu{}m}$"


def test_group_setup_opens_beside_the_table_and_then_draws(window):
    window.state.pp.dataset.add_column("Batch", ["a", "a", "b", "b"], {"title": "Batch"})
    window.central_table.set_dataframe(window.state.dataframe, window.state.roles)
    panel = window.mode_manager.panels["Simple"]
    drawn = []
    assert panel._open_groups(then=lambda: drawn.append(True))
    setup = window.side_panel()
    assert setup is window._group_setup and setup.window() is window  # not a window of its own
    assert setup.column.currentData() == "Batch"
    setup.apply_button.click()
    assert window.side_panel() is None and window.state.roles["Batch"] == "Group" and drawn == [True]
    assert panel.gallery.click("overlay", "overlay_by_group")
    assert [line.get_label() for line in window.state.pp.last_figure.axes[0].lines] == ["a", "b"]


def test_protocol_steps_read_as_plain_sentences(window):
    from physplot_gui.panels.recorder_mode_panel import DELETE_COLUMN, SENTENCE_COLUMN

    window._refresh_all()
    table = window.mode_manager.panels["Advanced"].sequence_builder.timeline
    sentences = [table.item(row, SENTENCE_COLUMN).text() for row in range(table.rowCount())]
    assert sentences[-2:] == ["Use “Time (s)” as X (across the bottom)", "Use “Current (μA)” as Y (up the side)"]
    assert all(table.isColumnHidden(c) for c in (2, 3, 4)) and table.cellWidget(0, DELETE_COLUMN) is None
    before = table.rowCount()
    table.cellClicked.emit(before - 1, DELETE_COLUMN)  # the x deletes the step
    QtWidgets.QApplication.processEvents()
    assert table.rowCount() == before - 1


def test_fit_line_style_menu_hides_presets_that_change_nothing(window):
    assert window._same_as_fit_defaults({"line_style": "--", "line_width": 2.0, "label": "", "show_legend": True})
    assert not window._same_as_fit_defaults({"line_style": ":", "line_width": 2.0})
    window._populate_fit_style_menu()
    names = [a.text() for a in window.fit_style_menu.actions()]
    assert "Default LSQ Fit" not in names
