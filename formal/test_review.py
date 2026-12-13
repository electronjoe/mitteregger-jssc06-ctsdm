"""Alternative checks from oscillator step responses and affine state propagation."""
from bisect import bisect_right
from fractions import Fraction as Q
import unittest

import sympy as sp

if __package__:
    from . import bounded, equivalence, invariant
else:
    import bounded, equivalence, invariant


def propagate(x, u, word):
    """Use the original A and both B columns, including in removal runs."""
    error = Q(word, 15) - x[2] - bounded.C[3]*x[3]
    return tuple(sum(a*v for a, v in zip(row, x, strict=True)) + g*u + h*error
                 for row, (g, h) in zip(bounded.A, bounded.LINEAR["B"], strict=True))


def relaxed(last, removed):
    """Split the affine state x=m*u+b. Each tie after reset admits both words."""
    def scaled(x):
        return 15*(x[2] if removed else x[2]+bounded.C[3]*x[3])

    m = propagate((0,)*4, 1, 0)
    active = [(None, None, propagate((0,)*4, 0, 1))]
    for _ in range(last):
        if scaled(m) <= 0:
            raise ArithmeticError("Expected positive slope")
        children = []
        for left, right, b in active:
            bias, slope = scaled(b), scaled(m)
            cuts = [(i-bias)/slope for i in range(-16, 17, 2)]
            for k, a, z in zip(range(-15, 16, 2), cuts[:-1], cuts[1:], strict=True):
                if left is not None:
                    a, z = max(left, a), min(right, z)
                if a <= z:
                    children.append((a, z, propagate(b, 0, k)))
        m = propagate(m, 1, 0)
        active = children
        yield [(a, z) for a, z, _ in active]


class Review(unittest.TestCase):
    def test_step_matrix(self):
        # The main and delayed steps have aged 2n-1 and 2n-2 half periods.
        c, s, k, g, j, D = sp.symbols("c s k g j D")
        matrix = sp.Matrix([[sp.chebyshevt(i, c)-1, -s*sp.chebyshevu(i-1, c),
                             s*sp.chebyshevu(i-2, c)] for i in (1, 3, 5)])
        direct = matrix*sp.Matrix([k, g, j]) + sp.ones(3, 1)*D
        sample = tuple(equivalence.step_errors(c, s, k, g, j, D))
        for a, b in zip(direct, sample, strict=True):
            self.assertEqual(sp.rem(a-b, s*s+c*c-1, s), 0)
        self.assertEqual(sp.rem(matrix.det()-8*c*s**4, s*s+c*c-1, s), 0)

    def test_closed_bins(self):
        for removed, last in ((False, 3), (True, 12)):
            original, _ = bounded.partition(bounded.enclosed_map(), removed=removed, last=last)
            for boxes, paths in zip(relaxed(last, removed), original, strict=True):
                # Even admitting both neighbors creates no extra singleton paths.
                self.assertEqual(boxes, [(s.lo, s.hi) for s, _ in paths])
                self.assertTrue(all(a < z for a, z in boxes))
            if removed:
                self.assertEqual(boxes, [])

    def test_dual_by_impulse_columns(self):
        # Expand v_n - sum_j mu_j y_(n-j) directly. The six columns correspond
        # to input, quantization error and the four additive perturbations.
        inv = invariant
        A, C = sp.Matrix(bounded.A), sp.Matrix([bounded.C])
        G = sp.Matrix(bounded.LINEAR["B"]).row_join(sp.eye(4))
        h = [C*A**i*G for i in range(inv.DEPTH+len(inv.PIVOTS))]

        def evaluate(weights, codes, startup):
            mu = [sp.Rational(m, 10**8) for m in weights]
            value = sum(max(m*c/15 for c in group)
                        for m, group in zip(mu, codes, strict=True))
            for k in range(len(mu)+(0 if startup else inv.DEPTH)):
                row = h[k].copy()
                for j, m in enumerate(mu[:k]):
                    row -= m*h[k-j-1]
                if k < len(mu):
                    row[1] -= mu[k]
                budget = inv.DISTURBANCE if k < len(mu) else inv.PAD
                value += abs(row[0])*inv.U + abs(row[1])/15 + budget*sum(map(abs, row[2:]))
            self.assertLess(value, Q(16, 15))
            self.assertEqual(Q(value), inv.bound(inv.model(), inv.U, codes, weights, startup))

        for i, (pivot, pair) in enumerate(zip(inv.PIVOTS, inv.DUALS, strict=True)):
            prefix = [(j,) for j in inv.PIVOTS[:i]]
            last = i+1 == len(inv.PIVOTS)
            evaluate(pair[0], prefix + [range(-15, pivot+int(last), 2)], False)
            evaluate(pair[1], prefix + [range(pivot+2, 16, 2)], False)
            evaluate(pair[0][:-1], prefix, True)

    def test_overload_witness(self):
        x = (0,)*4
        words = []
        thresholds = range(-14, 15, 2)
        for i, value in enumerate(invariant.WITNESS):
            v = x[2]+bounded.C[3]*x[3]
            self.assertLess(abs(v), Q(16, 15))
            if i:
                self.assertGreater(min(abs(v-Q(t, 15)) for t in thresholds), Q("8e-7"))
            words.append(2*bisect_right(thresholds, 15*v)-15)
            x = propagate(x, Q(value, 10**10), words[-1])
        peak = x[2]+bounded.C[3]*x[3]
        self.assertGreater(peak-Q(16, 15), Q("1e-6"))
        self.assertEqual((tuple(words), peak), invariant.witness())
