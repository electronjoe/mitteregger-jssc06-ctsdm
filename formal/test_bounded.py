"""Independent point and boundary checks for the all-DC result."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import unittest

if __package__:
    from . import bounded as b
else:
    import bounded as b


def integrate(dc, removed, last):
    """Diagnostic Taylor integration of the two holds, independent of A, B, C."""
    p, q, r = map(D, ('0.6131436144012371', '1.6875583496182172', '2.3212912842376277'))
    w2 = D('0.023131885315053186')
    gain = D(0) if removed else D('0.9614542784091373')
    with localcontext() as ctx:
        ctx.prec = 50
        x1 = x2 = x3 = prev = D(0)
        for _ in range(last+1):
            v = x3 - gain*prev
            k = -15 + 2*sum(15*v >= t for t in range(-14, 15, 2))
            yield Q(v), k
            word = D(k)/15
            for dac in (prev, word):
                a, c, f = D(dc)-dac, p*x1-w2*x3, q*x1+x2-r*dac
                for i in range(1, 23):
                    # Taylor term i over T/2. Differentiate once for term i+1.
                    a, c, f = a/(2*i), c/(2*i), f/(2*i)
                    x1, x2, x3 = x1+a, x2+c, x3+f
                    a, c, f = D(0), p*a-w2*f, q*a+c
            prev = word


class TestDC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.safe, cls.bounds, cls.direct, cls.removed, cls.trace = b.check()

    def test_classification(self):
        self.assertEqual(self.direct, [16, 43, 125])
        self.assertEqual(self.removed, [16, 27, 81, 172, 320, 234, 127, 37, 29, 14, 17, 0])
        expected = [('-0.599893867310', '-0.540506333745', False),
                    ('-0.525246302874', '0.437781051631', True),
                    ('0.447957182259', '0.512875548891', True)]
        for span, (lo, hi, closed) in zip(self.safe, expected, strict=True):
            self.assertLess(abs(span.lo-Q(lo)), Q('5e-13'))
            self.assertLess(abs(span.hi-Q(hi)), Q('5e-13'))
            self.assertEqual(span.closed, closed)
        for value, limit in zip(self.bounds, ('0.00008', '1.07', '4.5'), strict=True):
            self.assertLess(value, Q(limit))

    def test_exact_ties_and_limits(self):
        # At -10/15 the upper code -9/15 causes overload one decision later.
        endpoints = [x for s in self.safe for x in (s.lo, s.hi)]
        cases = [(3, -16, -15), (1, -10, -9), (2, -16, -15),
                 (2, 16, 15), (1, 4, 5), (2, 16, 15)]
        for x, (n, threshold, code) in zip(endpoints, cases, strict=True):
            trace = list(b.replay(x, removed=False, last=3))
            self.assertEqual(trace[n], (Q(threshold, 15), code))
            hits = [j for j, (v, _) in enumerate(trace) if 15*abs(v) > 16]
            self.assertEqual(hits, [2] if threshold == -10 else [])

    def test_safe_histories_replay(self):
        levels, _ = b.partition(b.enclosed_map(), removed=False, last=3)
        for span, history in levels[-1]:
            for u in (span.lo, (span.lo+span.hi)/2):
                trace = list(b.replay(u, removed=False, last=3))
                self.assertEqual(tuple(k for _, k in trace), history)
                self.assertTrue(all(15*abs(v) <= 16 for v, _ in trace))

    def test_independent_continuous_trajectories(self):
        self.assertEqual([k for _, k in self.trace],
                         [1, 1, 1, 3, 3, 1, -1, 1, 9, 5, -15, -13, 15])
        cases = [('0.44', False, 3, [2]), ('0.45', False, 3, []), ('0.0985', True, 12, [12])]
        for u, removed, last, expected in cases:
            actual = list(integrate(u, removed, last))
            self.assertEqual([n for n, (v, _) in enumerate(actual) if 15*abs(v) > 16], expected)
            reference = b.replay(Q(u), removed=removed, last=last)
            for (v, k), (v0, k0) in zip(actual, reference, strict=True):
                self.assertEqual(k, k0)
                self.assertLess(abs(v-v0), Q('1e-12'))

    def test_ambiguous_order_fails_closed(self):
        a, u, y = b.enclosed_map()
        u[2] = b.ct.I('0.8', '1.2')
        with self.assertRaisesRegex(ArithmeticError, 'Unresolved ordering'):
            b.partition((a, u, y), removed=False, last=1)
