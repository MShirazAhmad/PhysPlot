"""XRD noise removal for PhysPlot: Savitzky-Golay smoothing of an intensity column.

Input data structure:
    ``values`` is a one-dimensional sequence of XRD intensities in measurement order.

Return type:
    A NumPy array of the same length with the counting noise smoothed out. A 3rd-order polynomial is fitted
    in a sliding window of 11 points (about 0.27° 2θ at a 0.024° step), which keeps peak heights and widths
    to within the window's resolution.
"""

import numpy as np

DISPLAY_NAME = "XRD: Noise Remove"
DEFAULT_LABEL = "XRD noise removed"
WINDOW = 11
ORDER = 3


def transform(values):
    """Smooth ``values`` with a Savitzky-Golay filter (window 11, order 3)."""
    from scipy.signal import savgol_filter

    values = np.asarray(values, dtype=float)
    if values.size < WINDOW:
        return values.copy()
    finite = np.isfinite(values)
    if not finite.all():
        values = values.copy()
        index = np.arange(values.size)
        values[~finite] = np.interp(index[~finite], index[finite], values[finite])
    return savgol_filter(values, WINDOW, ORDER)
