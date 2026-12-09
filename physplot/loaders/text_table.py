"""Tolerant reader for delimited text tables exported by instruments.

Many instrument exports put metadata above the numeric table (Panalytical
XRD ``[Measurement conditions]`` blocks, EDAX EDS headers), use tabs in a
``.csv`` file, or store a spectrum as rows (PHI XPS). ``read_text_table``
keeps the plain pandas result when it already gives a usable table and
otherwise locates the numeric block itself.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Callable

import pandas as pd

MODULE_ID = "physplot.loaders.text_table"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-09-25-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"

DELIMITERS = (",", "\t", ";", None)  # None splits on any whitespace
MAX_HEADER_LINES = 200


def read_text_table(path: Path, read_plain: Callable[[Path], pd.DataFrame]) -> pd.DataFrame:
    """Read ``path`` with ``read_plain``, falling back to locating the numeric block.

    Skipped metadata lines are kept in ``DataFrame.attrs["header_lines"]``.
    """
    path = Path(path)
    raw = path.read_bytes()
    if not raw.strip():
        raise ValueError(f"'{path.name}' is empty.")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise ValueError(
            f"'{path.name}' is UTF-16 text, which the built-in text loaders do not read. "
            "Choose a loader plugin for this instrument in the Data Loader menu."
        )
    if b"\x00" in raw[:8192]:
        raise ValueError(f"'{path.name}' is a binary file, not a text table; PhysPlot cannot read this format.")
    text = _decode(raw)
    # Instrument formats with a known layout are read by their own reader, which names
    # the columns from the file instead of "Column 1", "Column 2".
    for reader in (read_emsa, read_phi_xps):
        table = reader(text)
        if table is not None:
            return table
    plain, plain_error = None, None
    try:
        plain = read_plain(path)
        if _numeric_column_count(plain) >= 2:
            return plain
    except Exception as exc:  # fall through to the tolerant reader
        plain_error = exc
    table = find_numeric_table(text)
    if table is not None:
        return table
    if plain is not None:
        return plain
    raise ValueError(f"Could not find a numeric table in '{path.name}': {plain_error}") from plain_error


_UNIT_CASE = {"ev": "eV", "kev": "keV", "mev": "meV", "nm": "nm", "um": "µm", "s": "s", "counts": "counts"}


def _unit(text: str) -> str:
    return _UNIT_CASE.get(text.strip().lower(), text.strip())


def read_emsa(text: str) -> pd.DataFrame | None:
    """Read an EMSA/MAS spectral data file (``.msa``, ``.emsa``), or return None.

    The keyword header (``#XUNITS``, ``#YUNITS``, ``#XLABEL``, ``#XPERCHAN``, ``#OFFSET``,
    ``#DATATYPE``) names the columns, for example ``Energy (eV)`` and ``Intensity``.
    ``#DATATYPE: XY`` files hold x,y pairs; ``Y`` files hold only y values and the x axis is
    ``OFFSET + channel × XPERCHAN``. The energy axis gets the X role and the intensity the Y role.
    """
    lines = text.splitlines()
    first = next((line for line in lines if line.strip()), "")
    if not (first.lstrip().upper().startswith("#FORMAT") and "EMSA" in first.upper()):
        return None
    keys, header, values, in_data = {}, [], [], False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            key, _, value = stripped.lstrip("#").partition(":")
            key = key.split("-")[0].strip().upper()
            if key == "SPECTRUM":
                in_data = True
            elif key == "ENDOFDATA":
                break
            else:
                keys.setdefault(key, value.strip())
            header.append(stripped)
            continue
        if in_data:
            values.extend(field for field in stripped.replace(",", " ").split() if field)
    try:
        numbers = [float(value) for value in values]
    except ValueError:
        return None
    if not numbers:
        return None

    def name(label_key: str, unit_key: str, fallback: str) -> str:
        units = keys.get(unit_key, "")
        parsed = parse_label(units)
        if parsed[1]:  # "#XUNITS: Energy (EV)"
            return f"{parsed[0] or fallback} ({_unit(parsed[1])})"
        label = keys.get(label_key, "") or fallback
        label = label.replace("X-RAY", "").replace("X-Ray", "").strip() or fallback
        if units and units.lower() not in {label.lower(), "intensity", "counts"} or units.lower() == "counts":
            return f"{label} ({_unit(units)})"
        return units if units and units.lower() == "intensity" else label

    x_name = name("XLABEL", "XUNITS", "Energy")
    y_name = name("YLABEL", "YUNITS", "Intensity")
    if x_name == y_name:
        y_name = f"{y_name} (y)"
    if keys.get("DATATYPE", "XY").upper().startswith("XY"):
        if len(numbers) % 2:
            numbers = numbers[:-1]
        x, y = numbers[0::2], numbers[1::2]
    else:
        step = float(keys.get("XPERCHAN", "1") or 1)
        offset = float(keys.get("OFFSET", "0") or 0)
        y = numbers
        x = [offset + index * step for index in range(len(y))]
    frame = pd.DataFrame({x_name: x, y_name: y})
    frame.attrs["header_lines"] = header[:MAX_HEADER_LINES]
    frame.attrs["suggested_roles"] = {x_name: "X", y_name: "Y"}
    return frame


def read_phi_xps(text: str) -> pd.DataFrame | None:
    """Read a PHI MultiPak XPS export (spectra stored as rows), or return None.

    Each region is a block: a count line, a description (``no area description``), the
    region name (``C1s``), a ``1,1`` line, then one row of binding energies and one row of
    counts. Every region becomes two columns, ``C1s Binding Energy (eV)`` and
    ``C1s Intensity (counts)``; the first region gets the X and Y roles. Regions of
    different lengths are padded with blanks.
    """
    lines = [line.strip() for line in text.splitlines()]
    regions = []
    index = 0
    while index < len(lines):
        row = [field for field in lines[index].split(",") if field.strip()]
        following = [field for field in lines[index + 1].split(",") if field.strip()] if index + 1 < len(lines) else []
        phi_marker = index > 0 and re.fullmatch(r"\d+\s*,\s*\d+", lines[index - 1] or "") is not None
        if (
            phi_marker  # PHI writes "1,1" just above each region's two data rows
            and len(row) >= 10
            and len(row) == len(following)
            and _numeric_count(row) == len(row)
            and _numeric_count(following) == len(following)
        ):
            # The region name is the last non-numeric line above the two data rows.
            name = next(
                (lines[back] for back in range(index - 1, max(-1, index - 5), -1)
                 if lines[back] and _numeric_count(lines[back].split(",")) == 0 and lines[back].lower() != "no area description"),
                f"Region {len(regions) + 1}",
            )
            regions.append((name, [float(v) for v in row], [float(v) for v in following]))
            index += 2
            continue
        index += 1
    if not regions:
        return None
    # Only a PHI-style file: the region rows must make up the data (not a wide normal table).
    if sum(1 for line in lines if line) > 6 * len(regions) + 2:
        return None
    columns, roles, seen = {}, {}, set()
    for number, (name, energies, counts) in enumerate(regions):
        base = name if name not in seen else f"{name} {number + 1}"
        seen.add(name)
        x_name, y_name = f"{base} Binding Energy (eV)", f"{base} Intensity (counts)"
        columns[x_name] = pd.Series(energies)
        columns[y_name] = pd.Series(counts)
        if number == 0:
            roles = {x_name: "X", y_name: "Y"}
    frame = pd.DataFrame(columns)
    frame.attrs["header_lines"] = [f"PHI XPS regions: {', '.join(name for name, _, _ in regions)}"]
    frame.attrs["suggested_roles"] = roles
    return frame


def parse_label(text: str) -> tuple[str, str]:
    """``"Energy (EV)"`` -> ``("Energy", "EV")``; text without brackets -> ``(text, "")``."""
    text = str(text).strip()
    if text.endswith(")") and "(" in text:
        title, _, unit = text[:-1].rpartition("(")
        return title.strip(), unit.strip()
    return text, ""


def find_numeric_table(text: str) -> pd.DataFrame | None:
    """Return the longest block of numeric rows in ``text`` as a DataFrame, or None."""
    lines = text.splitlines()
    best = None  # (rows, cols, delimiter, start, end, width)
    for delimiter in DELIMITERS:
        split = [_split(line, delimiter) for line in lines]
        for start, end, width in _numeric_blocks(split):
            rows, cols = end - start, width
            if rows <= 3 and cols >= 20:
                rows, cols = cols, rows  # a spectrum stored as rows
            if rows < 2 or cols < 2:
                continue
            # Earlier (explicit) delimiters win ties so "a b\tc" keeps "a b" together.
            if best is None or rows > best[0] or (rows == best[0] and delimiter == best[2] and cols > best[1]):
                best = (rows, cols, delimiter, start, end, width)
    if best is None:
        return None
    _, _, delimiter, start, end, width = best
    split = [_split(line, delimiter) for line in lines]
    body = split[start:end]
    transposed = len(body) <= 3 and width >= 20
    header = None
    if not transposed:
        # A header is less numeric than the data under it; it may be numeric-ish
        # itself ("X/Y, 1, 2, 3") and so sit inside the block.
        if len(body) > 2 and _numeric_count(body[0]) < min(_numeric_count(row) for row in body[1:]):
            header, body, start = body[0], body[1:], start + 1
        elif start > 0 and len(split[start - 1]) == width and (
            _numeric_count(split[start - 1]) < min(_numeric_count(row) for row in body)
        ):
            header = split[start - 1]
            above = split[start - 2] if start >= 2 else []
            if len(above) == width and _numeric_count(above) == 0 and _numeric_count(header) == 0:
                # Two header rows, as in Origin's peak-fit table: names, then "Value" / "Standard Error".
                header = _merge_header_rows(above, header)
                start -= 1
    frame = pd.DataFrame([row[:width] + [""] * (width - len(row)) for row in body])
    if transposed:
        frame = frame.T.reset_index(drop=True)
    frame.columns = _unique_names(header, frame.shape[1])
    for column in frame.columns:
        numeric = pd.to_numeric(frame[column], errors="coerce")
        filled = frame[column].astype(str).str.strip().ne("")
        if numeric[filled].notna().all():
            frame[column] = numeric
    header_index = start - 1 if header is not None else start
    frame.attrs["header_lines"] = [line.strip() for line in lines[:header_index] if line.strip()][:MAX_HEADER_LINES]
    return frame


def _merge_header_rows(upper: list[str], lower: list[str]) -> list[str]:
    """Join two header rows cell by cell: "y0" over "Value" becomes "y0 Value"."""
    merged = []
    for top, bottom in zip(upper, lower):
        top, bottom = top.strip().strip('"'), bottom.strip().strip('"')
        merged.append(top if top == bottom or not bottom else f"{top} {bottom}".strip())
    return merged


def _numeric_blocks(split: list[list[str]]):
    """Yield (start, end, width) for runs of numeric rows of similar width.

    Rows may be a little ragged (e.g. fit statistics on the first row only);
    ``width`` is the widest row of the run.
    """
    start, first_width, width = None, None, None
    for index, fields in enumerate(split + [[]]):
        is_data = len(fields) >= 2 and _numeric_count(fields) >= max(2, (len(fields) + 1) // 2)
        if is_data and start is not None and abs(len(fields) - first_width) <= max(1, first_width // 2):
            width = max(width, len(fields))
            continue
        if start is not None:
            yield start, index, width
        start, first_width, width = (index, len(fields), len(fields)) if is_data else (None, None, None)


def _split(line: str, delimiter: str | None) -> list[str]:
    if delimiter is None:
        fields = line.split()
    else:  # csv handles quoted fields such as "7.74" or "Weight %"
        fields = [field.strip() for field in next(csv.reader([line], delimiter=delimiter), [])]
    while fields and fields[-1] == "":
        fields.pop()
    return fields


def _numeric_count(fields: list[str]) -> int:
    count = 0
    for field in fields:
        try:
            float(field)
        except ValueError:
            continue
        count += 1
    return count


def _numeric_column_count(frame: pd.DataFrame) -> int:
    count = 0
    for column in frame.columns:
        values = pd.to_numeric(frame[column], errors="coerce")
        if len(values) and values.notna().sum() >= max(1, 0.5 * len(values)):
            count += 1
    return count


def _unique_names(header: list[str] | None, width: int) -> list[str]:
    names, seen = [], {}
    for index in range(width):
        name = (header[index].strip().strip('"') if header and index < len(header) else "") or f"Column {index + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}.{seen[name]}"
        else:
            seen[name] = 0
        names.append(name)
    return names


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")
