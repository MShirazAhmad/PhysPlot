"""Style edits made in the plot window, kept in the protocol so a replay repeats them.

A right-click or floating-bar change (a line's colour, thickness, style, a title's size, the
plot area colour ...) is stored in the plot step's ``edits`` setting as
``{"<target>|<setter>": value}``, for example ``{"0.line.1|set_color": "#d62728"}``.
:func:`apply_edits` repeats them on a freshly drawn figure.

Only the setters in :data:`ALLOWED_SETTERS` are ever called, because a sequence file can be
written by anyone.
"""

from __future__ import annotations

import numpy as np

MODULE_ID = "physplot.core.edits"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

ALLOWED_SETTERS = frozenset({
    "set_color", "set_linewidth", "set_linestyle", "set_marker", "set_markersize", "set_facecolor",
    "set_edgecolor", "set_fontsize", "set_fontweight", "set_sizes", "set_alpha",
})


def _lines(ax):
    return [line for line in ax.lines if not getattr(line, "_easy_helper", False)]


def target_key(figure, obj) -> str | None:
    """The edit key of ``obj`` in ``figure`` (``"0.line.1"``, ``"0.title"``...), or ``None``."""
    from .units import text_key

    if obj is figure.patch:
        return "figure.patch"
    key = text_key(figure, obj)
    if key is not None:
        return key
    for index, ax in enumerate(figure.axes):
        if obj is ax.patch:
            return f"{index}.patch"
        for number, line in enumerate(_lines(ax)):
            if obj is line:
                return f"{index}.line.{number}"
        for number, coll in enumerate(ax.collections):
            if obj is coll:
                return f"{index}.points.{number}"
        for name, spine in ax.spines.items():
            if obj is spine:
                return f"{index}.spine.{name}"
    return None


def resolve_target(figure, key: str):
    """The artist for ``key`` (see :func:`target_key`), or ``None`` when it no longer exists."""
    try:
        if key == "figure.patch":
            return figure.patch
        if key == "suptitle":
            return getattr(figure, "_suptitle", None)
        index, _, rest = key.partition(".")
        ax = figure.axes[int(index)]
        kind, _, number = rest.partition(".")
        if kind == "patch":
            return ax.patch
        if kind == "line":
            return _lines(ax)[int(number)]
        if kind == "points":
            return ax.collections[int(number)]
        if kind == "spine":
            return ax.spines[number]
        return {"title": ax.title, "xlabel": ax.xaxis.label, "ylabel": ax.yaxis.label}.get(kind)
    except (ValueError, IndexError, KeyError, AttributeError):
        return None


def apply_edits(figure, edits: dict | None) -> int:
    """Repeat the stored edits on ``figure``; return how many were applied. Never raises."""
    done = 0
    for key, value in (edits or {}).items():
        target, _, setter = str(key).partition("|")
        if setter not in ALLOWED_SETTERS:
            continue
        obj = resolve_target(figure, target)
        if obj is None or not hasattr(obj, setter):
            continue
        try:
            getattr(obj, setter)(np.asarray(value) if setter == "set_sizes" else value)
            done += 1
        except Exception:
            continue
    return done
