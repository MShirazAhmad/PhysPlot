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
    "set_edgecolor", "set_fontsize", "set_fontweight", "set_sizes", "set_alpha", "set_visible",
    "set_xlim", "set_ylim", "set_xscale", "set_yscale", "grid",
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
        if obj is ax:
            return f"{index}.axes"
        if obj is ax.get_legend() and obj is not None:
            return f"{index}.legend"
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
        if kind == "axes":
            return ax
        if kind == "legend":
            return ax.get_legend()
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


def _hex(value):
    import matplotlib.colors as mcolors

    try:
        return mcolors.to_hex(value)
    except (ValueError, TypeError):
        return None


def _grid_on(ax) -> bool:
    return any(line.get_visible() for line in ax.xaxis.get_gridlines() + ax.yaxis.get_gridlines())


def snapshot(figure) -> dict:
    """The editable look of ``figure`` as ``{"<target>|<setter>": plain value}``.

    The plot window takes one when a plot opens and another after every edit; the difference
    is what the person changed (see :func:`changed_edits`).
    """
    found: dict = {}

    def put(target, setter, value):
        if value is not None:
            found[f"{target}|{setter}"] = value

    put("figure.patch", "set_facecolor", _hex(figure.patch.get_facecolor()))
    for index, ax in enumerate(figure.axes):
        put(f"{index}.patch", "set_facecolor", _hex(ax.patch.get_facecolor()))
        put(f"{index}.axes", "grid", _grid_on(ax))
        put(f"{index}.axes", "set_xscale", ax.get_xscale())
        put(f"{index}.axes", "set_yscale", ax.get_yscale())
        if not ax.get_autoscalex_on():
            put(f"{index}.axes", "set_xlim", [float(v) for v in ax.get_xlim()])
        if not ax.get_autoscaley_on():
            put(f"{index}.axes", "set_ylim", [float(v) for v in ax.get_ylim()])
        for part, text in (("title", ax.title), ("xlabel", ax.xaxis.label), ("ylabel", ax.yaxis.label)):
            put(f"{index}.{part}", "set_fontsize", float(text.get_fontsize()))
            put(f"{index}.{part}", "set_fontweight", text.get_fontweight())
            put(f"{index}.{part}", "set_color", _hex(text.get_color()))
            put(f"{index}.{part}", "set_visible", bool(text.get_visible()))
        for number, line in enumerate(_lines(ax)):
            key = f"{index}.line.{number}"
            put(key, "set_color", _hex(line.get_color()))
            put(key, "set_linewidth", float(line.get_linewidth()))
            put(key, "set_linestyle", line.get_linestyle() if isinstance(line.get_linestyle(), str) else None)
            put(key, "set_marker", line.get_marker() if isinstance(line.get_marker(), str) else None)
            put(key, "set_markersize", float(line.get_markersize()))
            put(key, "set_visible", bool(line.get_visible()))
        for number, coll in enumerate(ax.collections):
            if not (hasattr(coll, "get_sizes") and hasattr(coll, "get_facecolor")):
                continue  # error bars and other collections without point sizes
            key = f"{index}.points.{number}"
            faces = coll.get_facecolor()
            put(key, "set_facecolor", _hex(faces[0]) if len(faces) else None)
            sizes = coll.get_sizes()
            put(key, "set_sizes", [float(v) for v in sizes] if len(sizes) else None)
            put(key, "set_visible", bool(coll.get_visible()))
        for name, spine in ax.spines.items():
            key = f"{index}.spine.{name}"
            put(key, "set_color", _hex(spine.get_edgecolor()))
            put(key, "set_linewidth", float(spine.get_linewidth()))
            put(key, "set_visible", bool(spine.get_visible()))
        legend = ax.get_legend()
        if legend is not None:
            put(f"{index}.legend", "set_visible", bool(legend.get_visible()))
    return found


def changed_edits(figure, baseline: dict, stored: dict | None = None) -> dict:
    """The edits that turn the figure as drawn at ``baseline`` into the figure now.

    ``stored`` are the edits already in the protocol when the plot opened (they are part of the
    baseline). Limits that are automatic again are dropped from them.
    """
    now = snapshot(figure)
    edits = {key: value for key, value in (stored or {}).items()}
    for key, value in now.items():
        if baseline.get(key) != value:
            edits[key] = value
    for key in list(edits):
        if key.endswith(("|set_xlim", "|set_ylim")) and key not in now:
            del edits[key]  # automatic range again
    return edits
