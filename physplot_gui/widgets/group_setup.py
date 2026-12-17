"""Group Setup: decide which rows belong to which group, outside the data sheet.

Plots such as *overlay by group* or *subplots by group* draw one curve or panel per group.
Instead of typing group names into a column of the table, a panel beside the table (in the
main window, not a separate window) offers two ways:

* **By a column**: use a column that already holds the group names. The dialog lists
  the groups it finds and how many rows each has.
* **By rows**: give each group a name and a row range (*A: rows 1–4, B: rows 5–8*).
  PhysPlot then writes a *Group* column for you.

The panel only collects the choice; :meth:`GroupSetupDialog.result_spec` returns it and
``on_apply(spec)`` (the main window) applies and records it (one *Set Groups* protocol row).
"""

from __future__ import annotations

import pandas as pd

from physplot.qt_compat import QtCore, QtWidgets
from physplot_gui.widgets.side_panel import SidePanel


def _clean(values: pd.Series) -> pd.Series:
    return values.astype(str).str.strip().replace({"nan": "", "None": ""})


def group_summary(values: pd.Series) -> list[tuple[str, int]]:
    """Return ``(group, row count)`` pairs in first-seen order, skipping blank cells."""
    values = _clean(values)
    values = values[values != ""]
    return [(str(name), int(count)) for name, count in values.value_counts(sort=False).items()]


class GroupSetupDialog(SidePanel):
    """Choose groups by an existing column or by row ranges (a side panel of the main window)."""

    def __init__(self, dataframe: pd.DataFrame, current_group_column: str | None = None, parent=None, roles=None,
                 on_apply=None):
        super().__init__(parent, "Group Setup")
        self.on_apply = on_apply
        self.dataframe = dataframe
        self.rows = len(dataframe.index)
        layout = self.body
        intro = QtWidgets.QLabel(
            "Plots by group draw one curve (or panel) per group. Choose how rows are grouped."
        )
        intro.setObjectName("Muted")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.by_column = QtWidgets.QRadioButton("By a column that holds the group names")
        self.by_rows = QtWidgets.QRadioButton("By rows: name each group and give its rows")
        layout.addWidget(self.by_column)

        column_box = QtWidgets.QWidget()
        column_layout = QtWidgets.QVBoxLayout(column_box)
        column_layout.setContentsMargins(24, 0, 0, 0)
        self.column = QtWidgets.QComboBox()
        # Columns already plotted (X, Y, errors ...) are not offered: making one the group
        # column would take its role away.
        roles = roles or {}
        for column in dataframe.columns:
            if roles.get(column, "Ignore") in ("Ignore", "Group", "Label"):
                self.column.addItem(str(column), column)
        self.column_groups = QtWidgets.QListWidget()
        self.column_groups.setObjectName("SideList")
        self.column_groups.setMaximumHeight(130)
        column_layout.addWidget(self.column)
        column_layout.addWidget(self.column_groups)
        layout.addWidget(column_box)

        layout.addWidget(self.by_rows)
        rows_box = QtWidgets.QWidget()
        rows_layout = QtWidgets.QVBoxLayout(rows_box)
        rows_layout.setContentsMargins(24, 0, 0, 0)
        self.ranges = QtWidgets.QTableWidget(0, 3)
        self.ranges.setHorizontalHeaderLabels(["Group name", "From row", "To row"])
        self.ranges.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.ranges.verticalHeader().setVisible(False)
        buttons_row = QtWidgets.QHBoxLayout()
        add = QtWidgets.QPushButton("Add Group")
        add.clicked.connect(lambda: self.add_range())
        remove = QtWidgets.QPushButton("Remove Group")
        remove.clicked.connect(self._remove_range)
        buttons_row.addWidget(add)
        buttons_row.addWidget(remove)
        buttons_row.addStretch(1)
        rows_layout.addWidget(self.ranges)
        rows_layout.addLayout(buttons_row)
        layout.addWidget(rows_box)

        self.message = QtWidgets.QLabel("")
        self.message.setObjectName("Problem")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        row = QtWidgets.QHBoxLayout()
        row.addStretch(1)
        cancel = QtWidgets.QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.apply_button = QtWidgets.QPushButton("Apply Groups")
        self.apply_button.setProperty("primary", True)
        self.apply_button.setDefault(True)
        self.apply_button.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(self.apply_button)
        layout.addLayout(row)

        self.column.currentIndexChanged.connect(self._show_column_groups)
        self.by_column.toggled.connect(lambda on: column_box.setEnabled(on))
        self.by_rows.toggled.connect(lambda on: rows_box.setEnabled(on))
        # Start from the current Group column when there is one, else from two halves.
        half = max(1, self.rows // 2)
        self.add_range("A", 1, half)
        if self.rows > 1:
            self.add_range("B", half + 1, self.rows)
        offered = [self.column.itemData(i) for i in range(self.column.count())]
        if current_group_column is not None and current_group_column in offered:
            self.column.setCurrentIndex(offered.index(current_group_column))
            self.by_column.setChecked(True)
            rows_box.setEnabled(False)
        else:
            text_column = next(
                (c for c in offered if pd.to_numeric(dataframe[c], errors="coerce").isna().all()
                 and (_clean(dataframe[c]) != "").any()),
                None,
            )
            if text_column is not None:
                self.column.setCurrentIndex(offered.index(text_column))
                self.by_column.setChecked(True)
                rows_box.setEnabled(False)
            else:
                self.by_rows.setChecked(True)
                column_box.setEnabled(False)
        self._show_column_groups()

    def add_range(self, name: str = "", start: int | None = None, stop: int | None = None) -> None:
        """Add a row to the group table (name, first row, last row)."""
        row = self.ranges.rowCount()
        self.ranges.insertRow(row)
        if start is None:
            start = 1
            if row:
                previous = self.ranges.item(row - 1, 2)
                start = min(self.rows, int(previous.text() or 0) + 1) if previous else 1
        if stop is None:
            stop = self.rows
        name = name or (chr(ord("A") + row) if row < 26 else f"Group {row + 1}")
        for column, value in enumerate([name, str(start), str(stop)]):
            self.ranges.setItem(row, column, QtWidgets.QTableWidgetItem(value))

    def _remove_range(self) -> None:
        row = self.ranges.currentRow()
        if row < 0:
            row = self.ranges.rowCount() - 1
        if row >= 0:
            self.ranges.removeRow(row)

    def _show_column_groups(self) -> None:
        self.column_groups.clear()
        column = self.column.currentData()
        if column is None:
            return
        summary = group_summary(self.dataframe[column])
        for name, count in summary[:50]:
            self.column_groups.addItem(f"{name}   ({count} rows)")
        if len(summary) > 50:
            self.column_groups.addItem(f"… {len(summary) - 50} more groups")
        if not summary:
            self.column_groups.addItem("(this column is empty)")

    def row_ranges(self) -> list[tuple[str, int, int | None]]:
        """``(name, first row, last row)`` per group; the range ending on the last row ends
        at ``None`` ("end"), so the recorded step also fits files with more rows.

        :raises ValueError: when a row is in two groups or in none.
        """
        labels = self.row_assignments()
        missing = [index + 1 for index, label in enumerate(labels) if not label]
        if missing:
            shown = ", ".join(map(str, missing[:5])) + (" …" if len(missing) > 5 else "")
            raise ValueError(f"Row(s) {shown} are in no group; put every row in a group.")
        ranges = []
        for row in range(self.ranges.rowCount()):
            name = self.ranges.item(row, 0).text().strip()
            start, stop = int(self.ranges.item(row, 1).text()), int(self.ranges.item(row, 2).text())
            ranges.append((name, start, None if stop == self.rows else stop))
        return ranges

    def row_assignments(self) -> list[str]:
        """Group name per data row from the row table (``""`` for rows in no group)."""
        labels = [""] * self.rows
        for row in range(self.ranges.rowCount()):
            name = (self.ranges.item(row, 0).text() if self.ranges.item(row, 0) else "").strip()
            try:
                start = int(self.ranges.item(row, 1).text())
                stop = int(self.ranges.item(row, 2).text())
            except (AttributeError, ValueError):
                raise ValueError(f"Group {row + 1}: rows must be whole numbers.") from None
            if not name:
                raise ValueError(f"Group {row + 1} needs a name.")
            if ";" in name or ":" in name:
                # The protocol step stores the groups as "A: 1-4; B: 5-end".
                raise ValueError(f"Group '{name}': a name cannot contain ':' or ';'.")
            if not 1 <= start <= stop <= self.rows:
                raise ValueError(f"Group '{name}': rows must run from 1 to {self.rows}, first ≤ last.")
            for index in range(start - 1, stop):
                if labels[index] and labels[index] != name:
                    raise ValueError(f"Row {index + 1} is in both '{labels[index]}' and '{name}'.")
                labels[index] = name
        return labels

    def result_spec(self) -> dict:
        """``{"mode": "column", "column": ...}`` or ``{"mode": "rows", "ranges": [...]}``."""
        if self.by_column.isChecked():
            if self.column.currentData() is None:
                raise ValueError("No free column holds group names; group by rows instead.")
            return {"mode": "column", "column": self.column.currentData()}
        return {"mode": "rows", "ranges": self.row_ranges()}

    def _accept(self) -> None:
        try:
            spec = self.result_spec()
            if spec["mode"] == "column" and not group_summary(self.dataframe[spec["column"]]):
                raise ValueError("That column is empty; pick one that holds group names.")
            if spec["mode"] == "rows" and not spec["ranges"]:
                raise ValueError("Add at least one group.")
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        self.accept()
        if self.on_apply is not None:
            self.on_apply(spec)
