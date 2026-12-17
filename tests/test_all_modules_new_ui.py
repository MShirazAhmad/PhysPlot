"""Sweep every module through the Simple Mode GUI as a user would drive it.

* every data loader (backend and ``config/data_importers`` plugins) on the sample files
  in ``test_data/``, through ``MainWindow.load_file``;
* every plotter and plot type, by clicking its picture in the plot gallery (which draws at
  once);
* every transformation, by clicking its operation button and **Apply**;
* the recorded sequence replays headlessly to the same table.

A failure inside the GUI is reported by ``MainWindow._error`` (``last_error``); the tests
fail on it with the message.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from physplot.qt_compat import QtWidgets  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "test_data"


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def new_window(app):
    from physplot_gui.app.main_window import MainWindow

    window = MainWindow()
    window.last_error = None
    return window


def close(window, app):
    editor = getattr(window, "_plot_editor", None)
    if editor is not None:
        editor.close()
    window.close()
    plt.close("all")
    app.processEvents()


def loader_entry(window, display_name):
    for entry in window.backend_loader_entries():
        if entry["display_name"] == display_name:
            return entry
    raise AssertionError(f"loader {display_name!r} not offered; have {[e['display_name'] for e in window.backend_loader_entries()]}")


def excel_file(tmp_path_factory):
    path = tmp_path_factory.mktemp("xlsx") / "sheet.xlsx"
    pd.DataFrame({"Time (s)": [0, 1, 2, 3], "Voltage (V)": [0.0, 1.1, 1.9, 3.2]}).to_excel(path, index=False)
    return path


def imagej_file(tmp_path_factory):
    path = tmp_path_factory.mktemp("imagej") / "Results.csv"
    pd.DataFrame({" ": [1, 2, 3], "Area": [1.5, 2.0, 0.7], "Perim.": [4.1, 5.0, 3.0], "Feret": [1.2, 1.9, 0.9]}).to_csv(
        path, index=False
    )
    return path


# (loader display name, file relative to test_data, or a factory for a temporary file)
LOADER_CASES = [
    ("Auto Loader", "sample_linear.csv"),
    ("Auto Loader", "XRD.csv"),
    ("Auto Loader", "sine_wave.csv"),
    ("Auto Loader", "XRD/quick_scan.xrdml"),
    ("Auto Loader", "XRD/smartlab_si_powder.ras"),
    ("Auto Loader", "FTIR/polystyrene_film.jdx"),
    ("Auto Loader", "OES/spectrum_1.HRF"),
    ("Auto Loader", "EDS/eds_spectrum.msa"),
    ("Auto Loader", "XPS/phi_c1s_scan.csv"),
    ("CSV Loader", "sample_linear.csv"),
    ("CSV Loader", "XRD/panalytical_export.csv"),
    ("CSV Loader", "XRD/origin_peak_fit.csv"),
    ("CSV Loader", "EDS/edax_map.csv"),
    ("CSV Loader", "EDS/smartquant_spot.csv"),
    ("CSV Loader", "batch/sample_001.csv"),
    ("Excel Loader", excel_file),
    ("Nanoindentation Loader", "sample_nanoindentation.csv"),
    ("XRDML Loader (Panalytical XRD)", "XRD/quick_scan.xrdml"),
    ("XRDML Loader (Panalytical XRD)", "XRD/repeated_scans.xrdml"),
    ("XRDML Loader (Panalytical XRD)", "XRD/schema1.5_scan.XRDML"),
    ("Default Loader", "sample_linear.csv"),
    ("ImageJ Pore Results Loader", imagej_file),
    ("JCAMP-DX Spectrum Loader", "FTIR/polystyrene_film.jdx"),
    ("OES HRF Loader", "OES/spectrum_2.HRF"),
    ("OES HRF Loader", "OES.HRF"),
    ("Rigaku RAS Loader (XRD)", "XRD/anneal_series/tio2_400C.ras"),
    ("TA Instruments TGA/DSC Loader", "Thermal/tga_calcium_oxalate.txt"),
]


def _case_id(case):
    loader, source = case
    return f"{loader}:{source if isinstance(source, str) else source.__name__}"


@pytest.mark.parametrize("case", LOADER_CASES, ids=[_case_id(c) for c in LOADER_CASES])
def test_every_loader_loads_and_every_offered_plotter_draws(case, app, tmp_path_factory):
    loader, source = case
    path = DATA / source if isinstance(source, str) else source(tmp_path_factory)
    window = new_window(app)
    try:
        entry = loader_entry(window, loader)
        if loader == "Auto Loader":
            entry = "auto"
        assert window.load_file(path, entry), window.last_error
        frame = window.state.dataframe
        assert not frame.empty and len(frame.columns) >= 1
        # The table shows the data, and the units row matches the column names.
        table = window.central_table
        assert table.column_names()[: len(frame.columns)] == list(frame.columns)
        header = table.table.horizontalHeader()
        from physplot.core.metadata import parse_column_label

        for index, column in enumerate(frame.columns):
            assert header.unit(index) == parse_column_label(column)["unit"]
        # Every plotter offered for this data: click its first picture in the gallery.
        panel = window.mode_manager.panels["Simple"]
        groups = panel.gallery.groups()
        assert groups, "the gallery is empty"
        tried = set()
        for group in groups:
            if group["plotter_id"] in tried and group["plotter_id"] == "basic":
                continue
            tried.add(group["plotter_id"])
            plot_type = group["types"][0]["id"]
            required, _ = panel._uses_groups(group["plotter_id"], plot_type)
            if required and window.group_column() is None:
                continue  # needs Group Setup; covered by test_group_plots
            window.last_error = None
            panel.gallery.click(group["plotter_id"], plot_type)
            if window.last_error and "requires" in str(window.last_error[1]).lower():
                continue  # the plotter needs columns this file does not have
            assert window.last_error is None, f"{group['name']} / {plot_type}: {window.last_error}"
            assert window.state.pp.last_figure is not None
            window.state.pp.last_figure.canvas.draw()
            plt.close("all")
    finally:
        close(window, app)


@pytest.mark.parametrize("loader", ["auto", "txt"])
def test_utf16_instrument_file_is_refused_with_a_pointer_to_the_plugin(loader, app):
    window = new_window(app)
    try:
        entry = "auto" if loader == "auto" else loader_entry(window, "TXT Loader")
        assert not window.load_file(DATA / "Thermal/tga_calcium_oxalate.txt", entry)
        assert "loader plugin" in str(window.last_error[1])
    finally:
        close(window, app)


def gallery_frame():
    gx, gy = np.meshgrid(np.linspace(-2, 2, 12), np.linspace(-2, 2, 10))
    x, y = gx.ravel(), gy.ravel()
    return pd.DataFrame(
        {
            "x (\\mu m)": x,
            "y (cm^-1)": np.sin(x) + y,
            "y2": np.cos(x),
            "z": np.exp(-(x**2 + y**2)),
            "u": -y,
            "v": x,
            "w": np.ones_like(x) * 0.5,
            "xerr": np.full_like(x, 0.05),
            "yerr": np.full_like(x, 0.1),
            "group": np.where(x > 0, "right", "left"),
            "label": [f"p{i}" for i in range(len(x))],
        }
    )


ROLE_COLUMNS = {
    "X": "x (\\mu m)", "Y": "y (cm^-1)", "Y2": "y2", "Z": "z", "U": "u", "V": "v", "W": "w",
    "X Error": "xerr", "Y Error": "yerr", "Group": "group", "Label": "label",
}


def _frame_for(plot_type):
    frame = gallery_frame()
    if plot_type in ("pie", "donut", "nested_pie", "radar", "bar_categorical"):
        frame = frame.head(5).assign(**{"y (cm^-1)": [1, 2, 3, 4, 5]})
    if plot_type == "sankey":
        frame = frame.head(4).assign(**{"y (cm^-1)": [3.0, -1.0, -1.0, -1.0]})
    if plot_type == "voxels":
        frame = frame.head(8).assign(
            **{"x (\\mu m)": [0, 1, 0, 1, 0, 1, 0, 1], "y (cm^-1)": [0, 0, 1, 1, 0, 0, 1, 1], "z": [0, 0, 0, 0, 1, 1, 1, 1]}
        )
    return frame


def all_gallery_types():
    from physplot.plotting_modules.registry import PlotterRegistry

    cases = []
    for plotter in PlotterRegistry.default().list_plotters(None):
        if plotter.plotter_id in ("nanoindentation", "oliver_pharr"):
            continue  # need instrument columns: covered by the nanoindentation loader case
        for plot_type in plotter.supported_plot_types:
            cases.append((plotter.plotter_id, plot_type))
    return cases


@pytest.mark.parametrize("plotter_id,plot_type", all_gallery_types())
def test_every_plot_type_draws_from_a_gallery_click(plotter_id, plot_type, app):
    window = new_window(app)
    try:
        window.state.load_dataframe(_frame_for(plot_type), name="gallery")
        window.central_table.set_dataframe(window.state.dataframe, window.state.roles)
        window._refresh_all()
        for role, column in ROLE_COLUMNS.items():
            window.set_column_role(column, role)
        panel = window.mode_manager.panels["Simple"]
        assert panel.gallery.click(plotter_id, plot_type), f"{plotter_id}:{plot_type} not in the gallery"
        assert window.last_error is None, window.last_error
        row = window.state.timeline[-1]
        assert row["action"] == "Generate Plot" and plot_type in row["details"]
        figure = window.state.pp.last_figure
        figure.canvas.draw()  # mathtext units must render
        labels = [ax.get_xlabel() + ax.get_ylabel() for ax in figure.axes]
        assert not any("\\mu m" in text and "$" not in text for text in labels), labels
    finally:
        close(window, app)


def test_group_plots_after_group_setup(app):
    window = new_window(app)
    try:
        assert window.load_file(DATA / "sample_linear.csv", "auto")
        window.set_column_role("Time", "X")
        window.set_column_role("Voltage", "Y")
        window.apply_group_spec({"mode": "column", "column": "Group"})
        panel = window.mode_manager.panels["Simple"]
        for plotter_id, plot_type in [
            ("overlay", "overlay_by_group"),
            ("subplot_grid", "subplots_by_group"),
            ("basic", "boxplot"),
            ("basic", "violinplot"),
        ]:
            window.last_error = None
            assert panel.gallery.click(plotter_id, plot_type)
            assert window.last_error is None, (plot_type, window.last_error)
            plt.close("all")
    finally:
        close(window, app)


def _operation_names(window):
    panel = window.mode_manager.panels["Simple"]
    return [panel.function.itemText(i) for i in range(panel.function.count())]


def test_every_transformation_button_applies_and_replays(app):
    from physplot import PhysPlot

    window = new_window(app)
    try:
        frame = pd.DataFrame({"t": [1.0, 2.0, 3.0, 4.0], "x": [0.1, 0.2, 0.4, 0.8]})
        window.state.load_dataframe(frame, name="ops")
        window.central_table.set_dataframe(window.state.dataframe, window.state.roles)
        window._refresh_all()
        window.set_column_role("t", "X")
        window.set_column_role("x", "Y")
        panel = window.mode_manager.panels["Simple"]
        names = _operation_names(window)
        assert len(names) == len(panel.operation_buttons.buttons()) >= 20
        outputs = {}
        for index, name in enumerate(names):
            entry = panel.function.itemData(index)
            if isinstance(entry, dict) and entry.get("multi"):
                # Two or more columns in or out: the button opens the form beside the table.
                panel.operation_buttons.button(index).click()
                assert window.side_panel() is not None and window.side_panel().kind == "multi", name
                window.close_side_panel()
                continue
            panel.operation_buttons.button(index).click()
            assert panel.function.currentIndex() == index
            assert panel.operation_buttons.checkedId() == index
            panel.input_column.setCurrentIndex(panel.input_column.findData("x"))
            output = f"out{index}"
            panel.output_column.setEditText(output)
            if name in ("multiply", "divide"):
                panel.offset.setText("2")
            elif name in ("add", "subtract"):
                panel.offset.setText("0.5")
            else:
                panel.offset.setText("0")
            window.last_error = None
            panel._apply()
            assert window.last_error is None, (name, window.last_error)
            assert output in window.state.dataframe.columns, f"{name}: no output column"
            outputs[name] = pd.to_numeric(window.state.dataframe[output], errors="coerce").to_numpy()
        x = frame["x"].to_numpy()
        np.testing.assert_allclose(outputs["multiply"], x * 2)
        np.testing.assert_allclose(outputs["divide"], x / 2)
        np.testing.assert_allclose(outputs["add"], x + 0.5)
        np.testing.assert_allclose(outputs["subtract"], x - 0.5)
        np.testing.assert_allclose(outputs["x^2"], x**2)
        np.testing.assert_allclose(outputs["ln(x)"], np.log(x))

        # The recorded steps replay headlessly to the same table.
        steps = [step for step in window.state.pp.workflow]
        replay = PhysPlot()
        replay.load(frame, loader="dataframe", dataset_name="ops")
        replay.run_workflow(steps[1:] if type(steps[0]).__name__ == "LoadDataStep" else steps, allow_column_number_fallback=True)
        several = {i for i in range(len(names))
                   if isinstance(panel.function.itemData(i), dict) and panel.function.itemData(i).get("multi")}
        for index in range(len(names)):
            if index in several:
                continue
            column = f"out{index}"
            np.testing.assert_allclose(
                pd.to_numeric(replay.dataset.dataframe[column], errors="coerce").to_numpy(),
                pd.to_numeric(window.state.dataframe[column], errors="coerce").to_numpy(),
                equal_nan=True,
                err_msg=names[index],
            )
    finally:
        close(window, app)


def test_reload_config_and_mode_switch_keep_the_new_controls(app):
    window = new_window(app)
    try:
        assert window.load_file(DATA / "sample_linear.csv", "auto")
        panel = window.mode_manager.panels["Simple"]
        panel.operation_buttons.button(panel.function.findText("multiply")).click()
        tabs = panel.gallery.tabs.count()
        window.reload_config_modules()
        window.mode_manager.set_mode("Advanced")
        window.mode_manager.set_mode("Simple")
        assert panel.gallery.tabs.count() == tabs
        assert panel.function.currentText() == "multiply"
        assert panel.operation_buttons.checkedId() == panel.function.currentIndex()
        assert [a.text() for a in window.template_menu.actions()][0] == "None"
    finally:
        close(window, app)
