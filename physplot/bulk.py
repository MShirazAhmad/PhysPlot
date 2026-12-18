"""Bulk workflow execution."""

from __future__ import annotations

import logging
from pathlib import Path

from .api import PhysPlot
from .steps.load_data import LoadDataStep, load_input, plugin_load_step
from .workflow import load_workflow

MODULE_ID = "physplot.bulk"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-09-25-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

LOGGER = logging.getLogger(__name__)
TABULAR_SUFFIXES = {".csv", ".txt", ".dat", ".tsv", ".msa", ".xls", ".xlsx", ".xrdml"}


def run_folder(
    workflow,
    input_folder,
    output_folder,
    loader="auto",
    allow_column_number_fallback=False,
):
    steps = load_workflow(workflow) if not isinstance(workflow, list) else workflow
    # A sequence recorded on a plugin format (e.g. Rigaku .ras, via a loader plugin
    # or Auto Loader) processes files with that extension; otherwise the
    # built-in tabular formats.
    template = plugin_load_step(steps) or next(
        (step for step in steps if isinstance(step, LoadDataStep) and step.path), None
    )
    suffixes = TABULAR_SUFFIXES
    if template is not None and template.path and loader == "auto":
        suffix = Path(str(template.path)).suffix.lower()
        if template.loader_plugin or suffix not in TABULAR_SUFFIXES:
            suffixes = {suffix}
    input_folder = Path(input_folder)
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    results = []
    for path in sorted(input_folder.iterdir()):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        pp = PhysPlot()
        try:
            remaining = load_input(pp, path, steps, loader=loader)
            pp.run_workflow(remaining, allow_column_number_fallback=allow_column_number_fallback)
        except Exception as exc:
            LOGGER.exception("Workflow failed for %s", path)
            exc.input_path = path  # lets callers such as the GUI name the failing file
            raise
        dataset_output = output_folder / path.stem
        pp.export(dataset_output)
        results.append(dataset_output)
    return results


def list_input_files(workflow, input_folder, loader="auto") -> list[Path]:
    """The files of ``input_folder`` that :func:`run_folder` would process for ``workflow``, in name order."""
    steps = load_workflow(workflow) if not isinstance(workflow, list) else workflow
    template = plugin_load_step(steps) or next(
        (step for step in steps if isinstance(step, LoadDataStep) and step.path), None
    )
    suffixes = TABULAR_SUFFIXES
    if template is not None and template.path and loader == "auto":
        suffix = Path(str(template.path)).suffix.lower()
        if template.loader_plugin or suffix not in TABULAR_SUFFIXES:
            suffixes = {suffix}
    return [
        path
        for path in sorted(Path(input_folder).iterdir())
        if path.is_file() and path.suffix.lower() in suffixes and not path.name.startswith(("._", "."))
    ]


def run_folder_report(
    workflow,
    input_folder,
    output_folder=None,
    loader="auto",
    allow_column_number_fallback=True,
    files=None,
    stop_on_error=False,
    progress=None,
):
    """Run ``workflow`` over several files and report what happened to each.

    Unlike :func:`run_folder` a failing file does not end the run (unless ``stop_on_error``); it is
    recorded and the next file is tried. With ``output_folder=None`` nothing is written: a dry run
    that only checks every file.

    :param files: Paths to process; default every matching file of ``input_folder``.
    :param progress: Optional ``progress(index, total, path)`` called before each file; return
        ``False`` to cancel (the remaining files are reported as ``"cancelled"``).
    :returns: One dict per file: ``file``, ``status`` (``"ok"``, ``"failed"`` or ``"cancelled"``),
        ``error`` (text, empty when ok) and ``output`` (folder written, or ``None``).
    """
    steps = load_workflow(workflow) if not isinstance(workflow, list) else workflow
    paths = [Path(p) for p in files] if files is not None else list_input_files(steps, input_folder, loader)
    out_root = Path(output_folder) if output_folder else None
    if out_root is not None:
        out_root.mkdir(parents=True, exist_ok=True)
    report = []
    cancelled = False
    for index, path in enumerate(paths):
        if cancelled:
            report.append({"file": path, "status": "cancelled", "error": "", "output": None})
            continue
        if progress is not None and progress(index, len(paths), path) is False:
            cancelled = True
            report.append({"file": path, "status": "cancelled", "error": "", "output": None})
            continue
        pp = PhysPlot()
        try:
            remaining = load_input(pp, path, steps, loader=loader)
            pp.run_workflow(remaining, allow_column_number_fallback=allow_column_number_fallback)
            destination = None
            if out_root is not None:
                destination = out_root / path.stem
                pp.export(destination)
            report.append({"file": path, "status": "ok", "error": "", "output": destination})
        except Exception as exc:  # one bad file must not stop the others
            LOGGER.exception("Workflow failed for %s", path)
            report.append({"file": path, "status": "failed", "error": str(exc), "output": None})
            if stop_on_error:
                cancelled = True
    return report


def write_report(report, output_folder) -> Path:
    """Write ``run_summary.csv`` (file, status, error, output) into ``output_folder``."""
    import csv

    target = Path(output_folder) / "run_summary.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file", "status", "error", "output"])
        for row in report:
            writer.writerow([Path(row["file"]).name, row["status"], row["error"].replace("\n", " "), row["output"] or ""])
    return target
