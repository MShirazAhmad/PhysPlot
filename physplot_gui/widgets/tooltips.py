"""Hover hints for everything: widgets without a tooltip get a plain-language one.

:func:`fill_missing_tooltips` walks a window and adds a hint to every button, drop-down, text box,
tab bar and splitter handle that has none, from this module's table (by text or object name) or,
failing that, from the widget's accessible name or placeholder. Existing tooltips are never changed.
"""

from __future__ import annotations

from physplot.qt_compat import QtWidgets

MODULE_ID = "physplot_gui.widgets.tooltips"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

BY_OBJECT = {
    "RoleCombo": "What this column is for. X and Y are the axes of a plot; Ignore leaves the column out. "
                 "Pick a role, then choose a plot.",
    "NavCta": "A few questions, then PhysPlot sets up your plot for you.",
    "NavFold": "Fold the sidebar to icons, or open it again.",
    "SheetTabs": "Your tables. Click to open one, double-click to rename, drag to reorder, right-click for more.",
    "PanelClose": "Close this panel.",
    "qt_tableview_cornerbutton": "Select the whole table.",
    "ScrollLeftButton": "Scroll the tabs left.",
    "ScrollRightButton": "Scroll the tabs right.",
    "qt_menubar_ext_button": "More menus.",
}

BY_TEXT = {
    "Simple": "Simple mode: guided steps for one table. Good for a quick plot.",
    "Advanced": "Advanced mode: the full recipe, protocol sequences, scripts and many files at once.",
    "Browse": "Pick a file or folder on your computer.",
    "Table": "Show the steps as a table of rows.",
    "Code": "Show the steps as Python code you can copy or edit.",
    "Apply": "Run this on the table now.",
    "Import Data": "Read a data file into the table.",
    "Import Folder": "Read every file of a folder.",
    "Export Data": "Save the table to a file.",
    "Run Bulk Workflow": "Repeat the same steps on every file in the input folder.",
    "Import Sequence.py": "Load a saved list of steps from a Python file.",
    "Export Sequence.py": "Save the steps as a Python file you can run again later.",
    "Apply This Sequence": "Run the whole list of steps on the open table.",
    "Apply Code to Table": "Run the code shown here on the open table.",
    "Copy as Script": "Copy the steps as a Python script.",
    "Clear Sequence": "Forget all recorded steps (the table keeps its data).",
    "Live": "Live plot: the plot follows the table as you change values.",
    "Bigger plot": "Give the plot the whole window.",
    "Pop out": "Open the plot in a window of its own.",
    "Export…": "Save the plot as a picture or PDF.",
    "Export style…": "Save this plot's look to use on other plots.",
    "Copy": "Copy to the clipboard.",
    "Parts & properties": "Click a part of the plot (axis, line, text) to change its look.",
    "Menu ▾": "More plot actions.",
    "?": "Help with this part.",
}


def hint_for(widget) -> str:
    """The tooltip text for ``widget`` (empty when nothing sensible can be said)."""
    name = widget.objectName()
    if name in BY_OBJECT:
        return BY_OBJECT[name]
    text = ""
    if isinstance(widget, QtWidgets.QAbstractButton):
        text = widget.text().replace("&", "").strip()
    if text in BY_TEXT:
        return BY_TEXT[text]
    label = widget.accessibleName() or (widget.placeholderText() if isinstance(widget, QtWidgets.QLineEdit) else "")
    if label:
        return label
    if isinstance(widget, QtWidgets.QAbstractButton) and text:
        return text
    return ""


def fill_missing_tooltips(root) -> int:
    """Add a hint to every control under ``root`` that has none; returns how many were added."""
    added = 0
    kinds = (QtWidgets.QAbstractButton, QtWidgets.QComboBox, QtWidgets.QLineEdit, QtWidgets.QTabBar,
             QtWidgets.QSplitterHandle)
    for widget in root.findChildren(QtWidgets.QWidget):
        if isinstance(widget, kinds) and not widget.toolTip():
            hint = hint_for(widget)
            if not hint and isinstance(widget, QtWidgets.QSplitterHandle):
                hint = "Drag to change the sizes of the two sides."
            if hint:
                widget.setToolTip(hint)
                added += 1
    return added
