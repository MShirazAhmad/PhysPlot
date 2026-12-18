"""Steps and repeat: recorded steps, undo, turning steps off, the Blocks window and folder runs."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402

APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
DATA = Path(__file__).resolve().parents[1] / "test_data"


def _tile(chooser, label):
    for i in range(chooser.grid.count()):
        tile = chooser.tile_for(chooser.grid.item(i))
        if tile is not None and tile.label == label:
            return chooser.grid.item(i), tile
    raise AssertionError(f"no tile {label!r}: {[chooser.tile_for(chooser.grid.item(i)).label for i in range(chooser.grid.count())]}")


def _category(chooser, name):
    names = [chooser.categories.item(i).text() for i in range(chooser.categories.count())]
    chooser.categories.setCurrentRow(names.index(name))
    APP.processEvents()


@pytest.fixture()
def win():
    from physplot_gui.app.main_window import MainWindow

    window = MainWindow()
    window.resize(1400, 820)
    window.show()
    window.load_file(str(DATA / "sample_linear.csv"))
    window.rail.buttons["transform"].click()
    chooser = window._transform_chooser
    _category(chooser, "Arithmetic")
    item, _ = _tile(chooser, "Multiply by a value")
    chooser.grid.itemClicked.emit(item)
    dialog = window._side_current
    for i in range(dialog.checks.count()):
        dialog.checks.item(i).setCheckState(QtCore.Qt.CheckState.Checked)
    dialog.value.setValue(2.0)
    dialog.apply()
    window.close_side_panel()
    window.generate_module_plot("basic", "scatter")
    APP.processEvents()
    yield window
    window.close()


def _kinds(window):
    return [type(step).__name__ for step in window.state.pp.workflow]


def _columns(window):
    return list(window.state.dataframe.columns)


# -- step names ---------------------------------------------------------------

def test_steps_are_named_by_what_they_do(win):
    from physplot_gui.widgets.advanced_chooser import step_title

    titles = [step_title(i + 1, row) for i, row in enumerate(win.state.timeline)]
    assert titles[0].startswith("1. ") and len(set(titles)) == len(titles)
    assert any("Multiply" in t or "multiply" in t for t in titles), titles
    assert all(len(t) <= 30 for t in titles)
    assert any("multiply Time" in t for t in titles), titles  # which column it works on
    assert len(set(titles)) == len(titles)


def test_step_title_never_empty():
    from physplot_gui.widgets.advanced_chooser import step_title

    assert step_title(3, {}) == "3. Step"
    assert step_title(2, {"action": "Transform", "details": ""}) == "2. Transform"
    assert step_title(1, {"action": "File Loader", "details": "Auto Loader (column names)", "target": "a.csv"}) == "1. Open file"
    assert step_title(2, {"action": "A very long kind of step name here"}).endswith("…")
    assert step_title(5, {"action": "Generate Plot", "details": "Create basic scatter"}) == "5. basic scatter"


# -- undo ---------------------------------------------------------------------

def test_nothing_to_undo_at_first(win):
    assert not win.can_undo_steps()
    assert win.undo_steps() is False


def test_undo_a_delete(win):
    before = _kinds(win)
    win.delete_timeline_step(len(win.state.timeline) - 1)
    assert len(win.state.pp.workflow) < len(before)
    assert win.can_undo_steps() and win.undo_steps()
    assert _kinds(win) == before and not win.can_undo_steps()


def test_undo_a_move(win):
    rows = [r["code"] for r in win.state.timeline]
    index = next(i for i in range(len(rows) - 1) if win.can_move_timeline_row(i, 1) and rows[i] != rows[i + 1])
    win.move_timeline_row(index, 1)
    assert [r["code"] for r in win.state.timeline] != rows
    win.undo_steps()
    assert [r["code"] for r in win.state.timeline] == rows


def test_undo_forget_all(win):
    n = len(win.state.pp.workflow)
    win.clear_recording()
    assert win.state.pp.workflow == []
    assert win.undo_steps()
    assert len(win.state.pp.workflow) == n and len(win.state.timeline) >= 1


def test_undo_applying_code(win):
    n = len(win.state.pp.workflow)
    code = win.sequence_code_text()
    win.apply_sequence_code(code)
    win.delete_timeline_step(len(win.state.timeline) - 1)
    assert win.undo_steps() and win.undo_steps()  # the delete, then the code
    assert len(win.state.pp.workflow) == n


def test_undo_survives_a_bad_code_edit(win):
    n = len(win.state.pp.workflow)
    with pytest.raises(Exception):
        win.apply_sequence_code("this is not python (")
    assert len(win.state.pp.workflow) == n and not win.can_undo_steps()


def test_undo_stack_is_per_table(win):
    win.delete_timeline_step(len(win.state.timeline) - 1)
    assert win.can_undo_steps()
    win.sheet_bar.add_requested.emit()
    APP.processEvents()
    assert not win.can_undo_steps()
    win.sheet_bar.current_changed.emit(0)
    APP.processEvents()
    assert win.can_undo_steps()


def test_undo_limit(win):
    for _ in range(win._UNDO_LIMIT + 5):
        win._push_steps_undo()
    assert len(win._steps_undo) == win._UNDO_LIMIT


# -- turning a step off --------------------------------------------------------

def _transform_row(win):
    return next(i for i, r in enumerate(win.state.timeline) if "ransform" in r["action"])


def test_turn_a_step_off_and_on(win):
    with_new = _columns(win)
    row = _transform_row(win)
    win.set_timeline_row_enabled(row, False)
    assert win.timeline_row_enabled(win.state.timeline[row]) is False
    assert len(_columns(win)) < len(with_new)  # the step no longer runs
    win.set_timeline_row_enabled(row, True)
    assert win.timeline_row_enabled(win.state.timeline[row]) is True
    assert _columns(win) == with_new


def test_turning_off_is_undoable(win):
    row = _transform_row(win)
    win.set_timeline_row_enabled(row, False)
    win.undo_steps()
    assert win.timeline_row_enabled(win.state.timeline[row]) is True


# -- editing a step ------------------------------------------------------------

def test_change_a_steps_settings_changes_the_result(win):
    row = _transform_row(win)
    steps = win._steps_for_row(win.state.timeline[row])
    assert steps
    from physplot_gui.widgets.step_editor import StepEditorDialog

    dialog = StepEditorDialog(steps, win._table_columns(), win)
    box = dialog.widgets[0]["params"]
    assert hasattr(box, "setting_editors"), "settings should be boxes, not the text {'factor': 2.0}"
    box.setting_editors["factor"].setValue(5.0)
    changed = dialog.validated_values()
    win.apply_step_edits(row, changed)
    first = _columns(win)[-3]
    assert list(win.state.dataframe[first])[0] == pytest.approx(5.0 * list(win.state.dataframe[first.replace("_multiply", "")])[0])
    win.undo_steps()
    assert list(win.state.dataframe[first])[0] == pytest.approx(2.0 * list(win.state.dataframe[first.replace("_multiply", "")])[0])


# -- the Blocks window ---------------------------------------------------------

def test_blocks_window_toggle_undo_and_marker(win):
    from physplot_gui.widgets.advanced_chooser import CodeDialog

    dialog = CodeDialog(win)
    dialog.show()
    row = _transform_row(win)
    dialog.block_list.setCurrentRow(row)
    assert dialog.toggle_button.text() == "Turn off" and not dialog.undo_button.isEnabled()
    dialog.toggle_button.click()
    assert "(turned off)" in dialog.block_list.item(row).text() and dialog.block_list.item(row).font().strikeOut()
    assert dialog.toggle_button.text() == "Turn on" and dialog.undo_button.isEnabled()
    dialog.undo_button.click()
    assert "(turned off)" not in dialog.block_list.item(row).text() and not dialog.undo_button.isEnabled()
    dialog.block_list.setCurrentRow(dialog.block_list.count() - 1)
    n = dialog.block_list.count()
    dialog.delete_button.click()
    assert dialog.block_list.count() == n - 1
    dialog.undo_button.click()
    assert dialog.block_list.count() == n
    dialog.close()


def test_blocks_window_move_respects_the_loader(win):
    from physplot_gui.widgets.advanced_chooser import CodeDialog

    dialog = CodeDialog(win)
    dialog.block_list.setCurrentRow(0)
    assert not dialog.up_button.isEnabled()  # nothing above the step that opens the file
    dialog.block_list.setCurrentRow(1)
    assert not dialog.up_button.isEnabled()  # and nothing may go above it


def test_code_and_blocks_stay_in_step(win):
    from physplot_gui.widgets.advanced_chooser import CodeDialog

    dialog = CodeDialog(win)
    n = dialog.block_list.count()
    dialog.set_mode("code")
    text = dialog.editor.toPlainText()
    assert "PlotModuleStep" in text or "plot_with_module" in text or "Plot" in text
    dialog.editor.setPlainText(text)
    dialog.editor.document().setModified(True)
    dialog.set_mode("blocks")
    assert dialog.block_list.count() == n


# -- the gallery ---------------------------------------------------------------

def test_gallery_tiles_follow_the_state(win):
    win.rail.buttons["recipe"].click()
    chooser = win._recipe_panel
    _category(chooser, "Recipes")
    _, undo = _tile(chooser, "Undo the last change")
    assert not undo.enabled and "nothing" in undo.reason
    win.delete_timeline_step(len(win.state.timeline) - 1)
    chooser = win._recipe_panel
    _category(chooser, "Recipes")
    _, undo = _tile(chooser, "Undo the last change")
    assert undo.enabled
    _category(chooser, "Steps so far")
    assert chooser.grid.count() == len(win.state.timeline)


def test_gallery_without_steps_explains(win):
    win.clear_recording()
    win.rail.buttons["recipe"].click()
    chooser = win._recipe_panel
    _category(chooser, "Repeat")
    for label in ("Run all steps again", "Do the same on a folder"):
        _, tile = _tile(chooser, label)
        assert not tile.enabled and "no recorded steps" in tile.reason


def test_step_tile_menu(win, monkeypatch):
    win.rail.buttons["recipe"].click()
    chooser = win._recipe_panel
    _category(chooser, "Steps so far")
    shown = []
    monkeypatch.setattr(QtWidgets.QMenu, "exec", lambda self, *a, **k: shown.append([x.text() for x in self.actions()]))
    chooser._tile_menu(chooser.grid.visualItemRect(chooser.grid.item(0)).center())
    assert shown[-1][:2] == ["Run again from this step", "Delete this step"]


def test_run_again_from_any_step(win):
    for index in range(len(win.state.timeline)):
        win.rerun_from_timeline_step(index)
    assert len(win.state.timeline) >= 3


# -- recipes -------------------------------------------------------------------

def test_recipe_round_trip_and_undo(win, tmp_path, monkeypatch):
    target = tmp_path / "recipe.py"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(target), "")))
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(target), "")))
    n = len(win.state.pp.workflow)
    win.save_workflow()
    assert target.exists() and "WORKFLOW_STEPS" in target.read_text()
    win.clear_recording()
    win.open_workflow()
    assert len(win.state.pp.workflow) == n
    win.undo_steps()
    assert win.state.pp.workflow == []


def test_recipe_with_bad_file_leaves_steps_alone(win, tmp_path, monkeypatch):
    bad = tmp_path / "bad.py"
    bad.write_text("raise RuntimeError('nope')")
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(bad), "")))
    errors = []
    win._error = lambda title, exc: errors.append(title)
    n = len(win.state.pp.workflow)
    win.open_workflow()
    assert len(win.state.pp.workflow) == n and errors


# -- folder runs (backend) -----------------------------------------------------

@pytest.fixture()
def folder(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    shutil.copy(DATA / "XRD" / "schema1.5_scan.XRDML", src / "a.xrdml")
    shutil.copy(DATA / "XRD" / "repeated_scans.xrdml", src / "b.xrdml")
    (src / "c.xrdml").write_text("not xml at all")
    (src / "._hidden.xrdml").write_text("junk")
    return src


@pytest.fixture()
def steps():
    from physplot import PhysPlot

    pp = PhysPlot()
    return list(pp.workflow)


def test_list_input_files_skips_hidden(folder, steps):
    from physplot.bulk import list_input_files

    assert [p.name for p in list_input_files(steps, folder)] == ["a.xrdml", "b.xrdml", "c.xrdml"]


def test_report_continues_after_a_failure(folder, steps, tmp_path):
    from physplot.bulk import run_folder_report, write_report

    out = tmp_path / "out"
    report = run_folder_report(steps, folder, out)
    assert [r["status"] for r in report] == ["ok", "ok", "failed"]
    assert "not a readable" in report[2]["error"] and report[2]["output"] is None
    assert (out / "a").is_dir() and (out / "b").is_dir() and not (out / "c").exists()
    summary = write_report(report, out).read_text()
    assert summary.splitlines()[0] == "file,status,error,output" and "c.xrdml,failed" in summary


def test_report_can_stop_at_the_first_failure(folder, steps, tmp_path):
    from physplot.bulk import run_folder_report

    (folder / "a.xrdml").write_text("also broken")
    report = run_folder_report(steps, folder, tmp_path / "out", stop_on_error=True)
    assert [r["status"] for r in report] == ["failed", "cancelled", "cancelled"]


def test_dry_run_writes_nothing(folder, steps, tmp_path):
    from physplot.bulk import run_folder_report

    report = run_folder_report(steps, folder, None)
    assert [r["status"] for r in report] == ["ok", "ok", "failed"] and all(r["output"] is None for r in report)
    assert list(tmp_path.glob("out*")) == []


def test_progress_and_cancel(folder, steps, tmp_path):
    from physplot.bulk import run_folder_report

    seen = []
    report = run_folder_report(steps, folder, tmp_path / "out",
                               progress=lambda i, n, p: (seen.append((i, n, p.name)), i < 1)[1])
    assert seen[0] == (0, 3, "a.xrdml") and [r["status"] for r in report] == ["ok", "cancelled", "cancelled"]


def test_subset_of_files(folder, steps, tmp_path):
    from physplot.bulk import run_folder_report

    report = run_folder_report(steps, folder, tmp_path / "out", files=[folder / "b.xrdml"])
    assert [r["file"].name for r in report] == ["b.xrdml"] and report[0]["status"] == "ok"


def test_wrong_column_names_are_reported_not_fatal(win, tmp_path):
    from physplot.bulk import run_folder_report

    src = tmp_path / "csvs"
    src.mkdir()
    (src / "good.csv").write_text("Time,Voltage,Error,Group\n1,2,0.1,A\n2,4,0.2,A\n")
    (src / "other.csv").write_text("a,b\n1,2\n2,4\n")
    report = run_folder_report(list(win.state.pp.workflow), src, tmp_path / "out")
    status = {r["file"].name: r for r in report}
    assert status["good.csv"]["status"] == "ok"
    assert status["other.csv"]["status"] == "failed" and "Available columns" in status["other.csv"]["error"]


# -- folder runs (window) ------------------------------------------------------

def test_folder_dialog_lists_checks_and_runs(win, folder, tmp_path):
    from physplot_gui.widgets.folder_run import FolderRunDialog

    src = tmp_path / "csv_in"
    src.mkdir()
    for name in ("one.csv", "two.csv"):
        (src / name).write_text("Time,Voltage,Error,Group\n1,2,0.1,A\n2,4,0.2,A\n3,6,0.2,B\n")
    (src / "bad.csv").write_text("x,y\n1,2\n")
    dialog = FolderRunDialog(win)
    dialog.show()
    assert not dialog.run_button.isEnabled() and not dialog.check_button.isEnabled()
    out = tmp_path / "results"
    dialog.set_folders(src, out)
    assert [dialog.files.item(i).text() for i in range(dialog.files.count())] == ["bad.csv", "one.csv", "two.csv"]
    assert dialog.run_button.isEnabled() and dialog.check_button.isEnabled()

    dialog.check_button.click()
    assert not out.exists()  # a check writes nothing
    assert "1 failed" in dialog.summary.text() and "2 would work" in dialog.summary.text()
    texts = [dialog.results.item(i).text() for i in range(dialog.results.count())]
    assert texts[0].startswith("bad.csv: failed") and texts[1] == "one.csv: would work"

    dialog.run_button.click()
    assert (out / "one").is_dir() and (out / "two").is_dir() and not (out / "bad").exists()
    assert "run_summary.csv" in dialog.summary.text() and (out / "run_summary.csv").exists()
    assert dialog.open_button.isEnabled()
    dialog.close()


def test_folder_dialog_untick_and_stop_on_failure(win, tmp_path):
    from physplot_gui.widgets.folder_run import FolderRunDialog

    src = tmp_path / "csv_in"
    src.mkdir()
    (src / "a_bad.csv").write_text("x,y\n1,2\n")
    (src / "b.csv").write_text("Time,Voltage,Error,Group\n1,2,0.1,A\n2,4,0.2,A\n")
    dialog = FolderRunDialog(win)
    dialog.set_folders(src, tmp_path / "out")
    dialog.keep_going.setChecked(False)
    dialog.run_button.click()
    assert [r["status"] for r in dialog.report] == ["failed", "cancelled"]
    assert "not run" in dialog.results.item(1).text()
    dialog._tick_all(False)
    assert not dialog.run_button.isEnabled()
    dialog.files.item(1).setCheckState(QtCore.Qt.CheckState.Checked)
    dialog.keep_going.setChecked(True)
    dialog.run_button.click()
    assert [r["status"] for r in dialog.report] == ["ok"] and (tmp_path / "out" / "b").is_dir()


def test_folder_dialog_without_steps(win, tmp_path):
    from physplot_gui.widgets.folder_run import FolderRunDialog

    win.clear_recording()
    dialog = FolderRunDialog(win)
    dialog.set_folders(tmp_path, tmp_path / "out")
    assert not dialog.run_button.isEnabled() and "no recorded steps" in dialog.summary.text()


def test_folder_dialog_empty_or_missing_folder(win, tmp_path):
    from physplot_gui.widgets.folder_run import FolderRunDialog

    dialog = FolderRunDialog(win)
    dialog.set_folders(tmp_path / "nowhere", tmp_path / "out")
    assert dialog.files.count() == 0 and not dialog.run_button.isEnabled()
    empty = tmp_path / "empty"
    empty.mkdir()
    dialog.set_folders(empty)
    assert dialog.files.count() == 0 and "No file" in dialog.summary.text()


def test_folder_dialog_stop_button(win, tmp_path):
    from physplot_gui.widgets.folder_run import FolderRunDialog

    src = tmp_path / "csv_in"
    src.mkdir()
    for name in ("a.csv", "b.csv", "c.csv"):
        (src / name).write_text("Time,Voltage,Error,Group\n1,2,0.1,A\n2,4,0.2,A\n")
    dialog = FolderRunDialog(win)
    dialog.set_folders(src, tmp_path / "out")
    original = dialog.progress.setValue

    def stop_after_first(value):
        original(value)
        if value == 1:
            dialog.cancel_button.click()

    dialog.progress.setValue = stop_after_first
    dialog.run_button.click()
    assert [r["status"] for r in dialog.report] == ["ok", "cancelled", "cancelled"]


def test_gallery_tile_opens_the_folder_window(win):
    win.rail.buttons["recipe"].click()
    chooser = win._recipe_panel
    _category(chooser, "Repeat")
    item, _ = _tile(chooser, "Do the same on a folder")
    chooser.grid.itemClicked.emit(item)
    assert chooser._folder_dialog.isVisible()
    chooser._folder_dialog.close()
