"""The three working panels are also reachable from the top menu bar."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd  # noqa: E402

from physplot.qt_compat import QtWidgets  # noqa: E402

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
    assert texts[0] == "Transformation Gallery..." and "Applies to: V (V)" in texts and "ln" in texts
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
    assert chooser.categories.count() >= 5 and chooser.grid.count() > 5
    chooser.categories.setCurrentRow(1)
    chooser.categories.setCurrentRow(0)
    item = next(chooser.grid.item(i) for i in range(chooser.grid.count())
                if chooser.grid.item(i).text() == "scatter(x, y)")
    chooser.choose(item)
    _APP.processEvents()
    assert win.plot_canvas() is not None
    win.close()


def test_transformation_gallery_applies_to_the_chosen_column():
    from physplot_gui.widgets.transform_chooser import TransformChooser

    win = _window()
    chooser = TransformChooser(win)
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    assert names[:3] == ["Basic", "Logs and powers", "Trigonometry"]
    chooser.column.setCurrentText("V (V)")
    chooser.categories.setCurrentRow(1)
    item = next(chooser.grid.item(i) for i in range(chooser.grid.count()) if chooser.grid.item(i).toolTip()
                and chooser.grid.item(i).text() == "Square")
    chooser.choose(item)
    assert list(win.state.dataframe.iloc[:, -1])[-1] == 64.0
    win.close()
