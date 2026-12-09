"""EDS EMSA/MAS and PHI XPS files load with named columns and X/Y roles."""

from pathlib import Path

import pytest

from physplot import PhysPlot
from physplot.loaders.text_table import read_emsa, read_phi_xps

DATA = Path(__file__).resolve().parents[1] / "test_data"


def roles(pp):
    return {c: m["suggested_role"] for c, m in pp.dataset.column_metadata.items() if m["suggested_role"] != "Ignore"}


@pytest.mark.parametrize("loader", ["auto", "txt"])
def test_emsa_spectrum_is_named_from_its_header(loader):
    pp = PhysPlot()
    pp.load(DATA / "EDS/eds_spectrum.msa", loader=loader)
    frame = pp.dataset.dataframe
    assert list(frame.columns) == ["Energy (eV)", "Intensity"]
    assert len(frame) == 4096 and frame["Energy (eV)"].iloc[1] == 5.0
    assert roles(pp) == {"Energy (eV)": "X", "Intensity": "Y"}
    assert any("BEAMKV" in line for line in pp.dataset.metadata["header_lines"])


def test_emsa_y_only_file_builds_the_energy_axis():
    text = "\n".join(
        [
            "#FORMAT      : EMSA/MAS Spectral Data File",
            "#NPOINTS     : 4",
            "#XUNITS      : keV",
            "#YUNITS      : counts",
            "#XLABEL      : Energy",
            "#DATATYPE    : Y",
            "#XPERCHAN    : 0.01",
            "#OFFSET      : -0.2",
            "#SPECTRUM    :",
            "1, 2, 3",
            "4",
            "#ENDOFDATA   :",
        ]
    )
    frame = read_emsa(text)
    assert list(frame.columns) == ["Energy (keV)", "Intensity (counts)"]
    assert frame["Energy (keV)"].round(3).tolist() == [-0.2, -0.19, -0.18, -0.17]
    assert frame["Intensity (counts)"].tolist() == [1.0, 2.0, 3.0, 4.0]


@pytest.mark.parametrize("loader", ["auto", "csv"])
def test_phi_xps_regions_become_named_column_pairs(loader):
    pp = PhysPlot()
    pp.load(DATA / "XPS/phi_c1s_scan.csv", loader=loader)
    columns = list(pp.dataset.dataframe.columns)
    assert columns[:2] == ["C1s Binding Energy (eV)", "C1s Intensity (counts)"]
    assert len(columns) == 12 and "W4f Intensity (counts)" in columns
    assert pp.dataset.dataframe["C1s Binding Energy (eV)"].iloc[0] == 298.0
    assert roles(pp) == {"C1s Binding Energy (eV)": "X", "C1s Intensity (counts)": "Y"}


def test_two_numeric_rows_without_phi_marker_are_not_taken_as_xps():
    values = ",".join(str(v) for v in range(30))
    assert read_phi_xps(f"{values}\n{values}\n") is None
    assert read_emsa("x,y\n1,2\n") is None


@pytest.mark.parametrize("plotter,plot_type", [("basic", "line"), ("basic", "scatter"), ("line", "line"), ("scatter", "scatter")])
def test_xps_binding_energy_axis_falls_to_the_right(plotter, plot_type):
    import matplotlib

    matplotlib.use("Agg")
    pp = PhysPlot()
    pp.load(DATA / "XPS/phi_c1s_scan.csv")
    pp.set_roles(x="C1s Binding Energy (eV)", y="C1s Intensity (counts)")
    ax = pp.plot_with_module(plotter, plot_type, record=False).axes[0]
    assert ax.xaxis_inverted()
    left, right = ax.get_xlim()
    assert left > right


def test_overlay_of_binding_energy_is_reversed_but_histogram_is_not():
    import pandas as pd

    pp = PhysPlot()
    frame = pd.DataFrame({"Binding Energy (eV)": [290, 289, 288, 290, 289, 288], "Counts": [1, 3, 2, 2, 4, 1], "Run": list("aaabbb")})
    pp.load(frame, loader="dataframe", dataset_name="xps")
    pp.set_roles(x="Binding Energy (eV)", y="Counts", group="Run")
    assert pp.plot_with_module("overlay", "overlay_by_group", record=False).axes[0].xaxis_inverted()
    assert not pp.plot_with_module("basic", "hist", record=False).axes[0].xaxis_inverted()


def test_axis_direction_rules():
    from physplot.plotting_modules.utils import is_binding_energy_axis, runs_high_to_low

    assert is_binding_energy_axis("C1s Binding Energy (eV)")
    assert is_binding_energy_axis("binding_energy")
    assert is_binding_energy_axis("B.E. (eV)")
    assert not is_binding_energy_axis("Kinetic Energy (eV)")
    assert not is_binding_energy_axis("Energy (eV)")  # EDS energy rises to the right
    assert runs_high_to_low("Wavenumber (1/cm)") and not runs_high_to_low("Raman shift (1/cm)")
