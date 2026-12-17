"""The guided "Start here" helper and dropping a file on the window."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd  # noqa: E402

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402
from physplot_gui.widgets.start_here import StartHereDialog, suggest_plots  # noqa: E402

_APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_suggestions_follow_the_data():
    two = pd.DataFrame({"Time (s)": [0, 1, 2], "Voltage (V)": [5, 3, 2]})
    kinds = [s[1] for s in suggest_plots(two)]
    assert kinds[:3] == ["scatter_line", "line", "scatter"] and "hist" in kinds
    assert "Voltage (V)" in suggest_plots(two)[0][3]
    one = pd.DataFrame({"v": [1.0, 2.0, 2.5]})
    assert [s[1] for s in suggest_plots(one)] == ["hist"]
    named = pd.DataFrame({"sample": ["a", "b"], "mass": [1.0, 2.0]})
    assert "bar_categorical" in [s[1] for s in suggest_plots(named)]
    assert suggest_plots(None) == [] and suggest_plots(pd.DataFrame()) == []


def test_guided_flow_loads_and_draws(tmp_path):
    from physplot_gui.app.main_window import MainWindow

    csv = tmp_path / "decay.csv"
    csv.write_text("Time (s),Voltage (V)\n" + "\n".join(f"{t},{5 * 0.7**t:.3f}" for t in range(12)))
    window = MainWindow()
    dialog = StartHereDialog(window)
    assert "Step 1" in dialog.heading.text()
    assert dialog.use_file(str(csv))
    assert "Step 2" in dialog.heading.text()
    buttons = dialog.findChildren(QtWidgets.QPushButton)
    assert any("joined by a line" in b.text() for b in buttons)
    dialog.draw("basic", "scatter_line")
    _APP.processEvents()
    assert window.state.pp.workflow  # a plot step was recorded
    window.close()


def test_dropping_a_file_opens_it(tmp_path):
    from physplot_gui.app.main_window import MainWindow

    csv = tmp_path / "d.csv"
    csv.write_text("x,y\n1,2\n2,4\n3,6\n")
    window = MainWindow()
    assert window.acceptDrops()
    mime = QtCore.QMimeData()
    mime.setUrls([QtCore.QUrl.fromLocalFile(str(csv))])
    from PyQt6.QtGui import QDropEvent

    event = QDropEvent(QtCore.QPointF(5, 5), QtCore.Qt.DropAction.CopyAction, mime,
                       QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier)
    window.dropEvent(event)
    assert window.state.pp.dataset is not None and list(window.state.pp.dataset.dataframe.columns) == ["x", "y"]
    window.close()
