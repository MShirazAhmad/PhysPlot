import os
import pickle

import matplotlib
import json

from PyQt6.QtWidgets import (
    QWidget,
    QMessageBox,
)
from PyQt6.QtCore import pyqtSignal as Signal

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import numpy as np

from physplot_gui.figure_editor import CURRENT_DIR
from physplot_gui.figure_editor.property_inspector import PropertyInspector
from physplot_gui.figure_editor.figure_explorer import FigureExplorer, friendly_name, is_hidden_part
from physplot_gui.figure_editor.easy_menu import EditHistory, FloatingBar, exec_menu


class FigureManager(QWidget):
    updateLabel = Signal(str)
    selectionMessage = Signal(str)  # PhysPlot: what a click on the figure selected
    editError = Signal(str)  # PhysPlot: an edit that Matplotlib refused (shown in the status bar)
    """
    A class that manages the creation, loading, and modification of figures.

    Attributes:
        pi (PropertyInspector): An instance of the PropertyInspector class.
        fe (FigureExplorer): An instance of the FigureExplorer class.
        figure (Figure): The matplotlib Figure object.
        canvas (FigureCanvas): The canvas for displaying the figure.
        unsaved_changes (bool): A flag indicating whether there are unsaved changes.
        file_name (str): The name of the file associated with the figure.
        structure (dict): The JSON figure property structure.

    Signals:
        itemSelected: A signal emitted when an item is selected in the FigureExplorer.
        propertyChanged: A signal emitted when a property is changed in the PropertyInspector.
    """

    def __init__(self, preferences, figure=None) -> None:
        """
        Initializes a new instance of the FigureManager class.
        """
        super().__init__()
        self.preferences = preferences

        self.pi = PropertyInspector()
        self.fe = FigureExplorer()

        # Setup the figure and canvas
        self.unsaved_changes = False
        self.file_name = None
        if figure is not None:
            # PhysPlot: edit the given figure itself (it is shared with PhysPlot's plot
            # window), not a copy of its attributes in a new Figure.
            self.figure = figure
            self.canvas = FigureCanvas(self.figure)
        else:
            self.figure = Figure()
            self.canvas = FigureCanvas(self.figure)
            self.new_figure()
            self.figure.__dict__.update(create_default_figure().__dict__)
        self.canvas.draw()
        self.fe.build_tree(self.figure)

        # PhysPlot: click a part of the figure to edit its properties; clicking the same
        # spot again cycles through the parts that overlap there.
        self._last_click = None  # ((x, y), parts under the mouse, index shown)
        # PhysPlot: Undo/Redo of every edit, and the parts a person hid with the right-click menu.
        self.history = EditHistory(after=self._edit_finished)
        self.floating_bar = FloatingBar(self)
        # PhysPlot: what the plot looked like when it opened, to tell which edits the person made.
        from physplot.core.edits import snapshot

        try:
            self._edit_baseline = snapshot(self.figure)
        except Exception:  # a plot type the snapshot does not know must still open
            self._edit_baseline = {}
        self.stored_edits: dict = {}
        #: Set by PhysPlot: called with the full ``edits`` dict after every change to the plot.
        self.record_edits = None
        self.hidden_parts: list = []
        self.canvas.mpl_connect("button_press_event", self.on_canvas_press)
        # PhysPlot: a legend can be dragged to where it fits better.
        self.canvas.mpl_connect("draw_event", self._make_legends_draggable)

        # Connect signals to slots
        self.fe.itemSelected.connect(self.on_item_selected)
        self.fe.refreshTree.connect(lambda: self.load_figure(self.file_name))
        self.pi.propertyChanged.connect(self.on_property_changed)
        self.selected_obj = None

        # Load the JSON figure property structure as a dict
        self.load_json_structure()

    def load_json_structure(self) -> None:
        """
        Loads the JSON figure property structure from a file.
        """
        json_file = os.path.join(CURRENT_DIR, "structure.json")
        with open(json_file) as f:
            self.structure = json.load(f)
        if self.preferences.get("debug"):
            print(f"Loaded structure: {json_file}")

    def load_figure(self, file_name) -> None:
        """
        Loads a figure from a file.

        Args:
            file_name (str): The name of the file to load the figure from.
        """
        if file_name is None:
            return
        self.new_figure()
        with open(file_name, "rb") as f:
            data = pickle.load(f)
        # PhysPlot: files saved here record the Matplotlib version; a figure pickled by
        # another version may not load or draw correctly, so say which one made it.
        if isinstance(data, dict) and "figure" in data:
            saved_with = data.get("matplotlib")
            data = data["figure"]
            if saved_with and saved_with != matplotlib.__version__:
                self.editError.emit(
                    f"Saved with Matplotlib {saved_with}; PhysPlot uses {matplotlib.__version__}. "
                    "Check the figure, or redraw it in PhysPlot."
                )
        self.figure.__dict__.update(data.__dict__)
        self.canvas.draw()
        self.unsaved_changes = False
        self.updateLabel.emit(
            file_name.split("/")[-1] if self.file_name is not None else "New Figure"
        )
        self.fe.build_tree(self.figure)
        self.pi.clear_properties()
        self.file_name = file_name
        if self.preferences.get("debug"):
            print(f"Loaded figure from {file_name}")

    def save_figure(self, file_name) -> None:
        """
        Saves the figure to a file.

        Args:
            file_name (str): The name of the file to save the figure to.
        """
        with open(file_name, "wb") as f:
            pickle.dump({"matplotlib": matplotlib.__version__, "figure": self.figure}, f)
        self.unsaved_changes = False
        self.updateLabel.emit(file_name.split("/")[-1])
        if self.preferences.get("debug"):
            print(f"Saved figure to {file_name}")

    def new_figure(self) -> None:
        """
        Creates a new empty figure.
        """
        self.figure.clear()
        self.file_name = None
        self.unsaved_changes = False
        self.updateLabel.emit("New Figure")
        self.canvas.draw()
        self.fe.build_tree(self.figure)
        if self.preferences.get("debug"):
            print("Created new figure")

    def artists_at(self, event) -> list:
        """PhysPlot: return the editable figure parts under a mouse event, most specific first.

        Every visible artist in the figure tree whose class the Property Inspector knows
        (``structure.json``) and whose ``contains(event)`` is true is returned, deepest in the
        tree first (a tick label before its axis, a line before its axes), then by z-order.
        The figure itself is always last.
        """
        hits = []

        def walk(artist, depth):
            for child in artist.get_children():
                if child is artist:
                    continue
                if child.get_visible() and child.__class__.__name__ in self.structure and not is_hidden_part(child):
                    try:
                        inside = child.contains(event)[0]
                    except Exception:
                        inside = False
                    if inside:
                        hits.append((depth, child.get_zorder(), child))
                walk(child, depth + 1)

        walk(self.figure, 1)
        hits.sort(key=lambda hit: (-hit[0], -hit[1]))
        found = []
        for _, _, artist in hits:
            if not any(artist is seen for seen in found):
                found.append(artist)
        if self.figure.__class__.__name__ in self.structure:
            found.append(self.figure)
        return found

    @staticmethod
    def describe_artist(artist) -> str:
        """PhysPlot: a readable name for a figure part, e.g. ``Title "Intensity vs Angle"``."""
        return friendly_name(artist)

    def on_canvas_press(self, event) -> None:
        """PhysPlot: on a click (left or right), open the properties of the part under the mouse.

        The most specific editable part under the mouse (for example the title rather than
        the axes behind it, or a fit line drawn over the data) is shown in the Property
        Inspector straight away. Clicking the same spot again (within 4 pixels, with the
        same parts under it) shows the next part there, wrapping round; ``selectionMessage``
        names it, for example ``Line2D - fit (1 of 3)``.
        """
        if event.button not in (1, 3):
            return
        if getattr(event, "dblclick", False):
            self.floating_bar.hide()
            return  # PhysPlot: a double-click edits text in place (InlineTextEditor)
        toolbar = getattr(self.canvas, "toolbar", None)
        if toolbar is not None and getattr(toolbar, "mode", ""):
            return  # PhysPlot: pan or zoom is on; the click belongs to it
        artists = self.artists_at(event)
        if not artists:
            self.floating_bar.hide()
            return
        if self.classic_mode():
            self.floating_bar.hide()
            event_button = 1  # the original manner: any click only selects the part
        else:
            event_button = event.button
        if event_button == 3:
            self.floating_bar.hide()
            # PhysPlot: right-click opens a menu in plain words for the part under the mouse.
            self.select_artist(artists[0])
            self.selectionMessage.emit(self.describe_artist(artists[0]))
            exec_menu(self, artists[0], event)
            return
        index = 0
        if self._last_click is not None:
            (x, y), previous, previous_index = self._last_click
            same_spot = abs(event.x - x) <= 4 and abs(event.y - y) <= 4
            same_parts = len(previous) == len(artists) and all(a is b for a, b in zip(previous, artists))
            if same_spot and same_parts:
                index = (previous_index + 1) % len(artists)
        self._last_click = ((event.x, event.y), artists, index)
        self.select_artist(artists[index])
        message = self.describe_artist(artists[index])
        if len(artists) > 1:
            message += f" ({index + 1} of {len(artists)}, click again for the next)"
        self.selectionMessage.emit(message)
        if not self.classic_mode():
            self.floating_bar.show_for(artists[index], event)

    @staticmethod
    def classic_mode() -> bool:
        """PhysPlot: True when *View > Classic plot window* is on (the original manner: click selects, no bar or menu)."""
        from PyQt6.QtCore import QSettings

        return str(QSettings("PhysLab", "PhysPlot").value("plot/classic", "false")).lower() == "true"

    def select_artist(self, obj) -> None:
        """PhysPlot: show ``obj`` in the Property Inspector and highlight it in the explorer."""
        if not self.fe.select_object(obj):
            self.fe.build_tree(self.figure, obj)
        self.on_item_selected(obj)

    def _make_legends_draggable(self, _event=None) -> None:
        """PhysPlot: let every legend be dragged with the left mouse button."""
        from .extras import make_notes_draggable

        make_notes_draggable(self.figure)
        for ax in self.figure.axes:
            legend = ax.get_legend()
            if legend is not None and not legend.get_draggable():
                try:
                    legend.set_draggable(True)
                except Exception:
                    pass

    def _edit_finished(self, label: str) -> None:
        """PhysPlot: after an edit, undo or redo: redraw, mark the figure changed, refresh the panels."""
        try:
            self.canvas.draw()
        except Exception as exc:  # leave the figure drawable: take the last edit back
            self.editError.emit(f"{label} could not be drawn: {' '.join(str(exc).split())[:160]}")
            return
        self.unsaved_changes = True
        self.updateLabel.emit(
            f"{self.file_name.split('/')[-1] if self.file_name is not None else 'New Figure'} *"
        )
        if self.selected_obj is not None:
            try:
                self.refresh_selection(self.selected_obj)
            except Exception:
                pass
        if self.floating_bar.isVisible():
            self.floating_bar.refresh()
        self.sync_edits()
        from .extras import autosave_figure

        autosave_figure(self.figure)  # so a crash never loses the edits

    def sync_edits(self) -> None:
        """PhysPlot: hand the protocol every style change made so far (for replays and bulk runs)."""
        if self.record_edits is None:
            return
        from physplot.core.edits import changed_edits

        try:
            self.record_edits(changed_edits(self.figure, self._edit_baseline, self.stored_edits))
        except Exception:
            pass

    def undo(self) -> None:
        """PhysPlot: take back the last edit."""
        label = self.history.undo()
        self.selectionMessage.emit(f"Undone: {label}" if label else "Nothing to undo")

    def redo(self) -> None:
        """PhysPlot: bring back the edit that was just undone."""
        label = self.history.redo()
        self.selectionMessage.emit(f"Done again: {label}" if label else "Nothing to redo")

    def refresh_selection(self, obj) -> None:
        """PhysPlot: rebuild the explorer and inspector after ``obj`` changed outside them.

        Used after a title, label or legend text is edited in place, so the explorer entry
        and the inspector's Text field show the new words. ``obj`` stays selected.
        """
        self.fe.build_tree(self.figure, obj)
        self.on_item_selected(obj)

    def on_item_selected(self, obj) -> None:
        """
        Handles the selection of an item in the FigureExplorer.

        Args:
            obj: The selected object.
        """
        self.selected_obj = obj
        self.pi.clear_properties()
        # PhysPlot: this runs in a Qt slot inside PhysPlot, where an unhandled exception
        # aborts the whole application (PyQt6). Parts the inspector has no entry for in
        # structure.json (tick containers, the legend frame, ...) are still selectable in
        # the tree, so they show no properties instead of raising KeyError, and a property
        # whose value cannot be read is left out instead of stopping the others.
        entry = self.structure.get(obj.__class__.__name__)
        if entry is None:
            self.selectionMessage.emit(f"{friendly_name(obj)}: no editable properties; select one of its parts")
            return
        properties = entry["attributes"]

        for property_name in properties:
            prop = properties[property_name]
            value_type = prop["type"]
            value_options = prop["value_options"] if "value_options" in prop else None
            types = prop["types"] if "types" in prop else None
            get_index = prop["get_index"] if "get_index" in prop else None
            try:
                value = self.get_value(obj, prop["get"], get_index)
                if value_type == "tuple" or value_type == "dict":
                    types = prop["types"]
                self.pi.add_property(property_name, value_type, value, value_options, types)
            except Exception as exc:
                if self.preferences.get("debug"):
                    print(f"Skipped {property_name} on {obj.__class__.__name__}: {exc}")

        if self.preferences.get("debug"):
            print(f"Selected {obj.__class__.__name__}")

    def on_property_changed(self, property_name: str, value) -> None:
        """
        Handles the change of a property in the PropertyInspector.

        Args:
            property_name (str): The name of the property that changed.
            value: The new value of the property.
        """
        obj = self.selected_obj
        obj_class = obj.__class__.__name__
        prop = self.structure.get(obj_class, {}).get("attributes", {}).get(property_name)
        if obj is None or prop is None:
            return
        set_method = prop["set"]

        def wrap(raw):
            return {prop["set_parameter"]: raw} if "set_parameter" in prop else raw

        # PhysPlot: Matplotlib refuses some values (an aspect ratio of 0, "top" as a y-axis
        # label position) and a text that is half-typed mathtext (``$x^$``) only fails when
        # the figure is drawn. Either way the exception must not leave this Qt slot (PyQt6
        # aborts PhysPlot), and the figure must not stay broken, because the PhysPlot plot
        # window draws the same figure. So the old value is put back, the figure redrawn,
        # and the reason shown in the status bar; the field keeps what was typed, and the
        # figure takes it as soon as it is valid.
        try:
            old_value = self.get_value(obj, prop["get"], prop.get("get_index"))
        except Exception:
            old_value = None
        try:
            self.set_value(obj, set_method, wrap(value))
            self.canvas.draw()
        except Exception as exc:
            try:
                if old_value is not None:
                    self.set_value(obj, set_method, wrap(old_value))
                self.canvas.draw()
            except Exception:
                pass
            message = " ".join(str(exc).split())[:200] or exc.__class__.__name__
            self.editError.emit(f"{property_name} not changed: {message}")
            return

        self.unsaved_changes = True
        self.updateLabel.emit(
            f"{self.file_name.split('/')[-1] if self.file_name is not None else 'New Figure'} *"
        )
        if old_value is not None:
            # PhysPlot: the inspector's edits can be undone too (Edit > Undo).
            def redo(obj=obj, value=value):
                self.set_value(obj, set_method, wrap(value))

            def undo(obj=obj, old=old_value):
                self.set_value(obj, set_method, wrap(old))

            self.history.record(f"Change {property_name}", redo, undo)
        self.sync_edits()

        if self.preferences.get("debug"):
            print(f"Changed {property_name} to {value} on {obj_class}")

    def delete_obj(self) -> None:
        """
        Deletes the selected object and removes it from the figure explorer.
        """
        if self.selected_obj is None:
            return

        if not self.attempt_delete(self.selected_obj):
            return
        try:
            self.canvas.draw()
        except Exception as exc:
            self.editError.emit(f"Redraw after delete failed: {exc}")
        self.unsaved_changes = True
        self.updateLabel.emit(
            f"{self.file_name.split('/')[-1] if self.file_name is not None else 'New Figure'} *"
        )

        self.fe.build_tree(self.figure)
        self.selected_obj = None
        # PhysPlot: the inspector's fields belonged to the deleted part.
        self.pi.clear_properties()

        if self.preferences.get("debug"):
            print(f"Attempting to delete {self.selected_obj}")

    def attempt_delete(self, obj) -> None:
        """
        Attempts to delete an object, if it can be.

        Args:
            obj: The object to delete.
        """
        try:
            obj.remove()
        except NotImplementedError:
            QMessageBox.critical(self, "Error", "Cannot delete this item.")
            return False
        except Exception as exc:  # PhysPlot: e.g. a part that was already removed
            QMessageBox.critical(self, "Error", f"Cannot delete this item: {exc}")
            return False
        return True

    def get_value(self, obj, attr_path: str, index: None | int = None):
        """
        Gets the value of an attribute of an object.

        Args:
            obj: The object.
            attr_path (str): The path to the attribute.
            index: The index to use if the attribute is iterable.

        Returns:
            The value of the attribute.
        """
        attrs = attr_path.split(".")
        for attr in attrs:
            obj = getattr(obj, attr)
            if callable(obj):
                obj = obj()
        if callable(obj):
            value = obj()
        else:
            value = obj
        if index is not None:
            try:
                value = value[index]
            except TypeError:
                if self.preferences.get("debug"):
                    print(f"Indexing failed on {value} for {obj}")
                value = value
        return value

    def set_value(self, obj, attr_path: str, value) -> None:
        """
        Sets the value of an attribute of an object. Attempts to discern whether
        `attr_path` is is an attribute or setter method.

        Args:
            obj: The object.
            attr_path (str): The path to the attribute.
            value: The new value of the attribute.
        """
        attrs = attr_path.split(".")
        for attr in attrs[:-1]:
            obj = getattr(obj, attr)
            if callable(obj):
                obj = obj()
        if type(value) == dict:
            if self.preferences.get("debug"):
                print(f"Calling {attr_path}({value}) on {obj}")
            getattr(obj, attrs[-1])(**value)
        elif callable(getattr(obj, attrs[-1])):
            if self.preferences.get("debug"):
                print(f"Calling {attr_path}({value}) on {obj}")
            getattr(obj, attrs[-1])(value)
        else:
            if self.preferences.get("debug"):
                print(f"Setting {attr_path} to {value} on {obj}")
            setattr(obj, attrs[-1], value)


def create_default_figure():
    """
    Creates a default figure.

    Returns:
        The default figure.
    """
    x = np.linspace(0, 10, 100)
    y = np.sin(x)

    np.random.seed(0)
    x_scatter = np.random.rand(100)
    y_scatter = np.random.rand(100)
    colors = np.random.rand(100)
    sizes = 1000 * np.random.rand(100)

    categories = ["A", "B", "C", "D"]
    values = np.random.rand(len(categories))

    data = np.random.randn(100, 4)

    # Create the figure
    fig, axs = plt.subplots(2,2)
    fig.suptitle("New Figure", fontsize=16, label="suptitle")

    # Line plot
    axs[0, 0].plot(x, y, marker="o", linestyle="-", color="b", label="sin(x)")
    axs[0, 0].set_label("Line Plot")
    axs[0, 0].set_title("Line Plot")
    axs[0, 0].legend()
    axs[0, 0].set_xscale("symlog")
    axs[0, 0].set_xlabel("x")
    axs[0, 0].set_ylabel("sin(x)")

    for spine in axs[0, 0].spines:
        if spine == "top" or spine == "right":
            axs[0, 0].spines[spine].set_visible(False)
        if spine == "bottom":
            axs[0, 0].spines[spine].set_bounds(min(x), max(x))
        if spine == "left":
            axs[0, 0].spines[spine].set_bounds(min(y), max(y))

    # Scatter plot
    scatter = axs[0, 1].scatter(
        x_scatter, y_scatter, c=colors, s=sizes, alpha=0.3, cmap="viridis"
    )
    axs[0, 1].set_label("Scatter Plot")
    axs[0, 1].set_title("Scatter Plot")
    axs[0, 1].annotate(
        "Example Annotation",
        xy=(0.5, 0.5),
        xytext=(0.7, 0.7),
        arrowprops=dict(
            arrowstyle="->", connectionstyle="arc3,rad=0.5", facecolor="black", lw=0.5
        ),
    )
    fig.colorbar(scatter, ax=axs[0, 1])

    # Bar chart
    axs[1, 0].bar(
        categories, values, color=["lightgray", "darkgray", "lightgray", "lightgray"]
    )
    axs[1, 0].set_label("Bar Chart")
    axs[1, 0].set_title("Bar Chart")
    axs[1, 0].grid(True, axis="y", color="white")

    for spine in axs[1, 0].spines:
        axs[1, 0].spines[spine].set_visible(False)

    # Box plot
    axs[1, 1].boxplot(data)
    axs[1, 1].set_label("Box Plot")
    axs[1, 1].set_title("Box Plot")

    return fig
