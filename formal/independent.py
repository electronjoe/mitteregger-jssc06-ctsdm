"""Independent sample bound. Only Python's standard library is needed.

See independent.md for the convolution identity, phase basis and tail proof.
All operations on noninteger quantities use directed Decimal contexts.
"""
from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR
from functools import lru_cache
import json
from pathlib import Path


PRECISION = 48
TERMS = 18
LENGTH = 48
BINS = 256
DOWN = Context(prec=PRECISION, rounding=ROUND_FLOOR)
UP = Context(prec=PRECISION, rounding=ROUND_CEILING)
DISPLAY = Decimal("1e-16")


@dataclass(frozen=True)
class Box:
    lo: Decimal
    hi: Decimal

    def __post_init__(self):
        if not (self.lo.is_finite() and self.hi.is_finite() and self.lo <= self.hi):
            raise ArithmeticError("invalid interval")

    def __add__(self, b):
        b = box(b)
        return Box(DOWN.add(self.lo, b.lo), UP.add(self.hi, b.hi))

    __radd__ = __add__

    def __neg__(self):
        return Box(self.hi.copy_negate(), self.lo.copy_negate())

    def __sub__(self, b):
        return self + (-box(b))

    def __rsub__(self, b):
        return box(b) + (-self)

    def __mul__(self, b):
        b = box(b)
        pairs = ((self.lo, b.lo), (self.lo, b.hi),
                 (self.hi, b.lo), (self.hi, b.hi))
        return Box(min(DOWN.multiply(a, c) for a, c in pairs),
                   max(UP.multiply(a, c) for a, c in pairs))

    __rmul__ = __mul__

    def __truediv__(self, b):
        b = box(b)
        if b.lo <= 0:
            raise ArithmeticError("division requires a positive interval")
        return self * Box(DOWN.divide(Decimal(1), b.hi),
                          UP.divide(Decimal(1), b.lo))

    def mag(self):
        return max(self.lo.copy_abs(), self.hi.copy_abs())

    def bounds(self):
        return [str(DOWN.quantize(self.lo, DISPLAY)), str(UP.quantize(self.hi, DISPLAY))]


def box(x):
    if isinstance(x, Box):
        return x
    if not isinstance(x, (int, str, Decimal)):
        raise TypeError("use an exact decimal string or integer")
    return Box(Decimal(x), Decimal(x))


P = box("0.6131436144012371")
W2 = box("0.023131885315053186")
A = P / W2
EDGE = box(640000000) * box("2e-12")
LIMIT = box(16) / 15
HALF = box("0.5")
ONE = box(1)
ZERO = box(0)


@lru_cache(maxsize=None)
def trig(t):
    """Return sin(wt)/w and cos(wt). Bracket by consecutive Taylor sums."""
    x = W2 * t * t
    if t.lo < 0 or x.hi > 1:
        raise ArithmeticError("outside alternating-series domain")
    s, c = t, ONE
    ts, tc = t, ONE
    for m in range(1, TERMS + 1):
        ts = -ts * x / (2*m * (2*m+1))
        tc = -tc * x / (2*m * (2*m-1))
        last_s, last_c = s, c
        s, c = s + ts, c + tc
    return (Box(min(last_s.lo, s.lo), max(last_s.hi, s.hi)),
            Box(min(last_c.lo, c.lo), max(last_c.hi, c.hi)))


def parameters(paired):
    q = box("1.6875583496182172")
    r = box("2.3212912842376277")
    d = box("0.9614542784091373")
    if not paired:
        return q, r, d, ZERO
    s, c = trig(box("0.25"))
    return q + d*W2, r - d*W2*s/c, ZERO, d/trig(HALF)[0]


def denominator(q, r, d, j):
    # K is the primitive of the impulse response being subtracted for a.
    def K(t):
        s, c = trig(t)
        return A*(t-s) + q*(1-c)/W2 + (r+j)*s

    c1 = trig(ONE)[1]
    D = [ONE, -1-2*c1, 1+2*c1, -ONE]
    feedback = [ONE]  # identity plus strictly delayed feedback
    for lag in range(1, 5):
        t = box(lag-1)
        late = K(t+HALF) - K(t)
        early = d if lag == 1 else (
            K(t) - K(t-HALF) - j*(trig(t)[0] - trig(t-1)[0]))
        feedback.append(late + early)
    den = [sum(D[k] * feedback[i-k] for k in range(min(i, 3)+1))
           for i in range(5)]
    return D, den


def response(D, den, q, r, j):
    """Expand E = D/den and the filtered kernels in the common phase basis."""
    # Basis is (1, S(z), 1-C(z), z-S(z)). Build the first five raw rows.
    step, edge = [], []
    for m in range(5):
        s, c = trig(box(m))
        L = A*(m-s) + q*(1-c)/W2
        h = A*(1-c) + q*s
        g = h + (r+j)*c
        step.append((L, h, A*s + q*c/W2, A))
        edge.append((g, q*c - (r+j-A)*W2*s, A-g, ZERO))
    # For m >= 5 the step residual is homogeneous, as is the edge response.
    e, residual, jitter = [], [], []
    for m in range(LENGTH):
        lags = range(1, min(4, m)+1)
        e.append((D[m] if m < 4 else ZERO) - sum(den[k]*e[m-k] for k in lags))
        if m < 5:
            residual.append(tuple(
                sum(e[k] * step[m-k][i] for k in range(m+1)) - int(i == 0 and m >= 1)
                for i in range(4)))
            jitter.append(tuple(
                sum(e[k] * edge[m-k][i] for k in range(m+1)) for i in range(4)))
        else:
            for seq in (residual, jitter):
                seq.append(tuple(-sum(den[k]*seq[m-k][i] for k in lags)
                                 for i in range(4)))
    return e, residual, jitter


def phase(a, b):
    """Enclose the basis on [a,b] by monotonicity for 0 <= z <= 1."""
    if not (0 <= a.lo <= b.hi <= 1):
        raise ArithmeticError("phase outside supported range")
    l, u = box(a.lo), box(b.hi)
    sl, cl = trig(l)
    su, cu = trig(u)
    return (ONE, Box(sl.lo, su.hi), Box((1-cl).lo, (1-cu).hi),
            Box((l-sl).lo, (u-su).hi))


def value(row, basis):
    return row[0] + sum(row[i]*basis[i] for i in range(1, 4))


def norm(mags, rho):
    """Sum supplied upper bounds and extend them by four-term contraction."""
    if len(mags) < 5 or not (0 <= rho.lo <= rho.hi < 1):
        raise ArithmeticError("uncertified tail")
    finite = sum(map(box, mags))
    tail = 4 * rho * box(max(mags[-4:])) / (1-rho)
    return finite + tail, tail


def upper(x):
    return str(UP.quantize(x.hi, DISPLAY))


def certificate(paired):
    q, r, d, j = parameters(paired)
    D, den = denominator(q, r, d, j)
    rho = sum(box(c.mag()) for c in den[1:])
    e, residual, jitter = response(D, den, q, r, j)
    noise, tn = norm([v.mag() for v in e[1:]], rho)
    window = phase(HALF-EDGE, HALF+EDGE)
    impulse, tj = norm([value(row, window).mag() for row in jitter], rho)
    # The sum of bin suprema times bin width encloses the absolute integral.
    bins = [phase(box(i)/BINS, box(i+1)/BINS) for i in range(BINS)]
    step, ts = norm([(sum(box(value(row, b).mag()) for b in bins)/BINS).hi
                     for row in residual], rho)
    # Contraction also holds for integrals of absolute values over phase.
    bound_u = box("0.64") + box("0.026") * step
    bound_j = 2 * EDGE * impulse
    cases = {}
    for shift in ("0", "0.004"):
        h = box(shift)
        bound_e = (ONE/15+h)*noise
        v = bound_u + bound_e + bound_j
        margin = LIMIT - (v+h)
        if margin.lo <= 0:
            raise ArithmeticError("overload criterion not certified")
        cases[shift] = {
            "error_contribution_upper": upper(bound_e),
            "abs_v_upper": upper(v),
            "abs_v_plus_shift_upper": upper(v+h),
            "margin_lower": str(DOWN.quantize(margin.lo, DISPLAY)),
        }
    return {
        "denominator_ascending": [c.bounds() for c in den],
        "contraction_upper": upper(rho),
        "absolute_sums_upper": {
            "error": upper(noise), "step_residual_integral": upper(step),
            "edge_window": upper(impulse)},
        "tail_only_upper": {
            "error": upper(tn), "step_residual_integral": upper(ts),
            "edge_window": upper(tj)},
        "input_contribution_upper": upper(bound_u),
        "jitter_contribution_upper": upper(bound_j),
        "by_threshold_shift": cases,
    }


def report():
    return {
        "arithmetic": {"decimal_digits": PRECISION, "last_series_index": TERMS,
                       "first_omitted_lag": LENGTH, "phase_bins": BINS},
        "edge_radius_clocks": str(EDGE.hi),
        "decimal": certificate(False),
        "paired": certificate(True),
    }


def main():
    result = json.dumps(report(), indent=2, sort_keys=True) + "\n"
    target = Path(__file__).resolve().parents[1] / "results" / "independent.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
