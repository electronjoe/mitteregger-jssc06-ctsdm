"""Regression and identity checks. No existing result file is read."""
from decimal import Decimal, localcontext
from fractions import Fraction
from math import factorial
import unittest

from formal import independent as k


class IndependentTests(unittest.TestCase):
    def encloses(self, interval, x):
        self.assertLessEqual(Fraction(interval.lo), x)
        self.assertGreaterEqual(Fraction(interval.hi), x)

    def overlaps(self, a, b):
        self.assertLessEqual(a.lo, b.hi)
        self.assertLessEqual(b.lo, a.hi)

    def test_outward(self):
        x = k.Box(Decimal("-0.38"), Decimal("1.25"))
        y = k.Box(Decimal("0.1"), Decimal("3.71"))
        with localcontext() as ctx:
            ctx.prec = 3  # Operations must use private directed contexts.
            for a in (Fraction(x.lo), Fraction(x.hi)):
                for b in (Fraction(y.lo), Fraction(y.hi)):
                    for op in (lambda u,v: u+v, lambda u,v: u-v,
                               lambda u,v: u*v, lambda u,v: u/v):
                        self.encloses(op(x, y), op(a, b))
            self.encloses(k.ONE/15, Fraction(1, 15))
        with self.assertRaises(ArithmeticError):
            _ = y/x
        with self.assertRaises(TypeError):
            k.box(0.1)

    def test_trig_vs_exact_longer_series(self):
        for t in ("0", "0.25", "0.5", "1", "4", "6.5"):
            x = -Fraction("0.023131885315053186") * Fraction(t)**2
            s, c = k.trig(k.box(t))
            for n in (24, 25):
                self.encloses(c, sum(x**i / factorial(2*i) for i in range(n)))
                self.encloses(s, sum(Fraction(t)*x**i / factorial(2*i+1)
                                     for i in range(n)))
        with self.assertRaises(ArithmeticError):
            k.trig(k.box(7))

    def test_full_feedback_and_step(self):
        for paired in (False, True):
            q, r, d, j = k.parameters(paired)
            D, den = k.denominator(q, r, d, j)
            e, residual, jitter = k.response(D, den, q, r, j)

            def L(t):
                s, c = k.trig(t)
                return k.A*(t-s)+q*(1-c)/k.W2

            def raw(t):
                s, c = k.trig(t)
                return k.A*(1-c)+q*s+(r+j)*c

            # One y pulse drives a for a full clock except at the first sample.
            def pulse(lag):
                a = k.box(lag)-k.HALF
                b = a-1 if lag > 1 else k.ZERO
                g = L(a)-L(b)+(r+j)*(k.trig(a)[0]-k.trig(b)[0])
                if lag == 1:
                    return g+d
                return g-j*(k.trig(k.box(lag-1))[0]-k.trig(k.box(lag-2))[0])

            self.overlaps(sum(den), 2*k.A*(1-k.trig(k.ONE)[1]))
            for m in range(1, 7):
                self.encloses(e[m] + sum(pulse(i)*e[m-i] for i in range(1, m+1)), 0)
            for z in (k.ZERO, k.HALF, k.ONE):
                basis = k.phase(z, z)
                for m in range(6):
                    direct = sum(e[i]*L(m-i+z) for i in range(m+1))-int(m >= 1)
                    direct_edge = sum(e[i]*raw(m-i+z) for i in range(m+1))
                    self.overlaps(k.value(residual[m], basis), direct)
                    self.overlaps(k.value(jitter[m], basis), direct_edge)

    def test_contraction(self):
        with self.assertRaises(ArithmeticError):
            k.norm([Decimal(1)]*5, k.ONE)
        total, tail = k.norm([Decimal(1)]*5, k.HALF)
        self.encloses(total, 9)
        self.encloses(tail, 4)

    def test_all_cases(self):
        data = k.report()
        self.assertEqual(Decimal(data["edge_radius_clocks"]), Decimal("0.00128"))
        for model in ("decimal", "paired"):
            case = data[model]
            self.assertLess(Decimal(case["contraction_upper"]), Decimal("0.989"))
            for bound in case["tail_only_upper"].values():
                self.assertLess(Decimal(bound), Decimal("3e-12"))
            for shift in ("0", "0.004"):
                row = case["by_threshold_shift"][shift]
                self.assertLess(Decimal(row["abs_v_plus_shift_upper"]), Decimal("1.052"))
                self.assertGreater(Decimal(row["margin_lower"]), Decimal("0.0147"))


if __name__ == "__main__":
    unittest.main()
