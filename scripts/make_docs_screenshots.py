"""Take the screenshots used by docs/new_ui/ from the real window.

    QT_QPA_PLATFORM=cocoa .venv/bin/python scripts/make_docs_screenshots.py

Uses test_data/ only, a throw-away folder for saved transformations and no saved settings
written back, so it can be run again after any UI change.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "_static" / "new_ui"
OUT.mkdir(parents=True, exist_ok=True)
TD = ROOT / "test_data"

from physplot.core import pipeline as pl  # noqa: E402
sys.path.insert(0, str(ROOT / "tests"))
import isolated_settings  # noqa: E402,F401

from physplot.qt_compat import QtWidgets  # noqa: E402

custom = Path(tempfile.mkdtemp())
pl.custom_dir = lambda: custom
p = pl.Pipeline()
a, b = p.add_column("m"), p.add_column("d")
r = p.add_module("ratio_columns")
p.connect(a, 0, r, 0)
p.connect(b, 0, r, 1)
pl.save_custom(p, "Ratio two")

from physplot_gui.app.main_window import MainWindow  # noqa: E402

app = QtWidgets.QApplication(sys.argv)
w = MainWindow()
w.resize(1400, 820)
w.show()
app.processEvents()


def settle():
    for _ in range(3):
        app.processEvents()


def shot(name, widget=None):
    settle()
    (widget or w).grab().save(str(OUT / f"{name}.png"))
    print("saved", name)


def rail(key):
    w.rail.buttons[key].click()
    settle()
    return w.side_panel()


def category(chooser, name):
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    chooser.categories.setCurrentRow(names.index(name))
    settle()


def tile(chooser, label):
    for i in range(chooser.grid.count()):
        t = chooser.tile_for(chooser.grid.item(i))
        if t is not None and t.label == label:
            chooser.grid.setCurrentRow(i)
            chooser.grid.itemClicked.emit(chooser.grid.item(i))
            settle()
            return
    raise SystemExit(f"no tile {label}")


def close_panel():
    w.close_side_panel()
    settle()


# 1. A fresh start
shot("01_start")

# 2. File gallery
c = rail("import")
category(c, "Text & sheets")
shot("02_file_gallery")

# 3. Load a table and draw a plot
w.load_file(str(TD / "sample_linear.csv"))
close_panel()
w.generate_module_plot("basic", "scatter")
shot("03_table_and_plot")

# 4. Transform gallery and an apply form
c = rail("transform")
category(c, "Arithmetic")
shot("04_transform_gallery")
tile(c, "Multiply by a value")
dlg = w._side_current
for i in range(dlg.checks.count()):
    dlg.checks.item(i).setCheckState(__import__("physplot.qt_compat", fromlist=["QtCore"]).QtCore.Qt.CheckState.Checked)
dlg.value.setValue(2.0)
shot("05_transform_apply_form")
dlg.apply()
close_panel()
shot("06_transform_applied")

# 5. My transformations
c = rail("transform")
if w.side_panel() is not w._transform_chooser:
    c = rail("transform")
c = w._transform_chooser
category(c, "My transformations")
c.grid.setCurrentRow(0)
shot("07_my_transformations")

# 6. Transformation Builder
w.show_pipeline_builder()
settle()
ed = w._pipeline_editor
ed.resize(1240, 780)
shot("08_transformation_builder", ed)
ed.close()

# 7. Plot gallery
c = rail("plot")
if w.side_panel() is not w._plot_chooser:
    c = rail("plot")
c = w._plot_chooser
shot("09_plot_gallery")
close_panel()

# Folder run window with one bad file
from physplot_gui.widgets.folder_run import FolderRunDialog  # noqa: E402

folder = Path(tempfile.mkdtemp())
for name in ("sample_a", "sample_b"):
    (folder / f"{name}.csv").write_text("Time,Voltage,Error,Group\n1,2,0.1,A\n2,4,0.2,A\n3,6,0.2,B\n")
(folder / "wrong_columns.csv").write_text("x,y\n1,2\n")
fr = FolderRunDialog(w)
fr.show()
fr.set_folders(folder, folder / "results")
fr.run(dry=True)
settle()
shot("18_folder_run", fr)
fr.close()

# 8. Two tables
w.new_sheet()
w.load_file(str(TD / "XRD" / "schema1.5_scan.XRDML"))
settle()
w.sheet_bar.renamed.emit(0, "Linear")
w.sheet_bar.renamed.emit(1, "XRD scan")
shot("10_tables")

# 9. Export window and plot export dialog
from physplot_gui.widgets.export_dialog import ExportDialog  # noqa: E402

ex = ExportDialog(w)
ex.show()
settle()
shot("11_export_window", ex)
ex.close()
from physplot_gui.figure_editor.dialogs.physplot_export import ExportFigureDialog  # noqa: E402

w.generate_module_plot("basic", "scatter")
fig = w.state.pp.last_figure
if fig is not None:
    ef = ExportFigureDialog(fig, None, w, start_dir=Path(tempfile.gettempdir()), start_name="Table1_plot")
    ef.show()
    settle()
    shot("12_export_plot_dialog", ef)
    ef.close()

# 10. Steps and repeat
w.set_timeline_row_enabled(1, False)  # shown as turned off in the Blocks window
c = rail("recipe")
category(c, "Steps so far")
shot("13_steps_and_repeat")
category(c, "Repeat")
shot("14_repeat")
close_panel()

from physplot_gui.widgets.advanced_chooser import CodeDialog  # noqa: E402

cd = CodeDialog(w)
cd.show()
cd.block_list.setCurrentRow(1)
cd._enable()
settle()
shot("15_edit_steps_blocks", cd)
cd.set_mode("code")
settle()
shot("16_edit_steps_code", cd)
cd.close()
w.set_timeline_row_enabled(1, True)

# 11. XRD example
w.load_file(str(TD / "XRD" / "schema1.5_scan.XRDML"))
close_panel()
w.generate_module_plot("basic", "line")
w.resize(1400, 820)
shot("17_xrd_example")
os._exit(0)
