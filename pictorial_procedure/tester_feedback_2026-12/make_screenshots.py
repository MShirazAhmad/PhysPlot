"""Screenshots of the UI changes made for the tester's "Suggestions for the PhysPlot" (Dec 2026).

Run from the repository root::

    QT_QPA_PLATFORM=offscreen .venv/bin/python pictorial_procedure/tester_feedback_2026-12/make_screenshots.py

Every picture is taken from the real PhysPlot window driven the way a user would (clicks,
typing, dialogs), on the sample files in ``test_data/``. Files are written next to this
script, numbered by the suggestion they answer (``01_...`` for suggestion 1, and so on).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import pandas as pd  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
from physplot_gui.app.main_window import MainWindow  # noqa: E402
from physplot_gui.style.theme import APP_STYLESHEET  # noqa: E402
from physplot_gui.widgets.group_setup import GroupSetupDialog  # noqa: E402

app.setStyleSheet(APP_STYLESHEET)
W, H = 1600, 980


def pump(times: int = 25) -> None:
    for _ in range(times):
        app.processEvents()
        QtCore.QThread.msleep(10)


def save(widget, name: str) -> None:
    pump()
    widget.grab().save(str(OUT / name))
    print("wrote", name)


def window() -> MainWindow:
    win = MainWindow()
    win.open_in_figure_editor = False
    win.resize(W, H)
    win.show()
    pump()
    return win


def last_plot(win):
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

    dialog = win._module_plot_dialogs[-1]
    dialog.resize(900, 660)
    dialog.show()
    canvas = dialog.findChild(FigureCanvasQTAgg)
    canvas.draw()
    pump()
    return dialog, canvas


def units_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Time (s)": [0, 1, 2, 3, 4, 5],
            "Current (\\mu A)": [0.0, 1.9, 4.1, 6.0, 8.2, 9.9],
            "Wavenumber (cm^-1)": [400, 800, 1200, 1600, 2000, 2400],
            "Resistance (\\Omega)": [10.0, 10.1, 10.3, 10.2, 10.4, 10.5],
            "Temperature (\\circ C)": [20, 25, 30, 35, 40, 45],
            "Notes": ["a", "b", "c", "d", "e", "f"],
        }
    )


def load(win, frame: pd.DataFrame, name: str = "demo") -> None:
    win.state.load_dataframe(frame, name=name)
    win.central_table.set_dataframe(win.state.dataframe, win.state.roles)
    win._refresh_all()
    pump()


# 1. Clickable plot gallery: a click draws the plot (no Generate Plot needed).
win = window()
assert win.load_file(ROOT / "test_data/sample_linear.csv", "auto")
panel = win.mode_manager.panels["Simple"]
save(win, "01a_plot_gallery_in_plotter_module.png")
panel.gallery.click("basic", "scatter_line")
dialog, _ = last_plot(win)
save(dialog, "01b_click_scatter_line_draws_at_once.png")
for index, tab in enumerate(["Statistics", "3D", "Overlay Plotter"]):
    names = [panel.gallery.tabs.tabText(i).replace("&&", "&") for i in range(panel.gallery.tabs.count())]
    panel.gallery.tabs.setCurrentIndex(names.index(tab))
    pump()
    save(panel, f"01c{index + 1}_gallery_tab_{tab.replace(' ', '_').lower()}.png")
win.set_column_role("Error", "Y Error")
panel.gallery.click("basic", "errorbar")
dialog, _ = last_plot(win)
save(dialog, "01d_click_errorbar_draws_at_once.png")

# 2. Group Setup dialog instead of typing groups into the sheet.
win2 = window()
load(win2, pd.DataFrame({"Time (s)": [1, 2, 3, 4, 5, 6], "Voltage (V)": [2.0, 4.1, 5.9, 3.0, 5.2, 7.1]}), "groups")
win2.set_column_role("Time (s)", "X")
win2.set_column_role("Voltage (V)", "Y")
dialog = GroupSetupDialog(win2.state.dataframe, None, win2, roles=win2.state.roles)
dialog.ranges.item(0, 0).setText("Run 1")
dialog.ranges.item(1, 0).setText("Run 2")
dialog.show()
save(dialog, "02a_group_setup_by_rows.png")
spec = dialog.result_spec()
dialog.close()
win2.apply_group_spec(spec)
pump()
win2.mode_manager.panels["Simple"].gallery.click("overlay", "overlay_by_group")
plot, _ = last_plot(win2)
save(plot, "02b_overlay_by_group_result.png")
save(win2, "02c_table_after_group_setup.png")
frame = pd.DataFrame({"t": [1, 2, 3, 4], "v": [1, 2, 3, 4], "sample": ["s1", "s1", "s2", "s2"]})
dialog = GroupSetupDialog(frame, None, roles={"t": "X", "v": "Y"})
dialog.show()
save(dialog, "02d_group_setup_by_column.png")
dialog.close()

# 3. Units row under each column name, written the mathematical way, also on the plot.
win3 = window()
load(win3, units_frame(), "units")
win3.set_column_role("Time (s)", "X")
win3.set_column_role("Current (\\mu A)", "Y")
save(win3, "03a_units_row_in_table_header.png")
header = win3.central_table.table.horizontalHeader()
header_strip = win3.central_table.table.grab(QtCore.QRect(0, 0, 820, header.height() + 40))
header_strip.save(str(OUT / "03b_units_row_close_up.png"))
print("wrote 03b_units_row_close_up.png")
win3.mode_manager.panels["Simple"].gallery.click("basic", "scatter")
plot, _ = last_plot(win3)
save(plot, "03c_units_on_plot_axes.png")

# 4. Every mathematical operation as a button, all in view; a real factor for multiply.
panel3 = win3.mode_manager.panels["Simple"]
panel3.operation_buttons.button(panel3.function.findText("multiply")).click()
panel3.input_column.setCurrentIndex(1)
panel3.offset.setText("1000")
panel3.output_column.setEditText("Current (nA)")
pump()
save(panel3, "04a_operation_buttons_multiply_by_factor.png")
panel3._apply()
save(win3, "04b_after_apply_new_column.png")

# 5. Edit a title / axis label directly in the plot window (double-click).
win5 = window()
load(win5, units_frame(), "edit")
win5.set_column_role("Time (s)", "X")
win5.set_column_role("Current (\\mu A)", "Y")
win5.mode_manager.panels["Simple"].gallery.click("basic", "scatter_line")
plot, canvas = last_plot(win5)
ax = canvas.figure.axes[0]
editor = canvas.inline_text_editor.edit(ax.title)
editor.setText("Charging current, run 3")
pump()
save(plot, "05a_double_click_title_editing.png")
QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
editor = canvas.inline_text_editor.edit(ax.xaxis.label)
editor.setText("Elapsed time (s)")
QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
canvas.draw()
save(plot, "05b_title_and_label_changed.png")
win5.mode_manager.set_mode("Advanced")
win5.mode_manager.panels["Advanced"].sequence_builder.code_button.click()
code_view = win5.mode_manager.panels["Advanced"].sequence_builder.findChild(QtWidgets.QPlainTextEdit, "CodeView")
code_view.find("'0.title'")  # show the recorded text in the plot step
code_view.centerCursor()
save(win5, "05c_edit_recorded_in_protocol_code_view.png")

# 6 + 7. Fit Style and Template removed from the panel; presets/templates in the Plot menu.
win6 = window()
assert win6.load_file(ROOT / "test_data/sample_linear.csv", "auto")
panel6 = win6.mode_manager.panels["Simple"]
panel6.fit_enabled.setChecked(True)
save(panel6, "06_07a_plotter_panel_without_template_and_fit_style.png")
for menu, name in ((win6.template_menu, "06_07b_plot_menu_figure_template.png"), (win6.fit_style_menu, "06_07c_plot_menu_fit_line_style.png")):
    menu.popup(QtCore.QPoint(0, 0))
    pump()
    save(menu, name)
    menu.hide()

# 8. Advanced mode: plain-language guide on each tab.
win8 = window()
assert win8.load_file(ROOT / "test_data/sample_linear.csv", "auto")
win8.mode_manager.panels["Simple"].gallery.click("basic", "scatter")
win8.mode_manager.set_mode("Advanced")
save(win8, "08a_advanced_build_protocol_guide.png")
win8.mode_manager.panels["Advanced"].tabs.setCurrentIndex(1)
save(win8, "08b_advanced_run_sequence_guide.png")

# 9. Figure Editor: selecting a tick row (the crash) and an invalid value no longer crash.
win9 = window()
win9.mode_manager.set_mode("Advanced")
assert win9.load_file(ROOT / "test_data/sample_linear.csv", "auto")
win9.generate_plot()
plot = win9._module_plot_dialogs[-1]
button = [b for b in plot.findChildren(QtWidgets.QPushButton) if "Advanced" in b.text()][0]
button.click()
pump()
editor = list(win9._figure_editors.values())[0]
editor.resize(1300, 820)
fm = editor.fm
stack, items = [fm.fe.tree.topLevelItem(0)], []
while stack:
    item = stack.pop()
    items.append(item)
    stack.extend(item.child(i) for i in range(item.childCount()))
tick = next(item for item in items if type(item.reference).__name__ == "XTick")
fm.fe.tree.setCurrentItem(tick)
fm.fe.tree.itemClicked.emit(tick, 0)
save(editor, "09a_figure_editor_tick_selected_no_crash.png")
axes = next(item for item in items if type(item.reference).__name__ == "Axes")
fm.fe.tree.setCurrentItem(axes)
fm.fe.tree.itemClicked.emit(axes, 0)
fm.on_property_changed("Aspect Ratio", 0)  # Matplotlib refuses 0: reported, not a crash
save(editor, "09b_figure_editor_invalid_value_reported.png")

print("done")
