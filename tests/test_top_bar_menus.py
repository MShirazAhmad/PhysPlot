"""The three working panels are also reachable from the top menu bar."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd  # noqa: E402

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402

_APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _window():
    from physplot_gui.app.main_window import MainWindow

    win = MainWindow()
    win.state.load_dataframe(pd.DataFrame({"Time (s)": [1, 2, 3, 4], "V (V)": [2.0, 4.0, 6.0, 8.0]}), name="d")
    win.central_table.set_dataframe(win.state.dataframe, win.state.roles)
    win._refresh_all()
    return win


def _texts(menu):
    return [a.text() for a in menu.actions() if a.text()]


def test_data_transform_and_plot_menus_work():
    win = _window()
    win._fill_data_menu()
    assert {"Import Data...", "Import Folder...", "Export Data..."} <= set(_texts(win.data_menu))
    assert "Import with a specific loader" in _texts(win.data_menu)

    win.central_table.table.setCurrentCell(0, 1)
    win._fill_transform_menu()
    texts = _texts(win.transform_menu)
    assert texts[0] == "Help me calculate..." and "Applies to: V (V)" in texts and "ln" in texts
    action = next(a for a in win.transform_menu.actions() if a.text() == "x²")
    action.trigger()
    assert any(c.startswith("V (V)") and c != "V (V)" for c in win.state.dataframe.columns)
    assert list(win.state.dataframe.iloc[:, -1])[-1] == 64.0

    win._fill_choose_plot_menu()
    groups = _texts(win.choose_plot_menu)
    assert "Lines & bars" in groups or "Lines, bars and markers" in groups
    group = win.choose_plot_menu.actions()[0].menu()
    assert any(a.text() == "scatter(x, y)" for a in group.actions())
    win.set_column_role("Time (s)", "X")
    win.set_column_role("V (V)", "Y")
    next(a for a in group.actions() if a.text() == "scatter(x, y)").trigger()
    _APP.processEvents()
    assert win.plot_canvas() is not None
    win.close()


def test_plot_gallery_picks_like_origin():
    from physplot_gui.widgets.plot_chooser import PlotChooser

    win = _window()
    win.set_column_role("Time (s)", "X")
    win.set_column_role("V (V)", "Y")
    chooser = PlotChooser(win._simple_panel(), win)
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    assert "Suggested for your data" in names and chooser.categories.count() >= 6
    assert chooser.grid.count() >= 3
    chooser.categories.setCurrentRow(names.index("Suggested for your data"))
    item = next(chooser.grid.item(i) for i in range(chooser.grid.count())
                if chooser.grid.item(i).text() == "scatter(x, y)")
    chooser.tile_chosen(chooser.tile_for(item))
    _APP.processEvents()
    assert win.plot_canvas() is not None
    win.close()


def test_plot_gallery_search_recents_favourites_and_greyed_tiles():
    from physplot_gui.widgets.plot_chooser import PlotChooser

    win = _window()
    chooser = PlotChooser(win._simple_panel(), win)
    chooser.search.setText("histogram")
    assert 0 < chooser.grid.count() and all("histogram" in (chooser.tile_for(chooser.grid.item(i)).label
                                                           + chooser.tile_for(chooser.grid.item(i)).tip).lower()
                                            for i in range(chooser.grid.count()))
    chooser.search.setText("")
    key = chooser.tiles[0].key
    chooser.toggle_favourite(key)
    assert key in chooser.favourites and chooser.categories.item(0).text().endswith("Favourites")
    chooser.toggle_favourite(key)
    assert key not in chooser.favourites
    chooser.record_use("basic|scatter")
    assert chooser.recent[0] == "basic|scatter"
    # a plot that needs three number columns is greyed out for two-column data
    grey = [t for t in chooser.tiles if not t.enabled and "number columns" in t.reason]
    assert grey and all(t.category for t in grey)
    chooser.live.setChecked(True)  # thumbnails from the data must not crash
    for _ in range(40):
        _APP.processEvents()
        chooser._draw_next()
    chooser.live.setChecked(False)
    win.close()


def _gallery_tile(chooser, label):
    return next(t for t in chooser.tiles if t.label == label)


def test_transformation_gallery_applies_to_several_columns_with_a_value():
    from physplot_gui.widgets.transform_chooser import ApplyDialog, TransformChooser

    win = _window()
    chooser = TransformChooser(win)
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    order = ["Arithmetic", "Powers and logs", "Trigonometry", "Rounding", "Totals and extremes", "Calculus",
             "Coordinates", "Scaling and cleaning", "Special numbers", "XRD"]
    assert [n for n in names if n in order] == order and "Other" not in names  # every category, in this order
    labels = [t.label for t in chooser.tiles if not t.key.startswith("multi|my:")]
    assert len(labels) == len(set(labels))  # one tile per calculation: no NumPy or plugin twin beside it
    assert "NumPy name: sin" in _gallery_tile(chooser, "Sine").tip
    assert all(not t.icon.isNull() for t in chooser.tiles)
    dialog = ApplyDialog(win, _gallery_tile(chooser, "Multiply by a value"))
    for i in range(dialog.checks.count()):
        dialog.checks.item(i).setCheckState(QtCore.Qt.CheckState.Checked)
    dialog.value.setValue(10.0)
    before = len(win.state.dataframe.columns)
    dialog.apply()
    assert len(win.state.dataframe.columns) == before + len(dialog.checked_columns())
    chooser.search.setText("square")
    assert chooser.grid.count() >= 1  # the built-in and NumPy's square
    win.close()


def test_two_input_and_two_output_transforms_ask_for_their_columns():
    from physplot_gui.widgets.transform_chooser import ApplyDialog, TransformChooser

    win = _window()
    chooser = TransformChooser(win)
    ratio = _gallery_tile(chooser, "A ÷ B")
    assert ratio.enabled
    dialog = ApplyDialog(win, ratio)
    assert len(dialog.inputs) == 2 and len(dialog.outputs) == 1
    first, second = dialog.columns[0], dialog.columns[1]
    dialog.inputs[0].setCurrentText(first)
    dialog.inputs[1].setCurrentText(second)
    assert dialog.apply_button.isEnabled() and dialog.preview.rowCount() == 5
    dialog.inputs[1].setCurrentText(first)
    assert not dialog.apply_button.isEnabled() and "different" in dialog.message.text()
    dialog.inputs[1].setCurrentText(second)
    name = dialog.outputs[0].text()
    dialog.apply()
    assert name in win.state.dataframe.columns
    # two outputs: one name box each, both columns appear
    polar = ApplyDialog(win, _gallery_tile(chooser, "r, θ → x, y"))
    assert len(polar.inputs) == 2 and len(polar.outputs) == 2
    polar.outputs[1].setText(polar.outputs[0].text())
    assert not polar.apply_button.isEnabled()
    polar.outputs[1].setText("my y")
    polar.outputs[0].setText("my x")
    polar.apply()
    assert {"my x", "my y"} <= set(win.state.dataframe.columns)
    assert "TransformColumnsStep" in repr(win.state.pp.workflow[-1].__class__)
    win.close()


def test_transform_gallery_greys_out_what_the_data_cannot_do():
    from physplot_gui.widgets.transform_chooser import TransformChooser

    win = _window()
    chooser = TransformChooser(win)
    win.state.dataframe[win.state.dataframe.columns[1:]] = "text"
    chooser.build()
    assert any(not t.enabled and "number columns" in t.reason for t in chooser.tiles)
    win.close()


def _entry(editor, label):
    return next(e for e in editor.entries if e["label"] == label)


def test_pipeline_builder_library_blocks_formulas_and_run(tmp_path):
    from physplot_gui.widgets.pipeline_editor import PipelineEditor

    win = _window()
    editor = PipelineEditor(win)
    cats = editor.category_names()
    assert cats[0] == "Sources" and {"Arithmetic", "Outputs"} <= set(cats)
    a = editor.add_block("column", win.state.dataframe.columns[0])
    b = editor.add_block("column", win.state.dataframe.columns[1])
    ratio = editor.add_block("module", "ratio_columns")
    assert ratio in editor.node_items and editor.node_items[ratio].face.text() == "u ÷ v"
    assert not editor.run_button.isEnabled() and "needs a wire" in editor.message.text()
    items = editor.node_items
    assert editor.wire(items[a].out_ports[0], items[ratio].in_ports[0])
    assert editor.wire(items[b].out_ports[0], items[ratio].in_ports[1])
    assert editor.run_button.isEnabled() and editor.wires and editor.wires[0].label.text() != ""
    first, second = win.state.dataframe.columns[0], win.state.dataframe.columns[1]
    assert editor.formula_box.toPlainText() == f"result = {first} ÷ {second}"
    number = editor.add_block("constant")
    twice = editor.add_block("module", "multiply")
    editor.pipeline.nodes[twice]["value"] = 2.0
    assert editor.wire(items[ratio].out_ports[0], items[twice].in_ports[0])
    assert "× 2" in editor.formula_box.toPlainText()
    assert not editor.wire(items[twice].out_ports[0], items[ratio].in_ports[0])  # loop refused
    assert len(editor.pipeline.edges) == 3  # the refused wire removed nothing
    path = str(tmp_path / "p.json")
    editor.save_to(path)
    editor.clear()
    editor.open_from(path)
    assert len(editor.wires) == 3
    before = len(win.state.dataframe.columns)
    editor.keep.setChecked(False)
    editor.run()
    assert len(win.state.dataframe.columns) == before + 1  # only the final result stays
    win.close()


def test_pipeline_builder_saves_a_transformation_into_the_library(tmp_path, monkeypatch):
    from physplot.core import pipeline as pl
    from physplot_gui.widgets.pipeline_editor import PipelineEditor

    monkeypatch.setattr(pl, "custom_dir", lambda: tmp_path)
    win = _window()
    editor = PipelineEditor(win)
    cols = list(win.state.dataframe.columns)
    a, b = editor.add_block("column", cols[0]), editor.add_block("column", cols[1])
    ratio = editor.add_block("module", "ratio_columns")
    editor.wire(editor.node_items[a].out_ports[0], editor.node_items[ratio].in_ports[0])
    editor.wire(editor.node_items[b].out_ports[0], editor.node_items[ratio].in_ports[1])
    editor.save_transformation("Ratio of two")
    assert "My transformations" in editor.category_names()
    assert any(e["label"] == "Ratio of two" and e["category"] == "My transformations" for e in editor.entries)
    # it is a block now: place it, wire two columns, read its printed function
    editor.clear()
    blk = editor.add_block("module", "my:ratio_of_two")
    assert editor.pipeline.formula(blk)[0].startswith("Ratio of two(")
    editor.delete_transformation("my:ratio_of_two")
    assert not any(e["label"] == "Ratio of two" for e in editor.entries)
    win.close()


def test_pipeline_builder_import_plot_export_blocks(tmp_path):
    import pandas as pd
    from physplot_gui.widgets.pipeline_editor import PipelineEditor

    win = _window()
    editor = PipelineEditor(win)
    src = tmp_path / "data.csv"
    pd.DataFrame({"x": [1.0, 2.0, 3.0], "y": [2.0, 4.0, 6.5]}).to_csv(src, index=False)
    imp = editor.add_block("import")
    exp = editor.add_block("export")
    plot = editor.add_block("plot")
    editor.pipeline.nodes[imp]["path"] = str(src)
    editor.pipeline.nodes[exp]["path"] = str(tmp_path / "out.csv")
    assert not editor.run_button.isEnabled()  # the plot still needs its two wires
    editor.remove_selected()
    editor.scene.clearSelection()
    editor.node_items[plot].setSelected(True)
    editor.remove_selected()
    assert editor.run_button.isEnabled() and editor.pipeline.import_path() == str(src)
    editor.run()
    assert (tmp_path / "out.csv").exists() and list(pd.read_csv(tmp_path / "out.csv").columns) == ["x", "y"]
    win.close()


def test_pipeline_builder_wires_by_mouse_drag():
    """Real press-move-release on the canvas, as a hand does it (a drag from a dot once crashed the app)."""
    from physplot.qt_compat import QtGui as _QtGui
    from physplot_gui.widgets.pipeline_editor import PipelineEditor

    win = _window()
    win.show()
    next(a for a in win.edit_menu.actions() if a.text().startswith("Transformation Builder")).trigger()
    editor = win._pipeline_editor
    assert isinstance(editor, PipelineEditor) and editor.isVisible() and editor.isWindow()
    _APP.processEvents()
    column = editor.add_node("column", win.state.dataframe.columns[0])
    module = editor.add_node("module", "log10")
    out = editor.node_items[column].out_ports[0]
    target = editor.node_items[module].in_ports[0]

    from PyQt6.QtTest import QTest

    view = editor.view

    def at(port):
        return view.mapFromScene(port.scenePos())

    QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=at(out))
    assert editor.scene.drag is not None
    QTest.mouseMove(view.viewport(), at(target))
    QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=at(target))
    assert editor.scene.drag is None and editor.pipeline.edges == [(column, 0, module, 0)]
    # picking up the wire at the input removes it
    QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=at(target))
    QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=at(target))
    assert editor.pipeline.edges == []
    win.close()


def test_pipeline_builder_inputs_are_column_pickers_and_outputs_name_columns():
    from physplot_gui.widgets.pipeline_editor import PipelineEditor

    win = _window()
    editor = PipelineEditor(win)
    cols = list(win.state.dataframe.columns)
    ratio = editor.add_block("module", "ratio_columns")
    item = editor.node_items[ratio]
    assert len(item.in_boxes) == 2 and len(item.out_edits) == 1 and not editor.run_button.isEnabled()
    assert "wire or a column" in editor.message.text()
    # pick the two columns right on the block
    item.in_boxes[0].choose(cols[0])
    item.in_boxes[1].choose(cols[1])
    assert editor.run_button.isEnabled() and editor.formula_box.toPlainText() == f"result = {cols[0]} ÷ {cols[1]}"
    assert editor.wires == []  # picked columns are not drawn as separate blocks
    # name the output column, then feed the result on to a second block instead
    item.out_edits[0].setText("my ratio")
    item.out_edits[0].textEdited.emit("my ratio")
    assert editor.pipeline.nodes[ratio]["outputs"] == ["my ratio"]
    twice = editor.add_block("module", "multiply")
    editor.pipeline.nodes[twice]["value"] = 2.0
    assert editor.wire(item.out_ports[0], editor.node_items[twice].in_ports[0])
    assert not item.out_edits[0].isEnabled() and not editor.node_items[twice].in_boxes[0].isEnabled()
    assert "× 2" in editor.formula_box.toPlainText()
    before = len(win.state.dataframe.columns)
    editor.run()
    assert len(win.state.dataframe.columns) == before + 2  # the in-between column is kept (box ticked)
    win.close()


def test_tools_open_inside_the_main_window_not_as_separate_windows():
    from physplot_gui.widgets.pipeline_editor import PipelineEditor

    win = _window()
    win._set_panels_wanted(True)
    win.show()
    _APP.processEvents()

    def windows():
        return {w for w in QtWidgets.QApplication.topLevelWidgets()
                if w.isVisible() and w.isWindow() and w.graphicsProxyWidget() is None}

    top_levels = windows()
    win.show_transform_chooser()
    assert win.side_panel() is win._transform_chooser and win.side_stack.isVisible()
    assert win._transform_chooser.window() is win
    chooser = win._transform_chooser
    chooser.tile_chosen(_gallery_tile(chooser, "A ÷ B"))  # the Apply form replaces the gallery in place
    form = win.side_panel()
    assert form is not chooser and form.window() is win and form.back is chooser
    form.go_back()
    assert win.side_panel() is chooser
    win.show_plot_chooser()
    assert win.side_panel() is win._plot_chooser
    win.show_calculate_guide()
    assert win.side_panel() is win._guide and win._guide.window() is win
    win._guide.close_button.click()
    assert win.side_panel() is None and not win.side_stack.isVisible()
    win.show_pipeline_builder()  # the Transformation Builder is a window of its own (Edit menu)
    editor = win._pipeline_editor
    assert isinstance(editor, PipelineEditor) and editor.isWindow() and editor.windowTitle() == "Transformation Builder"
    editor.add_block("module", "log10")
    editor.close_button.click()
    assert not editor.isVisible()
    win.show_pipeline_builder()
    assert len(editor.pipeline.nodes) == 1  # the diagram is kept between openings
    editor.close_button.click()
    win.close()


def test_pipeline_fields_open_a_real_menu_and_plugin_pins_use_their_names():
    from physplot_gui.widgets.pipeline_editor import NodeItem, PipelineEditor

    win = _window()
    win.show()
    win.show_pipeline_builder()
    editor = win._pipeline_editor
    _APP.processEvents()
    block = editor.add_block("module", "17_xrd_lattice_parameter")
    item: NodeItem = editor.node_items[block]
    assert [t.toolTip() for t in item.pin_labels[:2]] == ["2θ (deg)", "Intensity"]
    assert item.title.text() == "Lattice Parameter (cubic)"  # the XRD category is named in the library
    menu = item.in_boxes[0].open_menu(wait=False)
    assert isinstance(menu, QtWidgets.QMenu) and menu.isWindow()
    texts = [a.text() for a in menu.actions()]
    assert texts[1:] == list(win.state.dataframe.columns)
    menu.actions()[1].trigger()
    menu.close()
    assert editor.pipeline.input_column(block, 0) == win.state.dataframe.columns[0]
    assert item.in_boxes[0].text() == win.state.dataframe.columns[0]
    assert isinstance(editor, PipelineEditor)
    win.close()


def test_pipeline_builder_code_line_goes_both_ways():
    win = _window()
    win.set_column_role("Time (s)", "X")
    win.set_column_role("V (V)", "Y")
    win.show_pipeline_builder()
    editor = win._pipeline_editor
    editor.clear()
    editor.code_box.setPlainText("plot(x, normalize(y))")
    assert editor._code_dirty
    assert editor.apply_code()
    kinds = sorted(n["kind"] for n in editor.pipeline.nodes.values() if not n.get("hidden"))
    assert kinds == ["module", "plot"] and not editor._code_dirty
    assert editor.code_box.toPlainText() == "plot(x, normalize(y))"
    editor.add_block("module", "derivative")  # a diagram change shows up in the code line
    assert "derivative(" in editor.code_box.toPlainText()
    editor.code_box.setPlainText("plot(x, nonsense(y))")
    assert not editor.apply_code() and "nonsense" in editor.message.text()
    assert "derivative(" not in editor.message.text()
    editor.close_button.click()
    win.close()


def test_fully_wired_block_folds_to_its_function_name():
    win = _window()
    win.set_column_role("Time (s)", "X")
    win.set_column_role("V (V)", "Y")
    win.show_pipeline_builder()
    editor = win._pipeline_editor
    editor.clear()
    editor.code_box.setPlainText('plot(x, normalize(derivative(y, x)))')
    assert editor.apply_code()
    editor.refresh()
    items = {editor.pipeline.nodes[i]["name"]: it for i, it in editor.node_items.items()
             if editor.pipeline.nodes[i]["kind"] == "module"}
    assert items["normalize_max"].compact and items["normalize_max"].function_title() == "Normalize"
    assert not items["derivative"].compact  # its inputs are picked columns: it keeps its fields
    items["normalize_max"].mouseDoubleClickEvent(type("E", (), {"accept": lambda self: None})())
    assert not items["normalize_max"].compact  # double-click opens it
    editor.close_button.click()
    win.close()
