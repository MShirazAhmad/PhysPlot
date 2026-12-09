"""UI test of PhysPlot on every file in ``test_data/``, with a screenshot at each step.

Run from the repository root::

    QT_QPA_PLATFORM=offscreen .venv/bin/python docs/test/run_ui_test.py

For every data file the script does what a user does in Simple Mode:

1. picks the loader (the one ``test_data/README.md`` names, else the Auto Loader) and
   imports the file -> screenshot of the main window with the table and its units row;
2. clicks a fitting plot in the plot gallery (a click draws at once) -> screenshot of the
   plot window.

Then, in Advanced Mode, it runs three bulk runs over the folder series (``batch/``,
``XRD/anneal_series/``, ``OES/``) with **Run Sequence** -> screenshot of each.

Screenshots go to ``docs/test/screenshots/``; ``docs/test/RESULTS.md`` lists every step
with its result. A step that fails is recorded as FAIL with the message, and the run
goes on.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SHOTS = HERE / "screenshots"
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from physplot.qt_compat import QtCore, QtWidgets  # noqa: E402

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
from physplot_gui.app.main_window import MainWindow  # noqa: E402
from physplot_gui.style.theme import APP_STYLESHEET  # noqa: E402

app.setStyleSheet(APP_STYLESHEET)
W, H = 1600, 980
DATA = ROOT / "test_data"

#: Loader per file, as test_data/README.md says; anything else uses the Auto Loader.
LOADERS = {
    "sample_nanoindentation.csv": "Nanoindentation Loader",
    "OES.HRF": "OES HRF Loader",
    "Thermal/tga_calcium_oxalate.txt": "TA Instruments TGA/DSC Loader",
    "AI_Examples/methylene_blue.uvs": "example:acme_uvvis_loader",
    "AI_Examples/methylene_blue_single_scan.uvs": "example:acme_uvvis_loader",
}
#: Plot to click per file (plotter id, plot type); others get a line or scatter plot.
PLOTS = {
    "sample_nanoindentation.csv": ("nanoindentation", "load_depth"),
    "sample_linear.csv": ("basic", "errorbar"),
    "sine_wave.csv": ("basic", "errorbar"),
    "EDS/smartquant_spot.csv": ("basic", "bar_categorical"),
    "XRD/origin_peak_fit.csv": ("basic", "bar_categorical"),
    "XRD/repeated_scans.xrdml": ("basic", "line"),
}
BULK_RUNS = [
    ("batch", "batch/sample_001.csv"),
    ("XRD/anneal_series", "XRD/anneal_series/tio2_400C.ras"),
    ("OES", "OES/spectrum_1.HRF"),
]

results: list[dict] = []


def pump(times: int = 20) -> None:
    for _ in range(times):
        app.processEvents()
        QtCore.QThread.msleep(5)


def shot(widget, name: str) -> str:
    pump()
    widget.grab().save(str(SHOTS / name))
    return f"screenshots/{name}"


def slug(relative: str) -> str:
    return relative.replace("/", "__").replace(" ", "_").replace(".", "_")


def new_window() -> MainWindow:
    window = MainWindow()
    window.open_in_figure_editor = False
    window.last_error = None
    window.resize(W, H)
    window.show()
    pump()
    return window


def close(window) -> None:
    for dialog in getattr(window, "_module_plot_dialogs", []):
        dialog.close()
    for editor in getattr(window, "_figure_editors", {}).values():
        editor.close()
    window.close()
    plt.close("all")
    pump(5)


def example_loader(name: str) -> dict:
    path = ROOT / "config" / "data_importers" / "examples" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {"display_name": getattr(module, "title", name), "path": path, "module": module, "name": name}


def loader_for(window, relative: str):
    choice = LOADERS.get(relative, "Auto Loader")
    if choice.startswith("example:"):
        return example_loader(choice.split(":", 1)[1]), choice.split(":", 1)[1] + " (example loader from config/data_importers/examples)"
    if choice == "Auto Loader":
        return "auto", "Auto Loader"
    entry = next(e for e in window.backend_loader_entries() if e["display_name"] == choice)
    return entry, choice


def plot_for(window, relative: str) -> tuple[str, str]:
    if relative in PLOTS:
        return PLOTS[relative]
    roles = window.state.roles
    rows = len(window.state.dataframe.index)
    if "X" in roles.values() and "Y" in roles.values():
        return ("basic", "line" if rows > 60 else "scatter_line")
    return ("basic", "line")


def prepare_roles(window, relative: str) -> None:
    """Set the roles a user would set for the chosen plot when the loader left them out."""
    frame = window.state.dataframe
    if relative in ("sample_linear.csv",) and "Error" in frame.columns:
        window.set_column_role("Error", "Y Error")
    if relative == "sine_wave.csv" and "sin_error" in frame.columns:
        window.set_column_role("sin_error", "Y Error")
    if relative == "EDS/smartquant_spot.csv":
        text = next((c for c in frame.columns if str(c).lower().startswith("element")), frame.columns[0])
        number = next((c for c in frame.columns if "wt" in str(c).lower() or "weight" in str(c).lower()), None)
        window.set_column_role(text, "Label")
        if number:
            window.set_column_role(number, "Y")
    if relative == "XRD/origin_peak_fit.csv":
        text = next((c for c in frame.columns if pd.to_numeric(frame[c], errors="coerce").isna().all()), frame.columns[0])
        numeric = {c: pd.to_numeric(frame[c], errors="coerce") for c in frame.columns if c != text}
        varying = [c for c, v in numeric.items() if v.notna().sum() > 1 and v.std() > 0]
        # The column that varies most (the peak areas), not a constant such as y0.
        number = max(varying, key=lambda c: numeric[c].std()) if varying else None
        window.set_column_role(text, "Label")
        if number:
            window.set_column_role(number, "Y")


def test_file(index: int, path: Path) -> None:
    relative = path.relative_to(DATA).as_posix()
    window = new_window()
    record = {"n": index, "file": relative}
    try:
        loader, loader_name = loader_for(window, relative)
        record["loader"] = loader_name
        started = time.perf_counter()
        ok = window.load_file(path, loader)
        record["load_s"] = f"{time.perf_counter() - started:.2f}"
        stem = f"{index:02d}_{slug(relative)}"
        record["table_png"] = shot(window, f"{stem}_1_table.png")
        if not ok:
            record["result"] = "FAIL (import)"
            record["message"] = str(window.last_error[1]) if window.last_error else "load_file returned False"
            return
        frame = window.state.dataframe
        record["rows"], record["columns"] = len(frame.index), len(frame.columns)
        record["roles"] = ", ".join(f"{c}: {r}" for c, r in window.state.roles.items() if r != "Ignore") or "-"
        prepare_roles(window, relative)
        plotter, plot_type = plot_for(window, relative)
        record["plot"] = f"{plotter}: {plot_type}"
        window.last_error = None
        panel = window.mode_manager.panels["Simple"]
        if not panel.gallery.click(plotter, plot_type):
            record["result"] = "FAIL (plot type not offered)"
            return
        if window.last_error:
            record["result"] = "FAIL (plot)"
            record["message"] = str(window.last_error[1])
            return
        dialog = window._module_plot_dialogs[-1]
        dialog.resize(900, 640)
        dialog.show()
        record["plot_png"] = shot(dialog, f"{stem}_2_plot.png")
        record["result"] = "PASS"
    except Exception as exc:  # recorded, the run goes on
        record["result"] = "FAIL (exception)"
        record["message"] = f"{type(exc).__name__}: {exc}"
    finally:
        results.append(record)
        close(window)
        print(f"{index:02d} {record.get('result')}  {relative}  {record.get('message', '')}")


def test_bulk(index: int, folder: str, first: str, output_root: Path) -> None:
    window = new_window()
    record = {"n": index, "file": f"{folder}/ (bulk run)", "loader": "sequence recorded on " + first}
    try:
        loader, _name = loader_for(window, first)
        assert window.load_file(DATA / first, loader), window.last_error
        window.mode_manager.panels["Simple"].gallery.click("basic", "line")
        for dialog in window._module_plot_dialogs:
            dialog.close()
        window.mode_manager.set_mode("Advanced")
        advanced = window.mode_manager.panels["Advanced"]
        advanced.tabs.setCurrentIndex(1)
        bulk = advanced.recorder.bulk
        out = output_root / slug(folder)
        bulk.input_folder.setText(str(DATA / folder))
        bulk.output_folder.setText(str(out))
        window.last_error = None
        started = time.perf_counter()
        bulk.run_button.click()
        record["load_s"] = f"{time.perf_counter() - started:.2f}"
        stem = f"{index:02d}_bulk_{slug(folder)}"
        record["table_png"] = shot(window, f"{stem}_1_run_sequence.png")
        exported = sorted(p.parent.name for p in out.glob("*/data.csv"))
        record["rows"] = len(exported)
        record["roles"] = "exported: " + ", ".join(exported)
        record["plot"] = "plot.png per file" if all((out / name / "plot.png").exists() for name in exported) else "-"
        if window.last_error or not exported:
            record["result"] = "FAIL (bulk)"
            record["message"] = str(window.last_error[1]) if window.last_error else "nothing exported"
        else:
            record["result"] = "PASS"
            first_plot = out / exported[0] / "plot.png"
            if first_plot.exists():
                shutil.copy(first_plot, SHOTS / f"{stem}_2_first_output_plot.png")
                record["plot_png"] = f"screenshots/{stem}_2_first_output_plot.png"
    except Exception as exc:
        record["result"] = "FAIL (exception)"
        record["message"] = f"{type(exc).__name__}: {exc}"
    finally:
        results.append(record)
        close(window)
        print(f"{index:02d} {record.get('result')}  {folder} bulk  {record.get('message', '')}")


def write_results() -> None:
    passed = sum(1 for r in results if r.get("result") == "PASS")
    lines = [
        "# UI test on every file in `test_data/`",
        "",
        "Made by `docs/test/run_ui_test.py` (headless Qt on macOS, PhysPlot window at "
        f"{W} x {H}). Each file is imported with the loader `test_data/README.md` names and "
        "plotted by one click in the plot gallery; the folder series are bulk-run from "
        "Advanced Mode > Run Sequence. Pictures are in `screenshots/`.",
        "",
        f"**{passed} of {len(results)} steps passed.**",
        "",
        "| # | File | Loader | Rows | Cols | Roles after import | Plot clicked | Result | Table | Plot |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        result = r.get("result", "?")
        if r.get("message"):
            result += f": {r['message']}".replace("|", "/").replace("\n", " ")
        table = f"[table]({r['table_png']})" if r.get("table_png") else ""
        plot = f"[plot]({r['plot_png']})" if r.get("plot_png") else ""
        lines.append(
            f"| {r['n']} | `{r['file']}` | {r.get('loader', '')} | {r.get('rows', '')} | {r.get('columns', '')} | "
            f"{str(r.get('roles', '')).replace('|', '/')} | {r.get('plot', '')} | {result} | {table} | {plot} |"
        )
    lines += ["", "## Screenshots", ""]
    for r in results:
        lines.append(f"### {r['n']}. `{r['file']}` ({r.get('result', '?')})")
        lines.append("")
        for key in ("table_png", "plot_png"):
            if r.get(key):
                lines.append(f"![{r['file']} {key[:-4]}]({r[key]})")
                lines.append("")
    (HERE / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    if SHOTS.exists():
        for old in SHOTS.glob("*.png"):
            old.unlink()
    SHOTS.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in DATA.rglob("*") if p.is_file() and p.name != "README.md" and not p.name.startswith("."))
    for index, path in enumerate(files, start=1):
        test_file(index, path)
    with tempfile.TemporaryDirectory() as output_root:
        for offset, (folder, first) in enumerate(BULK_RUNS, start=len(files) + 1):
            test_bulk(offset, folder, first, Path(output_root))
    write_results()
    passed = sum(1 for r in results if r.get("result") == "PASS")
    print(f"{passed} of {len(results)} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
