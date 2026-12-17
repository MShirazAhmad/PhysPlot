"""The pipeline written as function calls, and read back (plot(x, normalize(y)))."""

import pytest

from physplot.core.pipeline_code import CodeError, from_code, function_names, signature, to_code
from physplot.core.pipeline import find_spec

COLUMNS = ["2Theta", "Intensity", "my col"]
ROLES = {"x": "2Theta", "y": "Intensity"}


def test_function_names_are_unique_identifiers():
    names = function_names()
    assert names["normalize_max"] == "normalize" and names["derivative"] == "derivative"
    assert len(set(names.values())) == len(names)
    assert all(n.isidentifier() for n in names.values())
    assert signature(find_spec("multiply")) == "multiply(column, factor)"


def test_plot_of_nested_functions_builds_and_prints_back():
    p = from_code("plot(x, normalize(y))", COLUMNS, ROLES)
    assert [n["kind"] for n in p.nodes.values() if not n.get("hidden")] == ["plot", "module"] or \
        sorted(n["kind"] for n in p.nodes.values() if not n.get("hidden")) == ["module", "plot"]
    assert to_code(p, COLUMNS, ROLES) == "plot(x, normalize(y))"
    # the same code reads back into the same code
    assert to_code(from_code(to_code(p, COLUMNS, ROLES), COLUMNS, ROLES), COLUMNS, ROLES) == "plot(x, normalize(y))"


def test_names_numbers_outputs_and_quotes():
    code = 'd = derivative(Intensity, 2Theta)'
    with pytest.raises(CodeError):
        from_code(code, COLUMNS, ROLES)  # 2Theta is not a name in code; it needs quotes
    p = from_code('d = derivative(y, "2Theta")\nmultiply("my col", 3)', COLUMNS, ROLES)
    text = to_code(p, COLUMNS, ROLES)
    assert text.splitlines()[0] == "d = derivative(y, x)" and text.splitlines()[1] == 'multiply("my col", 3)'
    assert p.problems() == []


def test_several_outputs_are_picked_in_square_brackets():
    p = from_code('plot(x, xrd_peak_fit(x, y)["Residual"])', COLUMNS, ROLES)
    assert to_code(p, COLUMNS, ROLES) == 'plot(x, xrd_peak_fit(x, y)["Residual"])'


def test_helpful_errors():
    with pytest.raises(CodeError, match="normalize"):
        from_code("normalise(y)", COLUMNS, ROLES)  # a near miss names the right function
    with pytest.raises(CodeError, match="takes 1 column"):
        from_code("normalize(x, y)", COLUMNS, ROLES)
    with pytest.raises(CodeError, match="is not a column"):
        from_code("normalize(speed)", COLUMNS, ROLES)
    with pytest.raises(CodeError, match="Line 1"):
        from_code("plot(x,", COLUMNS, ROLES)


def test_plot_type_and_load_save():
    p = from_code('load("a.xy")\nplot(x, y, "scatter")\nsave("out.csv")', COLUMNS, ROLES)
    assert to_code(p, COLUMNS, ROLES) == 'load("a.xy")\nplot(x, y, "scatter")\nsave("out.csv")'
