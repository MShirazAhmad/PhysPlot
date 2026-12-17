"""The .xy loader and the XRD noise / peak-fit / lattice-parameter modules, on a synthetic rock-salt pattern."""

import numpy as np
import pytest

from physplot.api import PhysPlot
from physplot.core.pipeline import Pipeline

A_TRUE = 4.33
LAMBDA = 1.54051


def pattern():
    angle = np.arange(10, 90, 0.025)
    y = 40 + 60 * np.exp(-(angle - 10) / 8)
    for n, height in ((3, 500), (4, 380), (8, 300), (11, 280), (12, 120)):
        d = A_TRUE / np.sqrt(n)
        centre = 2 * np.degrees(np.arcsin(LAMBDA / (2 * d)))
        y = y + height / (1 + ((angle - centre) / 0.25) ** 2)
    rng = np.random.default_rng(1)
    return angle, y + rng.normal(0, 6, angle.size)


def test_xy_loader_reads_every_line_with_no_header(tmp_path):
    angle, y = pattern()
    path = tmp_path / "scan.xy"
    path.write_text("# comment\n" + "\n".join(f"{a:.5f} {v:.3f}" for a, v in zip(angle, y)))
    pp = PhysPlot()
    pp.load(str(path))
    frame = pp.dataset.dataframe
    assert list(frame.columns) == ["2θ (deg)", "Intensity"] and len(frame) == angle.size
    assert frame["2θ (deg)"].iloc[0] == pytest.approx(10.0)


def test_xrd_chain_recovers_the_lattice_parameter(tmp_path):
    angle, y = pattern()
    path = tmp_path / "scan.xy"
    path.write_text("\n".join(f"{a:.5f} {v:.3f}" for a, v in zip(angle, y)))
    pp = PhysPlot()
    pp.load(str(path))
    p = Pipeline()
    base = p.add_module("14_xrd_baseline_remove")
    p.set_input_column(base, 0, "Intensity")
    noise = p.add_module("15_xrd_noise_remove")
    p.connect(base, 0, noise, 0)
    fit = p.add_module("16_xrd_peak_fit")
    p.set_input_column(fit, 0, "2θ (deg)")
    p.connect(noise, 0, fit, 1)
    lattice = p.add_module("17_xrd_lattice_parameter")
    p.set_input_column(lattice, 0, "2θ (deg)")
    p.connect(fit, 0, lattice, 1)
    assert p.problems() == []
    names = p.run(pp)
    frame = pp.dataset.dataframe
    a = frame[names[-1]].iloc[0]
    assert a == pytest.approx(A_TRUE, abs=0.01)
    smooth = frame[names[1]]
    assert np.std(np.diff(smooth)) < np.std(np.diff(frame["Intensity"]))
    assert frame[names[2]].max() > 300  # fitted peaks column


def test_live_preview_sees_the_whole_pattern(tmp_path):
    angle, y = pattern()
    path = tmp_path / "scan.xy"
    path.write_text("\n".join(f"{a:.5f} {v:.3f}" for a, v in zip(angle, y)))
    pp = PhysPlot()
    pp.load(str(path))
    p = Pipeline()
    fit = p.add_module("16_xrd_peak_fit")
    p.set_input_column(fit, 0, "2θ (deg)")
    p.set_input_column(fit, 1, "Intensity")
    lattice = p.add_module("17_xrd_lattice_parameter")
    p.set_input_column(lattice, 0, "2θ (deg)")
    p.connect(fit, 0, lattice, 1)
    values, error = p.preview(pp.dataset.dataframe)
    assert error == "" and values[(lattice, 0)][0] == pytest.approx(A_TRUE, abs=0.02)
