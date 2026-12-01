"""Warnings about data PhysPlot could not use as numbers.

Loaders, transformations and plotters used to skip empty or non-numeric cells, and to turn
``log(0)`` into ``-inf``, without telling anyone. They now raise :class:`DataWarning`. In a
script or a bulk run Python prints it; the GUI collects every one raised during an action
(:func:`collect_data_warnings`) and shows them together.
"""

from __future__ import annotations

import warnings
from contextlib import contextmanager

import numpy as np
import pandas as pd

MODULE_ID = "physplot.core.data_warnings"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-01-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

#: How many row numbers a message lists before it says "and N more".
MAX_ROWS_LISTED = 5


class DataWarning(UserWarning):
    """Some cells or results were not usable numbers."""


def warn_data(message: str, stacklevel: int = 2) -> None:
    warnings.warn(message, DataWarning, stacklevel=stacklevel + 1)


@contextmanager
def collect_data_warnings():
    """Collect the :class:`DataWarning` messages raised inside the ``with`` block.

    Yields a list that is filled as warnings arrive, each distinct message once.
    Other warnings pass through untouched.
    """
    messages: list[str] = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DataWarning)
        yield messages
    for item in caught:
        if issubclass(item.category, DataWarning):
            text = str(item.message)
            if text not in messages:
                messages.append(text)
        else:
            warnings.warn_explicit(item.message, item.category, item.filename, item.lineno)


def describe_rows(positions) -> str:
    """Return "row 3", "rows 3, 7" or "rows 3, 7, 9, 12, 15 and 4 more" for 1-based row numbers."""
    positions = [int(position) for position in positions]
    shown = ", ".join(str(position) for position in positions[:MAX_ROWS_LISTED])
    extra = len(positions) - MAX_ROWS_LISTED
    label = "row" if len(positions) == 1 else "rows"
    return f"{label} {shown}" + (f" and {extra} more" if extra > 0 else "")


def warn_unusable_cells(frame: pd.DataFrame, where: str = "") -> None:
    """Warn about empty or non-numeric cells inside columns that are otherwise numbers.

    A column counts as numeric when at least two cells and at least half of them are numbers.
    Wholly text columns (names, labels) and mostly empty columns (statistics beside a table)
    are not reported. Row numbers count the data rows from 1, below the header.
    """
    for column in frame.columns:
        numbers = pd.to_numeric(frame[column], errors="coerce")
        good = int(numbers.notna().sum())
        total = len(numbers)
        if good < 2 or good * 2 < total or good == total:
            continue
        bad_rows = np.flatnonzero(numbers.isna().to_numpy()) + 1
        texts = frame[column].iloc[bad_rows - 1]
        text_count = int(texts.map(lambda value: isinstance(value, str) and value.strip() != "").sum())
        kinds = []
        if text_count:
            kinds.append(f"{text_count} not a number")
        if len(bad_rows) - text_count:
            kinds.append(f"{len(bad_rows) - text_count} empty")
        prefix = f"{where}: " if where else ""
        warn_data(
            f"{prefix}Column '{column}' has {' and '.join(kinds)} ({describe_rows(bad_rows)}). "
            "PhysPlot leaves those cells out of plots and fits.",
            stacklevel=2,
        )


def warn_unusable_series(series, column: str, action: str = "plot") -> None:
    """Warn when ``series`` (already converted to numbers) holds NaN or infinite values."""
    values = np.asarray(series, dtype=float)
    missing = np.flatnonzero(np.isnan(values)) + 1
    infinite = np.flatnonzero(np.isinf(values)) + 1
    if missing.size:
        warn_data(
            f"Column '{column}' has {missing.size} empty or non-numeric cell(s) ({describe_rows(missing)}); "
            f"they are left out of the {action}.",
            stacklevel=2,
        )
    if infinite.size:
        warn_data(
            f"Column '{column}' has {infinite.size} infinite value(s) ({describe_rows(infinite)}), "
            f"for example from log(0) or 1/0; they are left out of the {action}.",
            stacklevel=2,
        )


def warn_new_nonfinite(source, result, function_name: str, output: str) -> None:
    """Warn when a transformation turned finite numbers into NaN or infinity."""
    source = np.asarray(pd.to_numeric(pd.Series(source), errors="coerce"), dtype=float)
    result = np.asarray(result, dtype=float)
    if source.shape != result.shape:
        return
    bad = np.isfinite(source) & ~np.isfinite(result)
    if not bad.any():
        return
    rows = np.flatnonzero(bad) + 1
    infinite = int(np.isinf(result[bad]).sum())
    nan = int(bad.sum()) - infinite
    parts = []
    if infinite:
        parts.append(f"{infinite} infinite (for example log of 0 or division by 0)")
    if nan:
        parts.append(f"{nan} blank/NaN (for example log or square root of a negative number)")
    warn_data(
        f"'{function_name}' gave {' and '.join(parts)} in column '{output}' ({describe_rows(rows)}). "
        "Those cells cannot be plotted.",
        stacklevel=2,
    )
