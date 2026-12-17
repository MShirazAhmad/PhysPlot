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
    assert p.problems() == ["Add at least one calculation, plot or export block."]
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


def test_save_a_pipeline_as_a_transformation_and_grow_it(tmp_path, monkeypatch):
    from physplot.core import pipeline as pl
    from physplot.core.multi_transforms import get_multi_transform

    monkeypatch.setattr(pl, "custom_dir", lambda: tmp_path)
    p, div = _density()
    module = pl.save_custom(p, "Density", "mass over diameter times thickness")
    assert module == "my:density" and [i["name"] for i in pl.list_custom()] == ["Density"]
    spec = find_spec(module)
    assert spec.inputs == ("m", "d", "t") and spec.category == "My transformations" and spec.multi
    # use the saved block like any module, on other columns, and replay the recorded step
    pp = PhysPlot()
    pp.load(pd.DataFrame({"mass": [1.25, 2.5], "dia": [10.0, 20.0], "thick": [2.0, 4.0]}),
            loader="dataframe", dataset_name="d")
    pp.transform_many(["mass", "dia", "thick"], module, ["rho"])
    assert np.allclose(pp.dataset.dataframe["rho"], [1.25 / 20, 2.5 / 80])
    fresh = PhysPlot()
    fresh.load(pp.dataset.dataframe[["mass", "dia", "thick"]].copy(), loader="dataframe", dataset_name="d")
    fresh.run_workflow(list(pp.workflow))
    assert np.allclose(fresh.dataset.dataframe["rho"], pp.dataset.dataframe["rho"])
    # growth: a new pipeline that contains the saved block, saved again
    q = Pipeline()
    a, b, c = q.add_column("mass"), q.add_column("dia"), q.add_column("thick")
    block = q.add_module(module)
    for port, src in enumerate((a, b, c)):
        q.connect(src, 0, block, port)
    ten = q.add_module("multiply")
    q.nodes[ten]["value"] = 10.0
    q.connect(block, 0, ten, 0)
    assert q.expression(ten, 0).startswith("multiply(my:density(mass, dia, thick)")
    pl.save_custom(q, "Density times ten")
    assert get_multi_transform("my:density_times_ten").function(np.array([1.25]), np.array([10.0]), np.array([2.0]))[0][0] \
        == pytest.approx(1.25 / 20 * 10)
    with pytest.raises(ValueError, match="itself"):
        pl.save_custom(q, "Density")  # q contains my:density; saving it under that name would make it contain itself
    pl.delete_custom("density_times_ten")
    assert [i["name"] for i in pl.list_custom()] == ["Density"]


def test_number_blocks_feed_modules_like_the_block_diagram():
    """(r + trop) ^ pow  x  4/3 x pi : numbers as blocks, power and product as modules."""
    p = Pipeline()
    r, trop = p.add_column("m"), p.add_column("d")
    num, den, pw = p.add_constant(4, "num"), p.add_constant(3, "den"), p.add_constant(2, "pow")
    add, power = p.add_module("sum_columns"), p.add_module("power_columns")
    div, prod = p.add_module("ratio_columns"), p.add_module("product_columns")
    p.connect(r, 0, add, 0)
    p.connect(trop, 0, add, 1)
    p.connect(add, 0, power, 0)
    p.connect(pw, 0, power, 1)
    p.connect(num, 0, div, 0)
    p.connect(den, 0, div, 1)
    p.connect(div, 0, prod, 0)
    p.connect(power, 0, prod, 1)
    assert p.expression(prod, 0) == "product_columns(ratio_columns(num, den), power_columns(sum_columns(m, d), pow))"
    values, error = p.preview(_pp().dataset.dataframe)
    assert not error and np.allclose(values[(prod, 0)], 4 / 3 * (np.array([11.25, 22.5])) ** 2)
    pp = _pp()
    added = p.run(pp, keep_intermediate=False)
    assert len(added) == 1 and np.allclose(pp.dataset.dataframe[added[0]], 4 / 3 * np.array([11.25, 22.5]) ** 2)
    assert list(pp.dataset.dataframe.columns) == ["m", "d", "t", added[0]]  # numbers and in-between columns removed
    fresh = _pp()
    fresh.run_workflow(list(pp.workflow))
    assert np.allclose(fresh.dataset.dataframe[added[0]], pp.dataset.dataframe[added[0]])
    q = Pipeline()
    c = q.add_constant(1, "k")
    with pytest.raises(ValueError, match="start of the pipeline"):
        q.connect(p.add_column("m"), 0, c, 0) if False else q.connect(q.add_column("m"), 0, c, 0)


def test_import_plot_and_export_blocks(tmp_path):
    p = Pipeline()
    src = tmp_path / "in.csv"
    pd.DataFrame({"m": [1.0, 2.0], "d": [10.0, 20.0], "t": [2.0, 4.0]}).to_csv(src, index=False)
    imp = p.add_import(str(src))
    m, d = p.add_column("m"), p.add_column("d")
    ratio = p.add_module("ratio_columns")
    out = p.add_export(str(tmp_path / "out" / "result.csv"))
    plot = p.add_plot("scatter_line")
    assert any("needs a wire" in x for x in p.problems())
    p.connect(m, 0, ratio, 0)
    p.connect(d, 0, ratio, 1)
    p.connect(d, 0, plot, 0)
    p.connect(ratio, 0, plot, 1)
    assert p.problems() == [] and p.import_path() == str(src)
    assert p.results() == [(ratio, 0)]  # a result that only feeds the plot is still a final result
    with pytest.raises(ValueError, match="no output"):
        p.connect(plot, 0, ratio, 0)
    pp = PhysPlot()
    pp.load(str(src))
    names = p.output_names(pp.dataset.dataframe.columns)
    added = p.run(pp)
    assert p.plots(names) == [("scatter_line", "d", added[-1])]
    written = p.export_to(pp.dataset.dataframe)
    assert written == [str(tmp_path / "out" / "result.csv")] and list(pd.read_csv(written[0]).columns) == ["m", "d", "t", added[-1]]
    # a pipeline of only import -> export needs no calculation and no plot
    q = Pipeline()
    q.add_import(str(src))
    q.add_export(str(tmp_path / "copy.csv"))
    assert q.problems() == []
    assert Pipeline.from_json(p.to_json()).import_path() == str(src)


def test_functions_print_as_formulas():
    from physplot.core.formulas import render

    p = Pipeline()
    m, d = p.add_column("m"), p.add_column("d")
    num, den, pw = p.add_constant(4, "num"), p.add_constant(3, "den"), p.add_constant(2, "pow")
    add, power = p.add_module("sum_columns"), p.add_module("power_columns")
    div, prod = p.add_module("ratio_columns"), p.add_module("product_columns")
    for src, dst, port in ((m, add, 0), (d, add, 1), (add, power, 0), (pw, power, 1), (num, div, 0), (den, div, 1),
                           (div, prod, 0), (power, prod, 1)):
        p.connect(src, 0, dst, port)
    assert p.formulas_text() == ["result = (4 ÷ 3) × (m + d)^2"]
    assert p.formulas_text(latex=True) == [r"result = (\frac{4}{3}) \cdot (m + d)^{2}"]
    assert render("log10", [("V", True)])[0] == "log₁₀(V)"
    assert render("multiply", [("V", True)], {"factor": 3})[0] == "V × 3"
    assert render("polar_to_xy", [("r", True), ("a", True)], port=1)[0] == "r sin(a)"
    assert render("x^2", [("m + d", False)], label="x^2")[0] == "(m + d)²"
    pp = _pp()
    pp.transform_many(["m", "d"], "ratio_columns", ["q"])
    pp.transform("t", "log10", output="lt")
    assert pp.dataset.column_metadata["q"]["formula"] == "m ÷ d" and pp.dataset.column_metadata["lt"]["formula"] == "log₁₀(t)"


def test_inputs_are_picked_as_columns_and_outputs_feed_on_or_become_columns():
    p = Pipeline()
    ratio = p.add_module("ratio_columns")
    assert any("wire or a column" in x for x in p.problems())
    p.set_input_column(ratio, 0, "m")
    p.set_input_column(ratio, 1, "d")
    assert p.input_column(ratio, 0) == "m" and p.problems() == [] and p.formulas_text() == ["result = m ÷ d"]
    # the output feeds the next block, whose other input is again a picked column
    mul = p.add_module("multiply")
    p.nodes[mul]["value"] = 2.0
    p.connect(ratio, 0, mul, 0)
    assert p.formulas_text() == ["result = (m ÷ d) × 2"] and p.results() == [(mul, 0)]
    # wiring over a picked column replaces it, and its hidden block goes away
    ratio2 = p.add_module("sum_columns")
    p.set_input_column(ratio2, 0, "t")
    p.connect(ratio, 0, ratio2, 0)
    assert p.input_column(ratio2, 0) is None and sum(1 for n in p.nodes.values() if n.get("hidden")) == 2
    p.set_input_column(ratio2, 1, "t")
    p.set_input_column(ratio2, 1, None)
    assert sum(1 for n in p.nodes.values() if n.get("hidden")) == 2
    # runs: the final results become new columns
    pp = _pp()
    q = Pipeline()
    r = q.add_module("ratio_columns")
    q.set_input_column(r, 0, "m")
    q.set_input_column(r, 1, "d")
    q.nodes[r]["outputs"] = ["m per d"]
    assert q.run(pp) == ["m per d"] and list(pp.dataset.dataframe["m per d"]) == [0.125, 0.125]
    again = Pipeline.from_json(q.to_json())
    assert again.input_column(r, 0) == "m" and again.formulas_text() == ["m per d = m ÷ d"]
    # a block fed by picked columns can be saved as a transformation of those columns
    assert [q.nodes[n]["column"] for n in q.input_nodes()] == ["m", "d"]


def test_every_numpy_math_function_is_a_transformation():
    """The functions of numpy.org/doc/2.5/reference/routines.math.html, one column in per array argument."""
    from physplot.core import numpy_math as nm
    from physplot.core.multi_transforms import all_multi_transforms

    specs = {s.name: s for s in all_multi_transforms() if s.name.startswith("np_")}
    assert len(specs) >= 90 and {"np_sin", "np_arctan2", "np_cumsum", "np_frexp", "np_clip"} <= set(specs)
    x = np.array([0.5, 1.0, 1.5, 2.0])
    for spec in specs.values():
        out = spec.function(*[x + i for i in range(len(spec.inputs))])
        assert len(out) == len(spec.outputs) and all(len(o) == len(x) for o in out), spec.name
    assert np.allclose(specs["np_sum"].function(x)[0], [5.0] * 4)  # a single number fills the column
    assert np.isnan(specs["np_diff"].function(x)[0][0])
    assert np.allclose(specs["np_arctan2"].function(x, x)[0], np.arctan2(x, x))
    assert set(nm.ALIASES.values()) <= {n[3:] for n in specs}
