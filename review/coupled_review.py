"""Independent half-cycle compensation check using elementary convolution.

Run with python3 coupled_review.py. No project code, data or scientific
packages required. All gains refer to the positive magnitude being subtracted.
Time is measured in modulator periods. This checks only ideal forced feedback.
"""

from fractions import Fraction
from math import cos, factorial, fsum, log10, pi, sin, sinh, sqrt, tan
import random


def replacement(w, h, direct=1.0):
    """Return paired DAC gain and changes in B, C. See the companion proof."""
    if w == 0:
        return direct / h, 0.0, 0.0
    a = direct * w / sin(w * h)
    return a, direct * w**2, -direct * w * tan(w * h / 2)


def rectangle(t, start, w):
    """Cosine and sine/w convolutions against a unit rectangle of width 1."""
    right = t - start
    if right <= 0:
        return 0.0, 0.0
    left = max(0.0, right - 1.0)
    if not w:
        return right - left, (right**2 - left**2) / 2
    mid = w * (right + left) / 2
    scale = 2 * sin(w * (right - left) / 2) / w
    return cos(mid) * scale, sin(mid) * scale / w


def correction(t, w, a, db, dc, h=0.5, delay=0.5, sign=-1.0):
    """Correction for one unit output code q[0] and zero prehistory.

    'db' enters through the feedforward path. 'dc' adjusts ordinary
    last-stage feedback. Neither is part of the matched DAC difference.
    """
    near, feedforward = rectangle(t, delay, w)
    far, _ = rectangle(t, delay + h, w)
    return a * (near + sign * far) + db * feedforward + dc * near


def worst(codes, taps, direct):
    """Maximum absolute sampled error over all codes and the available tail."""
    return max(abs(fsum(x * taps[n - j] for j, x in enumerate(codes) if j <= n)
                   - (direct * codes[n] if n < len(codes) else 0.0))
               for n in range(len(taps)))


def forced_tests():
    generator = random.Random(2643)
    cases = [[1.0], [1.0] * 128, [1.0, -1.0] * 64,
             [(2 * generator.randrange(16) - 15) / 15 for _ in range(128)]]
    # 15.5 MHz is an illustrative notch. Include the uncoupled limit and
    # two artificial resonances. The non-half case exercises both delay indices.
    w0 = 2 * pi * 15.5 / 640
    peak = 0.0
    for w in (0, 0.08, w0, 0.4):
        for h, delay in ((0.5, 0.5), (0.25, 0.5), (0.625, 0.375)):
            for d in (1.0, 0.375):
                gains = replacement(w, h, d)
                taps = [correction(n, w, *gains, h=h, delay=delay)
                        for n in range(1, 257)]
                for codes in cases:
                    peak = max(peak, worst(codes, taps, d))
    # 256 samples, 128 terms, subtraction of shifted trigonometric functions
    # at arguments up to 103 rad. This is a floating-point regression guard.
    assert peak < 2e-11
    print(f"max sampled error, 96 ideal checks = {peak:.3g}")
    a, db, dc = replacement(w0, 0.5)
    print(f"illustrative unit D, w = {w0:.12g}, a = {a:.12g}, "
          f"delta B = {db:.12g}, delta C = {dc:.12g}")
    intersample = correction(0.75, w0, a, db, dc)
    print(f"unit code at t=0.75, replacement = {intersample:.9f}, direct = 1")
    assert 0.45 < intersample < 0.55
    for label, gains, extra in (
        ("isolated-integrator gain in resonator", (2, 0, 0), {}),
        ("same gain as retuned pair, no B,C changes", (a, 0, 0), {}),
        ("opposite second DAC polarity", (a, db, dc), {"sign": 1.0}),
        ("relative delay shortened 0.01 T", (a, db, dc), {"h": 0.49}),
        ("relative delay lengthened 0.01 T", (a, db, dc), {"h": 0.51}),
    ):
        values = [correction(n, w0, *gains, **extra) for n in range(1, 17)]
        err = max(abs(value - float(k == 0)) for k, value in enumerate(values))
        print(f"{label}: q[0]=1, y[1:3]={values[0]:.8f}, {values[1]:.8f}, "
              f"max error over 16 samples={err:.6g}")
        assert err > 0.01
    # A half-period unit-height difference gives half a unit of area.
    assert correction(1, 0.0, 1.0, 0.0, 0.0) == 0.5


def markov_tests():
    """Exact ZOH arithmetic for F(s)=1/s + 1/s^2 + 1/s^3, a synthetic loop."""
    h = Fraction(1, 2)

    def primitive(t):
        return t + t**2 / 2 + t**3 / 6

    b = primitive(2 * h)
    direct = primitive(h)
    # The impulse of the strictly proper part after advancing by h is
    # f(t+h) = 13/8 + (3/2)*t + t^2/2. Integrate another half-cycle.
    strict_first = Fraction(13, 8) * h + Fraction(3, 4) * h**2 + h**3 / 6
    assert b == Fraction(5, 3) and direct == Fraction(31, 48)
    assert direct + strict_first == b and direct != b
    print(f"exact ZOH example: b={b}, b'={direct}, b-b'={strict_first}")


def window_tests():
    """Continuous Kaiser check with leading symmetric-grid correction.

    Ignore the common I0(beta) divisor. The mean square follows from
    multiplying the two power series and integrating term by term.
    """
    beta = 17
    mean = sinh(beta) / beta
    mean2 = fsum(beta**(2*k) / (factorial(k)**2 * (2*k + 1))
                 for k in range(80))
    for length, tone in ((32768, 4), (2097152, 16)):
        position = Fraction(length * tone, 40)
        off = position - round(position)
        assert off == Fraction(-1, 5)
        # The continuous width is N-1 sample spacings for a symmetric window.
        width = (length - 1) / length
        enbw = mean2 / mean**2 / width
        r = sqrt(beta**2 - (pi * float(off) * width)**2)
        scallop = sinh(r) / r / mean
        peak = 10 * log10(scallop**2 / enbw)
        assert 2.3711 < enbw < 2.3713 and -3.846 < peak < -3.843
        print(f"approximate Kaiser, N={length}: ENBW={enbw:.6f} bins, "
              f"power-normalized peak={peak:.6f} dB")


def arithmetic_tests():
    """Check definitions using printed rounded values, independently of fitting."""
    con = -10 * log10(10**(-76 / 10) + 10**(-78 / 10))
    enob = (con - 1.76) / 6.02
    assert round(con) == 74 and round(enob) == 12
    print(f"disjoint noise and distortion: SNDR={con:.6f} dB, ENOB={enob:.6f}")
    for mw in (20, 58):
        fom = mw * 1e-3 / (2**12 * 40e6) * 1e15
        print(f"12-bit FoM at {mw} mW = {fom:.6f} fJ/step")
    listed = 20 + 18 + 12 + 4
    print(f"power rows {listed} mW, stated total minus rows {58-listed} mW")
    assert 58 - 0.5 > listed + 4 * 0.5  # conditional on nearest-mW rounding
    nfft = 2**21
    df = 40e6 / nfft
    for width in (20, df):
        scaled = 20 * log10(16 / 640) + 10 * log10(width)
        assert round(scaled) == -19
        print(f"SSB density to power at {width:.6f} Hz = {scaled:+.6f} dB")


if __name__ == "__main__":
    markov_tests()
    forced_tests()
    arithmetic_tests()
    window_tests()
