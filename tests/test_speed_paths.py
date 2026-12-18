"""The table and plugin paths that were slow: they stay correct and stay fast enough."""
from __future__ import annotations

import os
import time

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6")

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402
from physplot_gui.widgets.central_table import CentralTable  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def frame(rows=50):
    return pd.DataFrame({"t": np.arange(rows, dtype=float), "v": np.arange(rows) * 0.5, "name": ["a"] * rows})


def test_to_dataframe_matches_what_was_shown(app):
    table = CentralTable()
    table.set_dataframe(frame(), {"t": "X", "v": "Y"})
    out = table.to_dataframe()
    assert list(out.columns)[:3] == ["t", "v", "name"]
    np.testing.assert_allclose(out["t"], np.arange(50.0))
    assert list(out["name"]) == ["a"] * 50


def test_an_edit_is_seen_after_the_text_was_remembered(app):
    table = CentralTable()
    table.set_dataframe(frame(), {})
    table.to_dataframe()  # the remembered text is now in use
    table.table.item(3, 1).setText("999")
    assert table.to_dataframe().iloc[2, 1] == 999
    table.table.setItem(5, 0, QtWidgets.QTableWidgetItem("-4"))
    assert table.to_dataframe().iloc[4, 0] == -4


def test_adding_and_removing_rows_is_seen(app):
    table = CentralTable()
    table.set_dataframe(frame(5), {})
    table.to_dataframe()
    table.table.setItem(30, 0, QtWidgets.QTableWidgetItem("7"))
    assert len(table.to_dataframe()) == 30


def test_cells_typed_into_an_empty_cell_are_centred(app):
    table = CentralTable()
    table.set_dataframe(frame(5), {})
    cell_item = QtWidgets.QTableWidgetItem("12")
    table.table.setItem(20, 5, cell_item)
    assert table.table.item(20, 5).textAlignment() == int(QtCore.Qt.AlignCenter)


def test_column_names_sit_above_the_units_line(app):
    table = CentralTable()
    table.set_dataframe(frame(), {})
    item = table.table.horizontalHeaderItem(0)
    # the name is aligned to the top of its header; centring it would draw it across the units line
    assert not (item.textAlignment() & int(QtCore.Qt.AlignVCenter))


def test_row_numbers_are_painted_without_header_items(app):
    table = CentralTable()
    table.set_dataframe(frame(), {})
    assert table.table.verticalHeaderItem(5) is None
    assert type(table.table.verticalHeader()).__name__ == "RowNumberHeader"


def test_a_large_table_fills_and_reads_back_quickly(app):
    table = CentralTable()
    big = pd.DataFrame({"t": np.linspace(0, 1, 30000), "v": np.random.rand(30000)})
    start = time.perf_counter()
    table.set_dataframe(big, {})
    out = table.to_dataframe()
    assert len(out) == 30000
    assert time.perf_counter() - start < 6.0  # was about 10 s before the table was sped up


def test_a_plugin_is_run_again_only_when_its_file_changes(tmp_path):
    from physplot.core import transformations as tr

    path = tmp_path / "plug.py"
    path.write_text("DISPLAY_NAME='One'\ndef transform(values):\n    return values\n")
    first = tr._load_plugin_module(path)
    assert tr._load_plugin_module(path) is first
    path.write_text("DISPLAY_NAME='Two'\ndef transform(values):\n    return values * 2\n")
    assert tr._load_plugin_module(path).DISPLAY_NAME == "Two"
