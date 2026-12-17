"""The pipeline as one line of code per result, and back.

Every transformation has a function name (``normalize``, ``derivative``, ``xrd_peak_fit`` ...), so a
whole sequence can be written as ordinary function calls::

    plot(x, normalize(y))
    d = derivative(y, x)
    peaks = xrd_peak_fit(x, y)["Fitted peaks"]

``to_code`` writes a :class:`~physplot.core.pipeline.Pipeline` in this form (the Pipeline Builder shows
it) and ``from_code`` builds a pipeline from such text, so a sequence can be edited either on the
diagram or in the code line. A column is written by its name (or by ``x``, ``y`` ... when it holds
that role), a number is a number, and ``plot``, ``load`` and ``save`` are the plot, import and export
blocks. Nothing here imports the GUI.
"""

from __future__ import annotations

import ast
import difflib
import json
import keyword
import re

from .pipeline import CUSTOM_PREFIX, VALUE_PARAMS, Pipeline, find_spec, module_specs

MODULE_ID = "physplot.core.pipeline_code"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

PLOT, LOAD, SAVE = "plot", "load", "save"
RESERVED = {PLOT, LOAD, SAVE}
DEFAULT_PLOT = "scatter_line"
ROLE_WORDS = ("x", "y", "z", "y2", "u", "v", "w")
_IDENT = re.compile(r"[^\W\d]\w*", re.UNICODE)

#: Friendlier function names than the module keys give by themselves.
ALIASES = {
    "normalize_max": "normalize", "01_identity": "copy", "02_square": "square", "03_cube": "cube",
    "04_reciprocal": "reciprocal", "06_log": "ln", "07_exponential": "exp",
}


class CodeError(ValueError):
    """The code could not be understood; the message says where and what to write instead."""


def function_names() -> dict[str, str]:
    """``module key -> function name``, unique, lower case, letters, digits and underscores."""
    names, used = {}, set(RESERVED)
    specs = module_specs()
    for spec in [s for s in specs if not s.name.startswith("np_")] + [s for s in specs if s.name.startswith("np_")]:
        key = spec.name
        base = ALIASES.get(key)
        if base is None:
            base = key[len(CUSTOM_PREFIX):] if key.startswith(CUSTOM_PREFIX) else key
            base = re.sub(r"^\d+_", "", base)
        base = re.sub(r"\W+", "_", base, flags=re.UNICODE).strip("_").lower() or "f"
        if base[0].isdigit() or keyword.iskeyword(base):
            base = "f_" + base
        name, number = base, 2
        if key.startswith("np_"):
            base = name = key[3:] if key[3:] not in used else key  # a built-in has the plain name: keep the prefix
        while name in used:
            name, number = f"{base}_{number}", number + 1
        used.add(name)
        names[key] = name
    return names


def signature(spec) -> str:
    """How a module is called, for example ``normalize(column)`` or ``multiply(column, factor)``."""
    inputs = [re.sub(r"\W+", "_", re.sub(r"\s*\(.*\)$", "", str(i)).strip().lower()).strip("_") or "column"
              for i in spec.inputs]
    if spec.name in VALUE_PARAMS:
        inputs.append(VALUE_PARAMS[spec.name][0])
    return f"{function_names().get(spec.name, spec.name)}({', '.join(inputs)})"


# pipeline -> code ---------------------------------------------------------------------------------

def to_code(pipeline: Pipeline, columns=(), roles=None) -> str:
    """The pipeline as lines of code (see the module text). ``roles`` maps ``'x'``/``'y'`` ... to column names."""
    fnames = function_names()
    columns = {str(c) for c in columns}
    by_column = {}
    for role, column in (roles or {}).items():
        word = str(role).lower()
        if word in ROLE_WORDS and column and word not in columns:  # a column really named "x" keeps its name
            by_column.setdefault(str(column), word)
    reserved = set(fnames.values()) | RESERVED | set(ROLE_WORDS)

    def column_text(name: str) -> str:
        if name in by_column:
            return by_column[name]
        if _IDENT.fullmatch(name) and name not in reserved and not keyword.iskeyword(name):
            return name
        return json.dumps(name, ensure_ascii=False)

    def expr(node_id: int, port: int = 0) -> str:
        node = pipeline.nodes[node_id]
        if node["kind"] == "column":
            return column_text(node["column"])
        if node["kind"] == "constant":
            return f"{node['value']:g}"
        spec = find_spec(node["name"])
        parts = []
        for p in range(len(spec.inputs)):
            source = pipeline.source_of(node_id, p)
            parts.append(expr(*source) if source else "None")
        if node["name"] in VALUE_PARAMS:
            value = node.get("value")
            parts.append(f"{(value if value is not None else VALUE_PARAMS[node['name']][1]):g}")
        text = f"{fnames[node['name']]}({', '.join(parts)})"
        if len(spec.outputs) > 1 and port:
            text += f"[{json.dumps(spec.outputs[port], ensure_ascii=False)}]"
        return text

    lines = []
    for node in pipeline.nodes.values():
        if node["kind"] == "import" and node.get("path"):
            lines.append(f"{LOAD}({json.dumps(node['path'], ensure_ascii=False)})")
    plotted = {pipeline.source_of(n, p)[0] for n, v in pipeline.nodes.items() if v["kind"] == "plot" for p in (0, 1)
               if pipeline.source_of(n, p)}
    for node_id, port in pipeline.results():
        if node_id in plotted:
            continue
        given = (pipeline.nodes[node_id].get("outputs") or [None] * (port + 1))[port]
        left = f"{given} = " if given and _IDENT.fullmatch(given) and not keyword.iskeyword(given) else ""
        lines.append(left + expr(node_id, port))
    for node_id in pipeline.order():
        node = pipeline.nodes[node_id]
        if node["kind"] != "plot":
            continue
        args = []
        for p in (0, 1):
            source = pipeline.source_of(node_id, p)
            args.append(expr(*source) if source else "None")
        if node.get("plot_type") and node["plot_type"] != DEFAULT_PLOT:
            args.append(json.dumps(node["plot_type"]))
        lines.append(f"{PLOT}({', '.join(args)})")
    for node in pipeline.nodes.values():
        if node["kind"] == "export" and node.get("path"):
            lines.append(f"{SAVE}({json.dumps(node['path'], ensure_ascii=False)})")
    return "\n".join(lines)


# code -> pipeline ---------------------------------------------------------------------------------

class _Builder:
    def __init__(self, columns, roles):
        self.columns = [str(c) for c in columns]
        self.roles = {str(k).lower(): str(v) for k, v in (roles or {}).items() if v}
        self.pipeline = Pipeline()
        self.table = {name: key for key, name in function_names().items()}
        from .numpy_math import ALIASES as _np_aliases  # asin = arcsin, amax = max, ... (the NumPy page's aliases)

        fn_to_key = dict(self.table)
        for alias, target in _np_aliases.items():
            key = f"np_{target}"
            if alias not in self.table and key in function_names():
                self.table[alias] = key

    def fail(self, node, message: str):
        line = getattr(node, "lineno", None)
        raise CodeError(f"Line {line}: {message}" if line else message)

    # columns and values ----------------------------------------------------------------------------

    def column(self, node, name: str) -> str:
        if not self.columns:
            return name
        if name in self.columns:
            return name
        if name.lower() in self.roles and self.roles[name.lower()] in self.columns:
            return self.roles[name.lower()]
        key = lambda s: re.sub(r"\W+", "", s, flags=re.UNICODE).lower()  # noqa: E731
        matches = [c for c in self.columns if key(c) == key(name)]
        if len(matches) == 1:
            return matches[0]
        listed = ", ".join(self.columns[:8]) + (" ..." if len(self.columns) > 8 else "")
        self.fail(node, f"“{name}” is not a column. Columns: {listed}. Write a name with spaces in quotes.")

    def value(self, node):
        """``('col', name)``, ``('num', x)``, ``('out', node id, port)``, ``('none',)`` or ``('str', text)``."""
        if isinstance(node, ast.Constant):
            if node.value is None:
                return ("none",)
            if isinstance(node.value, bool):
                self.fail(node, "True and False are not numbers or columns.")
            if isinstance(node.value, (int, float)):
                return ("num", float(node.value))
            if isinstance(node.value, str):
                return ("str", node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            inner = self.value(node.operand)
            if inner[0] == "num":
                return ("num", -inner[1] if isinstance(node.op, ast.USub) else inner[1])
        if isinstance(node, ast.Name):
            return ("col", self.column(node, node.id))
        if isinstance(node, ast.Subscript):
            if not isinstance(node.value, ast.Call):
                self.fail(node, "[...] picks one result of a function, as in xrd_peak_fit(x, y)[\"Residual\"].")
            kind, node_id, port = self.call(node.value)
            if kind != "out":
                self.fail(node, "That has no results to pick from.")
            spec = find_spec(self.pipeline.nodes[node_id]["name"])
            pick = node.slice.value if isinstance(node.slice, ast.Constant) else None
            if isinstance(pick, int) and 0 <= pick < len(spec.outputs):
                return ("out", node_id, pick)
            if isinstance(pick, str):
                for index, label in enumerate(spec.outputs):
                    if label.lower() == pick.lower():
                        return ("out", node_id, index)
            self.fail(node, f"{self.fname(spec)} gives: {', '.join(spec.outputs)}. Write one of those in quotes.")
        if isinstance(node, ast.Call):
            return self.call(node)
        self.fail(node, "I could not read that. Use function calls such as plot(x, normalize(y)).")

    def fname(self, spec) -> str:
        return function_names().get(spec.name, spec.name)

    def feed(self, node, dst: int, port: int, ref) -> None:
        p = self.pipeline
        kind = ref[0]
        try:
            if kind == "col":
                p.set_input_column(dst, port, ref[1])
            elif kind == "str":
                p.set_input_column(dst, port, self.column(node, ref[1]))
            elif kind == "out":
                p.connect(ref[1], ref[2], dst, port)
            elif kind == "num":
                p.connect(p.add_constant(ref[1]), 0, dst, port)
        except ValueError as exc:
            self.fail(node, str(exc))

    # calls -----------------------------------------------------------------------------------------

    def call(self, node: ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            self.fail(node, "Write calls as name(column, column), without = inside the brackets.")
        name = node.func.id.lower()
        if name == PLOT:
            return self.plot(node)
        if name in (LOAD, SAVE):
            if len(node.args) != 1 or not (isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                self.fail(node, f'{name}("file name") takes one file name in quotes.')
            path = node.args[0].value
            (self.pipeline.add_import if name == LOAD else self.pipeline.add_export)(path)
            return ("done",)
        if name not in self.table:
            close = difflib.get_close_matches(name, list(self.table), n=3, cutoff=0.6)
            hint = f" Did you mean {', '.join(close)}?" if close else " Open the library to see the functions."
            self.fail(node, f"There is no function called “{node.func.id}”.{hint}")
        spec = find_spec(self.table[name])
        wants = len(spec.inputs)
        args = list(node.args)
        typed = None
        if spec.name in VALUE_PARAMS and len(args) == wants + 1:
            typed = self.value(args.pop())
            if typed[0] != "num":
                self.fail(node, f"{name} needs a number as its last value, as in {name}(y, 2).")
        if len(args) != wants:
            shown = ", ".join(re.sub(r"\s*\(.*\)$", "", str(i)).strip() for i in spec.inputs)
            self.fail(node, f"{name} takes {wants} column{'s' if wants != 1 else ''} ({shown}); you gave {len(args)}.")
        refs = [self.value(a) for a in args]
        node_id = self.pipeline.add_module(spec.name)
        if typed is not None:
            self.pipeline.nodes[node_id]["value"] = typed[1]
        for port, (arg, ref) in enumerate(zip(args, refs)):
            self.feed(arg, node_id, port, ref)
        return ("out", node_id, 0)

    def plot(self, node: ast.Call):
        if not 2 <= len(node.args) <= 3:
            self.fail(node, 'plot(x, y) takes two columns, and optionally the plot type in quotes: plot(x, y, "scatter").')
        kind = DEFAULT_PLOT
        args = list(node.args)
        if len(args) == 3:
            if not (isinstance(args[2], ast.Constant) and isinstance(args[2].value, str)):
                self.fail(node, "The third value of plot is the plot type in quotes.")
            kind = args.pop().value
        refs = [self.value(a) for a in args]
        node_id = self.pipeline.add_plot(kind)
        for port, (arg, ref) in enumerate(zip(args, refs)):
            self.feed(arg, node_id, port, ref)
        return ("plot", node_id, 0)

    def statement(self, stmt) -> None:
        if isinstance(stmt, ast.Pass):
            return
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, (ast.Call, ast.Subscript)):
            self.value(stmt.value)
            return
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            ref = self.value(stmt.value)
            if ref[0] != "out":
                self.fail(stmt, "A name = ... line needs a function call on the right, such as d = derivative(y, x).")
            outputs = self.pipeline.nodes[ref[1]].setdefault("outputs", [])
            while len(outputs) <= ref[2]:
                outputs.append(None)
            outputs[ref[2]] = stmt.targets[0].id
            return
        self.fail(stmt, "Each line is a call such as plot(x, normalize(y)), or name = call.")


def from_code(text: str, columns=(), roles=None) -> Pipeline:
    """Build a pipeline from code. Raises :class:`CodeError` with the line and what to write instead."""
    try:
        tree = ast.parse(text.strip("\n") or "pass")
    except SyntaxError as exc:
        raise CodeError(f"Line {exc.lineno}: this is not written as a function call ({exc.msg}). "
                        "Write calls like plot(x, normalize(y)).") from None
    builder = _Builder(columns, roles)
    for stmt in tree.body:
        builder.statement(stmt)
    return builder.pipeline
