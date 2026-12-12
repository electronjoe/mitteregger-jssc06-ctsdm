"""Arithmetic and reading sensitivities for the sparse journal anchors.

Run with python anchor_checks.py. No model, input files beyond the public
CSV, tuning or plotting library are needed.
"""
import csv
from itertools import product
import json
from pathlib import Path

import numpy as np


def read_points():
    with (Path(__file__).parent / "data" / "anchors.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    return {name: np.array([[float(row[key]) for key in
                             ("x", "x_uncertainty", "y", "y_uncertainty")]
                            for row in rows if row["series"] == name])
            for name in sorted({row["series"] for row in rows})}


def _levels(lines):
    """Relative line sum, then bounds when all top readings move adversely."""
    _, _, y, dy = lines.T

    def relative(d):
        return 10*np.log10(np.sum(10**((y[1:]+d*dy[1:]-y[0]+d*dy[0])/10)))

    return [relative(case) for case in (0, -1, 1)]


def _range(markers):
    x, dx, y, dy = markers.T
    peak = np.argmax(y)
    slope, intercept = np.polyfit(x[:peak+1], y[:peak+1], 1)

    def zero(a, b, c, d):
        # Interpolate between the two markers bracketing 0 dB SNR.
        return a-c*(b-a)/(d-c)

    bounds = [zero(x[0]+i*dx[0], x[1]+j*dx[1], y[0]+k*dy[0], y[1]+m*dy[1])
              for i, j, k, m in product((-1, 1), repeat=4)]
    cross = zero(x[0], x[1], y[0], y[1])
    return dict(ascending_slope=slope, fitted_crossing_db=-intercept/slope,
                local_crossing_db=[cross, min(bounds), max(bounds)],
                span_to_peak_db=[x[peak]-cross, x[peak]-dx[peak]-max(bounds),
                                 x[peak]+dx[peak]-min(bounds)],
                last_observed_positive_snr_db=y[-1])


def _carrier(n, tone_hz):
    # Direct projection independent of the FFT meter. An even window times
    # a centered cosine eliminates the imaginary part in centered coordinates.
    w = np.kaiser(n, 17.)
    t = np.arange(n) - (n-1)/2
    df = 40e6/n
    k = round(tone_hz/df)
    x = np.cos((2*np.pi*tone_hz/40e6)*t)
    projection = np.sum(w*x*np.cos((2*np.pi*k/n)*t))
    e = np.mean(w*w)/np.mean(w)**2
    peak = 4*projection**2/(n*np.sum(w*w))
    return dict(spacing_hz=df, gain=w.mean(), enbw_bins=e, enbw_hz=e*df,
                offset_bins=tone_hz/df-k, peak_bin_dbfs=10*np.log10(peak),
                peak_coherent_dbfs=10*np.log10(peak*e),
                flat_noise_dbc_per_bin=-76-10*np.log10(n/2),
                flat_noise_dbc_coherent=-76-10*np.log10(n/(2*e)))


def audit():
    p = read_points()
    readings = _range(p["snr"])
    results = dict(fig17=readings, fig15_H2_H4_db=_levels(p["fft4"][:4]),
                   fig15_H2_H5_db=_levels(p["fft4"]),
                   implied_sndr_db=-10*np.log10(10**(-76/10)+10**(-78/10)),
                   implied_enob_from_74=(74-10*np.log10(1.5))/(20*np.log10(2.)))
    results["N32768"] = _carrier(32768, 4e6)
    long_record = results["N2097152"] = _carrier(2097152, 16e6)

    # Compare like offsets without interpolating a digitized spectrum.
    offsets = p["pll"][:, 0]
    if not np.array_equal(offsets, p["upper"][:, 0]):
        raise ValueError("PLL and inset offsets are not paired")
    # P[dB] is used as drawn. The additional carrier correction is a
    # sensitivity, assuming the inset and main plot use the same reference.
    difference = p["upper"][:, 2] - p["pll"][:, 2]
    k = list(offsets).index(200)
    carrier = p["fft16"][-1, 2]
    floor = p["upper"][-1, 2]
    floor_adjustment = 10*np.log10(1-10**((floor-p["upper"][k, 2])/10))
    results["paired_offsets_khz"] = offsets.tolist()
    for label, bandwidth in [("nominal", 20.), ("spacing", long_record["spacing_hz"]),
                             ("coherent", long_record["enbw_hz"])]:
        shift = 20*np.log10(16/640) + 10*np.log10(bandwidth)
        gap = difference-shift
        peak_key = "peak_coherent_dbfs" if label == "coherent" else "peak_bin_dbfs"
        integrated_carrier = carrier-long_record[peak_key]
        results[label] = dict(clock_to_tone_db=shift,
                              residuals_as_drawn_db=gap.tolist(),
                              residual_200k_line_top_db=gap[k]-carrier,
                              residual_200k_integrated_carrier_db=gap[k]-integrated_carrier,
                              residual_200k_floor_subtracted_db=gap[k]+floor_adjustment)
    return results


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
