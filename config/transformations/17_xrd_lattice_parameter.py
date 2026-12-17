"""XRD lattice parameter for PhysPlot: cubic cell edge from the peak positions of a pattern.

Input data structure:
    Two equal-length columns: the 2θ angle in degrees and an intensity with clear peaks (typically the
    fitted peaks from the peak-fit module).

Return type:
    One array of the same length with the lattice parameter a in Å repeated on every row.

Method:
    Peaks are located and refined by a parabola through the top three points. Bragg's law (Cu Kα1,
    1.54051 Å, as in the D2 Phaser instrument file) turns each 2θ into d. The peaks are indexed as a
    face-centred cubic (rock-salt) cell (h, k, l all even or all odd); the indexing whose a values agree best
    is kept, and a comes from the least-squares fit of 1/d² = (h²+k²+l²) / a². With several phases or a cell
    that is not cubic this gives one averaged value, not each phase's own.
"""

import numpy as np

DISPLAY_NAME = "XRD: Lattice Parameter (cubic)"
DEFAULT_LABEL = "Lattice parameter a (Å)"
INPUTS = ["2θ (deg)", "Intensity"]
OUTPUTS = ["Lattice parameter a (Å)"]
WAVELENGTH = 1.54051
#: h²+k²+l² for the allowed face-centred cubic reflections: 111, 200, 220, 311, 222, 400, 331, 420, 422, 511.
FCC_SUMS = [3, 4, 8, 11, 12, 16, 19, 20, 24, 27]


def peak_positions(angle, intensity):
    """2θ of every clear peak, refined with a parabola through the top three points."""
    from scipy.signal import find_peaks

    step = float(np.median(np.diff(angle)))
    top = float(np.max(intensity))
    found, _ = find_peaks(intensity, prominence=0.05 * top, distance=max(3, int(0.3 / step)))
    positions = []
    for i in found:
        if 0 < i < angle.size - 1:
            a, b, c = intensity[i - 1], intensity[i], intensity[i + 1]
            denominator = a - 2 * b + c
            shift = 0.5 * (a - c) / denominator if denominator else 0.0
            positions.append(float(angle[i] + shift * step))
    return positions


def index_cubic(positions):
    """Best ``(a, sums)`` for the peaks: the fcc indexing whose cell edges agree best."""
    d = WAVELENGTH / (2 * np.sin(np.radians(np.asarray(positions) / 2)))
    best = None
    for first in range(len(FCC_SUMS)):
        guess = d[0] * np.sqrt(FCC_SUMS[first])
        sums = [min(FCC_SUMS, key=lambda s: abs(di * np.sqrt(s) - guess)) for di in d]
        if len(set(sums)) < len(sums):
            continue
        edges = d * np.sqrt(sums)
        spread = float(np.std(edges))
        if best is None or spread < best[0]:
            best = (spread, sums)
    if best is None:
        raise ValueError("The peaks could not be indexed as a cubic cell.")
    sums = np.asarray(best[1], dtype=float)
    a = float(np.sqrt(np.sum(sums ** 2) / np.sum(sums / d ** 2)))
    return a, best[1]


def transform(two_theta, intensity):
    """Cubic lattice parameter (Å) from the peaks of ``intensity`` against ``two_theta``."""
    angle = np.asarray(two_theta, dtype=float)
    counts = np.asarray(intensity, dtype=float)
    positions = peak_positions(angle, counts)
    if len(positions) < 2:
        raise ValueError("Fewer than two peaks were found, so a lattice parameter cannot be fitted.")
    a, _ = index_cubic(positions)
    return np.full(angle.size, a)
