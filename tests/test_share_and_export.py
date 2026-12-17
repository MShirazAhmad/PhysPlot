"""Export for..., and the one-file share (save everything / open a shared file)."""

from __future__ import annotations

import os
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from PIL import Image  # noqa: E402

from physplot.qt_compat import QtWidgets  # noqa: E402
from physplot_gui.figure_editor.extras import EXPORT_TARGETS, export_for  # noqa: E402

_APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_export_for_sizes_files_and_restores_the_figure(tmp_path):
    figure = Figure(figsize=(8, 4))
    figure.add_subplot(111).plot([0, 1], [0, 1])
    for target, (ending, dpi, width, _help) in EXPORT_TARGETS.items():
        path = tmp_path / f"f_{ending}_{int(width * 10)}.{ending}"
        assert target.lower() in export_for(figure, target, path)
        assert path.stat().st_size > 0
        assert tuple(figure.get_size_inches()) == (8, 4)  # the figure itself is unchanged
    one = tmp_path / "j.tiff"
    export_for(figure, "Journal (one column)", one)
    assert Image.open(one).size[0] >= 3.4 * 600 * 0.9  # about 3.5 in wide at 600 dpi


def test_save_and_open_a_shared_file(tmp_path):
    from physplot_gui.app.main_window import MainWindow

    csv = tmp_path / "decay.csv"
    csv.write_text("Time (s),Voltage (V)\n" + "\n".join(f"{t},{5 * 0.7**t:.3f}" for t in range(10)))
    window = MainWindow()
    window.load_file(str(csv), "auto")
    window.set_column_role("Time (s)", "X")
    window.set_column_role("Voltage (V)", "Y")
    window.generate_plot()
    out = tmp_path / "share.zip"
    assert window.save_recipe(str(out)) == str(out)
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
    assert {"data.csv", "workflow.py", "README.txt"} <= names
    other = MainWindow()
    assert other.open_recipe(str(out))
    assert len(other.state.pp.dataset.dataframe) == 10
    assert other.plot_canvas() is not None  # the shared plot was drawn on opening
    window.close()
    other.close()
