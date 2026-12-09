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
