"""Loader for two-column XRD ``.xy`` files (2θ, intensity), as exported by diffractometer software.

Each data line holds a 2θ angle in degrees and an intensity, separated by spaces, tabs or commas. Lines that
do not start with two numbers (comments, headers) are skipped, so the first data point is never mistaken
for a column name.

Return type:
    ``load_data`` returns a pandas DataFrame with the columns ``2θ (deg)`` and ``Intensity``.
"""

from pathlib import Path

import pandas as pd

title = "XRD .xy Loader"
FILE_EXTENSIONS = [".xy"]
DEFAULT_COLUMN_ROLES = ["X", "Y"]


def load_data(file_path):
    """Read the (2θ, intensity) pairs of an ``.xy`` file.

    Parameters:
        file_path (str | pathlib.Path): Path to the ``.xy`` file.

    Returns:
        pandas.DataFrame: One row per measured point.

    Raises:
        ValueError: If the file has no line with two numbers.
    """
    angles, counts = [], []
    for line in Path(file_path).read_text(encoding="latin-1").splitlines():
        parts = line.replace(",", " ").replace(";", " ").split()
        if len(parts) < 2:
            continue
        try:
            angle, count = float(parts[0]), float(parts[1])
        except ValueError:
            continue
        angles.append(angle)
        counts.append(count)
    if not angles:
        raise ValueError("No lines with two numbers (2θ and intensity) were found. Is this an .xy file?")
    return pd.DataFrame({"2θ (deg)": angles, "Intensity": counts})
