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
import re
from dataclasses import dataclass
from pathlib import Path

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


CUSTOM_PREFIX = "my:"
MAX_NESTING = 12
_depth = 0


def custom_dir() -> Path:
    """Folder of the user's saved transformations (one ``.json`` per transformation)."""
    from ..user_paths import user_physplot_dir

    return user_physplot_dir() / "my_transformations"


def _slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", name.strip()).strip("_").lower()
    if not slug:
        raise ValueError("Give the transformation a name.")
    return slug


def list_custom() -> list[dict]:
    """Saved transformations: ``{"slug", "name", "help", "pipeline"}``, by name."""
    found = []
    folder = custom_dir()
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            Pipeline.from_json(json.dumps(data["pipeline"]), check_modules=False)
            found.append({"slug": path.stem, "name": data["name"], "help": data.get("help", ""),
                          "inputs": list(data["inputs"]), "outputs": list(data["outputs"]),
                          "pipeline": data["pipeline"]})
        except Exception:  # a damaged file must not break the palette
            continue
    return sorted(found, key=lambda d: d["name"].lower())


def delete_custom(slug: str) -> None:
    (custom_dir() / f"{slug}.json").unlink(missing_ok=True)


def save_custom(pipeline: "Pipeline", name: str, help: str = "") -> str:
    """Save ``pipeline`` as the reusable transformation ``name`` and return its module name (``my:<slug>``).

    Its inputs are the columns the pipeline starts from, its outputs the results nothing is wired from.
    It can then be used like any other module, including inside other pipelines.
    """
    slug = _slug(name)
    module = CUSTOM_PREFIX + slug
    problems = pipeline.problems()
    if problems:
        raise ValueError(" ".join(problems))
    if not pipeline.input_nodes() or not pipeline.results():
        raise ValueError("A transformation needs at least one input column and one result.")
    if any(n["kind"] == "module" and n["name"] == module for n in pipeline.nodes.values()):
        raise ValueError("A transformation cannot contain itself.")
    folder = custom_dir()
    folder.mkdir(parents=True, exist_ok=True)
    inputs = [pipeline.nodes[n]["column"] for n in pipeline.input_nodes()]
    # the labels are stored so that listing saved blocks never has to open the blocks inside them
    payload = {"name": name.strip(), "help": help.strip(), "inputs": inputs, "outputs": pipeline.result_labels(),
               "pipeline": json.loads(pipeline.to_json())}
    (folder / f"{slug}.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
    return module


def custom_spec(item: dict) -> "ModuleSpec":
    return ModuleSpec(CUSTOM_PREFIX + item["slug"], item["name"], tuple(item["inputs"]), tuple(item["outputs"]),
                      "My transformations", item["help"], True)


def custom_function(item: dict):
    """The saved pipeline as ``f(*arrays) -> tuple of arrays`` (one array per input, per result)."""
    inner = Pipeline.from_json(json.dumps(item["pipeline"]), check_modules=False)
    names = [inner.nodes[n]["column"] for n in inner.input_nodes()]

    def run(*arrays):
        global _depth
        if _depth >= MAX_NESTING:
            raise ValueError("Transformations contain each other in a loop.")
        _depth += 1
        try:
            frame = pd.DataFrame(dict(zip(names, arrays)))
            values, error = inner.preview(frame, rows=len(arrays[0]))
            if error:
                raise ValueError(error)
            return tuple(values[key] for key in inner.results())
        finally:
            _depth -= 1

    return run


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
        from .transformations import plugin_category, plugin_short_name

        specs.append(ModuleSpec(entry["name"], plugin_short_name(entry["display_name"]), ("Column",), ("Result",),
                                plugin_category(entry["display_name"], module),
                                doc[0] if doc else ""))
    for spec in all_multi_transforms():
        if spec.name.startswith(CUSTOM_PREFIX):
            continue  # added below with their own spec
        specs.append(ModuleSpec(spec.name, spec.label, tuple(spec.inputs), tuple(spec.outputs), spec.category,
                                spec.help, True))
    for item in list_custom():
        specs.append(custom_spec(item))
    return specs


def is_plugin(name: str) -> bool:
    """True for a module that comes from a plugin file (its category may be a domain such as ``XRD``)."""
    from .transformations import discover_plugin_transforms

    return any(entry["name"] == name for entry in discover_plugin_transforms())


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

    def add_constant(self, value: float, label: str = "n", pos=(0.0, 0.0)) -> int:
        """A fixed number as a block (``num = 4``); it feeds every row with the same value."""
        return self._new({"kind": "constant", "value": float(value), "label": str(label), "pos": list(pos)})

    def add_import(self, path: str = "", pos=(0.0, 0.0)) -> int:
        """Where the data comes from. Optional: without it the data already in the table is used."""
        return self._new({"kind": "import", "path": str(path), "pos": list(pos)})

    def add_export(self, path: str = "", pos=(0.0, 0.0)) -> int:
        """Saves the whole table (original and new columns) to ``path`` (.csv or .xlsx) when the pipeline runs."""
        return self._new({"kind": "export", "path": str(path), "pos": list(pos)})

    def add_plot(self, plot_type: str = "scatter_line", pos=(0.0, 0.0)) -> int:
        """Optional: draws one column against another (X and Y inputs) after the calculations."""
        return self._new({"kind": "plot", "plot_type": plot_type, "pos": list(pos)})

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
        self._prune_hidden()

    def connect(self, src: int, src_port: int, dst: int, dst_port: int) -> None:
        """Wire an output to an input. An input has one wire; a new one replaces the old."""
        if src == dst:
            raise ValueError("A module cannot be wired to itself.")
        if self.nodes[dst]["kind"] not in ("module", "plot"):
            raise ValueError("A column or a number is a start of the pipeline; it has no input.")
        if self.nodes[src]["kind"] in ("import", "export", "plot"):
            raise ValueError("That block has no output to wire from.")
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
        self._prune_hidden()

    def disconnect(self, dst: int, dst_port: int) -> None:
        self.edges = [e for e in self.edges if not (e[2] == dst and e[3] == dst_port)]
        self._prune_hidden()

    def set_input_column(self, node_id: int, port: int, column: str | None) -> None:
        """Feed input ``port`` of a block from a column of the data (picked on the block), instead of a wire.

        ``None`` or an empty name clears the input. Behind the scenes the column is a hidden column block, so
        everything else (formulas, running, saving) treats it like any wired column.
        """
        if self.nodes[node_id]["kind"] not in ("module", "plot"):
            raise ValueError("That block has no inputs.")
        if not 0 <= port < len(self.inputs_of(node_id)):
            raise ValueError("That input does not exist.")
        self.edges = [e for e in self.edges if not (e[2] == node_id and e[3] == port)]
        if column:
            hidden = self._new({"kind": "column", "column": str(column), "pos": [0.0, 0.0], "hidden": True})
            self.edges.append((hidden, 0, node_id, port))
        self._prune_hidden()

    def input_column(self, node_id: int, port: int) -> str | None:
        """The column picked for this input, or ``None`` when it is wired from a block (or empty)."""
        source = self.source_of(node_id, port)
        if source is not None and self.nodes[source[0]].get("hidden"):
            return self.nodes[source[0]]["column"]
        return None

    def _prune_hidden(self) -> None:
        used = {e[0] for e in self.edges}
        for node_id in [n for n, v in self.nodes.items() if v.get("hidden") and n not in used]:
            del self.nodes[node_id]

    # structure -------------------------------------------------------------------------------

    def inputs_of(self, node_id: int) -> tuple:
        node = self.nodes[node_id]
        if node["kind"] == "plot":
            return ("X axis", "Y axis")
        return find_spec(node["name"]).inputs if node["kind"] == "module" else ()

    def outputs_of(self, node_id: int) -> tuple:
        node = self.nodes[node_id]
        if node["kind"] == "module":
            return find_spec(node["name"]).outputs
        if node["kind"] in ("import", "export", "plot"):
            return ()
        return (node["column"] if node["kind"] == "column" else node["label"],)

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
        if not any(n["kind"] in ("module", "plot", "export") for n in self.nodes.values()):
            return ["Add at least one calculation, plot or export block."]
        for node_id, node in self.nodes.items():
            if node["kind"] == "plot":
                for port, label in enumerate(("X axis", "Y axis")):
                    if self.source_of(node_id, port) is None:
                        found.append(f"The plot needs a wire or a column into “{label}”.")
                continue
            if node["kind"] == "export" and not node.get("path"):
                found.append("The export block needs a file to save to.")
                continue
            if node["kind"] != "module":
                continue
            spec = find_spec(node["name"])
            for port, label in enumerate(spec.inputs):
                if self.source_of(node_id, port) is None:
                    found.append(f"'{spec.label}' needs a wire or a column into “{label}”.")
        return found

    # running ---------------------------------------------------------------------------------

    def output_names(self, existing=()) -> dict[tuple[int, int], str]:
        """The new column name of every module output: the typed name, else a unique default."""
        taken = {str(c) for c in existing}
        names = {}
        for node_id in self.order():
            node = self.nodes[node_id]
            if node["kind"] == "constant":
                name, number = node["label"], 2
                while name in taken:
                    name, number = f"{node['label']} ({number})", number + 1
                taken.add(name)
                names[(node_id, 0)] = name
                continue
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
        if node["kind"] == "constant":
            return node["label"]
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

    def input_nodes(self) -> list[int]:
        """One column node per distinct column the pipeline starts from, in node order."""
        seen, nodes = set(), []
        for node_id in sorted(self.nodes):
            node = self.nodes[node_id]
            if node["kind"] == "column" and node["column"] not in seen:
                seen.add(node["column"])
                nodes.append(node_id)
        return nodes

    def result_labels(self) -> list[str]:
        """Names of the final results (module name, plus the output's name when a module has several)."""
        labels = []
        for node_id, port in self.results():
            spec = find_spec(self.nodes[node_id]["name"])
            labels.append(spec.label if len(spec.outputs) == 1 else f"{spec.outputs[port]} of {spec.label}")
        return labels

    def formula(self, node_id: int, port: int = 0, latex: bool = False) -> tuple:
        """The function built along the wires, printed as maths: ``((4 ÷ 3) × (m + d)^2, one_piece)``."""
        from .formulas import render

        node = self.nodes[node_id]
        if node["kind"] == "column":
            return node["column"], True
        if node["kind"] == "constant":
            return f"{node['value']:g}", True
        spec = find_spec(node["name"])
        operands = []
        for p in range(len(spec.inputs)):
            source = self.source_of(node_id, p)
            operands.append(self.formula(*source, latex=latex) if source else ("?", True))
        return render(node["name"], operands, self._params(node), spec.label, port, latex, spec.outputs)

    def formulas_text(self, latex: bool = False) -> list[str]:
        """One printed equation per final result: ``result = (4 ÷ 3) × (m + d)^2``."""
        lines = []
        results = self.results()
        for number, (node_id, port) in enumerate(results, start=1):
            given = (self.nodes[node_id].get("outputs") or [None] * (port + 1))[port]
            left = given or ("result" if len(results) == 1 else f"result {number}")
            lines.append(f"{left} = {self.formula(node_id, port, latex)[0]}")
        return lines

    def results(self) -> list[tuple[int, int]]:
        """Module outputs nothing is wired from: the pipeline's final results."""
        used = {(e[0], e[1]) for e in self.edges if self.nodes[e[2]]["kind"] == "module"}
        return [(n, p) for n in self.order() if self.nodes[n]["kind"] == "module"
                for p in range(len(self.outputs_of(n))) if (n, p) not in used]

    def formulas(self) -> list[str]:
        """One line per final result: ``name = f(x, g(y))``."""
        names = self.output_names(())
        return [f"{names[key]} = {self.expression(*key)}" for key in self.results()]

    def column_name(self, node_id: int, port: int, names: dict) -> str:
        node = self.nodes[node_id]
        return node["column"] if node["kind"] == "column" else names[(node_id, port)]

    def preview(self, frame: pd.DataFrame, rows: int = 100000):
        """Values on every wire, computed on up to ``rows`` rows (whole patterns, so peak finders see their peaks): ``({(node, port): array}, error or "")``."""
        values: dict[tuple[int, int], np.ndarray] = {}
        try:
            for node_id in self.order():
                node = self.nodes[node_id]
                if node["kind"] in ("import", "export", "plot"):
                    continue
                if node["kind"] == "constant":
                    values[(node_id, 0)] = np.full(min(len(frame), rows), node["value"], dtype=float)
                    continue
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
        constants = []
        for node_id in self.order():
            node = self.nodes[node_id]
            if node["kind"] == "constant" and any(e[0] == node_id for e in self.edges):
                pp.calculate(repr(node["value"]), names[(node_id, 0)])
                constants.append(names[(node_id, 0)])
                continue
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
        added = constants + added if keep_intermediate else added
        if not keep_intermediate:
            used = {(e[0], e[1]) for e in self.edges if self.nodes[e[2]]["kind"] == "module"}
            hidden = constants + [names[key] for key in names if key in used and key in names
                                  and names[key] not in constants]
            if hidden:
                from ..steps.delete_columns import DeleteColumnsStep

                numbers = [pp.dataset.get_column_number(c) for c in hidden]
                pp.delete_columns(hidden)
                pp.workflow.append(DeleteColumnsStep(columns=hidden, column_numbers=numbers))
                added = [c for c in added if c not in hidden]
        return added

    def import_path(self) -> str:
        """The file named by the import block ('' when there is none or it names no file)."""
        return next((n["path"] for n in self.nodes.values() if n["kind"] == "import" and n.get("path")), "")

    def plots(self, names: dict | None = None) -> list[tuple[str, str, str]]:
        """``(plot type, X column, Y column)`` of every plot block; ``names`` maps module outputs to columns."""
        names = names if names is not None else self.output_names(())
        found = []
        for node_id in self.order():
            node = self.nodes[node_id]
            if node["kind"] == "plot":
                x = self.column_name(*self.source_of(node_id, 0), names)
                y = self.column_name(*self.source_of(node_id, 1), names)
                found.append((node["plot_type"], x, y))
        return found

    def export_to(self, frame: pd.DataFrame) -> list[str]:
        """Write ``frame`` to every export block's file (.csv, .tsv or .xlsx) and return the paths written."""
        written = []
        for node in self.nodes.values():
            if node["kind"] != "export" or not node.get("path"):
                continue
            path = Path(node["path"]).expanduser()
            path.parent.mkdir(parents=True, exist_ok=True)
            suffix = path.suffix.lower()
            if suffix in (".xlsx", ".xls"):
                frame.to_excel(path, index=False)
            elif suffix == ".tsv":
                frame.to_csv(path, sep="\t", index=False)
            else:
                frame.to_csv(path.with_suffix(".csv") if not suffix else path, index=False)
            written.append(str(path))
        return written

    # saving ----------------------------------------------------------------------------------

    def to_json(self) -> str:
        return json.dumps({"nodes": {str(k): v for k, v in self.nodes.items()}, "edges": self.edges}, indent=1)

    @classmethod
    def from_json(cls, text: str, check_modules: bool = True) -> "Pipeline":
        data = json.loads(text)
        pipeline = cls()
        pipeline.nodes = {int(k): v for k, v in data["nodes"].items()}
        pipeline.edges = [tuple(e) for e in data["edges"]]
        pipeline._next = max(pipeline.nodes, default=0) + 1
        for node in pipeline.nodes.values():
            if check_modules and node["kind"] == "module":
                find_spec(node["name"])  # fail early on a module that is no longer installed
        return pipeline
