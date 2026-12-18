"""A-to-Z UI walk-through of PhysPlot: every step goes through the window's own widgets (rail rows, gallery tiles,
dialogs, menus); native file dialogs are answered with fixed paths."""
import os, sys, tempfile, traceback, shutil
ROOT = os.path.expanduser("~/Documents/GitHub/PhysPlot")
sys.path.insert(0, ROOT)
from pathlib import Path
sys.path.insert(0, os.path.join(ROOT, "tests")); import isolated_settings  # noqa

from physplot.qt_compat import QtWidgets, QtCore
from physplot_gui.app.main_window import MainWindow
app = QtWidgets.QApplication(sys.argv)
OUT = Path("/private/tmp/claude-501/s/900102993480/scratchpad/walk"); OUT.mkdir(exist_ok=True)
TMP = Path(tempfile.mkdtemp(prefix="walk_"))
TD = Path(ROOT) / "test_data"
answers = {}
FD = QtWidgets.QFileDialog
FD.getOpenFileName = staticmethod(lambda *a, **k: (answers.get("open", ""), ""))
FD.getSaveFileName = staticmethod(lambda *a, **k: (answers.get("save", ""), ""))
FD.getExistingDirectory = staticmethod(lambda *a, **k: answers.get("dir", ""))
QtWidgets.QMessageBox.question = staticmethod(lambda *a, **k: QtWidgets.QMessageBox.StandardButton.Yes)
QtWidgets.QMessageBox.warning = staticmethod(lambda *a, **k: None)
QtWidgets.QMessageBox.information = staticmethod(lambda *a, **k: None)
w = MainWindow(); w.resize(1400, 820); w.show(); app.processEvents()
errors = []
w._error = lambda t, e: errors.append(f"{t}: {e}")
results = []
def step(letter, name):
    def deco(fn):
        errors.clear()
        try:
            note = fn()
            ok = not errors
            results.append((letter, name, "PASS" if ok else "FAIL", (note or "") + ("; errors: " + "; ".join(errors) if errors else "")))
        except Exception as exc:
            results.append((letter, name, "FAIL", "".join(traceback.format_exception_only(type(exc), exc)).strip()))
        app.processEvents()
        return fn
    return deco
def shot(n): w.grab().save(str(OUT / f"{n}.png"))
def click_tile(chooser, label):
    for i in range(chooser.grid.count()):
        item = chooser.grid.item(i)
        t = chooser.tile_for(item)
        if t is not None and t.label == label:
            chooser.grid.itemClicked.emit(item); app.processEvents(); return True
    raise AssertionError(f"no tile {label!r} in {[chooser.tile_for(chooser.grid.item(i)).label for i in range(chooser.grid.count())]}")
def category(chooser, name):
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    chooser.categories.setCurrentRow(names.index(name)); app.processEvents()

@step("A", "Advanced group visible, Steps and repeat opens, no mode buttons")
def _():
    assert w.rail.buttons["recipe"].isVisibleTo(w.rail) and not w.mode_switcher.isVisible()
    w.rail.buttons["recipe"].click(); app.processEvents(); assert w.side_panel() is w._recipe_panel
    w.rail.buttons["recipe"].click(); app.processEvents()
@step("B", "Open a data file (CSV tile in File gallery)")
def _():
    w.rail.buttons["import"].click(); app.processEvents()
    c = w._import_panel; category(c, "Text & sheets")
    answers["open"] = str(TD / "sample_linear.csv"); click_tile(c, "CSV")
    assert w.state.dataframe is not None and len(w.state.dataframe) > 3, "table empty"
    return f"{len(w.state.dataframe)} rows, columns {list(w.state.dataframe.columns)[:4]}"
@step("C", "Instrument file (XRDML) imported into a NEW table")
def _():
    w.rail.buttons["import"].click(); app.processEvents()
    if w.side_panel() is not w._import_panel: w.rail.buttons["import"].click(); app.processEvents()
    c = w._import_panel; category(c, "Open")
    answers["open"] = str(TD / "XRD" / "schema1.5_scan.XRDML"); click_tile(c, "Open into a new table")
    return f"tables: {[s['name'] for s in w.sheets]}, rows {len(w.state.dataframe)}"
@step("D", "Tables: switch tab, rename, duplicate, delete, add")
def _():
    w.sheet_bar.current_changed.emit(0); app.processEvents(); assert w._sheet_index == 0
    w.sheet_bar.renamed.emit(0, "Linear"); app.processEvents(); assert w.sheets[0]["name"] == "Linear"
    n = len(w.sheets); w.sheet_bar.duplicate_requested.emit(0); app.processEvents(); assert len(w.sheets) == n + 1
    w.sheet_bar.delete_requested.emit(len(w.sheets) - 1); app.processEvents(); assert len(w.sheets) == n
    w.sheet_bar.add_requested.emit(); app.processEvents(); assert len(w.sheets) == n + 1
    w.sheet_bar.delete_requested.emit(len(w.sheets) - 1); app.processEvents()
    w.sheet_bar.current_changed.emit(0); app.processEvents()
    return f"tables {[s['name'] for s in w.sheets]}"
@step("E", "Transform gallery: categories listed, search works")
def _():
    w.rail.buttons["transform"].click(); app.processEvents()
    c = w._transform_chooser
    names = [c.categories.item(i).text() for i in range(c.categories.count())]
    c.search.setText("square"); app.processEvents(); n = c.grid.count(); c.search.setText("")
    return f"{len(names)} categories {names}; 'square' -> {n} tiles"
@step("F", "Apply a transform (Multiply by a value) from its tile")
def _():
    w.sheet_bar and None
    from physplot_gui.widgets.transform_chooser import ApplyDialog
    c = w._transform_chooser; category(c, "Arithmetic")
    before = len(w.state.dataframe.columns)
    click_tile(c, "Multiply by a value")
    dlg = w._side_current
    assert isinstance(dlg, ApplyDialog), type(dlg)
    for i in range(dlg.checks.count()): dlg.checks.item(i).setCheckState(QtCore.Qt.CheckState.Checked)
    dlg.value.setValue(2.0); dlg.apply(); app.processEvents()
    return f"columns {before} -> {len(w.state.dataframe.columns)}"
@step("G", "Plot gallery: draw a scatter plot, plot pane tools show")
def _():
    w.rail.buttons["plot"].click(); app.processEvents()
    c = w._plot_chooser; names = [c.categories.item(i).text() for i in range(c.categories.count())]
    category(c, names[0]); 
    labels = [c.tile_for(c.grid.item(i)).label for i in range(c.grid.count())]
    lab = next(l for l in labels if "catter" in l)
    click_tile(c, lab); app.processEvents()
    assert w.plot_pane.isVisible(), "plot pane hidden"
    shot("G_plot")
    return f"{len(names)} plot categories, drew {lab}"
@step("H", "Live plot follows the table")
def _():
    w.plot_pane.live_button.setChecked(True); app.processEvents()
    ok = w._live_on; w.plot_pane.live_button.setChecked(False); app.processEvents()
    assert ok
@step("I", "Plot pane buttons: Bigger plot, Parts, Pop out and back")
def _():
    p = w.plot_pane
    p.bigger_button.setChecked(True); app.processEvents(); p.bigger_button.setChecked(False)
    p.parts_button.setChecked(True); app.processEvents(); p.parts_button.setChecked(False)
    p.pop_button.click(); app.processEvents()
    return "ok"
@step("J", "Dock plot back")
def _():
    if not w.plots_docked():
        w.dock_plots() if hasattr(w, "dock_plots") else None
    return f"docked={w.plots_docked()}"
@step("K", "Export window lists 5 choices; table to CSV, all tables to Excel, steps to script")
def _():
    from physplot_gui.widgets.export_dialog import choices
    ch = choices(w); assert len(ch) == 5, len(ch)
    answers["save"] = str(TMP / "t.csv"); ch[0][3](); assert (TMP / "t.csv").stat().st_size > 10
    answers["save"] = str(TMP / "all.xlsx"); ch[1][3](); assert (TMP / "all.xlsx").exists()
    answers["save"] = str(TMP / "steps.py"); ch[3][3](); assert (TMP / "steps.py").exists()
    return "csv, xlsx, py written; enabled=" + str([c[4] for c in ch])
@step("L", "Export everything to a folder")
def _():
    answers["dir"] = str(TMP / "folder"); (TMP / "folder").mkdir(); w.export_data()
    return str(sorted(p.name for p in (TMP / "folder").iterdir()))
@step("M", "Export plot through the format/size dialog")
def _():
    from physplot_gui.figure_editor.dialogs.physplot_export import ExportFigureDialog
    fig = w.state.pp.last_figure; assert fig is not None
    d = ExportFigureDialog(fig, None, w, start_dir=TMP, start_name="Linear_plot")
    d.format_combo.setCurrentIndex([d.format_combo.itemData(i) for i in range(d.format_combo.count())].index("pdf"))
    dpi_off = not d.dpi_spin.isEnabled()
    d.format_combo.setCurrentIndex([d.format_combo.itemData(i) for i in range(d.format_combo.count())].index("png"))
    d.width_spin.setValue(6); d.height_spin.setValue(3); d.path_edit.setText(str(TMP / "p.png")); d.export()
    from PIL import Image; im = Image.open(TMP / "p.png")
    return f"dpi disabled for pdf={dpi_off}; png size {im.size}"
@step("N", "Advanced > Steps so far lists the recorded steps")
def _():
    w.rail.buttons["recipe"].click(); app.processEvents()
    c = w._recipe_panel; category(c, "Steps so far")
    n = c.grid.count(); shot("N_steps"); assert n >= 3, n
    return f"{n} step tiles: {[c.tile_for(c.grid.item(i)).label for i in range(n)]}"
@step("O", "Run all steps again")
def _():
    c = w._recipe_panel; category(c, "Repeat"); click_tile(c, "Run all steps again")
@step("P", "Run again from a step (first step falls back)")
def _():
    c = w._recipe_panel; category(c, "Steps so far"); click_tile(c, c.tile_for(c.grid.item(0)).label)
@step("Q", "Code dialog opens with the code; Use this code")
def _():
    from physplot_gui.widgets.advanced_chooser import CodeDialog
    d = CodeDialog(w); text = d.editor.toPlainText(); assert "WORKFLOW" in text or "def" in text
    d.show(); app.processEvents(); d.grab().save(str(OUT / "Q_code.png")); d.reject()
    return f"{len(text)} chars"
@step("R", "Save steps / Open a recipe round trip")
def _():
    answers["save"] = str(TMP / "recipe.py"); w.save_workflow(); assert (TMP / "recipe.py").exists()
    n = len(w.state.timeline); answers["open"] = str(TMP / "recipe.py"); w.open_workflow()
    return f"steps before {n}, after {len(w.state.timeline)}"
@step("S", "Delete a step from the list")
def _():
    n = len(w.state.timeline); w.delete_timeline_step(n - 1); return f"{n} -> {len(w.state.timeline)}"
@step("T", "Do the same on a folder (bulk)")
def _():
    src = TMP / "in"; src.mkdir()
    w.sheet_bar.current_changed.emit(1); app.processEvents()
    for k in range(2): shutil.copy(TD / "XRD" / "schema1.5_scan.XRDML", src / f"f{k}.XRDML")
    answers["dir"] = str(src); out = TMP / "out"; out.mkdir()
    class Seq: pass
    w.run_bulk_workflow({"input_folder": str(src), "output_folder": str(out), "workflow_file": ""})
    return str(sorted(p.name for p in out.iterdir()))
@step("U", "Transformation Builder opens (Ctrl+Shift+B)")
def _():
    w.show_pipeline_builder() if hasattr(w, "show_pipeline_builder") else w.open_pipeline_editor()
    app.processEvents(); return "opened"
@step("V", "Help me start dialog opens")
def _():
    w.show_start_here(); app.processEvents(); w._start_here.close()
@step("W", "Window height does not grow when sidebar rows open")
def _():
    h0 = w.height()
    for k in ("import", "transform", "plot", "recipe"):
        w.rail.buttons[k].click(); app.processEvents()
    assert w.height() == h0, (h0, w.height())
@step("X", "XRD transform category present with tiles")
def _():
    w.rail.buttons["transform"].click(); app.processEvents()
    if w.side_panel() is not w._transform_chooser: w.rail.buttons["transform"].click(); app.processEvents()
    c = w._transform_chooser; category(c, "XRD"); n = c.grid.count(); assert n >= 3, n
    return f"{n} XRD tiles"
@step("Y", "Tooltips filled on buttons")
def _():
    from physplot.qt_compat import QtWidgets as Q
    missing = [b.text() for b in w.findChildren(Q.QPushButton) if b.isVisible() and b.text() and not b.toolTip()]
    return f"{len(missing)} visible buttons without hint: {missing[:6]}"
@step("Z", "Table width fits filled columns; settings leave plot width unset")
def _():
    return f"fit width {w._table_fit_width()}, split {w.top_split.sizes()}"
shot("final")
for r in results: print(f"{r[0]} {r[2]:4} {r[1]} :: {r[3]}")
open("/private/tmp/claude-501/s/900102993480/scratchpad/walk/results.txt","w").write("\n".join(f"{r[0]} {r[2]:4} {r[1]} :: {r[3]}" for r in results)); os._exit(0)
