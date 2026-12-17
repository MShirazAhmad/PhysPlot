"""Transformations with several input or output columns."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from physplot import PhysPlot
from physplot.steps import TransformColumnsStep


def _pp():
    pp = PhysPlot()
    pp.load(pd.DataFrame({"r": [1.0, 2.0, 3.0], "theta": [0.0, 90.0, 180.0], "t": [0.0, 1.0, 2.0]}),
            loader="dataframe", dataset_name="d")
    return pp


def test_two_inputs_one_output_and_replay():
    pp = _pp()
    pp.transform_many(["r", "theta"], "sum_columns", ["r + theta"])
    assert list(pp.dataset.dataframe["r + theta"]) == [1.0, 92.0, 183.0]
    step = pp.workflow[-1]
    assert isinstance(step, TransformColumnsStep) and step.input_columns == ["r", "theta"]
    fresh = _pp()
    fresh.run_workflow([step])
    assert list(fresh.dataset.dataframe["r + theta"]) == [1.0, 92.0, 183.0]
    assert "TransformColumnsStep(" in pp.workflow_script()


def test_one_input_pair_two_outputs():
    pp = _pp()
    pp.transform_many(["r", "theta"], "polar_to_xy", ["x", "y"])
    x, y = pp.dataset.dataframe["x"], pp.dataset.dataframe["y"]
    assert np.allclose(x, [1.0, 0.0, -3.0], atol=1e-9) and np.allclose(y, [0.0, 2.0, 0.0], atol=1e-9)
    pp.transform_many(["x", "y"], "xy_to_polar", ["r2", "a2"])
    assert np.allclose(pp.dataset.dataframe["r2"], [1, 2, 3]) and np.allclose(pp.dataset.dataframe["a2"], [0, 90, 180])
    pp.transform_many(["r", "t"], "derivative", ["dr/dt"])
    assert np.allclose(pp.dataset.dataframe["dr/dt"], 1.0)
    pp.transform_many(["r", "t"], "integral", ["area"])
    assert list(pp.dataset.dataframe["area"]) == [0.0, 1.5, 4.0]


def test_wrong_counts_and_names_are_refused():
    pp = _pp()
    with pytest.raises(ValueError, match="needs 2 input"):
        pp.transform_many(["r"], "sum_columns", ["s"])
    with pytest.raises(ValueError, match="gives 2 output"):
        pp.transform_many(["r", "theta"], "polar_to_xy", ["only one"])
    with pytest.raises(ValueError, match="own, non-empty"):
        pp.transform_many(["r", "theta"], "polar_to_xy", ["a", "a"])
    with pytest.raises(ValueError, match="Unknown"):
        pp.transform_many(["r", "theta"], "nope", ["a"])


def test_plugin_with_inputs_and_outputs(tmp_path, monkeypatch):
    from physplot.core import multi_transforms

    plugin = tmp_path / "20_mean_and_spread.py"
    plugin.write_text('"""Mean and spread of two columns."""\nINPUTS = ["A", "B"]\nOUTPUTS = ["Mean", "Spread"]\n'
                      'DISPLAY_NAME = "mean and spread"\n\ndef transform(a, b):\n    return (a + b) / 2, abs(a - b)\n')
    monkeypatch.setattr("physplot.core.transformations.plugin_search_dirs", lambda kind: [tmp_path])
    names = [spec.name for spec in multi_transforms.all_multi_transforms()]
    assert "20_mean_and_spread" in names
    pp = _pp()
    pp.transform_many(["r", "t"], "20_mean_and_spread", ["m", "s"])
    assert list(pp.dataset.dataframe["m"]) == [0.5, 1.5, 2.5] and list(pp.dataset.dataframe["s"]) == [1.0, 1.0, 1.0]
