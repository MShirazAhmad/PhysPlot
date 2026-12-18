"""Transformations that take several columns in, or give several columns out.

``transform(values)`` of the ordinary transformations turns one column into one column. The
operations here are different:

* **two or more inputs**: ``A + B``, ``A / B``, the derivative of ``y`` with respect to ``x``;
* **two or more outputs**: polar to x and y, x and y to radius and angle.

Each built-in is a :class:`MultiTransform`: a name, plain-language labels for what it needs
(``inputs``) and what it gives (``outputs``), and a function taking one numpy array per input
and returning one array per output. A plugin in ``config/transformations`` joins them by
defining ``INPUTS`` and/or ``OUTPUTS`` (lists of labels) next to ``transform``: with several
inputs ``transform(a, b, ...)`` gets one array per input, and with several outputs it returns
one array per output (a tuple or list).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

MODULE_ID = "physplot.core.multi_transforms"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"


@dataclass(frozen=True)
class MultiTransform:
    name: str
    label: str
    inputs: tuple
    outputs: tuple
    function: object
    help: str = ""
    category: str = "Arithmetic"


def _sum(a, b):
    return (a + b,)


def _difference(a, b):
    return (a - b,)


def _product(a, b):
    return (a * b,)


def _ratio(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        return (a / b,)


def _power(u, v):
    with np.errstate(all="ignore"):
        return (np.power(u, v),)


def _derivative(y, x):
    return (np.gradient(y, x),)


def _integral(y, x):
    steps = np.diff(x) * (y[1:] + y[:-1]) / 2.0
    return (np.concatenate([[0.0], np.cumsum(steps)]),)


def _normalize_area(y, x):
    area = np.trapezoid(y, x) if hasattr(np, "trapezoid") else np.trapz(y, x)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (y / abs(area),)


def _polar_to_xy(radius, angle_deg):
    angle = np.deg2rad(angle_deg)
    return radius * np.cos(angle), radius * np.sin(angle)


def _xy_to_polar(x, y):
    return np.hypot(x, y), np.rad2deg(np.arctan2(y, x))


MULTI_TRANSFORMS = {
    item.name: item
    for item in [
        MultiTransform("sum_columns", "A + B", ("First column (A)", "Second column (B)"), ("A + B",), _sum,
                       "Add two columns row by row.", "Arithmetic"),
        MultiTransform("difference_columns", "A − B", ("First column (A)", "Second column (B)"), ("A - B",),
                       _difference, "Subtract the second column from the first, row by row.", "Arithmetic"),
        MultiTransform("product_columns", "A × B", ("First column (A)", "Second column (B)"), ("A * B",), _product,
                       "Multiply two columns row by row.", "Arithmetic"),
        MultiTransform("ratio_columns", "A ÷ B", ("Top (A)", "Bottom (B)"), ("A / B",), _ratio,
                       "Divide the first column by the second, row by row.", "Arithmetic"),
        MultiTransform("power_columns", "u^v", ("Base (u)", "Exponent (v)"), ("u^v",), _power,
                       "Raise the first column to the power of the second, row by row.", "Powers and logs"),
        MultiTransform("derivative", "dy/dx", ("y column", "x column"), ("dy/dx",), _derivative,
                       "The slope of y against x at every point.", "Calculus"),
        MultiTransform("integral", "∫ y dx", ("y column", "x column"), ("Integral of y",), _integral,
                       "The running area under y against x (trapezoid rule).", "Calculus"),
        MultiTransform("normalize_area", "y ÷ area under y", ("y column", "x column"), ("y with unit area",),
                       _normalize_area, "Scale y so the area under it, against x, equals 1 (compare curves by shape).",
                       "Scaling & cleaning"),
        MultiTransform("polar_to_xy", "r, θ → x, y", ("Radius (r)", "Angle (degrees)"), ("x", "y"), _polar_to_xy,
                       "Turn a radius and an angle in degrees into x and y.", "Coordinates"),
        MultiTransform("xy_to_polar", "x, y → r, θ", ("x column", "y column"), ("Radius (r)", "Angle (degrees)"),
                       _xy_to_polar, "Turn x and y into a radius and an angle in degrees.", "Coordinates"),
    ]
}


def list_multi_transforms() -> list[str]:
    return list(MULTI_TRANSFORMS)


def plugin_multi(entry: dict) -> MultiTransform | None:
    """A :class:`MultiTransform` for a plugin entry that declares several inputs or outputs, else ``None``."""
    module = entry["module"]
    inputs = tuple(str(v) for v in (getattr(module, "INPUTS", None) or ()))
    outputs = tuple(str(v) for v in (getattr(module, "OUTPUTS", None) or ()))
    if len(inputs) < 2 and len(outputs) < 2:
        return None
    inputs = inputs or ("Column",)
    outputs = outputs or ("Result",)
    doc = (module.__doc__ or "").strip().splitlines()

    def run(*arrays):
        raw = module.transform(*arrays)
        if len(outputs) == 1 and not isinstance(raw, (tuple, list)):
            raw = (raw,)
        return tuple(raw)

    from .transformations import plugin_category, plugin_short_name

    return MultiTransform(entry["name"], plugin_short_name(entry["display_name"]), inputs, outputs, run,
                          doc[0] if doc else "", plugin_category(entry["display_name"], module))


def get_multi_transform(name: str) -> MultiTransform:
    """The built-in or plugin multi-column transformation called ``name``."""
    if name in MULTI_TRANSFORMS:
        return MULTI_TRANSFORMS[name]
    if name.startswith("np_"):
        from .numpy_math import numpy_transforms

        for spec in numpy_transforms():
            if spec.name == name:
                return spec
    if name.startswith("my:"):
        from .pipeline import custom_function, custom_spec, list_custom

        for item in list_custom():
            if "my:" + item["slug"] == name:
                spec = custom_spec(item)
                return MultiTransform(name, spec.label, spec.inputs, spec.outputs, custom_function(item),
                                      spec.help, spec.category)
        raise ValueError(f"The saved transformation '{name[3:]}' was not found in your my_transformations folder.")
    from .transformations import find_plugin_transform

    entry = find_plugin_transform(name)
    spec = plugin_multi(entry) if entry is not None else None
    if spec is None:
        raise ValueError(f"Unknown multi-column transformation '{name}'.")
    return spec


def all_multi_transforms() -> list[MultiTransform]:
    """Built-ins first, then every plugin that declares several inputs or outputs."""
    from .transformations import discover_plugin_transforms

    found = list(MULTI_TRANSFORMS.values())
    from .numpy_math import numpy_transforms

    found += numpy_transforms()
    for entry in discover_plugin_transforms():
        spec = plugin_multi(entry)
        if spec is not None:
            found.append(spec)
    from .pipeline import custom_function, custom_spec, list_custom

    for item in list_custom():
        spec = custom_spec(item)
        found.append(MultiTransform(spec.name, spec.label, spec.inputs, spec.outputs, custom_function(item),
                                    spec.help, spec.category))
    return found
