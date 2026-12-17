"""The pipeline model: modules wired together run in order and record ordinary steps."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from physplot import PhysPlot
from physplot.core.pipeline import Pipeline, find_spec, module_specs


def _pp():
    pp = PhysPlot()
    pp.load(pd.DataFrame({"m": [1.25, 2.5], "d": [10.0, 20.0], "t": [2.0, 4.0]}), loader="dataframe", dataset_name="d")
    return pp


def _density():
    """mass / (diameter * thickness): a two-level pipeline with a typed value in the middle."""
    p = Pipeline()
    m, d, t = p.add_column("m"), p.add_column("d"), p.add_column("t")
    prod = p.add_module("product_columns")
    div = p.add_module("ratio_columns")
    p.connect(d, 0, prod, 0)
    p.connect(t, 0, prod, 1)
    p.connect(m, 0, div, 0)
    p.connect(prod, 0, div, 1)
    return p, div


def test_catalog_has_single_and_multi_modules():
    names = {s.name for s in module_specs()}
    assert {"normalize_max", "log10", "product_columns", "polar_to_xy"} <= names
    assert find_spec("polar_to_xy").outputs == ("x", "y") and find_spec("log10").inputs == ("Column",)


def test_run_records_ordinary_steps_that_replay():
    p, div = _density()
    pp = _pp()
    added = p.run(pp)
    assert len(added) == 2 and np.allclose(pp.dataset.dataframe[added[-1]], [1.25 / 20, 2.5 / 80])
    steps = list(pp.workflow)
    assert [type(s).__name__ for s in steps] == ["TransformColumnsStep", "TransformColumnsStep"]
    fresh = _pp()
    fresh.run_workflow(steps)
    assert np.allclose(fresh.dataset.dataframe[added[-1]], pp.dataset.dataframe[added[-1]])


def test_single_module_with_value_and_preview():
    p = Pipeline()
    c = p.add_column("d")
    mul = p.add_module("multiply")
    p.nodes[mul]["value"] = 3.0
    p.connect(c, 0, mul, 0)
    values, error = p.preview(_pp().dataset.dataframe)
    assert not error and list(values[(mul, 0)]) == [30.0, 60.0]
    added = p.run(_pp())
    assert len(added) == 1


def test_problems_loops_and_save_load():
    p = Pipeline()
    assert p.problems() == ["Add at least one module."]
    a, b = p.add_module("log10"), p.add_module("log")
    p.connect(a, 0, b, 0)
    with pytest.raises(ValueError, match="loop"):
        p.connect(b, 0, a, 0)
    assert any("needs a wire" in s for s in p.problems())
    with pytest.raises(ValueError, match="itself"):
        p.connect(a, 0, a, 0)
    q, _ = _density()
    again = Pipeline.from_json(q.to_json())
    assert again.edges == q.edges and again.nodes == q.nodes
    pp = _pp()
    with pytest.raises(ValueError):
        p.run(pp)


def test_function_is_built_along_the_wires():
    p, div = _density()
    assert p.expression(div, 0) == "ratio_columns(m, product_columns(d, t))"
    mul = p.add_module("multiply")
    p.nodes[mul]["value"] = 3.0
    p.connect(div, 0, mul, 0)
    assert p.expression(mul, 0) == "multiply(ratio_columns(m, product_columns(d, t)); 3)"
    assert p.results() == [(mul, 0)] and p.formulas()[0].endswith(p.expression(mul, 0))
    q = Pipeline()
    polar = q.add_module("polar_to_xy")
    assert q.expression(polar, 1) == "polar_to_xy(?, ?)[y]"


def test_refused_wire_keeps_the_old_one():
    p = Pipeline()
    c = p.add_column("m")
    a, b = p.add_module("log10"), p.add_module("log")
    p.connect(c, 0, a, 0)
    p.connect(a, 0, b, 0)
    with pytest.raises(ValueError):
        p.connect(b, 0, a, 0)
    assert (c, 0, a, 0) in p.edges and len(p.edges) == 2


def test_hiding_in_between_columns_deletes_them_and_replays():
    p, div = _density()
    pp = _pp()
    added = p.run(pp, keep_intermediate=False)
    frame = pp.dataset.dataframe
    assert len(added) == 1 and list(frame.columns) == ["m", "d", "t", added[0]]
    fresh = _pp()
    fresh.run_workflow(list(pp.workflow))
    assert list(fresh.dataset.dataframe.columns) == list(frame.columns)
    assert np.allclose(fresh.dataset.dataframe[added[0]], frame[added[0]])
