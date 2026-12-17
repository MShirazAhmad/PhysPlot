"""A pipeline of calculations: columns and modules joined by wires, like a flow chart.

Nodes are either a **column** of the data or a **module** (any built-in or plugin transformation,
including the several-input / several-output ones of :mod:`multi_transforms`). A wire joins one
output port of a node to one input port of another. Running the pipeline in dependency order adds
one new column per module output and records ordinary workflow steps, so a saved sequence replays
it without the pipeline itself.

The model has no GUI imports; the editor in ``physplot_gui.widgets.pipeline_editor`` draws it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

MODULE_ID = "physplot.core.pipeline"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

#: Built-in modules that take a typed value, with the name of the parameter and its default.
VALUE_PARAMS = {"multiply": ("factor", 1.0), "divide": ("divisor", 1.0), "add": ("value", 0.0),
                "subtract": ("value", 0.0)}


@dataclass(frozen=True)
class ModuleSpec:
    """One module a pipeline can contain: what it needs, what it gives and its category."""

    name: str
    label: str
    inputs: tuple
    outputs: tuple
    category: str
    help: str = ""
    multi: bool = False


def module_specs() -> list[ModuleSpec]:
    """Every module: the single-column ones (built-in, then plugins), then the several-column ones."""
    from .multi_transforms import all_multi_transforms
    from .transformations import discover_plugin_transforms, list_transforms

    specs = []
    for name in list_transforms():
        specs.append(ModuleSpec(name, name.replace("_", " "), ("Column",), ("Result",), "Basic"))
    for entry in discover_plugin_transforms():
        module = entry["module"]
        declared_in = tuple(getattr(module, "INPUTS", None) or ())
        declared_out = tuple(getattr(module, "OUTPUTS", None) or ())
        if len(declared_in) >= 2 or len(declared_out) >= 2:
            continue  # listed below with the several-column modules
        doc = (module.__doc__ or "").strip().splitlines()
        specs.append(ModuleSpec(entry["name"], entry["display_name"], ("Column",), ("Result",), "Plugins",
                                doc[0] if doc else ""))
    for spec in all_multi_transforms():
        specs.append(ModuleSpec(spec.name, spec.label, tuple(spec.inputs), tuple(spec.outputs), spec.category,
                                spec.help, True))
    return specs


def find_spec(name: str) -> ModuleSpec:
    for spec in module_specs():
        if spec.name == name:
            return spec
    raise ValueError(f"Unknown module '{name}'.")


def run_single(name: str, series: pd.Series, params: dict) -> pd.Series:
    """The result of single-column module ``name`` for ``series``; ``params`` carries the typed value."""
    from .transformations import get_transform

    numbers = pd.to_numeric(series, errors="coerce")
    return get_transform(name)(numbers, **params)


class Pipeline:
    """Nodes and wires. Node ids are integers that stay fixed while the pipeline is edited."""

    def __init__(self):
        self.nodes: dict[int, dict] = {}
        self.edges: list[tuple[int, int, int, int]] = []  # (from node, from port, to node, to port)
        self._next = 1

    # building --------------------------------------------------------------------------------

    def add_column(self, column: str, pos=(0.0, 0.0)) -> int:
        node = self._new({"kind": "column", "column": str(column), "pos": list(pos)})
        return node

    def add_module(self, name: str, pos=(0.0, 0.0)) -> int:
        spec = find_spec(name)
        value = VALUE_PARAMS.get(name)
        return self._new({"kind": "module", "name": name, "pos": list(pos),
                          "value": value[1] if value else None, "outputs": [None] * len(spec.outputs)})

    def _new(self, node: dict) -> int:
        node_id = self._next
        self._next += 1
        self.nodes[node_id] = node
        return node_id

    def remove(self, node_id: int) -> None:
        self.nodes.pop(node_id, None)
        self.edges = [e for e in self.edges if node_id not in (e[0], e[2])]

    def connect(self, src: int, src_port: int, dst: int, dst_port: int) -> None:
        """Wire an output to an input. An input has one wire; a new one replaces the old."""
        if src == dst:
            raise ValueError("A module cannot be wired to itself.")
        if self.nodes[dst]["kind"] == "column":
            raise ValueError("A column is a start of the pipeline; it has no input.")
        if not 0 <= src_port < len(self.outputs_of(src)):
            raise ValueError("That output does not exist.")
        if not 0 <= dst_port < len(self.inputs_of(dst)):
            raise ValueError("That input does not exist.")
        previous = list(self.edges)
        self.edges = [e for e in self.edges if not (e[2] == dst and e[3] == dst_port)]
        self.edges.append((src, src_port, dst, dst_port))
        if self._has_cycle():
            self.edges = previous  # a refused wire must not remove the one it would have replaced
            raise ValueError("That wire would make a loop.")

    def disconnect(self, dst: int, dst_port: int) -> None:
        self.edges = [e for e in self.edges if not (e[2] == dst and e[3] == dst_port)]

    # structure -------------------------------------------------------------------------------

    def inputs_of(self, node_id: int) -> tuple:
        node = self.nodes[node_id]
        return () if node["kind"] == "column" else find_spec(node["name"]).inputs

    def outputs_of(self, node_id: int) -> tuple:
        node = self.nodes[node_id]
        return (node["column"],) if node["kind"] == "column" else find_spec(node["name"]).outputs

    def _has_cycle(self) -> bool:
        try:
            self.order()
        except ValueError:
            return True
        return False

    def order(self) -> list[int]:
        """Node ids with every wire's source before its target."""
        remaining = set(self.nodes)
        done: list[int] = []
        while remaining:
            ready = sorted(n for n in remaining if all(e[0] in done for e in self.edges if e[2] == n))
            if not ready:
                raise ValueError("The wires make a loop.")
            done.extend(ready)
            remaining -= set(ready)
        return done

    def source_of(self, node_id: int, port: int):
        for edge in self.edges:
            if edge[2] == node_id and edge[3] == port:
                return edge[0], edge[1]
        return None

    def problems(self) -> list[str]:
        """Plain-language reasons the pipeline cannot run yet (empty when it can)."""
        found = []
        if not any(n["kind"] == "module" for n in self.nodes.values()):
            return ["Add at least one module."]
        for node_id, node in self.nodes.items():
            if node["kind"] != "module":
                continue
            spec = find_spec(node["name"])
            for port, label in enumerate(spec.inputs):
                if self.source_of(node_id, port) is None:
                    found.append(f"'{spec.label}' needs a wire into “{label}”.")
        return found

    # running ---------------------------------------------------------------------------------

    def output_names(self, existing=()) -> dict[tuple[int, int], str]:
        """The new column name of every module output: the typed name, else a unique default."""
        taken = {str(c) for c in existing}
        names = {}
        for node_id in self.order():
            node = self.nodes[node_id]
            if node["kind"] != "module":
                continue
            spec = find_spec(node["name"])
            for port, label in enumerate(spec.outputs):
                wanted = (node.get("outputs") or [None] * len(spec.outputs))[port]
                if not wanted:
                    sources = [self.column_name(*self.source_of(node_id, p), names) for p in range(len(spec.inputs))
                               if self.source_of(node_id, p)]
                    wanted = f"{spec.label}({', '.join(sources)})" if len(spec.outputs) == 1 \
                        else f"{label} of {spec.label}({', '.join(sources)})"
                name, number = wanted, 2
                while name in taken:
                    name, number = f"{wanted} ({number})", number + 1
                taken.add(name)
                names[(node_id, port)] = name
        return names

    def expression(self, node_id: int, port: int = 0) -> str:
        """The function built along the wires, for example ``divide(m, multiply(d, t))`` (``f(x, g(y))``).

        A column is written by its name; a module by its short name with its inputs inside the brackets,
        a typed value after a semicolon (``multiply(d; 3)``); a missing wire shows as ``?``. A module
        with several outputs adds the output's name in square brackets.
        """
        node = self.nodes[node_id]
        if node["kind"] == "column":
            return node["column"]
        spec = find_spec(node["name"])
        parts = []
        for p in range(len(spec.inputs)):
            source = self.source_of(node_id, p)
            parts.append(self.expression(*source) if source else "?")
        text = f"{spec.name}({', '.join(parts)}"
        value = VALUE_PARAMS.get(node["name"])
        if value:
            text += f"; {node['value'] if node.get('value') is not None else value[1]:g}"
        text += ")"
        return text + (f"[{spec.outputs[port]}]" if len(spec.outputs) > 1 else "")

    def results(self) -> list[tuple[int, int]]:
        """Module outputs nothing is wired from: the pipeline's final results."""
        used = {(e[0], e[1]) for e in self.edges}
        return [(n, p) for n in self.order() if self.nodes[n]["kind"] == "module"
                for p in range(len(self.outputs_of(n))) if (n, p) not in used]

    def formulas(self) -> list[str]:
        """One line per final result: ``name = f(x, g(y))``."""
        names = self.output_names(())
        return [f"{names[key]} = {self.expression(*key)}" for key in self.results()]

    def column_name(self, node_id: int, port: int, names: dict) -> str:
        node = self.nodes[node_id]
        return node["column"] if node["kind"] == "column" else names[(node_id, port)]

    def preview(self, frame: pd.DataFrame, rows: int = 200):
        """Values on every wire from the first ``rows`` rows: ``({(node, port): array}, error or "")``."""
        values: dict[tuple[int, int], np.ndarray] = {}
        try:
            for node_id in self.order():
                node = self.nodes[node_id]
                if node["kind"] == "column":
                    if node["column"] not in frame.columns:
                        raise ValueError(f"Column '{node['column']}' is not in the data.")
                    values[(node_id, 0)] = pd.to_numeric(frame[node["column"]], errors="coerce") \
                        .to_numpy(dtype=float)[:rows]
                    continue
                spec = find_spec(node["name"])
                arrays = []
                for port in range(len(spec.inputs)):
                    source = self.source_of(node_id, port)
                    if source is None or source not in values:
                        raise ValueError(f"'{spec.label}' is missing an input.")
                    arrays.append(values[source])
                if spec.multi:
                    from .multi_transforms import get_multi_transform

                    results = get_multi_transform(spec.name).function(*arrays)
                else:
                    series = run_single(spec.name, pd.Series(arrays[0]), self._params(node))
                    results = (series.to_numpy(dtype=float),)
                for port, result in enumerate(results):
                    values[(node_id, port)] = np.asarray(result, dtype=float)
        except Exception as exc:
            return values, str(exc)
        return values, ""

    @staticmethod
    def _params(node: dict) -> dict:
        value = VALUE_PARAMS.get(node["name"])
        return {value[0]: node["value"] if node.get("value") is not None else value[1]} if value else {}

    def run(self, pp, keep_intermediate: bool = True) -> list[str]:
        """Add a new column for every module output to ``pp`` (recording workflow steps); return their names.

        With ``keep_intermediate=False`` the columns that only feed another module are deleted at the end
        (recorded as a delete-columns step, so a replay ends the same way) and only the final results are returned.
        """
        issues = self.problems()
        if issues:
            raise ValueError(" ".join(issues))
        names = self.output_names(pp.dataset.dataframe.columns)
        added = []
        for node_id in self.order():
            node = self.nodes[node_id]
            if node["kind"] != "module":
                continue
            spec = find_spec(node["name"])
            inputs = [self.column_name(*self.source_of(node_id, p), names) for p in range(len(spec.inputs))]
            outputs = [names[(node_id, p)] for p in range(len(spec.outputs))]
            if spec.multi:
                pp.transform_many(inputs, spec.name, outputs)
            else:
                pp.transform(inputs[0], spec.name, output=outputs[0], **self._params(node))
            added.extend(outputs)
        if not keep_intermediate:
            used = {(e[0], e[1]) for e in self.edges}
            hidden = [names[key] for key in names if key in used]
            if hidden:
                from ..steps.delete_columns import DeleteColumnsStep

                numbers = [pp.dataset.get_column_number(c) for c in hidden]
                pp.delete_columns(hidden)
                pp.workflow.append(DeleteColumnsStep(columns=hidden, column_numbers=numbers))
                added = [c for c in added if c not in hidden]
        return added

    # saving ----------------------------------------------------------------------------------

    def to_json(self) -> str:
        return json.dumps({"nodes": {str(k): v for k, v in self.nodes.items()}, "edges": self.edges}, indent=1)

    @classmethod
    def from_json(cls, text: str) -> "Pipeline":
        data = json.loads(text)
        pipeline = cls()
        pipeline.nodes = {int(k): v for k, v in data["nodes"].items()}
        pipeline.edges = [tuple(e) for e in data["edges"]]
        pipeline._next = max(pipeline.nodes, default=0) + 1
        for node in pipeline.nodes.values():
            if node["kind"] == "module":
                find_spec(node["name"])  # fail early on a module that is no longer installed
        return pipeline
