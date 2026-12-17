"""Public backend API for PhysPlot."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .core.edits import apply_edits
from .core.units import apply_text_overrides, format_figure_units
from .core.formula import evaluate_formula
from .execution import STATUS_OK, SnapshotStore, StepResult, execute_steps
from .core.data_warnings import warn_new_nonfinite
from .core.transformations import get_transform
from .loaders import get_loader
from .plotting_modules import PlotterRegistry
from .plotting_modules.utils import orient_reversed_axes
from .plotting_modules.fit_overlay import apply_lsq_fit_overlay
from .steps.calculate_column import CalculateColumnStep
from .steps.delete_columns import DeleteColumnsStep
from .steps.delete_rows import DeleteRowsStep
from .steps.load_data import LoadDataStep
from .steps.plot_module import PlotModuleStep
from .steps.rename_column import RenameColumnStep
from .steps.set_cell_value import SetCellValueStep
from .steps.set_role import SetRoleStep
from .steps.transform_column import TransformColumnStep
from .steps.transform_columns import TransformColumnsStep

MODULE_ID = "physplot.api"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-05-30-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"


def _printed_formula(function_name: str, sources: list[str], params: dict, port: int, spec=None) -> str | None:
    """The function as maths (``Mass ÷ Diameter``) for a derived column's metadata; ``None`` if it cannot be printed."""
    try:
        from .core.formulas import render

        label = spec.label if spec is not None else None
        if label is None:
            from .core.transformations import find_plugin_transform

            entry = find_plugin_transform(function_name) if function_name not in ("log", "log10") else None
            label = entry["display_name"] if entry else function_name
        outputs = tuple(spec.outputs) if spec is not None else ()
        return render(function_name, [(c, True) for c in sources], params, label, port, False, outputs)[0]
    except Exception:
        return None


class PhysPlot:
    """Package-first backend facade for loading, transforming, fitting, and exporting data."""

    def __init__(self):
        self.dataset = None
        self.workflow: list = []
        self.fit_result = None
        self.last_figure = None
        self.last_plot_path = None
        self.recording = False
        self.last_results: list[StepResult] = []
        self._snapshots = SnapshotStore()

    def load(self, path, loader="auto", dataset_name=None):
        self.dataset = get_loader(loader).load(path, dataset_name=dataset_name)
        return self.dataset

    def set_roles(self, record=True, **roles):
        """Assign column roles; recorded as a ``SetRoleStep`` so replays keep them."""
        self._require_dataset()
        role_names = {
            "x": "X",
            "y": "Y",
            "xerr": "X Error",
            "x_error": "X Error",
            "yerr": "Y Error",
            "y_error": "Y Error",
            "group": "Group",
            "label": "Label",
            "batch_key": "Batch Key",
            "fit_weight": "Fit Weight",
            "y2": "Y2",
            "z": "Z",
            "u": "U",
            "v": "V",
            "w": "W",
            "ignore": "Ignore",
        }
        for role, column_reference in roles.items():
            if column_reference is not None:
                self.dataset.set_role(column_reference, role_names.get(role.lower(), role))
        if record:
            self.workflow.append(SetRoleStep({role: column for role, column in roles.items() if column is not None}))
        return self

    def transform(self, input_column, function_name, output=None, record=True, **params):
        self._require_dataset()
        source_column = self.dataset.resolve_column(input_column)
        source_number = self.dataset.get_column_number(source_column)
        output = output or f"{source_column}_{function_name}"
        transform = get_transform(function_name)
        source_values = pd.to_numeric(self.dataset.dataframe[source_column], errors="coerce")
        if not source_values.notna().any():
            raise ValueError(f"Column '{source_column}' does not contain numeric values for transformation.")
        values = transform(source_values, **params)
        warn_new_nonfinite(source_values, values, function_name, output)
        metadata = {
            "title": output,
            "source_label": output,
            "column_number": len(self.dataset.dataframe.columns) + 1,
            "unit": None,
            "dtype": str(pd.Series(values).dtype),
            "suggested_role": "Ignore",
            "derived": True,
            "source_columns": [source_column],
            "source_column_numbers": [source_number],
            "transformation": {"function": function_name, "params": dict(params)},
            "formula": _printed_formula(function_name, [source_column], dict(params), 0),
        }
        self.dataset.add_column(output, values, metadata)
        output_number = self.dataset.get_column_number(output)
        self.dataset.column_metadata[output]["column_number"] = output_number
        if record:
            self.workflow.append(
                TransformColumnStep(
                    input_column=source_column,
                    input_column_number=source_number,
                    function_name=function_name,
                    output=output,
                    output_column_number=output_number,
                    params=dict(params),
                )
            )
        return self.dataset.dataframe[output]

    def transform_many(self, input_columns, function_name, outputs, record=True):
        """Run a transformation with several input and/or output columns (see ``multi_transforms``).

        ``input_columns`` are column references (one per input the function names), ``outputs`` the
        names of the new columns (one per output). Returns the new columns as a list of Series.
        """
        from .core.multi_transforms import get_multi_transform

        self._require_dataset()
        spec = get_multi_transform(function_name)
        if len(input_columns) != len(spec.inputs):
            raise ValueError(f"'{spec.label}' needs {len(spec.inputs)} input column(s): {', '.join(spec.inputs)}.")
        if len(outputs) != len(spec.outputs):
            raise ValueError(f"'{spec.label}' gives {len(spec.outputs)} output column(s): {', '.join(spec.outputs)}.")
        if len({str(o) for o in outputs}) != len(outputs) or any(not str(o).strip() for o in outputs):
            raise ValueError("Give every output column its own, non-empty name.")
        sources = [self.dataset.resolve_column(ref) for ref in input_columns]
        numbers = [self.dataset.get_column_number(c) for c in sources]
        arrays = []
        for column in sources:
            values = pd.to_numeric(self.dataset.dataframe[column], errors="coerce")
            if not values.notna().any():
                raise ValueError(f"Column '{column}' does not contain numeric values for transformation.")
            arrays.append(values.to_numpy(dtype=float, copy=True))
        try:
            results = spec.function(*arrays)
        except (Exception, SystemExit) as exc:
            raise RuntimeError(f"Transformation '{spec.label}' failed: {type(exc).__name__}: {exc}") from exc
        if len(results) != len(outputs):
            raise ValueError(f"'{spec.label}' returned {len(results)} column(s); expected {len(outputs)}.")
        index = self.dataset.dataframe.index
        added = []
        for name, result in zip(outputs, results):
            result = np.asarray(result, dtype=float)
            if result.shape != (len(index),):
                raise ValueError(f"'{spec.label}' returned an array of shape {result.shape}; one value per row is needed.")
            values = pd.Series(result, index=index)
            warn_new_nonfinite(pd.Series(arrays[0], index=index), values, function_name, name)
            self.dataset.add_column(name, values, {
                "title": name, "source_label": name,
                "column_number": len(self.dataset.dataframe.columns) + 1, "unit": None,
                "dtype": str(values.dtype), "suggested_role": "Ignore", "derived": True,
                "source_columns": list(sources), "source_column_numbers": list(numbers),
                "transformation": {"function": function_name, "params": {}},
                "formula": _printed_formula(function_name, list(sources), {}, len(added), spec),
            })
            self.dataset.column_metadata[name]["column_number"] = self.dataset.get_column_number(name)
            added.append(self.dataset.dataframe[name])
        if record:
            self.workflow.append(TransformColumnsStep(input_columns=sources, input_column_numbers=numbers,
                                                      function_name=function_name, outputs=list(outputs)))
        return added

    def calculate(self, formula: str, output: str, record=True):
        self._require_dataset()
        values, normalized_formula, source_columns, source_numbers = evaluate_formula(self.dataset, formula)
        metadata = {
            "title": output,
            "source_label": output,
            "column_number": len(self.dataset.dataframe.columns) + 1,
            "unit": None,
            "dtype": str(pd.Series(values).dtype),
            "suggested_role": "Ignore",
            "derived": True,
            "source_columns": source_columns,
            "source_column_numbers": source_numbers,
            "formula": normalized_formula,
            "formula_original": formula,
            "transformation": None,
        }
        self.dataset.add_column(output, values, metadata)
        output_number = self.dataset.get_column_number(output)
        if record:
            self.workflow.append(
                CalculateColumnStep(
                    formula=normalized_formula,
                    output=output,
                    formula_original=formula,
                    source_columns=source_columns,
                    source_column_numbers=source_numbers,
                    output_column_number=output_number,
                )
            )
        return self.dataset.dataframe[output]

    def describe_columns(self):
        self._require_dataset()
        return self.dataset.describe_columns()

    def get_column_metadata(self, column_reference):
        self._require_dataset()
        return self.dataset.get_column_metadata(column_reference)

    def rename_column(self, old_reference, new_name: str):
        self._require_dataset()
        return self.dataset.rename_column(old_reference, new_name)

    def set_cell_value(self, row_index: int, column_reference, value):
        self._require_dataset()
        self.dataset.set_cell_value(row_index, column_reference, value)
        return self

    def delete_rows(self, row_indices):
        self._require_dataset()
        self.dataset.delete_rows(row_indices)
        return self

    def delete_columns(self, column_references):
        self._require_dataset()
        self.dataset.delete_columns(column_references)
        return self

    def fit(self, kind="linear"):
        self._require_dataset()
        if kind != "linear":
            raise ValueError("Only linear fitting is currently available in the backend API.")
        x_col, y_col = self._role_column("X"), self._role_column("Y")
        x = self.dataset.dataframe[x_col].astype(float)
        y = self.dataset.dataframe[y_col].astype(float)
        slope, intercept = np.polyfit(x, y, 1)
        self.fit_result = {"kind": kind, "x": x_col, "y": y_col, "slope": slope, "intercept": intercept}
        return self.fit_result

    def plot(self, mode="single", output=None):
        self._require_dataset()
        x_col, y_col = self._role_column("X"), self._role_column("Y")
        fig, ax = plt.subplots()
        ax.plot(self.dataset.dataframe[x_col], self.dataset.dataframe[y_col], marker="o", linestyle="-")
        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
        if self.fit_result:
            x = self.dataset.dataframe[x_col].astype(float)
            ax.plot(x, self.fit_result["slope"] * x + self.fit_result["intercept"], linestyle="--")
        if output is None:
            output = Path("outputs") / f"{self.dataset.name}_plot.png"
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output, dpi=150)
        plt.close(fig)
        self.last_plot_path = output
        return output

    def plot_with_module(self, plotter_id, plot_type=None, record=True, **config):
        """Render a plot through the modular plotter registry."""
        self._require_dataset()
        registry = PlotterRegistry.default()
        plotter = registry.get(plotter_id)
        # "text" holds titles and axis labels edited in the plot window; it is applied after
        # drawing and is not passed to the plotter.
        text_overrides = config.get("text") or {}
        style_edits = config.get("edits") or {}
        plotter_config = {key: value for key, value in config.items() if key not in ("text", "edits")}
        base_plot_type, plot_config = registry.resolve_plot_type(plotter_id, plot_type, plotter_config)
        figure = plotter.plot(self.dataset, plot_type=base_plot_type, config=plot_config)
        # Every plotter: an IR wavenumber or XPS binding-energy x axis falls to the right.
        orient_reversed_axes(figure, self.dataset.column_roles and next(
            (column for column, role in self.dataset.column_roles.items() if role == "X"), None
        ))
        format_figure_units(figure)  # units in axis labels: "(\mu A)" shows as μA
        fit_result = apply_lsq_fit_overlay(figure, self.dataset, config.get("lsq_fit"))
        apply_text_overrides(figure, text_overrides)
        apply_edits(figure, style_edits)  # right-click and floating-bar changes made earlier
        if fit_result is not None:
            self.fit_result = {
                "method": "lsq",
                "expression": config["lsq_fit"].get("expression"),
                "parameters": fit_result["parameters"],
            }
        elif isinstance(self.fit_result, dict) and self.fit_result.get("method") == "lsq":
            self.fit_result = None
        self.last_figure = figure
        if record:
            self.workflow.append(PlotModuleStep(plotter_id=plotter_id, plot_type=plot_type, config=dict(config)))
        return figure

    def export(self, output):
        self._require_dataset()
        output = Path(output)
        output.mkdir(parents=True, exist_ok=True)
        self.dataset.dataframe.to_csv(output / "data.csv", index=False)
        self.describe_columns().to_csv(output / "columns.csv", index=False)
        self.export_workflow(output / "workflow.py")
        if self.fit_result:
            pd.Series(self.fit_result).to_json(output / "fit.json")
        if self.last_figure is not None:
            self.last_figure.savefig(output / "plot.png", dpi=150)
        return output

    def export_workflow(self, path):
        """Write an importable and headless-runnable Python sequence file."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.workflow_script(), encoding="utf-8")
        return path

    def workflow_script(self) -> str:
        """Return the same runnable Python source used by ``export_workflow``."""
        steps_code = ",\n".join(_indent(step.to_code(), 4) for step in self.workflow)
        return (
            "\"\"\"PhysPlot sequence generated by the GUI.\n\n"
            "Edit WORKFLOW_STEPS directly, import build_workflow() in Python, or\n"
            "call run() from a notebook/script. For terminal batches, use:\n"
            "physplot run-workflow sequence.py --input data.csv --output outputs/run\n"
            "\"\"\"\n\n"
            "from __future__ import annotations\n\n"
            "from physplot import PhysPlot\n"
            "from physplot.steps import (\n"
            "    AssignGroupsStep,\n"
            "    CalculateColumnStep,\n"
            "    DeleteColumnsStep,\n"
            "    DeleteRowsStep,\n"
            "    LoadDataStep,\n"
            "    PlotModuleStep,\n"
            "    RenameColumnStep,\n"
            "    SetCellValueStep,\n"
            "    SetRoleStep,\n"
            "    TransformColumnStep,\n"
            "    TransformColumnsStep,\n"
            ")\n"
            "from physplot.steps.load_data import load_input\n\n"
            f"WORKFLOW_STEPS = [\n{steps_code}\n]\n\n"
            "def build_workflow():\n"
            "    \"\"\"Return a copy of the ordered GUI sequence steps.\"\"\"\n"
            "    return list(WORKFLOW_STEPS)\n\n"
            "def run(input_path=None, output_dir='outputs/sequence_run', loader='auto'):\n"
            "    \"\"\"Run the sequence headlessly and export data/metadata/plots.\"\"\"\n"
            "    pp = PhysPlot()\n"
            "    steps = build_workflow()\n"
            "    if input_path:\n"
            "        steps = load_input(pp, input_path, steps, loader=loader)\n"
            "    pp.run_workflow(steps, allow_column_number_fallback=True)\n"
            "    pp.export(output_dir)\n"
            "    return pp\n\n"
            "# Notebook/script usage:\n"
            "# pp = run()\n"
        )

    def start_recording(self):
        self.recording = True
        return self

    def stop_recording(self):
        self.recording = False
        return self

    def save_workflow(self, path):
        return self.export_workflow(path)

    def load_workflow(self, path):
        from .workflow import load_workflow as load_workflow_steps

        return load_workflow_steps(path)

    def run_bulk(self, workflow, input_folder, output_folder, **kwargs):
        from .bulk import run_folder

        return run_folder(workflow, input_folder, output_folder, **kwargs)

    def run_workflow(self, steps, allow_column_number_fallback=False):
        """Run steps in order and raise the first failure.

        Per-step outcomes are still recorded on ``last_results``. Use
        ``run_workflow_detailed`` to get results without raising and to keep
        resume points for ``rerun_from``.
        """
        execute_steps(
            self,
            steps,
            allow_column_number_fallback=allow_column_number_fallback,
            raise_on_error=True,
        )
        return self

    def run_workflow_detailed(
        self,
        steps,
        *,
        start_index=0,
        allow_column_number_fallback=False,
        raise_on_error=False,
        keep_snapshots=True,
    ) -> list[StepResult]:
        """Run steps and return one ``StepResult`` per step.

        Execution stops at the first failing step; that step is ``failed``
        and every later step is ``skipped``. With ``raise_on_error`` the
        failure is re-raised after ``last_results`` is set. With
        ``keep_snapshots`` the state before each executed step is saved so
        ``rerun_from`` can resume without replaying earlier steps.
        """
        snapshots = None
        if keep_snapshots:
            if start_index == 0:
                self._snapshots.clear()
            else:
                self._snapshots.discard_after(start_index)
            snapshots = self._snapshots
        return execute_steps(
            self,
            steps,
            start_index=start_index,
            allow_column_number_fallback=allow_column_number_fallback,
            raise_on_error=raise_on_error,
            snapshots=snapshots,
        )

    def insert_step(self, index, step):
        """Insert ``step`` into ``self.workflow`` before position ``index``.

        ``index`` may equal ``len(self.workflow)`` to append. Negative indices
        are rejected so positions stay unambiguous for the GUI.
        """
        if not 0 <= index <= len(self.workflow):
            raise IndexError(f"Cannot insert at position {index + 1} in a sequence of {len(self.workflow)} steps.")
        self.workflow.insert(index, step)
        return step

    def move_step(self, old_index, new_index):
        """Move the step at ``old_index`` so it ends up at ``new_index``."""
        count = len(self.workflow)
        if not 0 <= old_index < count or not 0 <= new_index < count:
            raise IndexError(f"Cannot move step {old_index + 1} to {new_index + 1} in a sequence of {count} steps.")
        step = self.workflow.pop(old_index)
        self.workflow.insert(new_index, step)
        return step

    def rerun_from(
        self,
        index,
        steps=None,
        *,
        allow_column_number_fallback=False,
        raise_on_error=False,
    ) -> list[StepResult]:
        """Restore the saved state before step ``index`` and run from there.

        ``steps`` defaults to ``self.workflow``. Steps before ``index`` must be
        unchanged since the run that saved the state; editing ``index`` or a
        later step is fine. If the exact resume point was evicted, the latest
        valid earlier one is used. Raises ``RuntimeError`` when no valid saved
        state exists, in which case run the whole sequence first.
        """
        steps = list(self.workflow if steps is None else steps)
        if not 0 <= index < len(steps):
            raise IndexError(f"Step {index + 1} does not exist in a sequence of {len(steps)} steps.")
        snapshot = self._snapshots.best_for(steps, index)
        if snapshot is None:
            raise RuntimeError(
                f"No saved state before step {index + 1}. Run the whole sequence first, "
                "or the steps before it have changed since the last run."
            )
        previous = {
            result.index: result
            for result in self.last_results
            if result.index < len(steps) and steps[result.index] is result.step
        }
        prior_results = [
            StepResult(i, steps[i], STATUS_OK, duration_s=previous[i].duration_s if i in previous else 0.0)
            for i in range(snapshot.index)
        ]
        self._snapshots.discard_after(snapshot.index)
        snapshot.restore_into(self)
        return execute_steps(
            self,
            steps,
            start_index=snapshot.index,
            allow_column_number_fallback=allow_column_number_fallback,
            raise_on_error=raise_on_error,
            snapshots=self._snapshots,
            prior_results=prior_results,
        )

    def get_active_dataset(self):
        self._require_dataset()
        return self.dataset

    def _role_column(self, role):
        for column, column_role in self.dataset.column_roles.items():
            if column_role == role:
                return column
        raise ValueError(f"No column has role {role!r}.")

    def _require_dataset(self):
        if self.dataset is None:
            raise RuntimeError("No dataset loaded.")


def _indent(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line else line for line in text.splitlines())
