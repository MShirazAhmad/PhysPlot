"""Plain-language explanations for errors, so nobody has to read a Python traceback.

:func:`explain` turns an exception (or its text) into ``(what happened, what to try)``.
The original text is kept for the "Show details" part of the message box.
"""

from __future__ import annotations

import re

_RULES = [
    (r"FileNotFoundError|No such file", "The file could not be found. It may have been moved, renamed or deleted.",
     "Choose the file again with File > Import Data."),
    (r"PermissionError|Permission denied", "PhysPlot is not allowed to use that file or folder.",
     "Close the file in other programs (such as Excel), or choose a different place."),
    (r"UnicodeDecodeError|codec can't decode", "The file contains characters PhysPlot could not read.",
     "Open it in Excel or a text editor and save it again as CSV UTF-8."),
    (r"EmptyDataError|No columns to parse|empty", "The file seems to be empty.",
     "Check that the right file was chosen and that it holds data."),
    (r"ParserError|Error tokenizing|Expected \d+ fields", "The file is not laid out like a table that PhysPlot knows.",
     "Check that every row has the same number of columns, or pick a different Data Loader."),
    (r"could not convert string to float|not numeric|non-numeric",
     "Some cells contain words or symbols where numbers were expected.",
     "Look for text, units or blanks inside the number columns and fix or delete them."),
    (r"KeyError|column .* not found|No column", "A column the step needs is missing or was renamed.",
     "Check the column names in the table and choose the column again."),
    (r"ModuleNotFoundError|No module named", "A part PhysPlot needs is not installed.",
     "Update PhysPlot from Help > Check for Updates, or reinstall it."),
    (r"too short|NFFT|at least \d+ (points|samples)|need more (points|rows)",
     "There are too few numbers in the table for this plot or calculation.",
     "Add more rows of data, or choose a simpler plot."),
    (r"MemoryError", "The computer ran out of memory for this file.",
     "Close other programs, or load a smaller part of the file."),
    (r"singular|did not converge|Optimal parameters not found|RuntimeError.*fit",
     "The best-fit curve could not settle on an answer for this data.",
     "Try a simpler fit (a straight line) or select fewer points."),
]


def explain(exc) -> tuple[str, str]:
    """``(what happened, what to try)`` for ``exc``; never raises."""
    text = f"{type(exc).__name__}: {exc}" if isinstance(exc, BaseException) else str(exc)
    for pattern, what, advice in _RULES:
        if re.search(pattern, text, re.IGNORECASE):
            return what, advice
    return ("Something went wrong and PhysPlot could not finish.",
            "Your data is unchanged. Try again, and if it keeps happening use Help > Report Issues or Bugs.")
