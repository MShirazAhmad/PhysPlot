"""Plots open inside the main window (right of the table), can pop out and dock back."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd  # noqa: E402

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402

APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _window(width=1500, height=930):
    from physplot_gui.app.main_window import MainWindow

    settings = QtCore.QSettings("PhysLab", "PhysPlot")
    for key in ("plot/docked", "plot/bigger", "plot/parts", "layout/plot_width", "layout/side_width"):
        settings.remove(key)
    win = MainWindow()
    win.state.load_dataframe(pd.DataFrame({"t (s)": [1.0, 2, 3, 4], "v (V)": [2.0, 4, 6, 9]}), name="d")
    win.central_table.set_dataframe(win.state.dataframe, win.state.roles)
    win._refresh_all()
    win._set_panels_wanted(True)  # the bottom panels are off by default
    win.resize(width, height)
    win.show()
    APP.processEvents()
    win.set_column_role("t (s)", "X")
    win.set_column_role("v (V)", "Y")
    win.mode_manager.panels["Simple"].gallery.click("basic", "scatter")
    APP.processEvents()
    return win


def test_plot_opens_in_the_main_window_with_its_tools():
    win = _window()
    editor = win._plot_editor
    assert not editor.isWindow() and editor.window() is win and win.plot_pane.isVisible()
    assert win.plot_pane.editor is editor and not editor.menuBar().isVisible()
    assert win.plot_canvas() is editor.fm.canvas and win.plot_canvas().height() > 250
    # The window's menus are under Menu; Undo keeps its shortcut while the plot has the focus.
    titles = [a.text() for a in win.plot_pane.menu_button.menu().actions()]
    assert {"File", "Edit"} <= set(titles)
    assert editor.undo_action.shortcut().toString() == "Ctrl+Z"
    assert editor.undo_action in editor.actions()
    # Main-window shortcuts stay with the main window while docked.
    from physplot_gui.widgets.plot_pane import _leaf_actions

    keys = {a.text(): a.shortcut().toString() for a in _leaf_actions(editor.menuBar())}
    assert keys.get("Open...", "") == "" and "Ctrl+O" not in keys.values() and "Ctrl+S" not in keys.values()
    win.plot_pane.parts_button.setChecked(True)
    assert editor.left_splitter.isVisible()
    win.plot_pane.parts_button.setChecked(False)
    assert not editor.left_splitter.isVisible()
    editor.close()
    win.close()
    APP.processEvents()


def test_bigger_plot_hides_the_panels_below_and_is_remembered():
    win = _window()
    pane = win.plot_pane
    if pane.bigger_button.isChecked():
        pane.bigger_button.click()
    assert win.mode_manager.stack.isVisible()
    pane.bigger_button.click()
    assert not win.mode_manager.stack.isVisible() and pane.bigger_button.text() == "Show panels"
    assert QtCore.QSettings("PhysLab", "PhysPlot").value("plot/bigger") == "true"
    win.mode_manager.set_mode("Advanced")  # choosing a mode shows its panel again
    assert win.mode_manager.stack.isVisible() and not pane.bigger_button.isChecked()
    win._plot_editor.close()
    win.close()
    APP.processEvents()


def test_small_window_gives_the_plot_the_height():
    win = _window(1100, 720)
    assert win.plot_pane.bigger_button.isChecked() and not win.mode_manager.stack.isVisible()
    assert win.plot_canvas().height() > 250
    win._plot_editor.close()
    win.close()
    APP.processEvents()


def test_pop_out_and_dock_back():
    win = _window()
    editor = win._plot_editor
    win.pop_out_plots()
    APP.processEvents()
    assert editor.isWindow() and editor.menuBar().isVisible() and not win.plot_pane.isVisible()
    assert QtCore.QSettings("PhysLab", "PhysPlot").value("plot/docked") == "false"
    assert editor._dock_action.isVisible()
    # a new plot goes to the popped-out window
    win.mode_manager.panels["Simple"].gallery.click("basic", "line")
    APP.processEvents()
    assert editor.tab_widget.count() == 2 and editor.isWindow()
    editor._dock_action.trigger()
    APP.processEvents()
    assert not editor.isWindow() and win.plot_pane.isVisible() and win.plot_pane.editor is editor
    assert QtCore.QSettings("PhysLab", "PhysPlot").value("plot/docked") == "true"
    win.close_plots()  # the x of the plot area
    APP.processEvents()
    assert win._plot_editor is None and not win.plot_pane.isVisible()
    win.close()
    APP.processEvents()


def test_live_plot_follows_the_table():
    win = _window()
    win.generate_module_plot("basic", "scatter")
    pane = win.plot_pane
    figure = win._live_spec["figure"]
    ax = figure.get_axes()[0]
    before = [tuple(p) for p in ax.collections[0].get_offsets()] if ax.collections and len(ax.collections[0].get_offsets()) else None
    assert not pane.live_button.isChecked()
    pane.live_button.click()
    assert win._live_on
    # change a value in the table: the plot on screen follows
    win.central_table.table.item(3, 1).setText("40")
    win.central_table.table_edited.emit()
    win._live_refresh()
    data = [artist for artist in ax.lines + ax.collections if not str(artist.get_label()).startswith("_physplot")][0]
    values = data.get_ydata() if hasattr(data, "get_ydata") else data.get_offsets()[:, 1]
    assert 40 in list(map(float, values))
    assert before is None or before != [tuple(p) for p in ax.collections[0].get_offsets()]
    pane.live_button.click()
    assert not win._live_on
    win._plot_editor.close()
    win.close()
    APP.processEvents()


def test_sidebar_buttons_press_and_release_the_tools():
    win = _window()
    buttons = win._rail_buttons
    assert not any(b.isChecked() for b in buttons.values())
    buttons["transform"].click()
    assert win.side_stack.isVisible() and buttons["transform"].isChecked()
    buttons["plot"].click()  # one at a time: the Plot button takes over
    assert buttons["plot"].isChecked() and not buttons["transform"].isChecked()
    buttons["plot"].click()
    assert not win.side_stack.isVisible() and not buttons["plot"].isChecked()
    buttons["import"].click()  # Import is a gallery too: categories in the sidebar, tiles beside it
    assert buttons["import"].isChecked() and win.side_panel() is win._import_panel
    assert win.rail._subs["import"].layout().count() >= 5
    win.show_transform_chooser()  # opening from a menu presses the button too
    assert buttons["transform"].isChecked()
    assert win.rail._subs["transform"].layout().count() >= 6  # the gallery's categories sit in the sidebar
    assert win._transform_chooser.categories.isHidden()
    win.close()
    APP.processEvents()


def test_tables_like_excel_sheets():
    import pandas as pd

    win = _window()
    assert win.sheet_bar.names() == ["Table1"]
    win.central_table.table.item(1, 1).setText("7")
    win.central_table.table_edited.emit()
    index = win.new_sheet()  # a blank Table2, opened
    assert win.sheet_bar.names() == ["Table1", "Table2"] and win._sheet_index == index
    assert win.state is win.sheets[1]["state"] and win.state.row_count == 0
    # work on Table2 only: Table1 keeps its data
    win.state.load_dataframe(pd.DataFrame({"a": [1.0, 2, 3]}), name="Table2")
    win.central_table.set_dataframe(win.state.dataframe, win.state.roles)
    win.rename_sheet(1, "Peaks")
    assert win.sheet_bar.names() == ["Table1", "Peaks"]
    win.rename_sheet(1, "table1")  # a name already taken is refused
    assert win.sheet_bar.names()[1] == "Peaks"
    win.switch_sheet(0)
    assert win.state is win.sheets[0]["state"] and list(win.state.dataframe.columns)[:2] == ["t (s)", "v (V)"]
    assert str(win.state.dataframe["v (V)"].iloc[0]) in ("7", "7.0")
    win.switch_sheet(1)
    assert list(win.state.dataframe.columns) == ["a"]
    frame = win.sheet_frame(1)
    assert frame.shape == (3, 1)
    win.duplicate_sheet(1)
    assert win.sheet_bar.names()[-1] == "Peaks copy"
    # a calculation lands in the open table only
    win.switch_sheet(1)
    win.apply_multi_transform(["a", "a"], "sum_columns", ["a+a"])
    assert "a+a" in win.state.dataframe.columns
    win.switch_sheet(0)
    assert "a+a" not in win.state.dataframe.columns
    win.close()
    APP.processEvents()


def test_edit_and_delete_a_saved_transformation(tmp_path, monkeypatch):
    from physplot.core import pipeline as pl
    from physplot_gui.widgets.pipeline_editor import PipelineEditor

    monkeypatch.setattr(pl, "custom_dir", lambda: tmp_path)
    p = pl.Pipeline()
    m, d = p.add_column("m"), p.add_column("d")
    div = p.add_module("ratio_columns")
    p.connect(m, 0, div, 0)
    p.connect(d, 0, div, 1)
    pl.save_custom(p, "Ratio two")
    win = _window()
    win.edit_custom_transformation("ratio_two")
    editor = win._edit_windows[-1]
    assert isinstance(editor, PipelineEditor) and editor.isWindow() and "Ratio two" in editor.windowTitle()
    assert editor.run_button.isHidden() and editor.save_block.text() == "Save changes"
    kinds = {e["kind"] for e in editor.entries}  # no data, plot or export blocks: inputs/outputs stay defined
    assert not kinds & {"column", "import", "plot", "export"} and "module" in kinds
    # change it: add a scale step after the ratio, then save
    scale = editor.add_block("module", "multiply_value") if any(
        e["key"] == "multiply_value" for e in editor.entries) else None
    assert editor.save_changes()
    assert [i["name"] for i in pl.list_custom()] == ["Ratio two"]
    editor.close()
    pl.delete_custom("ratio_two")
    assert pl.list_custom() == []


def test_advanced_group_is_always_in_the_sidebar():
    win = _window()
    rail = win.rail
    assert rail.buttons["recipe"].isVisibleTo(rail)
    assert not win.mode_switcher.isVisible()
    rail.buttons["recipe"].click()
    assert win.side_panel() is win._recipe_panel


def test_transform_gallery_shows_create_edit_delete(tmp_path, monkeypatch):
    from physplot.core import pipeline as pl
    from physplot.qt_compat import QtWidgets

    monkeypatch.setattr(pl, "custom_dir", lambda: tmp_path)
    p = pl.Pipeline()
    m, d = p.add_column("m"), p.add_column("d")
    div = p.add_module("ratio_columns")
    p.connect(m, 0, div, 0)
    p.connect(d, 0, div, 1)
    pl.save_custom(p, "Ratio two")
    win = _window()
    win.rail.buttons["transform"].click()
    chooser = win._transform_chooser
    assert chooser.create_button.text().endswith("Create")
    assert not chooser.edit_button.isEnabled() and not chooser.delete_button.isEnabled()
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    chooser.categories.setCurrentRow(names.index("My transformations"))
    labels = [chooser.tile_for(chooser.grid.item(i)).label for i in range(chooser.grid.count())]
    assert "Create a transformation" in labels and any("Ratio" in label for label in labels)
    chooser.grid.setCurrentRow(next(i for i, label in enumerate(labels) if "Ratio" in label))
    assert chooser.edit_button.isEnabled() and chooser.delete_button.isEnabled()
    chooser.edit_button.click()
    assert win._edit_windows[-1].isWindow()
    win._edit_windows[-1].close()
    monkeypatch.setattr(QtWidgets.QMessageBox, "exec", lambda self: QtWidgets.QMessageBox.StandardButton.Yes)
    chooser.delete_button.click()
    assert pl.list_custom() == []
    chooser.create_button.click()
    assert win._pipeline_editor is not None and win._pipeline_editor.isVisible()


def test_right_click_menus_in_the_transform_gallery(tmp_path, monkeypatch):
    from physplot.core import pipeline as pl
    from physplot.qt_compat import QtWidgets

    monkeypatch.setattr(pl, "custom_dir", lambda: tmp_path)
    p = pl.Pipeline()
    m, d = p.add_column("m"), p.add_column("d")
    div = p.add_module("ratio_columns")
    p.connect(m, 0, div, 0)
    p.connect(d, 0, div, 1)
    pl.save_custom(p, "Ratio two")
    win = _window()
    win.rail.buttons["transform"].click()
    chooser = win._transform_chooser
    shown = []
    monkeypatch.setattr(QtWidgets.QMenu, "exec", lambda self, *a, **k: shown.append([x.text() for x in self.actions()]))
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    chooser.categories.setCurrentRow(names.index("My transformations"))
    labels = [chooser.tile_for(chooser.grid.item(i)).label for i in range(chooser.grid.count())]
    chooser._tile_menu(chooser.grid.visualItemRect(chooser.grid.item(labels.index("Ratio two"))).center())
    assert shown[-1][0].startswith("Edit") and shown[-1][1].startswith("Delete")
    chooser.categories.setCurrentRow(names.index("Arithmetic"))
    chooser._tile_menu(chooser.grid.visualItemRect(chooser.grid.item(0)).center())
    assert shown[-1][0].startswith("Built-in") and any("own version" in text for text in shown[-1])
    chooser._start_from(chooser.tile_for(chooser.grid.item(0)))
    assert win._pipeline_editor is not None and win._pipeline_editor.isVisible()
