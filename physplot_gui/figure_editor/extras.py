"""One-click helpers for the plot window, written for people who do not want to do maths.

* **Looks** (:data:`LOOKS`, :func:`apply_look`): *Paper*, *Slides*, *Poster*, *Colour-blind safe*
  restyle a whole figure in one step, and the step can be undone.
* **Fits** (:func:`fit_curve`): draw the best straight line, exponential decay or peak through
  a line's data and describe the result in a plain sentence.
* **Helpers** (:func:`find_peaks_on`, :func:`average_line`, :func:`shade_range`,
  :func:`mark_point`, :func:`add_arrow_note`): peaks, the average, a shaded x range, a labelled
  point, an arrow with a note. Notes can be dragged with the mouse.

Everything is undoable through the editor's :class:`EditHistory`. The functions take the
history and return a short sentence for the status line; none of them opens a dialog.
"""

from __future__ import annotations

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.offsetbox import DraggableAnnotation

# Colour-blind-safe cycle (Okabe-Ito).
OKABE_ITO = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#F0E442", "#000000"]

LOOKS = {
    "Paper": dict(font=9, title=10, line=1.2, marker=4, spine=0.8, ticks="in", grid=False, face="white"),
    "Slides": dict(font=16, title=18, line=2.5, marker=8, spine=1.2, ticks="out", grid=True, face="white"),
    "Poster": dict(font=22, title=26, line=3.5, marker=11, spine=1.6, ticks="out", grid=True, face="white"),
    "Colour-blind safe": dict(font=None, title=None, line=None, marker=None, spine=None, ticks=None, grid=None,
                              face=None, palette=OKABE_ITO),
}


def _snapshot(figure):
    """Collect ``(object, setter, old value)`` for everything a look may change."""
    saved = []

    def keep(obj, getter, setter):
        try:
            saved.append((obj, setter, getattr(obj, getter)()))
        except Exception:
            pass

    for ax in figure.axes:
        for text in (ax.title, ax.xaxis.label, ax.yaxis.label):
            keep(text, "get_fontsize", "set_fontsize")
        for label in ax.get_xticklabels() + ax.get_yticklabels():
            keep(label, "get_fontsize", "set_fontsize")
        for line in ax.lines:
            keep(line, "get_linewidth", "set_linewidth")
            keep(line, "get_markersize", "set_markersize")
            keep(line, "get_color", "set_color")
        for coll in ax.collections:
            keep(coll, "get_sizes", "set_sizes")
        for spine in ax.spines.values():
            keep(spine, "get_linewidth", "set_linewidth")
        legend = ax.get_legend()
        if legend is not None:
            for text in legend.get_texts():
                keep(text, "get_fontsize", "set_fontsize")
        keep(ax.patch, "get_facecolor", "set_facecolor")
    keep(figure.patch, "get_facecolor", "set_facecolor")
    return saved


def apply_look(figure, name: str) -> None:
    """Restyle ``figure`` as look ``name`` (see :data:`LOOKS`)."""
    look = LOOKS[name]
    for ax in figure.axes:
        if look["font"]:
            for text in (ax.xaxis.label, ax.yaxis.label):
                text.set_fontsize(look["font"])
            ax.title.set_fontsize(look["title"])
            ax.tick_params(labelsize=look["font"], direction=look["ticks"])
            legend = ax.get_legend()
            if legend is not None:
                for text in legend.get_texts():
                    text.set_fontsize(look["font"])
        if look["line"]:
            for line in ax.lines:
                line.set_linewidth(look["line"])
                if line.get_marker() not in (None, "None", "", " "):
                    line.set_markersize(look["marker"])
            for spine in ax.spines.values():
                spine.set_linewidth(look["spine"])
        if look["grid"] is not None:
            ax.grid(look["grid"])
        if look["face"]:
            ax.patch.set_facecolor(look["face"])
        palette = look.get("palette")
        if palette:
            for i, line in enumerate(l for l in ax.lines if not str(l.get_label()).startswith("_")):
                line.set_color(palette[i % len(palette)])
            for i, coll in enumerate(ax.collections):
                try:
                    coll.set_facecolor(palette[i % len(palette)])
                    coll.set_edgecolor(palette[i % len(palette)])
                except Exception:
                    pass
    if look["face"]:
        figure.patch.set_facecolor(look["face"])


def look_step(history, figure, name: str) -> str:
    """Apply a look as one undoable step."""
    saved = _snapshot(figure)
    ticks = [(ax, ax.xaxis.get_tick_params().get("direction", "out")) for ax in figure.axes]
    grids = [(ax, any(g.get_visible() for g in ax.xaxis.get_gridlines())) for ax in figure.axes]

    def undo():
        for obj, setter, value in saved:
            getattr(obj, setter)(value)
        for ax, direction in ticks:
            ax.tick_params(direction=direction)
        for ax, on in grids:
            ax.grid(on)

    history.do(f"Look: {name}", lambda: apply_look(figure, name), undo)
    return f"Look applied: {name}. Edit > Undo takes it back."


# ---------------------------------------------------------------------------------------------
# data of a line


def line_data(line):
    x = np.asarray(line.get_xdata(), dtype=float)
    y = np.asarray(line.get_ydata(), dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    return x[ok], y[ok]


def _add_artist(history, ax, artist, label, add):
    def redo():
        add(artist)
        artist.set_visible(True)

    def undo():
        artist.set_visible(False)

    history.do(label, redo, undo)


def _unit(n: float) -> str:
    return f"{n:.3g}"


def _fit_straight(x, y):
    slope, intercept = np.polyfit(x, y, 1)
    xs = np.linspace(x.min(), x.max(), 100)
    word = "rises" if slope > 0 else "falls"
    return xs, slope * xs + intercept, f"Straight line: y {word} by {_unit(abs(slope))} for every 1 step in x."


def _fit_exponential(x, y):
    from scipy.optimize import curve_fit

    def model(t, a, b, c):
        return a * np.exp(-b * (t - x.min())) + c

    c0 = y[-1]
    a0 = y[0] - c0 or 1.0
    span = max(x.max() - x.min(), 1e-12)
    popt, _ = curve_fit(model, x, y, p0=(a0, 3.0 / span, c0), maxfev=20000)
    xs = np.linspace(x.min(), x.max(), 200)
    b = popt[1]
    if abs(b) < 1e-12:
        raise ValueError("no clear exponential trend")
    half = np.log(2) / abs(b)
    if b > 0:
        words = f"Decay: it gets half-way to its final value ({_unit(popt[2])}) every {_unit(half)} in x."
    else:
        words = f"Growth: it doubles every {_unit(half)} in x."
    return xs, model(xs, *popt), words


def _fit_peak(x, y):
    from scipy.optimize import curve_fit

    def model(t, a, mu, sigma, c):
        return a * np.exp(-((t - mu) ** 2) / (2 * sigma**2)) + c

    i = int(np.argmax(np.abs(y - np.median(y))))
    sigma0 = max((x.max() - x.min()) / 10, 1e-12)
    popt, _ = curve_fit(model, x, y, p0=(y[i] - np.median(y), x[i], sigma0, np.median(y)), maxfev=20000)
    xs = np.linspace(x.min(), x.max(), 400)
    width = 2.3548 * abs(popt[2])
    return xs, model(xs, *popt), f"Peak at x = {_unit(popt[1])}, height {_unit(popt[0])}, width {_unit(width)} (full width at half height)."


FITS = {"Straight line": _fit_straight, "Falling or rising curve (exponential)": _fit_exponential,
        "Peak (bell shape)": _fit_peak}


def fit_curve(history, line, kind: str) -> str:
    """Add the best-fit curve of ``kind`` through ``line`` as one undoable step; return a sentence."""
    x, y = line_data(line)
    if len(x) < 4:
        return "Not enough points to draw a fit (at least 4 are needed)."
    try:
        xs, ys, words = FITS[kind](x, y)
    except Exception as exc:
        return f"A {kind.lower()} does not fit this data well ({' '.join(str(exc).split())[:80]})."
    ax = line.axes
    fit = Line2D(xs, ys, color="black", linestyle="--", linewidth=1.5, label=f"Fit: {kind.split(' (')[0].lower()}")
    fit._easy_helper = True
    _add_artist(history, ax, fit, f"Fit: {kind.split(' (')[0].lower()}", ax.add_line)
    return words


def find_peaks_on(history, line) -> str:
    from scipy.signal import find_peaks

    x, y = line_data(line)
    if len(x) < 5:
        return "Not enough points to look for peaks."
    span = np.ptp(y)
    idx, _ = find_peaks(y, prominence=0.1 * span if span > 0 else None)
    if not len(idx):
        return "No clear peaks found."
    marks = Line2D(x[idx], y[idx], linestyle="none", marker="v", markersize=8, color="red", label="Peaks")
    marks._easy_helper = True
    _add_artist(history, line.axes, marks, "Mark the peaks", line.axes.add_line)
    where = ", ".join(_unit(v) for v in x[idx][:6])
    return f"Found {len(idx)} peak{'s' if len(idx) != 1 else ''} at x = {where}."


def average_line(history, line) -> str:
    x, y = line_data(line)
    if not len(y):
        return "There is no data to average."
    mean = float(np.mean(y))
    ref = Line2D([x.min(), x.max()], [mean, mean], color="gray", linestyle=":", linewidth=1.5,
                 label=f"Average = {_unit(mean)}")
    ref._easy_helper = True
    _add_artist(history, line.axes, ref, "Show the average", line.axes.add_line)
    return f"Average of the plotted values: {_unit(mean)}."


def shade_range(history, ax, lo: float, hi: float) -> str:
    from matplotlib.patches import Rectangle

    lo, hi = sorted((lo, hi))
    patch = Rectangle((lo, 0), hi - lo, 1, transform=ax.get_xaxis_transform(), facecolor="gold", alpha=0.25,
                      edgecolor="none", zorder=0)
    patch._easy_helper = True
    _add_artist(history, ax, patch, "Shade a range", ax.add_patch)
    return f"Shaded x from {_unit(lo)} to {_unit(hi)}."


def _drag(annotation):
    try:
        annotation._easy_drag = DraggableAnnotation(annotation, use_blit=False)
    except Exception:
        pass


def make_notes_draggable(figure) -> None:
    """Let every annotation in ``figure`` be dragged with the mouse."""
    for ax in figure.axes:
        for child in ax.get_children():
            if child.__class__.__name__ == "Annotation" and not hasattr(child, "_easy_drag"):
                _drag(child)


def nearest_point(line, xdata, ydata, ax):
    """The data point of ``line`` closest (on screen) to ``(xdata, ydata)``."""
    x, y = line_data(line)
    if not len(x):
        return None
    pts = ax.transData.transform(np.column_stack([x, y]))
    here = ax.transData.transform([xdata, ydata])
    i = int(np.argmin(np.hypot(*(pts - here).T)))
    return float(x[i]), float(y[i])


def mark_point(history, ax, point) -> str:
    x, y = point
    note = ax.annotate(f"({_unit(x)}, {_unit(y)})", xy=(x, y), xytext=(24, 24), textcoords="offset points",
                       arrowprops=dict(arrowstyle="->"), bbox=dict(boxstyle="round", fc="white", ec="gray"))
    note.set_visible(False)
    note._easy_note = True
    _drag(note)
    _add_artist(history, ax, note, "Mark a point", lambda a: None)
    return f"Marked the point ({_unit(x)}, {_unit(y)}). Drag its label to move it."


def add_arrow_note(history, ax, text: str, target, offset=(40, 40)) -> str:
    note = ax.annotate(text, xy=target, xytext=offset, textcoords="offset points", arrowprops=dict(arrowstyle="->"),
                       bbox=dict(boxstyle="round", fc="white", ec="gray"))
    note.set_visible(False)
    note._easy_note = True
    _drag(note)
    _add_artist(history, ax, note, "Add an arrow and note", lambda a: None)
    return "Arrow and note added. Drag the note to move it."


# ---------------------------------------------------------------------------------------------
# Export for ...

#: name -> (file ending, dots per inch, width in inches or None for "as shown", one-line help)
EXPORT_TARGETS = {
    "Email or chat": ("png", 150, 6.0, "A small picture file that opens anywhere."),
    "Word document": ("png", 300, 6.0, "Sharp picture sized to fit a Word page."),
    "PowerPoint slide": ("png", 200, 10.0, "Wide picture for a slide."),
    "Print": ("pdf", 300, 6.5, "A PDF that stays sharp at any size."),
    "Journal (one column)": ("tiff", 600, 3.5, "High-resolution 8.9 cm wide picture for a journal."),
    "Journal (two columns)": ("tiff", 600, 7.2, "High-resolution 18 cm wide picture for a journal."),
}


def export_for(figure, target: str, path) -> str:
    """Save ``figure`` to ``path`` the way ``target`` needs it; the figure's own size is restored."""
    ending, dpi, width, _help = EXPORT_TARGETS[target]
    old_size = tuple(figure.get_size_inches())
    try:
        if width:
            figure.set_size_inches(width, width * old_size[1] / old_size[0])
        kwargs = {"dpi": dpi, "bbox_inches": "tight"}
        if ending == "tiff":
            kwargs["pil_kwargs"] = {"compression": "tiff_lzw"}
        figure.savefig(str(path), format=ending, **kwargs)
    finally:
        figure.set_size_inches(*old_size)
    return f"Saved for {target.lower()}: {path}"


# ---------------------------------------------------------------------------------------------
# Autosave: reopen the last plot after a crash


def autosave_path():
    from pathlib import Path

    folder = Path.home() / ".physplot" / "autosave"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "last_plot.pkl"


def autosave_figure(figure) -> bool:
    """Write ``figure`` to the autosave file; never raises (a failed save must not stop an edit)."""
    import pickle

    try:
        path = autosave_path()
        tmp = path.with_suffix(".tmp")
        with open(tmp, "wb") as handle:
            pickle.dump(figure, handle)
        tmp.replace(path)
        return True
    except Exception:
        return False


def load_autosave():
    """The figure saved by :func:`autosave_figure`, or ``None``."""
    import pickle

    try:
        with open(autosave_path(), "rb") as handle:
            return pickle.load(handle)
    except Exception:
        return None
