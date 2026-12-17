"""The plot area of the main window: PhysPlot's plot window (the Figure Editor), built in.

Plots open here, to the right of the table, instead of in a window of their own. The Figure
Editor keeps everything it does (plot tabs, the Matplotlib toolbar, click selection and the
little bar, right-click edits, double-click text editing, Undo/Redo, fits and legends, plugins,
Export); only its window frame changes:

* its menus are under **Menu ▾**, and *Export*, *Export style* and *Copy* are buttons in the
  plot area's title row;
* **Parts & properties** shows or hides the Figure Explorer and Property Inspector (the advanced
  figure editor), hidden by default to give the plot the room;
* **Bigger plot** hides the lower panels so the plot takes most of the window's height;
* **Pop out** moves the plots into their own window (for a second screen); that window has a
  **Dock into PhysPlot** button that brings them back. The choice is remembered.

Shortcuts of the plot window that the main window also uses (Ctrl+O, Ctrl+S, Ctrl+E, ...) belong
to the main window while the plots are built in; Undo/Redo (Ctrl+Z, Ctrl+Shift+Z), Copy figure
and Delete work while the plot has the keyboard focus.
"""

from __future__ import annotations

from physplot.qt_compat import QtCore, QtGui, QtWidgets, Signal
from physplot_gui.widgets.side_panel import tool_button

#: Plot-window shortcuts that the main window owns while the plots are built in.
MAIN_WINDOW_KEYS = {"Ctrl+N", "Ctrl+O", "Ctrl+S", "Ctrl+E", "Ctrl+Q", "Shift+F1"}
TIP = ("Click any part of the plot (a line, the title, an axis, the legend) to change it; right-click for "
       "more. Double-click a title, axis name or legend entry to type new words. Ctrl+Z undoes.")


def _leaf_actions(menu_bar) -> list:
    found = []

    def walk(actions):
        for action in actions:
            if action.menu() is not None:
                walk(action.menu().actions())
            elif not action.isSeparator():
                found.append(action)

    walk(menu_bar.actions())
    return found


def set_embedded(editor, embedded: bool, show_parts: bool = False) -> None:
    """Show the plot window's own frame (menus, toolbar, tip strip) or hide it for the plot area."""
    editor.menuBar().setVisible(not embedded)
    for bar in editor.findChildren(QtWidgets.QToolBar, options=QtCore.Qt.FindChildOption.FindDirectChildrenOnly):
        bar.setVisible(not embedded)
    guide = getattr(editor, "click_guide", None)
    if guide is not None:
        guide.setVisible(not embedded)
    tabs = getattr(editor, "tab_widget", None)
    if tabs is not None:  # one plot needs no tab strip; with two or more it comes back
        tabs.setTabBarAutoHide(embedded)
    compact_toolbars(editor, embedded)
    saved = getattr(editor, "_window_shortcuts", None)
    if saved is None:  # the window's own shortcuts, read once, so they can be given back
        saved = [(action, action.shortcut()) for action in _leaf_actions(editor.menuBar())
                 if not action.shortcut().isEmpty()]
        editor._window_shortcuts = saved
    for action, key in saved:
        if embedded:
            if key.toString() in MAIN_WINDOW_KEYS:
                action.setShortcut(QtGui.QKeySequence())
            else:
                action.setShortcut(key)
                action.setShortcutContext(QtCore.Qt.ShortcutContext.WidgetWithChildrenShortcut)
                editor.addAction(action)  # the hidden menu bar no longer triggers it
        else:
            action.setShortcut(key)
            action.setShortcutContext(QtCore.Qt.ShortcutContext.WindowShortcut)
    show_parts_panel(editor, show_parts or not embedded)


def compact_toolbars(editor, embedded: bool) -> None:
    """Smaller Matplotlib toolbar icons in the plot area (more height for the plot)."""
    from matplotlib.backends.backend_qtagg import NavigationToolbar2QT

    for bar in editor.findChildren(NavigationToolbar2QT):
        size = 18 if embedded else 24
        bar.setIconSize(QtCore.QSize(size, size))


def show_parts_panel(editor, show: bool) -> None:
    """Show or hide the Figure Explorer and Property Inspector beside the plot."""
    left = getattr(editor, "left_splitter", None)
    outer = left.parentWidget() if left is not None else None
    if not isinstance(outer, QtWidgets.QSplitter):
        return
    total = max(1, sum(outer.sizes()) or editor.width())
    if show:
        left.setMinimumWidth(320)
        left.show()
        outer.setSizes([min(380, total // 2), max(1, total - min(380, total // 2))])
    else:
        left.setMinimumWidth(0)
        left.hide()


class CloseWatcher(QtCore.QObject):
    """Calls ``on_closed`` once a built-in plot window has really closed.

    A closed child widget is deleted later than a closed window, so the main window is told
    straight away (the figures go back to their other canvases at once, as before).
    """

    def __init__(self, editor, on_closed):
        super().__init__(editor)
        self.editor, self.on_closed = editor, on_closed
        editor.installEventFilter(self)

    def eventFilter(self, watched, event):  # noqa: N802 (Qt name)
        if watched is self.editor and event.type() == QtCore.QEvent.Type.Close:
            QtCore.QTimer.singleShot(0, self._check)
        return False

    def _check(self) -> None:
        try:
            closed = self.editor.isHidden() and not self.editor.isWindow()
        except RuntimeError:
            return
        if closed:
            self.on_closed()


class PlotPane(QtWidgets.QFrame):
    """Title row with the plot tools, and the Figure Editor below it."""

    pop_out_requested = Signal()
    close_requested = Signal()
    bigger_toggled = Signal(bool)
    live_toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SidePanel")
        self.editor = None
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(6, 3, 6, 4)
        outer.setSpacing(3)
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(4)
        title = QtWidgets.QLabel("Plots")
        title.setObjectName("PanelTitle")
        top.addWidget(title)
        top.addStretch(1)
        tools = QtWidgets.QHBoxLayout()  # second row: the plot's own tools, so no button is squeezed
        tools.setSpacing(4)
        self.live_button = tool_button("Live", "Keep this plot in step with the table: when a value, a column or "
                                       "the X/Y choice changes, the plot changes with it")
        self.live_button.setCheckable(True)
        self.live_button.toggled.connect(self.live_toggled.emit)
        self.parts_button = tool_button("Parts",
                                        "Show the list of the plot's parts and all their settings (advanced figure editor)")
        self.parts_button.setCheckable(True)
        self.parts_button.toggled.connect(self._parts_toggled)
        self.export_button = tool_button("Save plot…", "Save this plot as a PNG, PDF or SVG file to use in a paper or slide",
                                         lambda: self._editor_call("export_figure"))
        self.style_button = tool_button("Save look…", "Save only the look of this plot (fonts, colours, sizes) so other plots can use it",
                                        lambda: self._editor_call("export_style"))
        self.copy_button = tool_button("Copy", "Copy the figure as a picture", lambda: self._editor_call("copy_figure"))
        self.menu_button = tool_button("Menu ▾", "The plot window's menus: File, Edit, Figure Editor plugins, Help")
        self.menu_button.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_button.setMenu(QtWidgets.QMenu(self.menu_button))
        help_button = tool_button("?", TIP)
        help_button.clicked.connect(lambda: QtWidgets.QToolTip.showText(
            help_button.mapToGlobal(QtCore.QPoint(0, help_button.height())), TIP, help_button))
        self.bigger_button = tool_button("Bigger plot", "Hide the panels below so the plot gets the window's height")
        self.bigger_button.setCheckable(True)
        self.bigger_button.toggled.connect(self.bigger_toggled.emit)
        self.bigger_button.toggled.connect(self._bigger_text)
        self.pop_button = tool_button("Pop out", "Move the plots into their own window (for example on a second "
                                      "screen); its Dock into PhysPlot button brings them back",
                                      self.pop_out_requested.emit)
        for button in (self.live_button, self.bigger_button, self.pop_button):
            top.addWidget(button)
        tools3 = QtWidgets.QHBoxLayout()  # third row, so no button is squeezed or cut off
        tools3.setSpacing(4)
        for button in (self.parts_button, self.copy_button, self.menu_button, help_button):
            tools.addWidget(button)
        tools.addStretch(1)
        for button in (self.export_button, self.style_button):
            tools3.addWidget(button)
        tools3.addStretch(1)
        close = QtWidgets.QToolButton()
        close.setObjectName("PanelClose")
        close.setText("×")
        close.setToolTip("Close the plots")
        close.setAccessibleName("Close the plots")
        close.clicked.connect(self.close_requested.emit)
        top.addWidget(close)
        outer.addLayout(top)
        outer.addLayout(tools)
        outer.addLayout(tools3)
        self.body = QtWidgets.QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(self.body, 1)
        self.setMinimumSize(380, 200)

    def _bigger_text(self, on: bool) -> None:
        self.bigger_button.setText("Show panels" if on else "Bigger plot")
        self.bigger_button.setToolTip("Bring back the panels below the table" if on
                                      else "Hide the panels below so the plot gets the window's height")

    def _settings(self) -> QtCore.QSettings:
        return QtCore.QSettings("PhysLab", "PhysPlot")

    def _editor_call(self, name: str) -> None:
        if self.editor is not None and hasattr(self.editor, name):
            getattr(self.editor, name)()

    def _parts_toggled(self, on: bool) -> None:
        self._settings().setValue("plot/parts", "true" if on else "false")
        if self.editor is not None:
            show_parts_panel(self.editor, on)

    def attach(self, editor) -> None:
        """Put the plot window ``editor`` into this area, without its window frame."""
        self.editor = editor
        editor.setParent(self)
        editor.setWindowFlags(QtCore.Qt.WindowType.Widget)
        # The window's own minimum size would make the whole main window taller than the screen.
        editor.setMinimumSize(200, 160)
        self.body.addWidget(editor, 1)
        parts = str(self._settings().value("plot/parts", "false")).lower() == "true"
        self.parts_button.blockSignals(True)
        self.parts_button.setChecked(parts)
        self.parts_button.blockSignals(False)
        set_embedded(editor, True, parts)
        menu = self.menu_button.menu()
        menu.clear()
        for action in editor.menuBar().actions():
            menu.addAction(action)
        editor.show()

    def detach(self):
        """Take the plot window out of this area (to become a window again); returns it."""
        editor, self.editor = self.editor, None
        if editor is not None:
            self.body.removeWidget(editor)
            self.menu_button.menu().clear()
        return editor
