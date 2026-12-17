"""Right-click menu in plain words, and Undo, for the plot window.

Right-click any part of a plot (a line, its points, the title, an axis, the legend, the empty
plot area) and a short menu offers what a person would want to do to *that* part, in everyday
words: *Change colour*, *Thickness*, *Line style*, *Bigger text*, *Hide*, *Add a note here*.
Nothing has to be learned first; the Property Inspector stays one click away under
*More options*.

Every change goes through :class:`EditHistory`, so **Edit > Undo** (Ctrl+Z) and **Redo**
(Ctrl+Shift+Z) take it back or bring it again. The Property Inspector's edits use the same
history.
"""

from __future__ import annotations

import matplotlib.colors as mcolors
from PyQt6.QtCore import Qt

from . import extras
from PyQt6.QtGui import QColor, QIcon, QPixmap
from PyQt6.QtWidgets import QColorDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QMenu, QToolButton

#: Colours offered first, with plain names. "Other colour…" opens the full colour chooser.
COLOURS = [
    ("Blue", "#1f77b4"),
    ("Orange", "#ff7f0e"),
    ("Green", "#2ca02c"),
    ("Red", "#d62728"),
    ("Purple", "#9467bd"),
    ("Brown", "#8c564b"),
    ("Pink", "#e377c2"),
    ("Grey", "#7f7f7f"),
    ("Black", "#000000"),
    ("White", "#ffffff"),
]
THICKNESS = [("Hairline", 0.5), ("Thin", 1.0), ("Normal", 1.5), ("Thick", 2.5), ("Very thick", 4.0)]
LINE_STYLES = [("Solid", "-"), ("Dashed", "--"), ("Dotted", ":"), ("Dash and dot", "-."), ("No line", "None")]
MARKERS = [
    ("No marker", "None"),
    ("Circle", "o"),
    ("Square", "s"),
    ("Triangle", "^"),
    ("Diamond", "D"),
    ("Plus", "+"),
    ("Cross", "x"),
    ("Star", "*"),
]
MARKER_SIZES = [("Small", 4.0), ("Medium", 6.0), ("Large", 9.0), ("Very large", 13.0)]
POINT_SIZES = [("Small", 12.0), ("Medium", 30.0), ("Large", 70.0), ("Very large", 140.0)]
TEXT_SIZES = [("Small", 9.0), ("Normal", 11.0), ("Large", 14.0), ("Huge", 18.0)]
LEGEND_PLACES = [
    ("Top right", "upper right"),
    ("Top left", "upper left"),
    ("Bottom right", "lower right"),
    ("Bottom left", "lower left"),
    ("Top middle", "upper center"),
    ("Bottom middle", "lower center"),
    ("Left side", "center left"),
    ("Right side", "center right"),
    ("Where it fits best", "best"),
]


class EditHistory:
    """Undo and redo for edits made in one plot.

    Each entry is a label with a ``redo`` and an ``undo`` function. ``after`` (if given) is
    called with the label after every do, undo or redo, so the window can redraw.
    """

    def __init__(self, after=None, limit: int = 200):
        self._undo: list[tuple[str, object, object]] = []
        self._redo: list[tuple[str, object, object]] = []
        self.after = after
        self.limit = limit

    def do(self, label: str, redo, undo) -> None:
        """Run ``redo`` now and remember how to undo it."""
        redo()
        self._undo.append((label, redo, undo))
        del self._undo[: -self.limit]
        self._redo.clear()
        self._finished(label)

    def record(self, label: str, redo, undo) -> None:
        """Remember an edit that was already applied (for example by the Property Inspector)."""
        self._undo.append((label, redo, undo))
        del self._undo[: -self.limit]
        self._redo.clear()

    def undo(self) -> str | None:
        if not self._undo:
            return None
        label, redo, undo = self._undo.pop()
        undo()
        self._redo.append((label, redo, undo))
        self._finished(label)
        return label

    def redo(self) -> str | None:
        if not self._redo:
            return None
        label, redo, undo = self._redo.pop()
        redo()
        self._undo.append((label, redo, undo))
        self._finished(label)
        return label

    def done_labels(self) -> list[str]:
        """The edits now applied, oldest first."""
        return [entry[0] for entry in self._undo]

    def go_back_to(self, count: int) -> None:
        """Undo (or redo) until exactly ``count`` edits are applied; 0 is the plot as it was opened."""
        count = max(0, min(count, len(self._undo) + len(self._redo)))
        while len(self._undo) > count:
            self.undo()
        while len(self._undo) < count and self._redo:
            self.redo()

    @property
    def undo_label(self) -> str | None:
        return self._undo[-1][0] if self._undo else None

    @property
    def redo_label(self) -> str | None:
        return self._redo[-1][0] if self._redo else None

    def _finished(self, label: str) -> None:
        if self.after is not None:
            self.after(label)


# --- plain names ------------------------------------------------------------------------------


def plain_name(artist) -> str:
    """What a layman would call this part of the plot."""
    cls = artist.__class__.__name__
    figure = getattr(artist, "figure", None)
    if cls == "Line2D":
        label = artist.get_label()
        return f"Line “{label}”" if label and not label.startswith("_") else "This line"
    if cls == "PathCollection":
        return "These points"
    if cls == "Legend":
        return "Legend"
    if cls in ("XAxis", "YAxis"):
        return "Horizontal axis" if cls == "XAxis" else "Vertical axis"
    if cls == "Spine":
        return "Border line"
    if cls == "Figure":
        return "Whole picture"
    if cls == "Rectangle":
        return "Plot area" if any(artist is ax.patch for ax in getattr(figure, "axes", [])) else "Background"
    if cls == "Axes":
        return "Plot area"
    if cls in ("Text", "Annotation"):
        for ax in getattr(figure, "axes", []):
            if artist is ax.title:
                return "Title"
            if artist is ax.xaxis.label:
                return "Horizontal axis name"
            if artist is ax.yaxis.label:
                return "Vertical axis name"
        if artist is getattr(figure, "_suptitle", None):
            return "Heading"
        return "This text" if not getattr(artist, "_easy_note", False) else "This note"
    return cls


def _swatch(colour: str) -> QIcon:
    pixmap = QPixmap(14, 14)
    pixmap.fill(QColor(colour))
    return QIcon(pixmap)


def _hex(value) -> str:
    try:
        return mcolors.to_hex(value, keep_alpha=False)
    except (ValueError, TypeError):
        return "#000000"


# --- the menu ---------------------------------------------------------------------------------


def _plain_value(value, setter):
    """``value`` as something a sequence file can hold: hex text, numbers, text or a list."""
    if setter in ("set_color", "set_facecolor", "set_edgecolor"):
        try:
            return mcolors.to_hex(value)
        except (ValueError, TypeError):
            return str(value)
    if hasattr(value, "tolist"):
        value = value.tolist()
    return value


class _Builder:
    """Builds the menu of one part. Kept in a class so each action can reach the manager."""

    def __init__(self, manager, artist, event, parent):
        self.manager = manager
        self.artist = artist
        self.event = event
        self.history = manager.history
        self.menu = QMenu(parent)
        self.menu.setToolTipsVisible(True)

    # helpers -------------------------------------------------------------------------------

    def act(self, menu, text, callback, *, checked=None, tip=None, icon=None, enabled=True):
        action = menu.addAction(text)
        if icon is not None:
            action.setIcon(icon)
        if checked is not None:
            action.setCheckable(True)
            action.setChecked(bool(checked))
        if tip:
            action.setToolTip(tip)
        action.setEnabled(enabled)
        action.triggered.connect(lambda _checked=False: callback())
        return action

    def change(self, label, obj, getter, setter, value, after=None):
        """Set ``obj.<setter>(value)`` as one undoable step."""
        old = getattr(obj, getter)()
        record = self._recorder(obj, setter)

        def redo():
            getattr(obj, setter)(value)
            record(value)

        def undo():
            getattr(obj, setter)(old)
            record(old)

        self.history.do(label, redo, undo)
        if after is not None:
            after()

    def _recorder(self, obj, setter):
        """A function that stores this change in the protocol (does nothing when it cannot)."""
        from physplot.core.edits import ALLOWED_SETTERS, target_key

        hook = getattr(self.manager, "record_edit", None)
        key = target_key(self.manager.figure, obj) if hook and setter in ALLOWED_SETTERS else None
        if key is None:
            return lambda value: None

        def record(value):
            hook(f"{key}|{setter}", _plain_value(value, setter))

        return record

    def colour_menu(self, title, obj, getter, setter, label):
        sub = self.menu.addMenu(title)
        for name, colour in COLOURS:
            self.act(sub, name, lambda c=colour, n=name: self.change(f"{label}: {n}", obj, getter, setter, c),
                     icon=_swatch(colour))
        sub.addSeparator()
        self.act(sub, "Other colour…", lambda: self.pick_colour(obj, getter, setter, label))
        return sub

    def pick_colour(self, obj, getter, setter, label):
        start = QColor(_hex(getattr(obj, getter)()))
        chosen = QColorDialog.getColor(start, self.menu.parent(), "Choose a colour")
        if chosen.isValid():
            self.change(label, obj, getter, setter, chosen.name())

    def choice_menu(self, title, options, obj, getter, setter, label, current=None):
        sub = self.menu.addMenu(title)
        for name, value in options:
            self.act(sub, name, lambda v=value, n=name: self.change(f"{label}: {n}", obj, getter, setter, v),
                     checked=(current is not None and current == value))
        return sub

    def hide(self, obj, noun):
        """Hide ``obj`` (undoable); the area menu can bring hidden parts back."""

        def redo():
            obj.set_visible(False)
            if obj not in self.manager.hidden_parts:
                self.manager.hidden_parts.append(obj)

        def undo():
            obj.set_visible(True)
            if obj in self.manager.hidden_parts:
                self.manager.hidden_parts.remove(obj)

        self.history.do(f"Hide {noun}", redo, undo)

    def ask_text(self, title, prompt, text=""):
        value, ok = QInputDialog.getText(self.menu.parent(), title, prompt, text=text)
        return value if ok else None

    # menus by kind -----------------------------------------------------------------------------

    def line_menu(self, line):
        self.colour_menu("Change colour", line, "get_color", "set_color", "Line colour")
        self.choice_menu("Thickness", THICKNESS, line, "get_linewidth", "set_linewidth", "Line thickness")
        self.choice_menu("Line style", LINE_STYLES, line, "get_linestyle", "set_linestyle", "Line style",
                         current=line.get_linestyle())
        self.choice_menu("Marker shape", MARKERS, line, "get_marker", "set_marker", "Marker shape",
                         current=line.get_marker())
        self.choice_menu("Marker size", MARKER_SIZES, line, "get_markersize", "set_markersize", "Marker size")
        self.act(self.menu, "Rename in the legend…", lambda: self.rename_line(line))
        self.menu.addSeparator()
        self.analysis_menu(line)
        self.menu.addSeparator()
        self.act(self.menu, "Hide this line", lambda: self.hide(line, "line"))

    def say(self, sentence):
        """Show a plain sentence in the line above the plot."""
        self.manager.selectionMessage.emit(f"Result: {sentence}")

    def analysis_menu(self, line):
        fit = self.menu.addMenu("Draw the best-fit curve")
        for kind in extras.FITS:
            self.act(fit, kind, lambda k=kind: self.say(extras.fit_curve(self.history, line, k)))
        self.act(self.menu, "Find the peaks", lambda: self.say(extras.find_peaks_on(self.history, line)))
        self.act(self.menu, "Show the average", lambda: self.say(extras.average_line(self.history, line)))
        x, y = getattr(self.event, "xdata", None), getattr(self.event, "ydata", None)
        if x is not None and y is not None and line.axes is not None:
            self.act(self.menu, "Mark the point nearest here",
                     lambda: self.mark_here(line, x, y))

    def mark_here(self, line, x, y):
        point = extras.nearest_point(line, x, y, line.axes)
        if point is not None:
            self.say(extras.mark_point(self.history, line.axes, point))

    def rename_line(self, line):
        old = line.get_label()
        new = self.ask_text("Rename", "Name shown in the legend:", "" if old.startswith("_") else old)
        if not new:
            return
        ax = line.axes

        def sync(source, target):
            legend = ax.get_legend() if ax is not None else None
            if legend is not None:
                for text in legend.get_texts():
                    if text.get_text() == source:
                        text.set_text(target)

        def redo():
            line.set_label(new)
            sync(old, new)

        def undo():
            line.set_label(old)
            sync(new, old)

        self.history.do("Rename line", redo, undo)

    def points_menu(self, points):
        self.colour_menu("Change colour", points, "get_facecolor", "set_color", "Point colour")
        sub = self.menu.addMenu("Point size")
        for name, size in POINT_SIZES:
            self.act(sub, name, lambda s=size, n=name: self.change(
                f"Point size: {n}", points, "get_sizes", "set_sizes", [s]))
        self.menu.addSeparator()
        self.act(self.menu, "Hide these points", lambda: self.hide(points, "points"))

    def text_menu(self, text):
        self.act(self.menu, "Edit text…", lambda: self.edit_text(text))
        sub = self.menu.addMenu("Text size")
        self.act(sub, "Bigger", lambda: self.change("Bigger text", text, "get_fontsize", "set_fontsize",
                                                    text.get_fontsize() + 2))
        self.act(sub, "Smaller", lambda: self.change("Smaller text", text, "get_fontsize", "set_fontsize",
                                                     max(4.0, text.get_fontsize() - 2)))
        sub.addSeparator()
        for name, size in TEXT_SIZES:
            self.act(sub, name, lambda s=size, n=name: self.change(f"Text size: {n}", text, "get_fontsize",
                                                                    "set_fontsize", s))
        self.act(self.menu, "Bold", lambda: self.change(
            "Bold text", text, "get_fontweight", "set_fontweight",
            "normal" if str(text.get_fontweight()) in ("bold", "700") else "bold"),
            checked=str(text.get_fontweight()) in ("bold", "700"))
        self.colour_menu("Text colour", text, "get_color", "set_color", "Text colour")
        self.menu.addSeparator()
        if getattr(text, "_easy_note", False):
            self.act(self.menu, "Delete this note", lambda: self.delete_note(text))
        else:
            self.act(self.menu, "Hide this text", lambda: self.hide(text, "text"))

    def edit_text(self, text):
        editor = getattr(self.manager.canvas, "inline_text_editor", None)
        x = getattr(self.event, "x", None)
        y = getattr(self.event, "y", None)
        if editor is not None:
            editor.edit(text, x, y)
            return
        new = self.ask_text("Edit text", "Text:", text.get_text())
        if new is not None:
            self.change("Edit text", text, "get_text", "set_text", new)

    def delete_note(self, note):
        ax = note.axes

        def redo():
            note.set_visible(False)

        def undo():
            note.set_visible(True)

        self.history.do("Delete note", redo, undo)
        del ax

    def legend_menu(self, legend):
        sub = self.menu.addMenu("Move the legend")
        for name, loc in LEGEND_PLACES:
            self.act(sub, name, lambda loc=loc, n=name: self.move_legend(legend, loc, n))
        sub = self.menu.addMenu("Text size")
        for name, size in TEXT_SIZES:
            self.act(sub, name, lambda s=size, n=name: self.legend_size(legend, s, n))
        self.act(self.menu, "Box around legend", lambda: self.change(
            "Legend box", legend, "get_frame_on", "set_frame_on", not legend.get_frame_on()),
            checked=legend.get_frame_on())
        self.menu.addSeparator()
        self.act(self.menu, "Hide the legend", lambda: self.hide(legend, "legend"))

    def move_legend(self, legend, loc, name):
        old = legend._loc

        def redo():
            legend.set_loc(loc)

        def undo():
            legend.set_loc(old)

        self.history.do(f"Legend: {name}", redo, undo)

    def legend_size(self, legend, size, name):
        olds = [t.get_fontsize() for t in legend.get_texts()]

        def redo():
            for t in legend.get_texts():
                t.set_fontsize(size)

        def undo():
            for t, old in zip(legend.get_texts(), olds):
                t.set_fontsize(old)

        self.history.do(f"Legend text: {name}", redo, undo)

    def axis_menu(self, axis):
        ax = axis.axes
        which = "x" if axis.__class__.__name__ == "XAxis" else "y"
        label = axis.label
        self.act(self.menu, "Name this axis…", lambda: self.edit_text(label))
        self.act(self.menu, "Set the range…", lambda: self.set_range(ax, which))
        self.act(self.menu, "Automatic range", lambda: self.auto_range(ax, which))
        self.act(self.menu, "Reverse direction", lambda: self.reverse(ax, which),
                 tip="Flip the axis so large values are on the other end.")
        scale = (ax.get_xscale() if which == "x" else ax.get_yscale())
        sub = self.menu.addMenu("Spacing of numbers")
        self.act(sub, "Even steps (normal)", lambda: self.set_scale(ax, which, "linear"), checked=scale == "linear")
        self.act(sub, "Logarithmic (powers of ten)", lambda: self.set_scale(ax, which, "log"),
                 checked=scale == "log", tip="Only for values above zero.")
        gridlines = axis.get_gridlines()
        grid_on = bool(gridlines and gridlines[0].get_visible())
        self.act(self.menu, "Grid lines", lambda: self.set_grid(ax, which, not grid_on), checked=grid_on)

    def limits(self, ax, which):
        return ax.get_xlim() if which == "x" else ax.get_ylim()

    def set_limits(self, ax, which, lim):
        (ax.set_xlim if which == "x" else ax.set_ylim)(lim)

    def set_range(self, ax, which):
        low, high = self.limits(ax, which)
        reply = self.ask_text("Set the range", "Show from … to … (for example 0, 10):", f"{low:g}, {high:g}")
        if reply is None:
            return
        parts = reply.replace(" to ", ",").replace(";", ",").split(",") if "," in reply or ";" in reply or " to " in reply \
            else reply.split()
        try:
            new_low, new_high = (float(p) for p in parts)
        except ValueError:
            self.manager.editError.emit("Range not changed: type two numbers, for example 0, 10")
            return
        if new_low == new_high:
            self.manager.editError.emit("Range not changed: the two numbers must differ")
            return
        old = (low, high)
        self.history.do("Set the range", lambda: self.set_limits(ax, which, (new_low, new_high)),
                        lambda: self.set_limits(ax, which, old))

    def auto_range(self, ax, which):
        old = self.limits(ax, which)

        def redo():
            ax.relim()
            ax.autoscale(axis=which)

        self.history.do("Automatic range", redo, lambda: self.set_limits(ax, which, old))

    def reverse(self, ax, which):
        flip = ax.invert_xaxis if which == "x" else ax.invert_yaxis
        self.history.do("Reverse direction", flip, flip)

    def set_scale(self, ax, which, scale):
        setter = ax.set_xscale if which == "x" else ax.set_yscale
        old = ax.get_xscale() if which == "x" else ax.get_yscale()
        old_limits = self.limits(ax, which)

        def undo():
            setter(old)
            self.set_limits(ax, which, old_limits)

        self.history.do(f"Spacing: {scale}", lambda: setter(scale), undo)

    def set_grid(self, ax, which, on):
        self.history.do("Grid lines", lambda: ax.grid(on, axis=which), lambda: ax.grid(not on, axis=which))

    def spine_menu(self, spine):
        self.colour_menu("Change colour", spine, "get_edgecolor", "set_edgecolor", "Border colour")
        self.choice_menu("Thickness", THICKNESS, spine, "get_linewidth", "set_linewidth", "Border thickness")
        self.menu.addSeparator()
        self.act(self.menu, "Hide this border line", lambda: self.hide(spine, "border line"))

    def area_menu(self, ax):
        figure = self.manager.figure
        if ax is not None:
            title = ax.title
            if not (title.get_visible() and title.get_text().strip()):
                self.act(self.menu, "Add a title…", lambda: self.edit_text(title))
            self.act(self.menu, "Add a note here…", lambda: self.add_note(ax))
            self.act(self.menu, "Add an arrow and note…", lambda: self.add_arrow(ax))
            self.act(self.menu, "Shade a range of x…", lambda: self.shade(ax))
            looks = self.menu.addMenu("Look of the whole plot")
            for name in extras.LOOKS:
                self.act(looks, name, lambda n=name: self.say(extras.look_step(self.history, figure, n)))
            legend = ax.get_legend()
            if legend is not None and not legend.get_visible():
                self.act(self.menu, "Show the legend", lambda: self.show_part(legend, "legend"))
            elif legend is None and any(
                    (not label.startswith("_")) for label in ax.get_legend_handles_labels()[1]):
                self.act(self.menu, "Add a legend", lambda: self.add_legend(ax))
            grid_on = any(line.get_visible() for line in ax.xaxis.get_gridlines() + ax.yaxis.get_gridlines())
            self.act(self.menu, "Grid lines", lambda: self.both_grids(ax, not grid_on), checked=grid_on)
            self.colour_menu("Plot area colour", ax, "get_facecolor", "set_facecolor", "Plot area colour")
        self.colour_menu("Picture background colour", figure, "get_facecolor", "set_facecolor",
                         "Background colour")
        if self.manager.hidden_parts:
            self.menu.addSeparator()
            self.act(self.menu, f"Show everything I hid ({len(self.manager.hidden_parts)})", self.show_all)

    def both_grids(self, ax, on):
        def state(value):
            ax.grid(value)

        self.history.do("Grid lines", lambda: state(on), lambda: state(not on))

    def add_legend(self, ax):
        holder = {}

        def redo():
            holder["legend"] = ax.legend()

        def undo():
            legend = holder.get("legend")
            if legend is not None:
                legend.set_visible(False)

        self.history.do("Add a legend", redo, undo)

    def show_part(self, part, noun):
        def redo():
            part.set_visible(True)
            if part in self.manager.hidden_parts:
                self.manager.hidden_parts.remove(part)

        def undo():
            part.set_visible(False)
            if part not in self.manager.hidden_parts:
                self.manager.hidden_parts.append(part)

        self.history.do(f"Show {noun}", redo, undo)

    def show_all(self):
        parts = list(self.manager.hidden_parts)

        def redo():
            for part in parts:
                part.set_visible(True)
            self.manager.hidden_parts.clear()

        def undo():
            for part in parts:
                part.set_visible(False)
            self.manager.hidden_parts[:] = parts

        self.history.do("Show hidden parts", redo, undo)

    def add_arrow(self, ax):
        text = self.ask_text("Add an arrow and note", "Text of the note:")
        if not text:
            return
        x, y = getattr(self.event, "xdata", None), getattr(self.event, "ydata", None)
        if x is None or y is None:
            xlim, ylim = ax.get_xlim(), ax.get_ylim()
            x, y = sum(xlim) / 2, sum(ylim) / 2
        self.say(extras.add_arrow_note(self.history, ax, text, (x, y)))

    def shade(self, ax):
        answer = self.ask_text("Shade a range", "Shade from x = … to x = … (for example 2, 5):")
        if not answer:
            return
        try:
            lo, hi = [float(part) for part in answer.replace(" to ", ",").replace(";", ",").split(",")]
        except ValueError:
            self.say("Please type two numbers, like 2, 5.")
            return
        self.say(extras.shade_range(self.history, ax, lo, hi))

    def add_note(self, ax):
        note_text = self.ask_text("Add a note", "Text of the note:")
        if not note_text:
            return
        x = getattr(self.event, "xdata", None)
        y = getattr(self.event, "ydata", None)
        holder = {}
        if x is None or y is None:
            transform, x, y = ax.transAxes, 0.5, 0.5
        else:
            transform = ax.transData

        def redo():
            if "note" in holder:
                holder["note"].set_visible(True)
            else:
                note = ax.text(x, y, note_text, transform=transform, ha="center", va="center")
                note._easy_note = True
                holder["note"] = note

        def undo():
            holder["note"].set_visible(False)

        self.history.do("Add a note", redo, undo)

    def figure_menu(self):
        self.area_menu(self.manager.figure.axes[0] if self.manager.figure.axes else None)

    def build(self):
        history = self.history
        header = self.menu.addAction(plain_name(self.artist))
        header.setEnabled(False)
        self.menu.addSeparator()
        cls = self.artist.__class__.__name__
        axes = getattr(self.artist, "axes", None)
        if cls == "Line2D":
            self.line_menu(self.artist)
        elif cls == "PathCollection":
            self.points_menu(self.artist)
        elif cls in ("Text", "Annotation"):
            self.text_menu(self.artist)
        elif cls == "Legend":
            self.legend_menu(self.artist)
        elif cls in ("XAxis", "YAxis"):
            self.axis_menu(self.artist)
        elif cls == "Spine":
            self.spine_menu(self.artist)
        elif cls == "Rectangle":
            owner = next((ax for ax in self.manager.figure.axes if self.artist is ax.patch), None)
            self.area_menu(owner)
        elif cls == "Axes":
            self.area_menu(self.artist)
        elif cls == "Figure":
            self.figure_menu()
        else:
            self.area_menu(axes)
        self.menu.addSeparator()
        self.act(self.menu, f"Undo {history.undo_label}" if history.undo_label else "Undo", self.manager.undo,
                 enabled=history.undo_label is not None)
        self.act(self.menu, f"Redo {history.redo_label}" if history.redo_label else "Redo", self.manager.redo,
                 enabled=history.redo_label is not None)
        self.act(self.menu, "More options…", lambda: self.manager.select_artist(self.artist),
                 tip="Opens every setting of this part in the panel on the left.")
        return self.menu


def build_menu(manager, artist, event=None, parent=None) -> QMenu:
    """The plain-language right-click menu for ``artist`` in ``manager``'s plot."""
    return _Builder(manager, artist, event, parent or manager.canvas).build()


def exec_menu(manager, artist, event) -> None:
    """Show the menu for ``artist`` at the mouse position of the matplotlib ``event``."""
    menu = build_menu(manager, artist, event)
    gui_event = getattr(event, "guiEvent", None)
    try:
        position = gui_event.globalPosition().toPoint()
    except Exception:
        from PyQt6.QtGui import QCursor

        position = QCursor.pos()
    menu.exec(position)
    menu.deleteLater()


class FloatingBar(QFrame):
    """A small bar of big, labelled buttons that floats beside the part you just clicked.

    It offers the same choices as the right-click menu (it is built from that menu), so a
    beginner never has to discover the right mouse button: click a part, then press what
    you want. Choices with options (colour, thickness...) open a list under their button.
    """

    def __init__(self, manager):
        super().__init__(manager.canvas)
        self.manager = manager
        self.artist = None
        self._menu = None
        self.setObjectName("floatingBar")
        self.setStyleSheet(
            "#floatingBar{background:#ffffff;border:1px solid #9aa5b1;border-radius:8px;}"
            "#floatingBar QLabel{font-weight:600;color:#1f2933;padding:0 6px;}"
            "#floatingBar QToolButton{padding:4px 9px;border:1px solid transparent;border-radius:5px;"
            "color:#1f2933;background:transparent;}"
            "#floatingBar QToolButton:hover{background:#e6f0fb;border-color:#a9c7ea;}"
            "#floatingBar QToolButton::menu-indicator{subcontrol-position:right center;}"
        )
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(6, 4, 6, 4)
        self._layout.setSpacing(2)
        self.hide()

    def show_for(self, artist, event=None) -> None:
        self.artist = artist
        self._anchor = (getattr(event, "x", None), getattr(event, "y", None))
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the buttons for the current part (labels such as Undo change after each edit)."""
        if self.artist is None:
            return
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        if self._menu is not None:
            self._menu.deleteLater()
        self._menu = build_menu(self.manager, self.artist, None, self.manager.canvas)
        title = QLabel(plain_name(self.artist))
        self._layout.addWidget(title)
        title.show()
        skip = ("Undo", "Redo", "More options")
        choices = [
            a for a in self._menu.actions()
            if not a.isSeparator() and not a.text().startswith(skip) and a.text() != plain_name(self.artist)
            and (a.isEnabled() or a.menu() is not None)
        ]
        shown, rest = choices[:3], choices[3:]

        def add_button(text, action=None, menu=None):
            button = QToolButton(self)
            button.setText(text.rstrip("…"))
            if action is not None:
                button.setToolTip(action.toolTip())
            if menu is not None:
                button.setMenu(menu)
                button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            elif action is not None:
                button.setDefaultAction(action)
                button.setText(text.rstrip("…"))
            self._layout.addWidget(button)
            button.show()  # widgets added to a bar that is already showing start hidden
            return button

        for action in shown:
            add_button(action.text(), action, action.menu())
        more = QMenu(self)
        for action in rest:
            more.addAction(action)
        if rest:
            more.addSeparator()
        undo = more.addAction(f"Undo {self.manager.history.undo_label}" if self.manager.history.undo_label else "Undo")
        undo.setEnabled(self.manager.history.undo_label is not None)
        undo.triggered.connect(lambda _c=False: self.manager.undo())
        more.addAction("All settings…").triggered.connect(lambda _c=False: self.manager.select_artist(self.artist))
        add_button("More ▾", None, more)
        close = QToolButton(self)
        close.setText("✕")
        close.setToolTip("Close this bar")
        close.clicked.connect(self.hide)
        self._layout.addWidget(close)
        close.show()
        self.adjustSize()
        self._place()
        self.show()
        self.raise_()

    def _place(self) -> None:
        canvas = self.manager.canvas
        x, y = self._anchor
        if x is None:
            x, y = canvas.width() / 2, canvas.height() / 2
        else:
            ratio = canvas.devicePixelRatio() or 1.0  # matplotlib events are in device pixels
            x, y = x / ratio, canvas.height() - y / ratio  # and count from the bottom
        left = int(min(max(4, x - self.width() / 2), max(4, canvas.width() - self.width() - 4)))
        top = int(y - self.height() - 18)
        if top < 4:
            top = int(y + 18)
        self.move(left, int(min(max(4, top), max(4, canvas.height() - self.height() - 4))))


__all__ = ["EditHistory", "FloatingBar", "build_menu", "exec_menu", "plain_name", "Qt"]
