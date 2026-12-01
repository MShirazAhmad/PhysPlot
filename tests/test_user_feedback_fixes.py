"""Regressions for the issues a tester reported after trying PhysPlot on Windows 11."""

import json
import os
import warnings

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from physplot import PhysPlot
from physplot.core.data_warnings import DataWarning, collect_data_warnings
from physplot.plotting_modules.errorbar_plotter import ErrorBarPlotter
from physplot.plotting_modules.utils import is_wavenumber_axis
from physplot.user_paths import ensure_user_physplot_dirs
from physplot_gui.app import updates

from tests.test_xrdml_loader import scan_xml, write_xrdml


def test_install_json_with_a_windows_powershell_bom_is_read(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "install_dir", lambda: tmp_path)
    record = {"ref": "main", "commit": "abc1234def"}
    (tmp_path / "install.json").write_bytes(b"\xef\xbb\xbf" + json.dumps(record).encode("utf-8"))

    assert updates.install_record() == record
    info = updates.check_for_update(fetch=lambda channel: {"sha": "abc1234def", "date": "", "message": ""})
    assert info.installed_by_installer and not info.available


def test_error_bar_plot_has_points_only_so_a_fit_adds_one_line(tmp_path):
    pp = PhysPlot()
    pp.load(pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 7], "e": [0.1, 0.2, 0.3]}))
    pp.set_roles(x="x", y="y", y_error="e")

    figure = ErrorBarPlotter().plot(pp.dataset, "y_errorbar")

    (container,) = figure.axes[0].containers
    data_line = container.lines[0]
    assert data_line.get_linestyle() in ("None", "none", " ", "")


def test_log_of_zero_and_negative_values_is_reported():
    pp = PhysPlot()
    pp.load(pd.DataFrame({"x": [1.0, 0.0, -2.0, 4.0]}))

    with pytest.warns(DataWarning, match=r"1 infinite.*1 blank/NaN.*rows 2, 3"):
        with np.errstate(all="ignore"):
            pp.transform("x", "log", output="ln_x")


def test_empty_and_text_cells_are_reported_on_load_and_on_plot(tmp_path):
    path = tmp_path / "gaps.csv"
    path.write_text("x,y\n1,10\n2,\n3,abc\n4,40\n5,50\n", encoding="utf-8")

    with collect_data_warnings() as loaded:
        pp = PhysPlot()
        pp.load(path)
    assert len(loaded) == 1 and "Column 'y' has 1 not a number and 1 empty (rows 2, 3)" in loaded[0]

    pp.set_roles(x="x", y="y")
    with collect_data_warnings() as plotted:
        pp.plot_with_module("basic", "scatter")
    assert any("Column 'y'" in message and "rows 2, 3" in message for message in plotted)


def test_clean_data_raises_no_warning(tmp_path):
    path = tmp_path / "clean.csv"
    path.write_text("x,y\n1,10\n2,20\n3,30\n", encoding="utf-8")
    with warnings.catch_warnings():
        warnings.simplefilter("error", DataWarning)
        PhysPlot().load(path)


def test_origin_two_row_header_keeps_parameter_names(tmp_path):
    path = tmp_path / "fit.csv"
    path.write_text(
        "\ty0\ty0\tA\tA\n\tValue\tStandard Error\tValue\tStandard Error\n"
        "Peak1\t1.0\t0.1\t5.0\t0.2\nPeak2\t1.5\t0.1\t6.0\t0.3\n",
        encoding="utf-8",
    )

    frame = PhysPlot().load(path).dataframe

    assert list(frame.columns)[1:] == ["y0 Value", "y0 Standard Error", "A Value", "A Standard Error"]


def test_aborted_xrdml_scan_is_flagged_incomplete(tmp_path):
    path = write_xrdml(tmp_path / "aborted.xrdml", scan_xml([5, 7, 9]).replace('status="Completed"', 'status="Aborted"'))

    with pytest.warns(DataWarning, match="incomplete XRD measurement.*scan 1: Aborted"):
        dataset = PhysPlot().load(path)

    assert dataset.metadata["xrdml"]["incomplete"] is True
    assert dataset.metadata["xrdml"]["status"] == ["Aborted"]


def test_completed_xrdml_is_not_flagged(tmp_path):
    path = write_xrdml(tmp_path / "ok.xrdml", scan_xml([5, 7, 9]))
    with warnings.catch_warnings():
        warnings.simplefilter("error", DataWarning)
        dataset = PhysPlot().load(path)
    assert "incomplete" not in dataset.metadata["xrdml"]


def test_repeated_xrdml_scans_name_the_summed_column(tmp_path):
    path = write_xrdml(tmp_path / "reps.xrdml", scan_xml([1, 2, 3]), scan_xml([4, 5, 6]), scan_xml([7, 8, 9]))
    assert list(PhysPlot().load(path).dataframe.columns)[:2] == ["2Theta", "Intensity (sum of 3 scans)"]


def test_ftir_wavenumber_axis_is_reversed_but_raman_shift_is_not():
    assert is_wavenumber_axis("Wavenumber (1/cm)") and is_wavenumber_axis("Position (cm-1)")
    assert not is_wavenumber_axis("Raman shift (cm-1)") and not is_wavenumber_axis("Wavelength (nm)")

    pp = PhysPlot()
    pp.load(pd.DataFrame({"Wavenumber (1/cm)": [500.0, 1000.0, 4000.0], "Transmittance": [0.9, 0.5, 0.8]}))
    pp.set_roles(x="Wavenumber (1/cm)", y="Transmittance")
    ax = pp.plot_with_module("basic", "line").axes[0]
    assert ax.xaxis_inverted()

    pp = PhysPlot()
    pp.load(pd.DataFrame({"Raman shift (cm-1)": [500.0, 1000.0], "Counts": [1.0, 2.0]}))
    pp.set_roles(x="Raman shift (cm-1)", y="Counts")
    assert not pp.plot_with_module("basic", "line").axes[0].xaxis_inverted()


def test_sample_data_is_copied_into_the_documents_test_data_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("PHYSPLOT_USER_DIR", str(tmp_path / "PhysPlot"))

    root = ensure_user_physplot_dirs()

    assert (root / "test_data" / "sample_linear.csv").is_file()
    assert (root / "test_data" / "XRD" / "repeated_scans.xrdml").is_file()

    # A folder the user has already filled is left alone.
    (root / "test_data" / "sample_linear.csv").write_text("mine", encoding="utf-8")
    ensure_user_physplot_dirs()
    assert (root / "test_data" / "sample_linear.csv").read_text(encoding="utf-8") == "mine"


def test_natural_log_is_labelled_ln_and_the_old_name_still_resolves():
    from physplot.core.transformations import discover_plugin_transforms, get_transform

    names = {entry["display_name"] for entry in discover_plugin_transforms()}
    assert "ln(x)" in names and "log(x)" not in names
    assert get_transform("log(x)").__name__ == "06_log"
