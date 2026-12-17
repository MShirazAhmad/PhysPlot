"""Draws the tile pictures of the Transformation Gallery (one SVG per calculation).

Run it after adding a calculation or changing a picture::

    .venv/bin/python physplot_gui/resources/transform_icons/build_icons.py

Every picture is written next to this file as ``<key>.svg``. The key is what the gallery knows the
calculation by: the function name of a built-in (``multiply``), the file name of a plugin
(``14_xrd_baseline_remove``) or the name of a multi-column calculation (``sum_columns``, ``np_sin``).
``transform_chooser.svg_icon`` loads them; a calculation with no file keeps its auto-drawn tile.

One family, one look (viewBox 96 x 64): a white card, **blue** for the result, **grey** for what goes
in, thin light axes. Curves are computed with NumPy from the real function, never typed by hand.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BLUE, GREY, AXIS, EDGE, INK = "#0b65d8", "#94a3b8", "#e3e8ef", "#cfcfcf", "#475569"
TINT, PALE = "#dbe9fb", "#f1f5f9"
FONT = "Arial, Helvetica, sans-serif"
BOX = (12.0, 11.0, 84.0, 53.0)  # left, top, right, bottom of the drawing area

SUP = str.maketrans("-−1234xvAB", "⁻⁻¹²³⁴ˣᵛᴬᴮ")
SUB = str.maketrans("012", "₀₁₂")

ICONS: dict[str, object] = {}


def icon(*names):
    def register(function):
        for name in names:
            ICONS[name] = function
        return function
    return register


def n(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


class Icon:
    """Collects SVG elements on the card."""

    def __init__(self):
        self.parts = [f'<rect x="1.5" y="1.5" width="93" height="61" rx="8" fill="#ffffff" stroke="{EDGE}" stroke-width="1"/>']

    def add(self, text: str) -> None:
        self.parts.append(text)

    def line(self, x1, y1, x2, y2, color=GREY, width=1.4, dash=None, cap="round"):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}" stroke="{color}" '
                 f'stroke-width="{width}" stroke-linecap="{cap}"{extra}/>')

    def path(self, d, color=BLUE, width=2.4, fill="none", dash=None, opacity=None):
        extra = (f' stroke-dasharray="{dash}"' if dash else "") + (f' fill-opacity="{opacity}"' if opacity else "")
        stroke = f'stroke="{color}" stroke-width="{width}"' if color else 'stroke="none"'
        self.add(f'<path d="{d}" fill="{fill}" {stroke} stroke-linecap="round" stroke-linejoin="round"{extra}/>')

    def poly(self, points, color=BLUE, width=2.4, fill="none", dash=None, close=False):
        d = "M" + " L".join(f"{n(x)} {n(y)}" for x, y in points) + (" Z" if close else "")
        self.path(d, color, width, fill, dash)

    def dot(self, x, y, r=2.4, color=BLUE, fill=None, width=1.4):
        fill = color if fill is None else fill
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{r}" fill="{fill}" stroke="{color}" stroke-width="{width}"/>')

    def rect(self, x, y, w, h, color=GREY, fill="none", width=1.2, rx=0.0, dash=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        stroke = f'stroke="{color}" stroke-width="{width}"' if color else 'stroke="none"'
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{rx}" fill="{fill}" {stroke}{extra}/>')

    def text(self, x, y, text, size=11.0, color=INK, anchor="start", weight="bold", italic=False):
        style = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{n(x)}" y="{n(y)}" font-family="{FONT}" font-size="{n(size)}" font-weight="{weight}" '
                 f'fill="{color}" text-anchor="{anchor}"{style}>{escape(text)}</text>')

    def rich(self, x, y, parts, size=11.0, color=INK, anchor="start"):
        """Text with raised or lowered pieces: ``["log", ("10", "sub")]``.

        The raised and lowered pieces become Unicode superscripts and subscripts, so the whole label is
        one string and needs no guessed letter widths (fonts differ between computers).
        """
        text = "".join(p if isinstance(p, str) else p[0].translate(SUP if p[1] == "sup" else SUB) for p in parts)
        self.text(x, y, text, size, color, anchor)

    def arrow(self, x1, y1, x2, y2, color=GREY, width=1.6, head=3.6):
        length = float(np.hypot(x2 - x1, y2 - y1)) or 1.0
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        bx, by = x2 - ux * head, y2 - uy * head
        self.line(x1, y1, bx, by, color, width)
        self.poly([(x2, y2), (bx - uy * head * 0.6, by + ux * head * 0.6), (bx + uy * head * 0.6, by - ux * head * 0.6)],
                  color, 0.6, fill=color, close=True)

    def svg(self) -> str:
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 64" width="96" height="64">\n'
                + "\n".join(self.parts) + "\n</svg>\n")


class Frame:
    """Maps data to the drawing area."""

    def __init__(self, xlim, ylim, box=BOX):
        self.x0, self.x1 = map(float, xlim)
        self.y0, self.y1 = map(float, ylim)
        self.left, self.top, self.right, self.bottom = box

    def X(self, x):
        return self.left + (np.asarray(x, dtype=float) - self.x0) / (self.x1 - self.x0) * (self.right - self.left)

    def Y(self, y):
        return self.bottom - (np.asarray(y, dtype=float) - self.y0) / (self.y1 - self.y0) * (self.bottom - self.top)

    def axes(self, ic: Icon, x_axis=True, y_axis=True):
        if x_axis and self.y0 <= 0 <= self.y1:
            ic.line(self.left - 3, self.Y(0), self.right + 3, self.Y(0), AXIS, 1.2)
        if y_axis and self.x0 <= 0 <= self.x1:
            ic.line(self.X(0), self.top - 3, self.X(0), self.bottom + 3, AXIS, 1.2)

    def segments(self, x, y):
        """Runs of points inside the frame; the pen lifts at gaps, at the edges and at jumps."""
        x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        span = self.y1 - self.y0
        good = np.isfinite(y) & (y >= self.y0 - 1e-9 * span) & (y <= self.y1 + 1e-9 * span)
        runs, run = [], []
        for i in range(len(x)):
            if not good[i] or (run and abs(y[i] - y[i - 1]) > 0.3 * span):
                if len(run) > 1:
                    runs.append(run)
                run = []
            if good[i]:
                run.append((float(self.X(x[i])), float(self.Y(y[i]))))
        if len(run) > 1:
            runs.append(run)
        return runs

    def curve(self, ic: Icon, x, y, color=BLUE, width=2.8, dash=None):
        for run in self.segments(x, y):
            ic.poly(run, color, width, dash=dash)

    def area(self, ic: Icon, x, y, fill=TINT, base=0.0):
        points = [(float(self.X(a)), float(self.Y(b))) for a, b in zip(x, y)]
        points += [(float(self.X(x[-1])), float(self.Y(base))), (float(self.X(x[0])), float(self.Y(base)))]
        ic.poly(points, None, 0, fill=fill, close=True)

    def pt(self, x, y):
        return float(self.X(x)), float(self.Y(y))


def tag(ic: Icon, parts, where="tl", size=12.0, color=INK):
    """The function's short name in a free corner."""
    left, top, right, bottom = BOX
    x = left - 2 if where[1] == "l" else right + 2
    y = top + 7 if where[0] == "t" else bottom + 1
    ic.rich(x, y, [parts] if isinstance(parts, str) else parts, size, color, "start" if where[1] == "l" else "end")


def limits(y, pad=0.08):
    y = np.asarray(y, dtype=float)
    y = y[np.isfinite(y)]
    low, high = float(y.min()), float(y.max())
    extra = (high - low) * pad or 1.0
    return low - extra, high + extra


def plot(function, xlim, ylim=None, label=None, where="tl", ghost=None, points=400):
    """A function drawn over its natural range, with axes through zero and its name in a corner."""
    ic = Icon()
    x = np.linspace(xlim[0], xlim[1], points)
    with np.errstate(all="ignore"):
        y = np.asarray(function(x), dtype=float)
    frame = Frame(xlim, ylim or limits(y))
    frame.axes(ic)
    if ghost is not None:
        with np.errstate(all="ignore"):
            frame.curve(ic, x, ghost(x), GREY, 1.6)
    frame.curve(ic, x, y)
    if label:
        tag(ic, label, where)
    return ic


# --- shared pieces ------------------------------------------------------------------------------

def column(ic: Icon, x, values, color=GREY, y=12.0, w=15.0, h=40.0, fill="#ffffff"):
    """A table column: one cell per row, a bar as long as its number (``None`` = empty cell)."""
    rows = len(values)
    step = h / rows
    ic.rect(x, y, w, h, color, fill, 1.3, rx=2.5)
    for row in range(1, rows):
        ic.line(x, y + row * step, x + w, y + row * step, color, 0.7, cap="butt")
    for row, value in enumerate(values):
        if value:
            ic.line(x + 3, y + (row + 0.5) * step, x + 3 + (w - 6) * value, y + (row + 0.5) * step, color, 3.0)


def two_columns(symbol, a=(0.5, 0.9, 0.3, 0.7), b=(0.8, 0.3, 0.6, 0.4), out=(0.9, 0.7, 0.5, 0.8), size=17.0):
    """Column A, the operation, column B, and the new column they give."""
    ic = Icon()
    column(ic, 8, a)
    ic.text(31.5, 37.5, symbol, size, BLUE, "middle")
    column(ic, 40, b)
    ic.arrow(58.5, 32, 67.5, 32, GREY)
    column(ic, 71, out, BLUE, fill="#f4f8fe")
    return ic


def example(top, bottom, top_size=15.0, bottom_size=17.0):
    """A worked example: what goes in (grey), an arrow, what comes out (blue)."""
    ic = Icon()
    ic.rich(48, 23, top, top_size, GREY, "middle")
    ic.arrow(48, 28.5, 48, 38.5, GREY)
    ic.rich(48, 55, bottom, bottom_size, BLUE, "middle")
    return ic


def bars(ic: Icon, values, colors, left=13.0, right=83.0, base=54.0, scale=1.0, gap=4.0, dashed=()):
    """Bars standing on a baseline; ``dashed`` positions are empty cells drawn as an outline."""
    count = len(values)
    width = (right - left - gap * (count - 1)) / count
    ic.line(left - 3, base, right + 3, base, AXIS, 1.2)
    tops = []
    for i, value in enumerate(values):
        x = left + i * (width + gap)
        height = value * scale
        if i in dashed:
            ic.rect(x + 0.5, base - height, width - 1, height, GREY, "none", 1.0, rx=1.5, dash="2 2")
        else:
            ic.rect(x, base - height, width, height, None, colors[i], rx=1.5)
        tops.append((x, base - height, width))
    return tops


def hump(x):
    return np.exp(-((x - 0.55) / 0.16) ** 2) + 0.35 * np.exp(-((x - 0.2) / 0.1) ** 2)


def wave(x):
    return 0.5 + 0.16 * np.sin(2 * np.pi * x * 1.2) + 0.25 * x


def before_after(before, after, ylim, label=None, where="tl", mark=None):
    """The same curve before (grey) and after (blue) the calculation."""
    ic = Icon()
    x = np.linspace(0, 1, 300)
    frame = Frame((0, 1), ylim)
    frame.axes(ic, y_axis=False)
    frame.curve(ic, x, before(x), GREY, 1.8)
    frame.curve(ic, x, after(x))
    if mark:
        mark(ic, frame)
    if label:
        tag(ic, label, where, color=BLUE)
    return ic


# --- Basic ---------------------------------------------------------------------------------------

@icon("identity", "01_identity")
def _copy():
    ic = Icon()
    values = (0.5, 0.9, 0.3, 0.7)
    column(ic, 19, values, w=18)
    ic.arrow(42, 32, 54, 32, GREY)
    column(ic, 59, values, BLUE, w=18, fill="#f4f8fe")
    return ic


@icon("normalize_max")
def _normalize():
    def mark(ic, frame):
        ic.line(frame.left + 7, frame.Y(1), frame.right + 3, frame.Y(1), BLUE, 1.0, "3 2.5")
        ic.text(frame.left - 2, frame.Y(1) + 3.6, "1", 10, BLUE)
    return before_after(lambda x: 1.75 * hump(x), hump, (0, 1.9), mark=mark)


@icon("multiply")
def _multiply():
    return before_after(lambda x: 0.75 * hump(x), lambda x: 1.7 * hump(x), (0, 1.9), ["× ", ("k", "")], "tr")


@icon("divide")
def _divide():
    return before_after(lambda x: 1.7 * hump(x), lambda x: 0.75 * hump(x), (0, 1.9), "÷ k", "tr")


def _shift(sign):
    def mark(ic, frame):
        for at in (0.18, 0.82):
            x, y0 = frame.pt(at, wave(at) + 0.3)
            y1 = float(frame.Y(wave(at) + 0.3 + sign * 0.42))
            ic.arrow(x, y0 - sign * 1.5, x, y1 + sign * 3.5, BLUE, 1.2, 3.0)
    upper = lambda x: wave(x) + 0.3 + (0.45 if sign > 0 else 0.0)
    lower = lambda x: wave(x) + 0.3 + (0.0 if sign > 0 else -0.45)
    before, after = (lower, upper) if sign > 0 else (upper, lower)
    return before_after(before, after, (0, 1.75), "+ k" if sign > 0 else "− k", "br", mark)


@icon("add")
def _add():
    return _shift(+1)


@icon("subtract")
def _subtract():
    return _shift(-1)


@icon("baseline_subtract")
def _subtract_first():
    start = float(wave(0.0)) + 0.35

    def mark(ic, frame):
        x, y = frame.pt(0, start)
        ic.arrow(x, y + 3.5, x, float(frame.Y(0)) - 3.5, BLUE, 1.2, 3.0)
        ic.dot(x, y, 2.4, GREY)
        ic.dot(x, float(frame.Y(0)), 2.6, BLUE)
    return before_after(lambda x: wave(x) + 0.35, lambda x: wave(x) + 0.35 - start, (-0.12, 1.4), mark=mark)


def _stairs(function, label, where="tl", step=1.0):
    ic = plot(lambda x: function(x / step) * step, (-2.4, 2.4), (-3.2, 3.2), label, where, ghost=lambda x: x, points=961)
    return ic


@icon("np_floor")
def _floor():
    return _stairs(np.floor, "⌊x⌋")


@icon("np_ceil")
def _ceil():
    return _stairs(np.ceil, "⌈x⌉", "br")


@icon("np_rint")
def _rint():
    return _stairs(np.rint, "≈ 1", "tl")


@icon("np_round")
def _round():
    return _stairs(np.rint, "≈ 0.1", "tl", step=0.5)


@icon("np_trunc", "np_fix")
def _trunc():
    return _stairs(np.trunc, "→ 0", "tl")


@icon("np_positive")
def _positive():
    ic = Icon()
    x = np.linspace(0, 1, 300)
    y = np.sin(2 * np.pi * x) * (1.2 - 0.5 * x)
    frame = Frame((0, 1), (-1.4, 1.4))
    frame.axes(ic, y_axis=False)
    frame.curve(ic, x, y, "#cbd5e1", 6.0)
    frame.curve(ic, x, y)
    tag(ic, "+x", "tr", color=BLUE)
    return ic


@icon("np_negative")
def _negative():
    signal = lambda x: np.sin(2 * np.pi * x) * (1.2 - 0.5 * x)
    return before_after(signal, lambda x: -signal(x), (-1.4, 1.4), "−x", "tr")


@icon("np_absolute", "np_fabs")
def _absolute():
    return plot(np.abs, (-2, 2), (-2.2, 2.2), "|x|", "bl", ghost=lambda x: x)


@icon("np_sign")
def _sign():
    ic = plot(lambda x: np.where(np.abs(x) < 0.04, np.nan, np.sign(x)), (-2, 2), (-1.7, 1.7), None, ghost=lambda x: x)
    frame = Frame((-2, 2), (-1.7, 1.7))
    ic.dot(*frame.pt(0, 0), 2.6, BLUE)
    ic.text(BOX[2] + 2, frame.Y(1) - 4, "+1", 10, BLUE, "end")
    ic.text(BOX[0] - 2, frame.Y(-1) + 11, "−1", 10, BLUE)
    return ic


@icon("np_clip")
def _clip():
    ic = Icon()
    x = np.linspace(0, 1, 300)
    y = np.sin(2 * np.pi * 1.5 * x)
    frame = Frame((0, 1), (-1.25, 1.25))
    for level in (-0.55, 0.55):
        ic.line(frame.left - 3, frame.Y(level), frame.right + 3, frame.Y(level), GREY, 1.0, "3 2.5")
    frame.curve(ic, x, y, GREY, 1.5)
    frame.curve(ic, x, np.clip(y, -0.55, 0.55))
    return ic


# --- Logs and powers -----------------------------------------------------------------------------

@icon("log", "06_log", "np_log")
def _ln():
    return plot(np.log, (0, 6), (-2.6, 2.2), "ln", "br")


@icon("log10", "05_log10", "np_log10")
def _log10():
    return plot(np.log10, (0, 12), (-1.3, 1.3), ["log", ("10", "sub")], "br")


@icon("np_log2")
def _log2():
    return plot(np.log2, (0, 9), (-3.4, 3.6), ["log", ("2", "sub")], "br")


@icon("np_log1p")
def _log1p():
    return plot(np.log1p, (-1, 5), (-2.6, 2.2), "ln(1+x)", "br")


@icon("07_exponential", "np_exp")
def _exp():
    return plot(np.exp, (-2.5, 2.2), (-0.8, 9), ["e", ("x", "sup")], "tl", )


@icon("np_exp2")
def _exp2():
    return plot(np.exp2, (-3, 3.1), (-0.8, 9), ["2", ("x", "sup")], "tl")


@icon("np_expm1")
def _expm1():
    return plot(np.expm1, (-2.5, 2.2), (-1.8, 8), ["e", ("x", "sup"), " − 1"], "tl")


@icon("02_square", "np_square")
def _square():
    return plot(np.square, (-2, 2), (-0.5, 4.2), ["x", ("2", "sup")], "br")


@icon("03_cube")
def _cube():
    return plot(lambda x: x ** 3, (-1.6, 1.6), (-4.2, 4.2), ["x", ("3", "sup")], "tl")


@icon("04_reciprocal", "np_reciprocal")
def _reciprocal():
    return plot(lambda x: 1 / x, (-3, 3), (-4, 4), "1/x", "tl")


@icon("np_sqrt")
def _sqrt():
    return plot(np.sqrt, (0, 4), (-0.25, 2.15), "√x", "br")


@icon("np_cbrt")
def _cbrt():
    return plot(np.cbrt, (-4, 4), (-1.8, 1.8), "∛x", "tl")


@icon("power_columns", "np_power", "np_float_power")
def _power():
    ic = Icon()
    x = np.linspace(0, 1.6, 300)
    frame = Frame((0, 1.6), (-0.15, 2.6))
    frame.axes(ic)
    for exponent in (0.5, 1.0, 3.0):
        frame.curve(ic, x, x ** exponent, GREY, 1.3)
    frame.curve(ic, x, x ** 2)
    tag(ic, ["u", ("v", "sup")], "tl", 13, BLUE)
    return ic


def _soft_max(function, label):
    """The two inputs as grey lines (A rising, B flat) and the smooth "larger of the two" above them."""
    ic = Icon()
    x = np.linspace(-4, 4, 300)
    frame = Frame((-4, 4), (-1.6, 4.6))
    frame.axes(ic)
    frame.curve(ic, x, x, GREY, 1.3)
    frame.curve(ic, x, 0 * x, GREY, 1.3)
    frame.curve(ic, x, function(x, 0 * x))
    tag(ic, label, "tl", 10)
    return ic


@icon("np_logaddexp")
def _logaddexp():
    return _soft_max(np.logaddexp, ["ln(e", ("A", "sup"), "+e", ("B", "sup"), ")"])


@icon("np_logaddexp2")
def _logaddexp2():
    return _soft_max(np.logaddexp2, ["log", ("2", "sub"), "(2", ("A", "sup"), "+2", ("B", "sup"), ")"])


# --- Trigonometry --------------------------------------------------------------------------------

@icon("09_sin", "np_sin")
def _sin():
    return plot(np.sin, (-np.pi, np.pi), (-1.25, 1.25), "sin", "tl")


@icon("08_cos", "np_cos")
def _cos():
    return plot(np.cos, (-np.pi, np.pi), (-1.25, 1.25), "cos", "tl")


@icon("10_tan", "np_tan")
def _tan():
    return plot(np.tan, (-1.5, 1.5), (-5, 5), "tan", "tl")


@icon("12_arcsin", "np_arcsin")
def _arcsin():
    return plot(np.arcsin, (-1, 1), (-1.75, 1.75), ["sin", ("−1", "sup")], "tl")


@icon("11_arccos", "np_arccos")
def _arccos():
    return plot(np.arccos, (-1, 1), (-0.3, 3.4), ["cos", ("−1", "sup")], "tr")


@icon("13_arctan", "np_arctan")
def _arctan():
    return plot(np.arctan, (-6, 6), (-1.9, 1.9), ["tan", ("−1", "sup")], "tl")


@icon("np_sinh")
def _sinh():
    return plot(np.sinh, (-2.4, 2.4), (-5.6, 5.6), "sinh", "tl")


@icon("np_cosh")
def _cosh():
    return plot(np.cosh, (-2.2, 2.2), (-0.6, 4.7), "cosh", "br", )


@icon("np_tanh")
def _tanh():
    return plot(np.tanh, (-3, 3), (-1.3, 1.3), "tanh", "tl")


@icon("np_arcsinh")
def _arcsinh():
    return plot(np.arcsinh, (-6, 6), (-2.8, 2.8), ["sinh", ("−1", "sup")], "tl")


@icon("np_arccosh")
def _arccosh():
    return plot(np.arccosh, (0, 8), (-0.3, 3.1), ["cosh", ("−1", "sup")], "br")


@icon("np_arctanh")
def _arctanh():
    return plot(np.arctanh, (-1, 1), (-3, 3), ["tanh", ("−1", "sup")], "tl")


@icon("np_unwrap")
def _unwrap():
    ic = Icon()
    x = np.linspace(0, 1, 600)
    phase = 5 * np.pi * x
    wrapped = np.angle(np.exp(1j * phase))
    frame = Frame((0, 1), (-4.2, 16.5))
    frame.axes(ic, y_axis=False)
    for level in (-np.pi, np.pi):
        ic.line(frame.left - 3, frame.Y(level), frame.right + 3, frame.Y(level), AXIS, 1.0, "2 2")
    frame.curve(ic, x, wrapped, GREY, 1.6)
    frame.curve(ic, x, np.unwrap(wrapped))
    return ic


# --- Coordinates ---------------------------------------------------------------------------------

@icon("np_hypot")
def _hypot():
    ic = Icon()
    a, b, c = (20, 50), (74, 50), (74, 16)
    ic.poly([a, b, c], GREY, 1.8)
    ic.poly([(b[0] - 6, b[1]), (b[0] - 6, b[1] - 6), (b[0], b[1] - 6)], GREY, 1.0)
    ic.line(*a, *c, BLUE, 2.8)
    ic.text(47, 60, "x", 10, GREY, "middle", italic=True)
    ic.text(80, 36, "y", 10, GREY, "middle", italic=True)
    ic.rich(34, 23, ["√(x", ("2", "sup"), "+y", ("2", "sup"), ")"], 9.5, BLUE, "middle")
    return ic


def _angle_picture(ic, origin, point, color_arc=BLUE, color_line=GREY, radius=15.0, label="θ"):
    ox, oy = origin
    px, py = point
    ic.line(ox, oy, px, py, color_line, 1.8)
    theta = np.arctan2(oy - py, px - ox)
    t = np.linspace(0, theta, 30)
    ic.poly([(ox + radius * np.cos(v), oy - radius * np.sin(v)) for v in t], color_arc, 2.4)
    if label:
        ic.text(ox + (radius + 7) * np.cos(theta / 2), oy - (radius + 7) * np.sin(theta / 2) + 3.5, label, 11,
                color_arc, "middle", italic=True)


@icon("np_arctan2")
def _arctan2():
    ic = Icon()
    origin, point = (30, 44), (72, 16)
    ic.line(10, origin[1], 86, origin[1], AXIS, 1.2)
    ic.line(origin[0], 8, origin[0], 56, AXIS, 1.2)
    ic.line(point[0], point[1], point[0], origin[1], GREY, 1.0, "2.5 2.5")
    ic.line(point[0], point[1], origin[0], point[1], GREY, 1.0, "2.5 2.5")
    _angle_picture(ic, origin, point)
    ic.dot(*point, 2.6, GREY)
    ic.text(point[0], 54, "x", 10, GREY, "middle", italic=True)
    ic.text(24, point[1] + 3.5, "y", 10, GREY, "middle", italic=True)
    return ic


def _protractor(ic, cx, cy, radius, color, sweep=np.pi):
    t = np.linspace(0, sweep, 40)
    ic.line(cx - radius - 2, cy, cx + radius + 2, cy, AXIS, 1.2)
    ic.poly([(cx + radius * np.cos(v), cy - radius * np.sin(v)) for v in t], color, 2.2)


@icon("np_degrees", "np_rad2deg")
def _degrees():
    ic = Icon()
    _protractor(ic, 48, 30, 19, GREY)
    ic.text(21, 56, "π", 16, GREY, "middle")
    ic.arrow(31, 51, 43, 51, GREY)
    ic.text(64, 56.5, "180°", 16, BLUE, "middle")
    return ic


@icon("np_radians", "np_deg2rad")
def _radians():
    ic = Icon()
    _protractor(ic, 48, 30, 19, GREY)
    ic.text(29, 56.5, "180°", 16, GREY, "middle")
    ic.arrow(50, 51, 62, 51, GREY)
    ic.text(73, 56, "π", 16, BLUE, "middle")
    return ic


def _polar(ic, cx, cy, color, radius=14.0):
    t = np.linspace(0, 2 * np.pi, 60)
    ic.poly([(cx + radius * np.cos(v), cy - radius * np.sin(v)) for v in t], AXIS, 1.2)
    ic.line(cx, cy, cx + radius + 3, cy, AXIS, 1.2)
    px, py = cx + radius * np.cos(0.9), cy - radius * np.sin(0.9)
    ic.line(cx, cy, px, py, color, 2.0)
    arc = np.linspace(0, 0.9, 12)
    ic.poly([(cx + 7 * np.cos(v), cy - 7 * np.sin(v)) for v in arc], color, 1.4)
    ic.dot(px, py, 2.4, color)


def _cartesian(ic, ox, oy, color, size=26.0):
    ic.line(ox - 2, oy, ox + size, oy, AXIS, 1.2)
    ic.line(ox, oy + 2, ox, oy - size, AXIS, 1.2)
    px, py = ox + size * 0.62, oy - size * 0.78
    ic.line(px, py, px, oy, color, 1.2, "2.5 2")
    ic.line(px, py, ox, py, color, 1.2, "2.5 2")
    ic.dot(px, py, 2.4, color)


@icon("polar_to_xy")
def _polar_to_xy():
    ic = Icon()
    _polar(ic, 25, 34, GREY)
    ic.arrow(45, 32, 54, 32, GREY)
    _cartesian(ic, 60, 46, BLUE)
    return ic


@icon("xy_to_polar")
def _xy_to_polar():
    ic = Icon()
    _cartesian(ic, 11, 46, GREY)
    ic.arrow(42, 32, 51, 32, GREY)
    _polar(ic, 71, 34, BLUE)
    return ic


# --- Calculate -----------------------------------------------------------------------------------

@icon("sum_columns", "np_add")
def _sum_columns():
    return two_columns("+", out=(0.95, 0.9, 0.65, 0.85))


@icon("difference_columns", "np_subtract")
def _difference_columns():
    return two_columns("−", a=(0.9, 0.7, 0.95, 0.8), b=(0.5, 0.2, 0.6, 0.3), out=(0.4, 0.5, 0.35, 0.5))


@icon("product_columns", "np_multiply")
def _product_columns():
    return two_columns("×", out=(0.5, 0.35, 0.25, 0.4))


@icon("ratio_columns", "np_divide")
def _ratio_columns():
    return two_columns("÷", out=(0.5, 1.0, 0.4, 0.8))


@icon("np_not_equal")
def _not_equal():
    return two_columns("≠", a=(0.8, 0.5, 0.6, 0.3), b=(0.8, 0.9, 0.6, 0.7), out=(None, 1.0, None, 1.0))


GROUP = (9.0, 13.0, 7.0, 11.0, 5.0)


def _reduce(label, pick=None, gap_at=None, stack=False, product=False):
    """A column of numbers (bars) and the one number it gives."""
    ic = Icon()
    values = list(GROUP)
    dashed = (gap_at,) if gap_at is not None else ()
    if pick is not None:
        scale = 2.9
        target = pick([v for i, v in enumerate(values) if i not in dashed])
        colors = [BLUE if (v == target and i not in dashed) else "#b6c2d2" for i, v in enumerate(values)]
        tops = bars(ic, values, colors, scale=scale, dashed=dashed, gap=5.0)
        level = 54 - target * scale
        ic.line(10, level, 86, level, BLUE, 1.0, "3 2.5")
    else:
        scale = 1.3
        tops = bars(ic, values, ["#b6c2d2"] * 5, right=55.0, scale=scale, dashed=dashed, gap=3.0)
        ic.arrow(59, 40, 67, 40, GREY)
        kept = [v for i, v in enumerate(values) if i not in dashed]
        if stack:
            base = 54.0
            unit = 42.0 / sum(kept)
            for value in kept:
                ic.rect(71, base - value * unit + 0.7, 13, value * unit - 0.7, None, BLUE, rx=1.2)
                base -= value * unit
        else:
            ic.rect(71, 12, 13, 42, None, BLUE, rx=1.5)
        ic.text(11, 22, label, 15, BLUE)
    return ic


@icon("np_sum")
def _sum():
    return _reduce("Σ", stack=True)


@icon("np_nansum")
def _nansum():
    return _reduce("Σ", stack=True, gap_at=2)


@icon("np_prod")
def _prod():
    return _reduce("Π")


@icon("np_nanprod")
def _nanprod():
    return _reduce("Π", gap_at=2)


@icon("np_max")
def _max():
    return _reduce("", pick=max)


@icon("np_nanmax")
def _nanmax():
    return _reduce("", pick=max, gap_at=3)


@icon("np_min")
def _min():
    return _reduce("", pick=min)


@icon("np_nanmin")
def _nanmin():
    return _reduce("", pick=min, gap_at=1)


def _envelope(function, gap=False):
    ic = Icon()
    x = np.linspace(0, 1, 400)
    a = 0.55 + 0.4 * np.sin(2 * np.pi * x)
    b = 0.55 + 0.4 * np.cos(2 * np.pi * x * 0.8 + 0.4)
    frame = Frame((0, 1), (0, 1.1))
    shown = a.copy()
    if gap:
        shown[(x > 0.12) & (x < 0.36)] = np.nan
    result = function(shown, b)
    frame.curve(ic, x, shown, GREY, 1.4)
    frame.curve(ic, x, b, GREY, 1.4)
    frame.curve(ic, x, result, BLUE, 2.8)
    return ic


@icon("np_maximum")
def _maximum():
    return _envelope(np.maximum)


@icon("np_fmax")
def _fmax():
    return _envelope(np.fmax, gap=True)


@icon("np_minimum")
def _minimum():
    return _envelope(np.minimum)


@icon("np_fmin")
def _fmin():
    return _envelope(np.fmin, gap=True)


@icon("np_remainder")
def _remainder():
    return plot(lambda x: np.remainder(x, 2), (-5, 5), (-2.6, 2.6), "mod", "bl", points=2001)


@icon("np_fmod")
def _fmod():
    return plot(lambda x: np.fmod(x, 2), (-5, 5), (-2.6, 2.6), "fmod", "tl", points=2001)


@icon("np_floor_divide")
def _floor_divide():
    return example(["7 ÷ 2"], ["3"])


@icon("np_divmod")
def _divmod():
    return example(["7 ÷ 2"], ["3 r 1"])


@icon("np_modf")
def _modf():
    return example(["3.7"], ["0.7 , 3"])


# --- Calculus ------------------------------------------------------------------------------------

def _smooth(x):
    return 0.25 + 0.75 * np.sin(np.pi * x * 0.9) ** 2 * (1 - 0.35 * x)


@icon("derivative", "np_gradient")
def _derivative():
    ic = Icon()
    x = np.linspace(0, 1, 300)
    frame = Frame((0, 1), (0, 1.15))
    frame.axes(ic, y_axis=False)
    frame.curve(ic, x, _smooth(x), GREY, 1.8)
    at = 0.27
    slope = float(np.gradient(_smooth(x), x)[int(at * 299)])
    half = 0.2
    ic.line(*frame.pt(at - half, _smooth(at) - slope * half), *frame.pt(at + half, _smooth(at) + slope * half), BLUE, 2.6)
    ic.dot(*frame.pt(at, _smooth(at)), 2.8, BLUE)
    tag(ic, "dy/dx", "br", 12, BLUE)
    return ic


@icon("integral")
def _integral():
    ic = Icon()
    x = np.linspace(0, 1, 300)
    frame = Frame((0, 1), (0, 1.15))
    part = x <= 0.62
    frame.area(ic, x[part], _smooth(x[part]))
    frame.axes(ic, y_axis=False)
    frame.curve(ic, x, _smooth(x), GREY, 1.8)
    frame.curve(ic, x[part], _smooth(x[part]))
    edge = frame.pt(0.62, _smooth(0.62))
    ic.line(edge[0], edge[1], edge[0], float(frame.Y(0)), BLUE, 1.6)
    ic.arrow(edge[0] + 2.5, 45, edge[0] + 12, 45, BLUE, 1.4, 3.2)
    ic.text(32, 47, "∫", 17, BLUE, "middle", weight="normal")
    return ic


@icon("np_trapezoid")
def _trapezoid():
    ic = Icon()
    x = np.linspace(0, 1, 300)
    knots = np.linspace(0, 1, 6)
    frame = Frame((0, 1), (0, 1.15))
    frame.area(ic, knots, _smooth(knots))
    frame.axes(ic, y_axis=False)
    frame.curve(ic, x, _smooth(x), GREY, 1.3)
    for knot in knots:
        ic.line(float(frame.X(knot)), float(frame.Y(_smooth(knot))), float(frame.X(knot)), float(frame.Y(0)), BLUE, 1.0)
    frame.curve(ic, knots, _smooth(knots), BLUE, 2.2)
    for knot in knots:
        ic.dot(*frame.pt(knot, _smooth(knot)), 1.8, BLUE)
    return ic


def _running(values, combine, label, gap_at=None):
    """Bars for each row and the staircase of their running total or product."""
    ic = Icon()
    kept = [1.0 if (combine is np.cumprod and i == gap_at) else (0.0 if i == gap_at else v) for i, v in enumerate(values)]
    total = combine(kept)
    scale = 40.0 / float(total[-1])
    dashed = (gap_at,) if gap_at is not None else ()
    tops = bars(ic, list(values), ["#b6c2d2"] * len(values), scale=scale, dashed=dashed, gap=3.0)
    points = []
    for (x, _top, width), value in zip(tops, total):
        y = 54 - float(value) * scale
        points += [(x - 1.5, y), (x + width + 1.5, y)]
    ic.poly(points, BLUE, 2.4)
    ic.text(11, 22, label, 15, BLUE)
    return ic


@icon("np_cumsum")
def _cumsum():
    return _running((6, 9, 5, 8, 4, 7), np.cumsum, "+")


@icon("np_nancumsum")
def _nancumsum():
    return _running((6, 9, 5, 8, 4, 7), np.cumsum, "+", gap_at=2)


@icon("np_cumprod")
def _cumprod():
    return _running((1.5, 1.3, 1.6, 1.2, 1.5, 1.4), np.cumprod, "×")


@icon("np_nancumprod")
def _nancumprod():
    return _running((1.5, 1.3, 1.6, 1.2, 1.5, 1.4), np.cumprod, "×", gap_at=2)


@icon("np_diff", "np_ediff1d")
def _diff():
    ic = Icon()
    xs = np.array([15, 31, 47, 63, 79], dtype=float)
    ys = np.array([49, 40, 34, 20, 15], dtype=float)
    for i in range(len(xs) - 1):
        ic.line(xs[i], ys[i], xs[i + 1], ys[i], GREY, 1.0, "2.5 2.5")
        ic.arrow(xs[i + 1], ys[i], xs[i + 1], ys[i + 1] + 3.2, BLUE, 2.2, 3.4)
    for x, y in zip(xs, ys):
        ic.dot(x, y, 2.5, GREY)
    ic.text(11, 22, "Δ", 14, BLUE)
    return ic


@icon("np_cross")
def _cross():
    ic = Icon()
    o = np.array([36.0, 46.0])
    a, b = np.array([36.0, 6.0]), np.array([16.0, -13.0])
    ic.poly([tuple(o), tuple(o + a), tuple(o + a + b), tuple(o + b)], None, 0, fill=PALE, close=True)
    ic.arrow(*o, *(o + a), GREY, 2.0, 4.2)
    ic.arrow(*o, *(o + b), GREY, 2.0, 4.2)
    ic.arrow(o[0], o[1], o[0], 11, BLUE, 2.6, 4.6)
    ic.text(74, 58, "a", 10, GREY, "middle", italic=True)
    ic.text(58, 30, "b", 10, GREY, "middle", italic=True)
    ic.text(41, 16, "a×b", 10, BLUE)
    return ic


# --- Other ---------------------------------------------------------------------------------------

@icon("np_i0")
def _i0():
    return plot(np.i0, (-3, 3), (-0.6, 5.2), ["I", ("0", "sub")], "br")


@icon("np_sinc")
def _sinc():
    return plot(np.sinc, (-4.5, 4.5), (-0.4, 1.15), "sinc", "tl")


@icon("np_signbit")
def _signbit():
    ic = plot(lambda x: np.where(np.abs(x) < 0.04, np.nan, np.signbit(x).astype(float)), (-2, 2), (-1.7, 1.7), None,
              ghost=lambda x: x)
    frame = Frame((-2, 2), (-1.7, 1.7))
    ic.text(BOX[0] - 2, frame.Y(1) - 4, "1", 10, BLUE)
    ic.text(BOX[2] + 2, frame.Y(0) + 11, "0", 10, BLUE, "end")
    return ic


@icon("np_heaviside")
def _heaviside():
    ic = plot(lambda x: np.where(np.abs(x) < 0.05, np.nan, np.heaviside(x, 0.5)), (-2, 2), (-0.35, 1.45), None)
    frame = Frame((-2, 2), (-0.35, 1.45))
    ic.dot(*frame.pt(0, 0.5), 2.6, BLUE, "#ffffff", 1.6)
    ic.text(BOX[2] + 2, frame.Y(1) - 4, "1", 10, BLUE, "end")
    ic.text(BOX[0] - 2, frame.Y(0) + 11, "0", 10, BLUE)
    return ic


@icon("np_copysign")
def _copysign():
    ic = Icon()
    x = np.linspace(0, 1, 400)
    a = 0.55 + 0.3 * np.sin(2 * np.pi * x * 1.5)
    b = np.where(x < 0.5, 1.0, -1.0)
    frame = Frame((0, 1), (-1.15, 1.15))
    frame.axes(ic, y_axis=False)
    ic.line(float(frame.X(0.5)), frame.top - 2, float(frame.X(0.5)), frame.bottom + 2, AXIS, 1.2, "2.5 2.5")
    frame.curve(ic, x, a, GREY, 1.5)
    frame.curve(ic, x, np.copysign(a, b))
    ic.text(frame.X(0.25), 60, "B > 0", 8.5, GREY, "middle")
    ic.text(frame.X(0.75), 13, "B < 0", 8.5, GREY, "middle")
    return ic


@icon("np_frexp")
def _frexp():
    return example(["8"], ["0.5 × 2", ("4", "sup")])


@icon("np_ldexp")
def _ldexp():
    return example(["0.5 × 2", ("4", "sup")], ["8"])


@icon("np_lcm")
def _lcm():
    return example(["4 , 6"], ["12"])


@icon("np_gcd")
def _gcd():
    return example(["12 , 18"], ["6"])


@icon("np_nan_to_num")
def _nan_to_num():
    ic = Icon()
    values = (0.6, None, 0.8, 0.4)
    column(ic, 14, values, w=22)
    ic.text(25, 30.5, "NaN", 7.5, GREY, "middle")
    ic.arrow(41, 32, 54, 32, GREY)
    column(ic, 59, values, BLUE, w=22, fill="#f4f8fe")
    ic.text(70, 31, "0", 10, BLUE, "middle")
    return ic


TICKS = (13.0, 18.0, 23.0, 28.0, 33.0, 43.0, 53.0, 63.0, 83.0)


def _number_line(ic, y=40.0):
    ic.line(9, y, 87, y, GREY, 1.4)
    for tick in TICKS:
        ic.line(tick, y - 4, tick, y + 4, GREY, 1.2)


@icon("np_nextafter")
def _nextafter():
    ic = Icon()
    _number_line(ic)
    ic.path("M43 34 Q48 20 53 33", BLUE, 1.8)
    ic.poly([(53, 35), (49.6, 31), (54.8, 30)], BLUE, 0.6, fill=BLUE, close=True)
    ic.dot(43, 40, 2.8, GREY)
    ic.dot(53, 40, 3.0, BLUE)
    ic.text(43, 55, "A", 10, GREY, "middle")
    ic.arrow(66, 52, 80, 52, GREY, 1.2, 3.0)
    ic.text(84, 55.5, "B", 10, GREY, "middle")
    return ic


@icon("np_spacing")
def _spacing():
    ic = Icon()
    _number_line(ic)
    ic.dot(43, 40, 2.8, GREY)
    ic.line(43, 24, 53, 24, BLUE, 2.4)
    ic.line(43, 19, 43, 29, BLUE, 2.0)
    ic.line(53, 19, 53, 29, BLUE, 2.0)
    ic.text(43, 55, "A", 10, GREY, "middle")
    return ic


def _plane(ic, origin=(28.0, 34.0)):
    ox, oy = origin
    ic.line(9, oy, 87, oy, AXIS, 1.2)
    ic.line(ox, 7, ox, 57, AXIS, 1.2)
    ic.text(87, oy + 10, "Re", 8.5, GREY, "end")
    ic.text(ox - 3, 14, "Im", 8.5, GREY, "end")


@icon("np_real")
def _real():
    ic = Icon()
    o, z = (28.0, 34.0), (64.0, 14.0)
    _plane(ic, o)
    ic.line(*o, *z, GREY, 1.5)
    ic.line(z[0], z[1], z[0], o[1], GREY, 1.0, "2.5 2.5")
    ic.line(o[0], o[1], z[0], o[1], BLUE, 3.0)
    ic.dot(*z, 2.6, GREY)
    ic.dot(z[0], o[1], 2.8, BLUE)
    return ic


@icon("np_imag")
def _imag():
    ic = Icon()
    o, z = (28.0, 34.0), (64.0, 14.0)
    _plane(ic, o)
    ic.line(*o, *z, GREY, 1.5)
    ic.line(z[0], z[1], o[0], z[1], GREY, 1.0, "2.5 2.5")
    ic.line(o[0], o[1], o[0], z[1], BLUE, 3.0)
    ic.dot(*z, 2.6, GREY)
    ic.dot(o[0], z[1], 2.8, BLUE)
    return ic


@icon("np_conj")
def _conj():
    ic = Icon()
    o, z = (28.0, 32.0), (64.0, 13.0)
    _plane(ic, o)
    mirror = (z[0], 2 * o[1] - z[1])
    ic.line(*o, *z, GREY, 1.5)
    ic.line(*z, *mirror, GREY, 1.0, "2.5 2.5")
    ic.line(*o, *mirror, BLUE, 2.4)
    ic.dot(*z, 2.6, GREY)
    ic.dot(*mirror, 2.8, BLUE)
    return ic


@icon("np_angle")
def _angle():
    ic = Icon()
    o, z = (28.0, 40.0), (68.0, 14.0)
    _plane(ic, o)
    _angle_picture(ic, o, z, radius=17.0)
    ic.dot(*z, 2.6, GREY)
    return ic


@icon("np_real_if_close")
def _real_if_close():
    ic = Icon()
    o = (28.0, 38.0)
    _plane(ic, o)
    ic.dot(62, 27, 2.6, GREY, "#ffffff", 1.5)
    ic.arrow(62, 30.5, 62, 35, BLUE, 1.6, 3.0)
    ic.line(o[0], o[1], 62, o[1], BLUE, 2.6)
    ic.dot(62, o[1], 2.8, BLUE)
    return ic


@icon("np_convolve")
def _convolve():
    ic = Icon()
    x = np.linspace(0, 1, 400)
    signal = ((x > 0.22) & (x < 0.62)).astype(float)
    kernel = np.exp(-((x - 0.5) / 0.055) ** 2)
    result = np.convolve(signal, kernel / kernel.sum(), mode="same")
    frame = Frame((0, 1), (-0.05, 1.75))
    frame.axes(ic, y_axis=False)
    frame.curve(ic, x, np.where(np.abs(np.gradient(signal)) > 0, np.nan, signal), GREY, 1.5)
    for edge in (0.22, 0.62):
        ic.line(float(frame.X(edge)), float(frame.Y(0)), float(frame.X(edge)), float(frame.Y(1)), GREY, 1.5)
    frame.curve(ic, x, result)
    small = Frame((0.3, 0.7), (0, 1.1), (64, 9, 86, 22))
    ic.text(60, 21, "∗", 13, GREY, "middle")
    near = (x > 0.3) & (x < 0.7)
    small.curve(ic, x[near], kernel[near], GREY, 1.5)
    return ic


@icon("np_interp")
def _interp():
    ic = Icon()
    xs = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
    ys = np.array([0.6, 2.1, 1.4, 3.0, 2.5])
    frame = Frame((-0.2, 4.2), (0, 3.4))
    frame.axes(ic, y_axis=False)
    frame.curve(ic, xs, ys, GREY, 1.3)
    for at in (0.5, 1.5, 2.5, 3.5):
        value = float(np.interp(at, xs, ys))
        ic.line(float(frame.X(at)), float(frame.Y(0)), float(frame.X(at)), float(frame.Y(value)), BLUE, 1.0, "2 2")
        ic.dot(*frame.pt(at, value), 2.7, BLUE)
    for x, y in zip(xs, ys):
        ic.dot(*frame.pt(x, y), 2.5, GREY, "#ffffff", 1.6)
    return ic


# --- XRD -----------------------------------------------------------------------------------------

def _pattern(x):
    peaks = ((0.2, 1.0, 0.016), (0.36, 0.55, 0.016), (0.6, 0.75, 0.018), (0.8, 0.35, 0.018))
    return sum(height * np.exp(-((x - centre) / width) ** 2) for centre, height, width in peaks)


@icon("14_xrd_baseline_remove")
def _xrd_baseline():
    ic = Icon()
    x = np.linspace(0, 1, 500)
    background = 0.42 + 0.5 * np.exp(-3.0 * x) + 0.12 * np.exp(-((x - 0.45) / 0.25) ** 2)
    frame = Frame((0, 1), (-0.04, 1.85))
    frame.axes(ic, y_axis=False)
    frame.curve(ic, x, background, GREY, 1.0, "2.5 2.5")
    frame.curve(ic, x, 0.85 * _pattern(x) + background, GREY, 1.4)
    frame.curve(ic, x, 0.85 * _pattern(x), BLUE, 2.0)
    return ic


@icon("15_xrd_noise_remove")
def _xrd_noise():
    ic = Icon()
    x = np.linspace(0, 1, 170)
    wide = lambda v: (np.exp(-((v - 0.3) / 0.05) ** 2) + 0.6 * np.exp(-((v - 0.68) / 0.06) ** 2)) + 0.12
    noise = np.random.default_rng(7).normal(0, 0.085, x.size)
    frame = Frame((0, 1), (-0.12, 1.3))
    frame.curve(ic, x, wide(x) + noise, GREY, 1.0)
    fine = np.linspace(0, 1, 400)
    frame.curve(ic, fine, wide(fine), BLUE, 2.4)
    return ic


@icon("16_xrd_peak_fit")
def _xrd_peak_fit():
    ic = Icon()
    model = lambda v: (np.exp(-((v - 0.32) / 0.07) ** 2) + 0.62 * np.exp(-((v - 0.68) / 0.08) ** 2)) + 0.06
    x = np.linspace(0.02, 0.98, 27)
    noise = np.random.default_rng(3).normal(0, 0.045, x.size)
    frame = Frame((0, 1), (-0.08, 1.2))
    frame.axes(ic, y_axis=False)
    fine = np.linspace(0, 1, 400)
    for centre, height, width in ((0.32, 1.0, 0.07), (0.68, 0.62, 0.08)):
        frame.area(ic, fine, height * np.exp(-((fine - centre) / width) ** 2) + 0.06, TINT, base=0.0)
    frame.curve(ic, fine, model(fine), BLUE, 2.2)
    for a, b in zip(x, model(x) + noise):
        ic.dot(*frame.pt(a, b), 1.5, "#64748b", "#ffffff", 1.1)
    return ic


@icon("17_xrd_lattice_parameter")
def _xrd_lattice():
    ic = Icon()
    x0, y0, size, dx, dy = 27.0, 19.0, 28.0, 15.0, -9.0
    front = [(x0, y0), (x0 + size, y0), (x0 + size, y0 + size), (x0, y0 + size)]
    back = [(x + dx, y + dy) for x, y in front]
    ic.line(*back[3], *back[0], "#cbd5e1", 1.1, "2.5 2")
    ic.line(*back[3], *back[2], "#cbd5e1", 1.1, "2.5 2")
    ic.line(*front[3], *back[3], "#cbd5e1", 1.1, "2.5 2")
    ic.poly([back[0], back[1], back[2]], GREY, 1.5)
    for i in (0, 1, 2):
        ic.line(*front[i], *back[i], GREY, 1.5)
    ic.poly(front, GREY, 1.5, close=True)
    ic.line(*front[3], *front[2], BLUE, 3.0)
    for x, y in front + back[:3]:
        ic.dot(x, y, 2.3, GREY)
    for x, y in (front[3], front[2]):
        ic.dot(x, y, 2.6, BLUE)
    ic.text(x0 + size / 2, 59, "a", 12, BLUE, "middle", italic=True)
    return ic


# --- Your own saved calculations -------------------------------------------------------------------

@icon("_custom")
def _custom():
    ic = Icon()
    ic.rect(30, 17, 36, 30, BLUE, "#f4f8fe", 1.6, rx=5)
    ic.text(48, 37.5, "ƒ(x)", 14, BLUE, "middle", italic=True)
    ic.arrow(12, 32, 28, 32, GREY)
    ic.arrow(68, 32, 84, 32, BLUE)
    return ic


def build(folder: Path = HERE) -> list[str]:
    """Write every picture into ``folder``; returns the names written."""
    written = []
    for name, function in sorted(ICONS.items()):
        (folder / f"{name}.svg").write_text(function().svg(), encoding="utf-8")
        written.append(name)
    return written


if __name__ == "__main__":
    names = build()
    print(f"{len(names)} icons written to {HERE}")
