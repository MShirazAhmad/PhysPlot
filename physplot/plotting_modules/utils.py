"""Utilities shared by plotting modules."""

from __future__ import annotations

import re

import pandas as pd

from physplot.core.data_warnings import warn_unusable_series

MODULE_ID = "physplot.plotting_modules.utils"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-06-05-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"


def role_column(dataset, role: str, required: bool = True) -> str | None:
    for column, column_role in dataset.column_roles.items():
        if column_role == role and column in dataset.dataframe.columns:
            return column
    if required:
        raise ValueError(f"No column has role {role!r}.")
    return None


def numeric_series(dataset, column: str) -> pd.Series:
    values = pd.to_numeric(dataset.dataframe[column], errors="coerce")
    if values.notna().sum() == 0:
        raise ValueError(f"Column '{column}' does not contain numeric data.")
    warn_unusable_series(values, column)  # blank, text and infinite cells are dropped by the plot
    return values


def is_wavenumber_axis(label: str) -> bool:
    """True for an infrared wavenumber axis, which by convention runs high to low.

    Matches "Wavenumber (1/cm)" and bare ``cm-1`` / ``1/cm`` units, but not a Raman shift,
    which is drawn increasing.
    """
    lowered = str(label).lower()
    if "raman" in lowered or "shift" in lowered:
        return False
    if "wavenumber" in lowered:
        return True
    return bool(re.search(r"\b1\s*/\s*cm\b|\bcm\s*\^?\s*[-−]\s*1\b|cm⁻¹", lowered))


def is_binding_energy_axis(label: str) -> bool:
    """True for an XPS binding-energy axis, which by convention runs high to low.

    Matches "Binding Energy (eV)", "C1s Binding Energy (eV)", "binding_energy" and
    "B.E. (eV)"; a kinetic or photon energy axis is drawn increasing.
    """
    lowered = str(label).lower().replace("_", " ")
    if "kinetic" in lowered:
        return False
    return "binding energy" in lowered or bool(re.search(r"\bb\.\s?e\.", lowered))


def runs_high_to_low(label: str) -> bool:
    """True for axes drawn with values falling to the right: IR wavenumber, XPS binding energy."""
    return is_wavenumber_axis(label) or is_binding_energy_axis(label)


def orient_reversed_axes(figure, x_column: str | None) -> None:
    """Reverse every 2D axes whose x axis shows ``x_column`` when that column runs high to low.

    Applied to every plotter's figure, so overlay, subplot, line and scatter plots of an XPS
    binding energy or an IR wavenumber all fall to the right. An axes already reversed is
    left alone, and so are axes whose x label is another column (a histogram of Y, ...).
    """
    if not x_column or not runs_high_to_low(x_column):
        return
    for ax in getattr(figure, "axes", []):
        if getattr(ax, "name", "") != "rectilinear" or ax.xaxis_inverted():
            continue
        label = getattr(ax.xaxis.label, "_physplot_source", None) or ax.get_xlabel()
        if label.strip() == str(x_column).strip():
            ax.invert_xaxis()


def first_numeric_column(dataset) -> str:
    for column in dataset.dataframe.columns:
        values = pd.to_numeric(dataset.dataframe[column], errors="coerce")
        if values.notna().sum() > 0:
            return column
    raise ValueError("No numeric columns are available to plot.")


def group_column(dataset) -> str | None:
    return role_column(dataset, "Group", required=False) or role_column(dataset, "Label", required=False)


def normalize_label(label: str) -> str:
    lowered = str(label).lower()
    lowered = re.sub(r"\([^)]*\)|\[[^]]*]", " ", lowered)
    return re.sub(r"[^a-z0-9]+", "", lowered)


def find_column(dataset, aliases: tuple[str, ...]) -> str | None:
    normalized_aliases = {normalize_label(alias) for alias in aliases}
    for column in dataset.dataframe.columns:
        metadata = dataset.column_metadata.get(column, {})
        candidates = [column, metadata.get("title", ""), metadata.get("source_label", "")]
        for candidate in candidates:
            if normalize_label(candidate) in normalized_aliases:
                return column
    return None


def require_columns(dataset, plot_name: str, columns: dict[str, tuple[str, ...]]) -> dict[str, str]:
    found = {}
    missing = []
    for logical_name, aliases in columns.items():
        column = find_column(dataset, aliases)
        if column is None:
            missing.append(logical_name)
        else:
            found[logical_name] = column
    if missing:
        joined = " and ".join(missing)
        raise ValueError(f"{plot_name} requires columns: {joined}.")
    return found
