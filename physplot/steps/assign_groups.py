"""Workflow step that writes a group column from row ranges (Simple Mode's Group Setup)."""

from __future__ import annotations

import re

from .base import WorkflowStep
from .fields import field

MODULE_ID = "physplot.steps.assign_groups"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-09-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

_RANGE_RE = re.compile(r"^\s*(?P<name>.+?)\s*:\s*(?P<start>\d+)\s*(?:-|–|to)\s*(?P<stop>\d+|end)\s*$")


def parse_group_ranges(text: str) -> list[tuple[str, int, int | None]]:
    """Read ``"A: 1-4; B: 5-end"`` into ``[("A", 1, 4), ("B", 5, None)]`` (``None`` = last row)."""
    ranges = []
    for part in str(text).split(";"):
        if not part.strip():
            continue
        match = _RANGE_RE.match(part)
        if not match:
            raise ValueError(f"Group range {part.strip()!r} is not 'name: first-last'.")
        stop = None if match.group("stop") == "end" else int(match.group("stop"))
        start = int(match.group("start"))
        if start < 1 or (stop is not None and stop < start):
            raise ValueError(f"Group range {part.strip()!r}: rows start at 1 and first ≤ last.")
        ranges.append((match.group("name"), start, stop))
    if not ranges:
        raise ValueError("Give at least one group range, for example 'A: 1-4; B: 5-end'.")
    return ranges


def format_group_ranges(ranges) -> str:
    """Inverse of :func:`parse_group_ranges`."""
    return "; ".join(f"{name}: {start}-{'end' if stop is None else stop}" for name, start, stop in ranges)


class AssignGroupsStep(WorkflowStep):
    """Write group names into ``column`` by row range, e.g. ``"A: 1-4; B: 5-end"``.

    The column is created when missing. ``end`` means the last row, so the step also fits
    files with a different number of rows in Run Sequence. Rows in no range are left blank.
    """

    display_name = "Set Groups"

    def __init__(self, column, groups, enabled=True):
        self.column = column
        self.groups = groups if isinstance(groups, str) else format_group_ranges(groups)
        self.enabled = enabled

    def labels(self, rows: int) -> list[str]:
        values = [""] * rows
        for name, start, stop in parse_group_ranges(self.groups):
            last = rows if stop is None else min(stop, rows)
            for index in range(start - 1, last):
                values[index] = name
        return values

    def apply(self, physplot, allow_column_number_fallback: bool = False):
        physplot._require_dataset()
        frame = physplot.dataset.dataframe
        values = self.labels(len(frame.index))
        if self.column not in frame.columns:
            physplot.dataset.add_column(self.column, values, {"title": self.column, "derived": False})
        else:
            frame[self.column] = values
            physplot.dataset.update_column_numbers()
        return physplot

    @classmethod
    def template(cls, columns=()):
        return cls("Group", "A: 1-end")

    def _describe_fields(self) -> dict:
        return {
            "column": field(self.column, "str", label="Group column"),
            "groups": field(
                self.groups,
                "str",
                label="Groups",
                help="name: first-last row, separated by ';'. 'end' means the last row, e.g. A: 1-4; B: 5-end",
            ),
        }

    def _set_field(self, name: str, value) -> None:
        if name == "groups":
            parse_group_ranges(value)  # reject a malformed edit
        super()._set_field(name, value)

    def to_code(self) -> str:
        return self._format_code([("column", self.column), ("groups", self.groups)])
