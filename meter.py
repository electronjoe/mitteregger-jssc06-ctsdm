"""Single-tone metrology for real voltage or normalized ADC records.

Frequencies in Hz. Powers have the square of the record's units.
See docs/metrology.md for masks, assumptions and limitations.
"""
from operator import index

import numpy as np
from scipy.fft import rfft, rfftfreq


def alias_hz(frequency, fs):
    """Frequency after folding into [0, fs/2], with no phase information."""
    r = frequency % fs
    return min(r, fs - r)


def _vector(x):
    x = np.asarray(x)
    if x.ndim != 1 or not np.isrealobj(x) or x.size < 4:
        raise ValueError("Expected a real vector of at least four samples")
    x = x.astype(float, copy=False)
    if not np.all(np.isfinite(x)):
        raise ValueError("Nonfinite sample")
    return x


def periodogram(x, fs, beta=17.):
    """Return frequency, power/bin, coherent gain, ENBW in bins. Keeps DC."""
    x = _vector(x)
    if not (0 < fs < np.inf and 0 <= beta < np.inf):
        raise ValueError("Require finite fs > 0 and Kaiser beta >= 0")
    n = x.size
    w = np.kaiser(n, beta) if beta else np.ones(n)
    gain = w.mean()
    ms = np.mean(w*w)
    if not (0 < ms < np.inf):
        raise ValueError("Kaiser window is numerically degenerate")
    p = np.abs(rfft(x*w))**2 / (n*n*ms)
    # DC and, only for even n, Nyquist have no negative-frequency partners.
    p[1:(n+1)//2] *= 2.
    return rfftfreq(n, 1./fs), p, float(gain), float(ms/gain**2)


def _db(a, b):
    """Scalar power ratio. 0/0 is undefined."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return float(10*np.log10(np.divide(a, b)))


def analyze(x, fs, tone, band, full_scale=1., beta=17., *, discard=0,
            harmonics=5, guard=None, spectrum=False):
    """Analyze a real record, given its in-band fundamental frequency.

    full_scale is a sine PEAK. discard counts samples removed from the front.
    harmonics is the highest order, inclusive (1 disables harmonic masks).
    guard is the number of adjacent bins on EACH side of a line. The default
    uses the approximate Kaiser first null rounded up, or 0 for a boxcar.
    Set spectrum=True for arrays and the harmonic classifications.
    """
    discard, harmonics = index(discard), index(harmonics)
    if discard < 0 or harmonics < 1:
        raise ValueError("Require discard >= 0 and harmonics >= 1")
    if not (0 < full_scale < np.inf and 0 < tone <= band <= fs/2
            and tone < fs/2):
        raise ValueError("Require full_scale > 0 and 0 < tone <= band <= fs/2, tone < fs/2")
    raw = np.asarray(x)
    if raw.ndim != 1:
        raise ValueError("Expected a vector")
    y = _vector(raw[discard:])
    dc = float(y.mean())
    f, p, gain, enbw = periodogram(y-dc, fs, beta)
    n = y.size
    df = fs/n
    if guard is None:
        guard = int(np.ceil(np.hypot(1., beta/np.pi))) if beta else 0
    guard = index(guard)
    if guard < 0:
        raise ValueError("Negative guard")
    # Include bin centers through the stated band, tolerating roundoff.
    stop = int(np.floor(band/df + 8*np.finfo(float).eps*n)) + 1
    bins = np.zeros(len(f), dtype=np.uint8)
    bins[guard+1:stop] = 3  # remaining in-band bins start as noise
    centers = {0: 0.}
    lines = []
    for order in range(1, harmonics+1):
        hz = alias_hz(order*tone, fs)
        tol = 16*np.finfo(float).eps*fs*order
        if hz > band+tol:
            lines.append((order, hz, "outside"))
            continue
        same = next((h for h, a in centers.items() if abs(a-hz) <= tol), None)
        if same is not None and order > 1:
            lines.append((order, hz, f"coincides with H{same}"))
            continue
        k = int(np.floor(hz/df + .5))
        start, end = k-guard, min(k+guard+1, stop)
        if start <= guard or start >= end or np.any(bins[start:end] != 3):
            raise ValueError(f"H{order} mask unresolved. Lengthen the record or reduce the guard")
        bins[start:end] = 1 if order == 1 else 2
        centers[order] = hz
        lines.append((order, hz, "signal" if order == 1 else "distortion"))

    if not np.any(bins == 3):
        raise ValueError("No bins left for noise")
    sig, dist, noise = (float(p[bins == i].sum()) for i in (1, 2, 3))
    # SFDR uses a local power sum about the strongest residual peak. Do not
    # reintroduce any excluded fundamental, DC or out-of-band bins.
    residual = np.where(bins >= 2, p, 0.)
    peak = int(np.argmax(residual))
    spur = float(residual[max(0, peak-guard):peak+guard+1].sum())
    reference = full_scale**2 / 2.
    level = _db(sig, reference)
    sndr = _db(sig, noise+dist)
    slope = 20*np.log10(2.)
    intercept = 10*np.log10(1.5)
    out = dict(n=n, dc=dc, gain=gain, bin_hz=df, enbw_bins=enbw, enbw_hz=enbw*df,
               guard=guard, noise_bins=int(np.count_nonzero(bins == 3)),
               harmonic_bins=int(np.count_nonzero(bins == 2)),
               signal=sig, noise=noise, distortion=dist, dbfs=level,
               snr_db=_db(sig, noise), thd_db=_db(dist, sig), sndr_db=sndr,
               sfdr_db=_db(sig, spur), enob=float((sndr-intercept)/slope),
               enob_corrected=float((sndr-level-intercept)/slope))
    if spectrum:
        with np.errstate(divide="ignore"):
            dbfs = 10*np.log10(p*enbw/reference)
        out.update(freq_hz=f, power=p, spectrum_dbfs=dbfs, mask=bins, lines=lines)
    return out
