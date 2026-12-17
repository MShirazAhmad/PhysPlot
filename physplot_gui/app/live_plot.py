"""Live plot: keep a plot that is already on screen in step with the table.

When *Live* is on, a change to the table (a typed value, a new column, a calculation, a changed
X/Y choice) draws the plot again in the background and copies the new numbers into the plot that is
showing. Titles, colours and everything else the user edited stay, because only the data moves.
"""

from __future__ import annotations

import numpy as np

_PLACEHOLDER = "_physplot_template"


def _data_artists(axes) -> tuple[list, list]:
    """The lines and point clouds of ``axes`` that carry data (not the editor's hidden placeholders)."""
    def real(artist) -> bool:
        return not str(artist.get_label() or "").startswith(_PLACEHOLDER)

    lines = [a for a in axes.lines if real(a)]
    clouds = [a for a in axes.collections if a.__class__.__name__ == "PathCollection" and real(a)]
    return lines, clouds


def can_update_in_place(old, new) -> bool:
    """Whether both figures hold the same kinds of drawing, so numbers can simply be swapped."""
    old_axes, new_axes = old.get_axes(), new.get_axes()
    if len(old_axes) != len(new_axes):
        return False
    for a, b in zip(old_axes, new_axes):
        if len(b.patches) != len([p for p in a.patches if not str(p.get_label() or "").startswith(_PLACEHOLDER)]):
            return False  # bars and histograms: the number of bars changed
        (la, ca), (lb, cb) = _data_artists(a), _data_artists(b)
        if len(la) != len(lb) or len(ca) != len(cb):
            return False
    return True


def copy_plot_data(old, new) -> bool:
    """Copy the numbers of ``new`` into ``old`` (same kind of plot). Returns ``False`` if they differ in kind."""
    if not can_update_in_place(old, new):
        return False
    for a, b in zip(old.get_axes(), new.get_axes()):
        (la, ca), (lb, cb) = _data_artists(a), _data_artists(b)
        for target, source in zip(la, lb):
            x, y = source.get_data(orig=True)
            target.set_data(np.asarray(x), np.asarray(y))
        for target, source in zip(ca, cb):
            target.set_offsets(source.get_offsets())
            array = source.get_array()
            if array is not None:
                target.set_array(array)
                target.set_clim(*source.get_clim())
        patches_old = [p for p in a.patches if not str(p.get_label() or "").startswith(_PLACEHOLDER)]
        for target, source in zip(patches_old, b.patches):
            target.set_xy(source.get_xy()) if hasattr(target, "set_xy") and hasattr(source, "get_xy") else None
            for name in ("width", "height"):
                getter, setter = getattr(source, f"get_{name}", None), getattr(target, f"set_{name}", None)
                if getter and setter:
                    setter(getter())
        a.relim()
        a.autoscale_view()
    return True
