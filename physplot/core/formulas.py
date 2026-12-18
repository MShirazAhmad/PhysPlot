"""The function of a transformation printed as a formula: ``u ÷ v``, ``ln(u)``, ``(m + d)^pow``.

:func:`render` writes one module's function for given operands; the pipeline nests them, so a
diagram prints as one equation (``result = (4 ÷ 3) × (m + d)^2``). Text uses plain symbols;
``latex=True`` gives LaTeX for a paper. Operands that are themselves sums, products and so on
are put in brackets when needed.
"""

from __future__ import annotations

import re

MODULE_ID = "physplot.core.formulas"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

#: name -> (text templates per output, LaTeX templates per output, result is one piece (no brackets needed),
#:          operands that need no brackets in LaTeX). ``{0}`` ``{1}``... are operands, ``{k}`` the typed value.
TEMPLATES = {
    "sum_columns": (["{0} + {1}"], [r"{0} + {1}"], False, set()),
    "difference_columns": (["{0} − {1}"], [r"{0} - {1}"], False, set()),
    "product_columns": (["{0} × {1}"], [r"{0} \cdot {1}"], False, set()),
    "ratio_columns": (["{0} ÷ {1}"], [r"\frac{{{0}}}{{{1}}}"], False, {0, 1}),
    "power_columns": (["{0}^{1}"], [r"{0}^{{{1}}}"], True, {1}),
    "derivative": (["d{0}/d{1}"], [r"\frac{{d{0}}}{{d{1}}}"], True, {0, 1}),
    "integral": (["∫{0} d{1}"], [r"\int {0}\, d{1}"], False, {0, 1}),
    "polar_to_xy": (["{0} cos({1})", "{0} sin({1})"], [r"{0}\cos({1})", r"{0}\sin({1})"], False, set()),
    "xy_to_polar": (["√({0}² + {1}²)", "atan2({1}, {0})"], [r"\sqrt{{{0}^2 + {1}^2}}", r"\operatorname{{atan2}}({1},{0})"],
                    True, {0, 1}),
    "normalize_area": (["{0} ÷ ∫{0} d{1}"], [r"\frac{{{0}}}{{\int {0}\, d{1}}}"], False, {0}),
    "normalize_max": (["{0} ÷ max|{0}|"], [r"\frac{{{0}}}{{\max|{0}|}}"], False, {0}),
    "multiply": (["{0} × {k}"], [r"{0} \cdot {k}"], False, set()),
    "divide": (["{0} ÷ {k}"], [r"\frac{{{0}}}{{{k}}}"], False, {0}),
    "add": (["{0} + {k}"], [r"{0} + {k}"], False, set()),
    "subtract": (["{0} − {k}"], [r"{0} - {k}"], False, set()),
    "baseline_subtract": (["{0} − first({0})"], [r"{0} - {0}_1"], False, set()),
    "log": (["ln({0})"], [r"\ln({0})"], True, set()),
    "log10": (["log₁₀({0})"], [r"\log_{{10}}({0})"], True, set()),
    "identity": (["{0}"], ["{0}"], True, set()),
}
VALUE_KEYS = {"multiply": "factor", "divide": "divisor", "add": "value", "subtract": "value"}
Operand = tuple  # (text, one piece?)


def _number(value) -> str:
    return f"{float(value):g}"


def render(name: str, operands: list[Operand], params: dict | None = None, label: str | None = None,
           port: int = 0, latex: bool = False, outputs: tuple = ()) -> Operand:
    """The formula of module ``name`` for ``operands`` (``(text, one_piece)`` pairs): ``(text, one_piece)``.

    ``label`` is the module's display name (needed for plugins and saved transformations); ``port`` picks
    the output of a module that gives several; ``params`` carries the typed value of multiply, add, ...
    """
    params = params or {}
    if name in TEMPLATES:
        texts, latexes, atomic, free = TEMPLATES[name]
        template = (latexes if latex else texts)[min(port, len(texts) - 1)]
        pieces = []
        for index, (text, one) in enumerate(operands):
            keep_bare = one or (latex and index in free)
            pieces.append(text if keep_bare else f"({text})")
        key = VALUE_KEYS.get(name)
        value = _number(params.get(key, 1.0 if name in ("multiply", "divide") else 0.0)) if key else ""
        return template.format(*pieces, k=value), atomic
    args = ", ".join(text for text, _one in operands)
    label = label or name
    if not name.startswith("my:") and len(operands) == 1:
        # plugin named like a function of x: "cos(x)", "x^2" -> put the operand where x stands
        if re.search(r"\bx\b", label):
            text, one = operands[0]
            return re.sub(r"\bx\b", text if one else f"({text})", label).replace("^2", "²").replace("^3", "³"), True
    suffix = f"[{outputs[port]}]" if len(outputs) > 1 else ""
    return f"{label}({args}){suffix}", True
