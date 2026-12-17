"""Every function of NumPy's "Mathematical functions" page, as column transformations.


:class:`~physplot.core.multi_transforms.MultiTransform` named ``np_<function>`` in the page's own
section (for example *Trigonometric functions*). A column goes in for every array argument, so
``arctan2(y, x)`` takes two columns and ``sin`` takes one. A few results need tidying so they fit a
table column:

* a single number (``sum``, ``max``, ``trapezoid`` ...) fills the whole column;
* a result a row shorter or longer (``diff``, ``convolve``) is padded with empty cells (``NaN``);
* an argument that is a single number in NumPy (``round`` digits, ``ldexp`` exponent) is read from the
  first row of its column.

The plain NumPy aliases (``asin``, ``pow``, ``amax`` ...) are listed in :data:`ALIASES` and work in the
code line too.
"""

from __future__ import annotations

import numpy as np

MODULE_ID = "physplot.core.numpy_math"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

#: ``alias -> function`` for names the page lists as the same function.
ALIASES = {
    "asin": "arcsin", "acos": "arccos", "atan": "arctan", "atan2": "arctan2", "asinh": "arcsinh",
    "acosh": "arccosh", "atanh": "arctanh", "around": "round", "cumulative_sum": "cumsum",
    "cumulative_prod": "cumprod", "pow": "power", "true_divide": "divide", "mod": "remainder",
    "conjugate": "conj", "amax": "max", "amin": "min",
}

A, B, C = "Column A", "Column B", "Column C"

#: Plain names for the gallery; the function name stays in the tooltip and in the code line.
FRIENDLY = {
    "sin": "Sine", "cos": "Cosine", "tan": "Tangent", "arcsin": "Inverse sine", "arccos": "Inverse cosine",
    "arctan": "Inverse tangent", "hypot": "Hypotenuse", "arctan2": "Angle of a point (x, y)",
    "degrees": "Radians to degrees", "radians": "Degrees to radians", "unwrap": "Unwrap angles",
    "deg2rad": "Degrees to radians", "rad2deg": "Radians to degrees",
    "sinh": "Hyperbolic sine", "cosh": "Hyperbolic cosine", "tanh": "Hyperbolic tangent",
    "arcsinh": "Inverse hyperbolic sine", "arccosh": "Inverse hyperbolic cosine",
    "arctanh": "Inverse hyperbolic tangent",
    "round": "Round to decimals", "rint": "Round to nearest whole", "fix": "Round towards zero",
    "floor": "Round down", "ceil": "Round up", "trunc": "Cut off decimals",
    "prod": "Product of all", "sum": "Sum of all", "nanprod": "Product (skip empty)", "nansum": "Sum (skip empty)",
    "cumsum": "Running total", "cumprod": "Running product", "nancumprod": "Running product (skip empty)",
    "nancumsum": "Running total (skip empty)", "diff": "Difference between rows",
    "ediff1d": "Difference between rows", "gradient": "Slope (gradient)", "cross": "Cross product",
    "trapezoid": "Area under the curve",
    "exp": "e to the power x", "expm1": "e^x − 1", "exp2": "2 to the power x", "log": "Natural log",
    "log10": "Log base 10", "log2": "Log base 2", "log1p": "ln(1 + x)", "logaddexp": "ln(e^A + e^B)",
    "logaddexp2": "log2(2^A + 2^B)",
    "i0": "Bessel function I0", "sinc": "Sinc",
    "signbit": "Is negative (1 or 0)", "copysign": "Copy the sign", "frexp": "Split mantissa and exponent",
    "ldexp": "Mantissa × 2^exponent", "nextafter": "Next number after", "spacing": "Gap to next number",
    "lcm": "Least common multiple", "gcd": "Greatest common divisor",
    "add": "A + B", "reciprocal": "One over x", "positive": "Keep sign", "negative": "Change sign",
    "multiply": "A × B", "divide": "A ÷ B", "power": "Power", "subtract": "A − B",
    "floor_divide": "Divide and round down", "float_power": "Power (decimal)", "fmod": "Remainder (sign of A)",
    "remainder": "Remainder (sign of B)", "modf": "Split whole and fraction", "divmod": "Quotient and remainder",
    "angle": "Angle of complex", "real": "Real part", "imag": "Imaginary part", "conj": "Complex conjugate",
    "maximum": "Larger of A and B", "max": "Largest value", "fmax": "Larger (skip empty)",
    "nanmax": "Largest (skip empty)", "minimum": "Smaller of A and B", "min": "Smallest value",
    "fmin": "Smaller (skip empty)", "nanmin": "Smallest (skip empty)",
    "convolve": "Smooth / convolve", "clip": "Limit between two values", "sqrt": "Square root",
    "cbrt": "Cube root", "square": "Square", "absolute": "Absolute value", "fabs": "Absolute value (decimal)",
    "sign": "Sign (−1, 0, +1)", "heaviside": "Step function", "nan_to_num": "Fill empty cells with 0",
    "real_if_close": "Drop tiny imaginary part", "interp": "Interpolate", "not_equal": "Are different (1 or 0)",
}

_SECTIONS: list[tuple[str, list[tuple]]] = []


SECTION_NAMES: set[str] = set()

#: The page's sections sit in the gallery's own categories; a few functions go elsewhere by name.
CATEGORY_OF_SECTION = {
    "Trigonometric functions": "Trigonometry", "Hyperbolic functions": "Trigonometry", "Rounding": "Rounding",
    "Sums, products, differences": "Totals and extremes", "Exponents and logarithms": "Powers and logs",
    "Other special functions": "Special numbers", "Floating point routines": "Special numbers",
    "Rational routines": "Special numbers", "Arithmetic operations": "Arithmetic",
    "Handling complex numbers": "Special numbers", "Extrema finding": "Totals and extremes",
    "Miscellaneous": "Scaling and cleaning",
}
CATEGORY_OF_FUNCTION = {
    "diff": "Calculus", "ediff1d": "Calculus", "gradient": "Calculus", "trapezoid": "Calculus",
    "cross": "Coordinates", "hypot": "Coordinates", "arctan2": "Coordinates", "degrees": "Coordinates",
    "radians": "Coordinates", "deg2rad": "Coordinates", "rad2deg": "Coordinates",
    "square": "Powers and logs", "sqrt": "Powers and logs", "cbrt": "Powers and logs", "power": "Powers and logs",
    "float_power": "Powers and logs", "reciprocal": "Powers and logs",
    "absolute": "Arithmetic", "fabs": "Arithmetic", "sign": "Arithmetic", "positive": "Arithmetic",
    "negative": "Arithmetic", "not_equal": "Arithmetic", "unwrap": "Trigonometry",
}


def _section(name: str, items: list[tuple]) -> None:
    _SECTIONS.append((name, items))
    SECTION_NAMES.add(name)


# (function name, inputs, outputs, help) ---------------------------------------------------------------
_section("Trigonometric functions", [
    ("sin", (A,), ("sin",), "Sine of each value (radians)."),
    ("cos", (A,), ("cos",), "Cosine of each value (radians)."),
    ("tan", (A,), ("tan",), "Tangent of each value (radians)."),
    ("arcsin", (A,), ("arcsin",), "Inverse sine (result in radians)."),
    ("arccos", (A,), ("arccos",), "Inverse cosine (result in radians)."),
    ("arctan", (A,), ("arctan",), "Inverse tangent (result in radians)."),
    ("hypot", ("x", "y"), ("hypot",), "Hypotenuse sqrt(x² + y²), row by row."),
    ("arctan2", ("y", "x"), ("arctan2",), "Angle of the point (x, y) in radians, with the right quadrant."),
    ("degrees", (A,), ("degrees",), "Radians to degrees."),
    ("radians", (A,), ("radians",), "Degrees to radians."),
    ("unwrap", (A,), ("unwrap",), "Remove 2π jumps from a phase angle in radians."),
    ("deg2rad", (A,), ("deg2rad",), "Degrees to radians."),
    ("rad2deg", (A,), ("rad2deg",), "Radians to degrees."),
])
_section("Hyperbolic functions", [
    ("sinh", (A,), ("sinh",), "Hyperbolic sine."),
    ("cosh", (A,), ("cosh",), "Hyperbolic cosine."),
    ("tanh", (A,), ("tanh",), "Hyperbolic tangent."),
    ("arcsinh", (A,), ("arcsinh",), "Inverse hyperbolic sine."),
    ("arccosh", (A,), ("arccosh",), "Inverse hyperbolic cosine."),
    ("arctanh", (A,), ("arctanh",), "Inverse hyperbolic tangent."),
])
_section("Rounding", [
    ("round", (A, "Digits (first row)"), ("round",), "Round to the given number of decimals (read from the first row of the second column)."),
    ("rint", (A,), ("rint",), "Round to the nearest whole number."),
    ("fix", (A,), ("fix",), "Round towards zero."),
    ("floor", (A,), ("floor",), "Round down."),
    ("ceil", (A,), ("ceil",), "Round up."),
    ("trunc", (A,), ("trunc",), "Cut off the decimals."),
])
_section("Sums, products, differences", [
    ("prod", (A,), ("prod",), "Product of the whole column (fills the column)."),
    ("sum", (A,), ("sum",), "Sum of the whole column (fills the column)."),
    ("nanprod", (A,), ("nanprod",), "Product, empty cells counted as 1."),
    ("nansum", (A,), ("nansum",), "Sum, empty cells counted as 0."),
    ("cumsum", (A,), ("cumsum",), "Running total."),
    ("cumprod", (A,), ("cumprod",), "Running product."),
    ("nancumprod", (A,), ("nancumprod",), "Running product, empty cells counted as 1."),
    ("nancumsum", (A,), ("nancumsum",), "Running total, empty cells counted as 0."),
    ("diff", (A,), ("diff",), "Difference between neighbouring rows (first row empty)."),
    ("ediff1d", (A,), ("ediff1d",), "Difference between neighbouring rows (first row empty)."),
    ("gradient", ("y column", "x column"), ("gradient",), "Slope of y against x (central differences)."),
    ("cross", ("a1", "a2", "a3", "b1", "b2", "b3"), ("c1", "c2", "c3"), "Cross product of two 3-vectors given as three columns each."),
    ("trapezoid", ("y column", "x column"), ("trapezoid",), "Area under y against x, one number (fills the column)."),
])
_section("Exponents and logarithms", [
    ("exp", (A,), ("exp",), "e to the power of each value."),
    ("expm1", (A,), ("expm1",), "exp(x) − 1, accurate for small x."),
    ("exp2", (A,), ("exp2",), "2 to the power of each value."),
    ("log", (A,), ("log",), "Natural logarithm."),
    ("log10", (A,), ("log10",), "Base-10 logarithm."),
    ("log2", (A,), ("log2",), "Base-2 logarithm."),
    ("log1p", (A,), ("log1p",), "log(1 + x), accurate for small x."),
    ("logaddexp", (A, B), ("logaddexp",), "log(e^A + e^B)."),
    ("logaddexp2", (A, B), ("logaddexp2",), "log2(2^A + 2^B)."),
])
_section("Other special functions", [
    ("i0", (A,), ("i0",), "Modified Bessel function of order 0."),
    ("sinc", (A,), ("sinc",), "sin(πx)/(πx)."),
])
_section("Floating point routines", [
    ("signbit", (A,), ("signbit",), "1 where the sign bit is set (negative), else 0."),
    ("copysign", (A, B), ("copysign",), "Magnitude of A with the sign of B."),
    ("frexp", (A,), ("mantissa", "exponent"), "Split into mantissa and exponent: A = mantissa × 2^exponent."),
    ("ldexp", ("Mantissa", "Exponent"), ("ldexp",), "Mantissa × 2^exponent, row by row."),
    ("nextafter", (A, B), ("nextafter",), "The next floating-point number after A towards B."),
    ("spacing", (A,), ("spacing",), "Distance to the nearest neighbouring floating-point number."),
])
_section("Rational routines", [
    ("lcm", (A, B), ("lcm",), "Least common multiple of whole numbers."),
    ("gcd", (A, B), ("gcd",), "Greatest common divisor of whole numbers."),
])
_section("Arithmetic operations", [
    ("add", (A, B), ("add",), "A + B."),
    ("reciprocal", (A,), ("reciprocal",), "1 / A."),
    ("positive", (A,), ("positive",), "+A."),
    ("negative", (A,), ("negative",), "−A."),
    ("multiply", (A, B), ("multiply",), "A × B."),
    ("divide", (A, B), ("divide",), "A ÷ B."),
    ("power", ("Base", "Exponent"), ("power",), "Base to the power of exponent."),
    ("subtract", (A, B), ("subtract",), "A − B."),
    ("floor_divide", (A, B), ("floor_divide",), "A ÷ B, rounded down."),
    ("float_power", ("Base", "Exponent"), ("float_power",), "Base to the power of exponent, in double precision."),
    ("fmod", (A, B), ("fmod",), "Remainder with the sign of A."),
    ("remainder", (A, B), ("remainder",), "Remainder with the sign of B (also called mod)."),
    ("modf", (A,), ("fraction", "whole"), "Split into fractional and whole parts."),
    ("divmod", (A, B), ("quotient", "remainder"), "Whole quotient and remainder."),
])
_section("Handling complex numbers", [
    ("angle", (A,), ("angle",), "Angle of the complex number (0 or π for real values)."),
    ("real", (A,), ("real",), "Real part."),
    ("imag", (A,), ("imag",), "Imaginary part (0 for real columns)."),
    ("conj", (A,), ("conj",), "Complex conjugate (same as the value for real columns)."),
])
_section("Extrema finding", [
    ("maximum", (A, B), ("maximum",), "Larger of A and B, row by row (empty cells win)."),
    ("max", (A,), ("max",), "Largest value of the column (fills the column)."),
    ("fmax", (A, B), ("fmax",), "Larger of A and B, row by row (empty cells ignored)."),
    ("nanmax", (A,), ("nanmax",), "Largest value, ignoring empty cells (fills the column)."),
    ("minimum", (A, B), ("minimum",), "Smaller of A and B, row by row (empty cells win)."),
    ("min", (A,), ("min",), "Smallest value of the column (fills the column)."),
    ("fmin", (A, B), ("fmin",), "Smaller of A and B, row by row (empty cells ignored)."),
    ("nanmin", (A,), ("nanmin",), "Smallest value, ignoring empty cells (fills the column)."),
])
_section("Miscellaneous", [
    ("convolve", ("Signal", "Kernel"), ("convolve",), "Convolution of two columns, same length as the signal."),
    ("clip", (A, "Lower limit", "Upper limit"), ("clip",), "Keep values between a lower and an upper limit, row by row."),
    ("sqrt", (A,), ("sqrt",), "Square root."),
    ("cbrt", (A,), ("cbrt",), "Cube root."),
    ("square", (A,), ("square",), "A × A."),
    ("absolute", (A,), ("absolute",), "Absolute value."),
    ("fabs", (A,), ("fabs",), "Absolute value as a float."),
    ("sign", (A,), ("sign",), "−1, 0 or +1."),
    ("heaviside", (A, "Value at zero"), ("heaviside",), "Step function: 0 below zero, the second column at zero, 1 above."),
    ("nan_to_num", (A,), ("nan_to_num",), "Empty cells become 0, infinities become huge numbers."),
    ("real_if_close", (A,), ("real_if_close",), "Drop a tiny imaginary part (real columns are unchanged)."),
    ("interp", ("x to find", "x known", "y known"), ("interp",), "Straight-line interpolation of y at the given x values."),
    ("not_equal", (A, B), ("not_equal",), "1 where A and B differ, else 0."),
])

_SPECIAL = {
    "round": lambda a, d: np.round(a, int(d[0]) if len(d) else 0),
    "cross": lambda *v: tuple(np.cross(np.column_stack(v[:3]), np.column_stack(v[3:])).T),
    "gradient": lambda y, x: np.gradient(y, x),
    "trapezoid": lambda y, x: np.trapezoid(y, x),
    "diff": lambda a: np.concatenate([[np.nan], np.diff(a)]),
    "ediff1d": lambda a: np.concatenate([[np.nan], np.ediff1d(a)]),
    "ldexp": lambda m, e: np.ldexp(m, np.asarray(e).astype(int)),
    "lcm": lambda a, b: np.lcm(np.asarray(a).astype(np.int64), np.asarray(b).astype(np.int64)),
    "gcd": lambda a, b: np.gcd(np.asarray(a).astype(np.int64), np.asarray(b).astype(np.int64)),
    "convolve": lambda s, k: np.convolve(s, k, mode="same"),
    "interp": lambda x, xp, fp: np.interp(x, xp, fp),
    "i0": lambda a: np.i0(a),
}


def _fit(values, rows: int) -> np.ndarray:
    """One column of ``rows`` numbers: a single number fills it, a short or long result is cut or padded."""
    array = np.asarray(values)
    if array.dtype == bool:
        array = array.astype(float)
    if np.iscomplexobj(array):
        array = array.real
    array = np.atleast_1d(array).astype(float)
    if len(array) == 1 and rows != 1:
        return np.full(rows, array[0])
    if len(array) < rows:
        return np.concatenate([array, np.full(rows - len(array), np.nan)])
    return array[:rows]


def _runner(name: str, outputs: int):
    function = _SPECIAL.get(name) or getattr(np, name)

    def run(*arrays):
        rows = len(arrays[0]) if arrays else 0
        with np.errstate(all="ignore"):
            raw = function(*[np.asarray(a, dtype=float) for a in arrays])
        if outputs == 1 and not isinstance(raw, tuple):
            raw = (raw,)
        return tuple(_fit(part, rows) for part in raw)

    return run


def numpy_transforms() -> list:
    """The page's functions as :class:`MultiTransform` objects, in the page's order."""
    from .multi_transforms import MultiTransform

    found = []
    for section, items in _SECTIONS:
        for name, inputs, outputs, text in items:
            if not hasattr(np, name) and name not in _SPECIAL:
                continue  # a function this NumPy version does not have
            found.append(MultiTransform(f"np_{name}", FRIENDLY.get(name, name), tuple(inputs), tuple(outputs),
                                        _runner(name, len(outputs)), f"{text} (function name: {name})",
                                        CATEGORY_OF_FUNCTION.get(name) or CATEGORY_OF_SECTION[section]))
    return found
