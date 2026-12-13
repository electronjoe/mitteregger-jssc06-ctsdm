#!/usr/bin/env python3
"""An all-time quantizer bound for two reconstructed CT sigma-delta loops.

Run with Python 3.10+ and the standard library. No files or network needed.
Source of the decimal model parameters and timing conventions
https://github.com/electronjoe/mitteregger-jssc06-ctsdm/tree/a04a3a05f8fcafab073c8864bedcb94dfe8000d8
See results/exact_baseline.json ("loop"), engine.py and docs/circuit.md.
This is a separate, computer-assisted mathematical argument. Its derivation,
code and Python integer arithmetic are trusted. No proof assistant is assumed.

Claim
-----
The samples v_n at the input of the ideal four-bit flash stay strictly inside
[-16/15, 16/15] indefinitely for either model below. Time is in 640 MHz clock
periods T. Reset all three states and the previous code to zero. Require a
continuous input u starting at zero, |u| <= 0.64, Lipschitz constant <= 0.026
per T, and a shared main feedback edge within 2 ps of the nominal T/2 on
each cycle. The edge may vary arbitrarily within that interval. Sample times
and the second feedback edge remain exact. DAC endpoints are -1 and +1.
The bounds are sufficient. The largest safe range is unknown.

Equations and argument
----------------------
In cycle n, a switches from y_(n-1) to y_n at the main edge. The delayed copy
stays at y_(n-1) throughout the cycle. With b = (1,0,0) and M defined below,

  x' = M x + b u + h y_(n-1) + k (a - y_(n-1))
  h = (-1,0,-r), k = (-1,0,-r-j)
  w_n = (x(n), y_(n-1)),  v_n = C w_n = x3(n) - d y_(n-1).

Q selects the nearest of 16 levels (2i-15)/15 for 0 <= i <= 15, with either
choice allowed at ties. Set e_n = y_n - v_n with y_n = Q(v_n). This identity
is exact even with the nonlinear quantizer. The error is <= 1/15 in absolute
value as long as |v_n| <= 16/15. Outer codes are allowed.

Write F(t)=exp(M t), L(t)=integral from 0 to t of F(tau) d tau. For the
nominal edge the coefficient of y_n is B = (L(1/2) k, 1). Substituting y_n =
C w_n + e_n gives the sampled transition matrix A in kernels(). The DC state s
satisfies C s = 1 and A s + (L(1) b,0) = s by direct substitution in the ODE.
With z_n = w_n - s u(n), z_0 = 0, variation of constants and integration of
u' (which exists almost everywhere for Lipschitz u) give the exact identity

  z_(n+1) = A z_n + B e_n + integral_0^1 R(t) u'(n+1-t) dt + p_n
  R(t) = (L(t) b,0) - s,      v_n = u(n) + C z_n.

For main edge 1/2 + eps_n, p_n is (y_n - y_(n-1)) times the oriented
integral of (F(t) k,0) from 1/2 to 1/2 - eps_n. The code difference is at
most 2. This term needs no probabilistic independence or timing linearization.

For each lag i >= 0 apply C A^i to all three terms. Bound their absolute
contributions separately, sum over time, and add the input amplitude. The
infinite tail is bounded by a geometric series. At any hypothetical first
overload all previous quantizer errors satisfy the assumed bound. The sum
is strictly below 16/15, a contradiction. This proves the claim by induction.

Scope
-----
The decimals define ideal real-valued continuous-time models. The second
model uses exact analytical retuning of those decimals. This says nothing
about floating-point trajectory equivalence, transistor headroom, analog
noise, sampling jitter, distortion, idle tones, ENOB or the manufactured IC.
The bounds on input and edge error are chosen here, not measured tolerances.
"""
from dataclasses import dataclass
from fractions import Fraction as Q
from math import factorial, ceil

# Endpoints are integers scaled by S. All operations round outwards.
S = 10**34
N = 34                  # Taylor terms through degree N
# Exact generator in (p,q,r,w²,d) order. Independent references stay frozen.
E1 = ('0.6131436144012371', '1.6875583496182172', '2.3212912842376277',
      '0.023131885315053186', '0.9614542784091373')


@dataclass(frozen=True)
class Policy:
    """All amplitudes in DAC peaks, time in 640 MHz clocks."""
    peak: Q = Q('0.64')
    rate: Q = Q('0.026')
    delta: Q = Q(2)/Q('1562.5')   # main edge only
    cells: int = 32
    block: int = 24

    def __post_init__(self):
        if not all(isinstance(x, Q) and x >= 0 for x in (self.peak, self.rate, self.delta)):
            raise ValueError('exact nonnegative fractions required')
        if self.delta > Q(1, 2) or not all(type(x) is int and x > 0 for x in (self.cells, self.block)):
            raise ValueError('invalid edge interval or partition')


DEFAULT = Policy()
# Compatibility with the archived review scripts. Calculations read the policy.
U, RATE, DELTA = DEFAULT.peak, DEFAULT.rate, DEFAULT.delta
CELLS, BLOCK = DEFAULT.cells, DEFAULT.block


def require(ok, msg):
    if not ok:
        raise ArithmeticError(msg)


class I:
    __slots__ = ('lo', 'hi')

    def __init__(self, lo, hi=None):
        a, b = Q(lo), Q(lo if hi is None else hi)
        require(a <= b, 'empty interval')
        self.lo, self.hi = (S*a)//1, ceil(S*b)

    @classmethod
    def raw(cls, a, b):
        obj = cls.__new__(cls)
        obj.lo, obj.hi = a, b
        return obj

    def __add__(self, other):
        y = box(other)
        return I.raw(self.lo + y.lo, self.hi + y.hi)

    __radd__ = __add__

    def __neg__(self):
        return I.raw(-self.hi, -self.lo)

    def __sub__(self, other):
        return self + (-other)

    def __rsub__(self, other):
        return (-self) + other

    def __mul__(self, other):
        y = box(other)
        p = (self.lo*y.lo, self.lo*y.hi, self.hi*y.lo, self.hi*y.hi)
        return I.raw(min(p)//S, -((-max(p))//S))

    __rmul__ = __mul__

    def __truediv__(self, other):
        y = box(other)
        require(y.lo > 0, 'positive denominator needed')
        return self * I(Q(S, y.hi), Q(S, y.lo))

    def mag(self):
        return Q(max(-self.lo, self.hi), S)


def box(x):
    return x if isinstance(x, I) else I(x)


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def mv(A, v):
    return [dot(row, v) for row in A]


def mm(A, B):
    return [[dot(row, col) for col in zip(*B, strict=True)] for row in A]


def eye(n):
    return [[I(int(i == j)) for j in range(n)] for i in range(n)]


def one(v):
    return sum(x.mag() for x in v)


def inf(v):
    return max(x.mag() for x in v)


def norm(A):
    return max(map(one, A))


def trig(square, sinc):
    """cos(x) or sin(x)/x from x^2 <= 1, using alternating series."""
    require(0 <= square.lo <= square.hi <= S, 'argument')
    term = I(1)
    value = term
    for n in range(1, 11):
        m = 2*n + int(sinc)
        term = -term*square / (m*(m-1))
        value += term
    err = Q(1, factorial(22 + int(sinc)))
    return value + I(-err, err)


def model(pair):
    # Read these as exact decimal rationals, ordered c, b, a, w2, r in E1.
    p, q, r, w2, d = map(I, E1)
    j = I(0)
    if pair:
        # q += d*w^2, r -= d*w*tan(w/4), j = d*w/sin(w/2).
        q += d*w2
        r -= d*(w2/4)*trig(w2/16, True)/trig(w2/16, False)
        j = 2*d/trig(w2/4, True)
        d = I(0)
    M = [[I(0)]*3, [p, I(0), -w2], [q, I(1), I(0)]]
    x1 = w2*(1+d)/p
    s = [x1, r-q*x1, 1+d, I(1)]
    C = [I(0), I(0), I(1), -d]
    return M, [I(-1), I(0), -r], [I(-1), I(0), -r-j], C, s


def propagator(M):
    """Enclose both F(t) and L(t) for any interval in [0,1]."""
    require(norm(M) <= 3 and N >= 6, 'Taylor tail hypothesis')
    # ||M^i t^i/i!||_inf <= 3^i/i!. Ratio after N is at most 1/2.
    # The integral of the omitted terms over length <= 1 obeys the same cap.
    err = 2*Q(3**(N+1), factorial(N+1))
    rem = I(-err, err)
    coeff = [eye(len(M))]
    for i in range(1, N+1):
        coeff.append([[x/i for x in row] for row in mm(coeff[-1], M)])

    integrated_coeff = [[[x/(i+1) for x in row] for row in mat]
                        for i, mat in enumerate(coeff)]

    def evaluate(t, integrated=False):
        require(0 <= t.lo <= t.hi <= S, 'time outside clock')
        series = integrated_coeff if integrated else coeff
        out = [[I(0)]*len(M) for _ in M]
        for mat in reversed(series):
            for j, row in enumerate(mat):
                for k, a in enumerate(row):
                    out[j][k] = out[j][k]*t + a
        return [[(x*t if integrated else x)+rem for x in row] for row in out]
    return evaluate


def kernels(pair, delta=None, cells=None, *, policy=DEFAULT):
    """Enclose the sample map and the continuous slew and edge kernels."""
    delta = policy.delta if delta is None else delta
    cells = policy.cells if cells is None else cells
    require(isinstance(delta, (int, Q)), 'exact edge bound required')
    require(0 <= delta <= Q(1, 2) and cells > 0, 'parameters')
    M, h, k, C, s = model(pair)
    flow = propagator(M)
    F = flow(I(1))
    Lh = mv(flow(I(1), True), h)
    B = mv(flow(I('0.5'), True), k) + [I(1)]
    A = [F[i]+[Lh[i]-B[i]] for i in range(3)] + [[I(0)]*4]
    A = [[x+B[i]*C[j] for j, x in enumerate(row)] for i, row in enumerate(A)]

    # Enclose each continuous kernel over complete intervals, including endpoints.
    R = []
    for m in range(cells):
        L = flow(I(Q(m, cells), Q(m+1, cells)), True)
        R.append([row[0]-s[i] for i, row in enumerate(L)] + [-s[3]])
    K = mv(flow(I(Q(1, 2)-delta, Q(1, 2)+delta)), k) + [I(0)]

    return A, B, C, R, K


def check(pair, delta=None, cells=None, block=None, *, policy=DEFAULT):
    """Return contraction and upper bounds. Safety requires sum(parts) < 16/15."""
    delta = policy.delta if delta is None else delta
    cells = policy.cells if cells is None else cells
    block = policy.block if block is None else block
    require(block > 0, 'block length')
    A, B, C, R, K = kernels(pair, delta, cells)
    P = eye(4)
    rows = []
    for _ in range(block):
        rows.append(mm([C], P)[0])
        P = mm(P, A)
    rho = norm(P)
    require(rho < 1, 'contraction inconclusive')
    # For i = r + q*block, ||C A^i||_1 <= ||C A^r||_1 rho^q.
    tail = sum(map(one, rows))*rho/(1-rho)

    def gain(vector):
        return sum(dot(row, vector).mag() for row in rows) + tail*inf(vector)

    contributions = (policy.peak, gain(B)/15, policy.rate*sum(map(gain, R))/cells, 2*delta*gain(K))
    return rho, contributions


def upper(x):
    """Six decimals rounded toward +infinity, for nonnegative rationals."""
    k = ceil(x*10**6)
    return f'{k//10**6}.{k%10**6:06d}'


if __name__ == '__main__':
    for pair, label in [(False, 'Direct compensation'), (True, 'Retuned DAC pair')]:
        rho, parts = check(pair)
        print(label)
        print(f'  ||A^{BLOCK}||_inf <= {upper(rho)}')
        for name, part in zip(('input', 'quantization', 'slew', 'edge'), parts):
            print(f'  {name:14} <= {upper(part)}')
        total = sum(parts)
        require(total < Q(16, 15), 'inconclusive bound, no counterexample implied')
        print(f'  All decisions: |v| <= {upper(total)} < 16/15')
