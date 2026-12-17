"""XRD peak fitting for PhysPlot: every clear peak fitted with a pseudo-Voigt line.

Input data structure:
    Two equal-length columns: the 2θ angle in degrees and the intensity (ideally background-removed).

Return type:
    Two arrays of the same length: the sum of the fitted peaks, and the intensity minus that fit. Peaks are
    those at least 5 % of the highest peak tall and 3 times the noise above the base; each is fitted in a
    window around it with height, centre, width and Lorentzian fraction free.
"""

import numpy as np

DISPLAY_NAME = "XRD: Peak Fit"
DEFAULT_LABEL = "XRD peak fit"
INPUTS = ["2θ (deg)", "Intensity"]
OUTPUTS = ["Fitted peaks", "Residual"]


def pseudo_voigt(x, height, centre, fwhm, eta):
    """Pseudo-Voigt line: ``eta`` Lorentzian plus ``1 - eta`` Gaussian, both of full width ``fwhm``."""
    sigma = fwhm / 2.3548200450309493
    gauss = np.exp(-0.5 * ((x - centre) / sigma) ** 2)
    lorentz = 1.0 / (1.0 + ((x - centre) / (fwhm / 2.0)) ** 2)
    return height * (eta * lorentz + (1.0 - eta) * gauss)


def fit_peaks(angle, intensity):
    """Return a list of ``(height, centre, fwhm, eta)`` for every peak found."""
    from scipy.optimize import curve_fit
    from scipy.signal import find_peaks, savgol_filter

    step = float(np.median(np.diff(angle)))
    smooth = savgol_filter(intensity, 11, 3) if intensity.size >= 11 else intensity
    noise = 1.4826 * np.median(np.abs(intensity - smooth)) + 1e-12
    top = float(np.max(smooth))
    found, _ = find_peaks(smooth, prominence=max(0.05 * top, 3 * noise), distance=max(3, int(0.3 / step)))
    peaks = []
    for index in found:
        half = max(int(1.0 / step), 8)
        lo, hi = max(0, index - half), min(angle.size, index + half + 1)
        x, y = angle[lo:hi], intensity[lo:hi]
        start = (float(smooth[index]), float(angle[index]), 0.3, 0.5)
        try:
            popt, _ = curve_fit(pseudo_voigt, x, y, p0=start,
                                bounds=([0, x[0], 0.5 * step, 0.0], [np.inf, x[-1], 3.0, 1.0]), maxfev=4000)
        except Exception:
            continue
        peaks.append(tuple(float(v) for v in popt))
    return peaks


def transform(two_theta, intensity):
    """Fit the peaks of ``intensity`` against ``two_theta``; return ``(fitted peaks, residual)``."""
    angle = np.asarray(two_theta, dtype=float)
    counts = np.asarray(intensity, dtype=float)
    fitted = np.zeros_like(counts)
    for height, centre, fwhm, eta in fit_peaks(angle, counts):
        fitted += pseudo_voigt(angle, height, centre, fwhm, eta)
    return fitted, counts - fitted
