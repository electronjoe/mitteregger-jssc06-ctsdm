"""Replay DC boundaries and the single-excursion argument with a second flow."""
from copy import deepcopy
from fractions import Fraction as Q
import unittest

from mpmath.ctx_iv import MPIntervalContext

from formal import bounded, dc_ranges as dc


def half_clocks(iv, case):
    """Closed trigonometric form of exp(M/2) and its integral, no CT Taylor code."""
    # Reuse just the five nominal inputs. Compute the pair and RC scaling here.
    m, h, _, sense, _ = dc.ct.model(False)

    def scalar(x):
        if x.lo != x.hi:
            raise ArithmeticError('expected an exact coefficient')
        return iv.mpf(x.lo)/dc.ct.S

    p, q, r, w2, d = map(scalar, (m[1][0], m[2][0], -h[2], -m[1][2], -sense[3]))
    w, j = iv.sqrt(w2), iv.mpf(0)
    if case.pair:
        q, r, j, d = q+d*w2, r-d*w*iv.tan(w/4), d*w/iv.sin(w/2), 0
    k = iv.mpf(str(1/case.rc_ratio))
    p, q, w, r, j = p*k**3, q*k**2, w*k, r*k, j*k
    m = iv.matrix([[0, 0, 0], [p, 0, -w**2], [q, 1, 0]])
    s, a = iv.sin(w/2)/w, (1-iv.cos(w/2))/w**2
    # M^3 = -w^2 M.
    f = iv.eye(3) + s*m + a*m**2
    g = iv.eye(3)/2 + a*m + (iv.mpf('0.5')-s)/w**2*m**2

    def advance(x, u, y):
        old = x[3]
        z = f*x[:3, :] + g*iv.matrix([u-old, 0, -r*old])
        z = f*z + g*iv.matrix([u-y, 0, -r*y-j*(y-old)])
        return iv.matrix([z[0], z[1], z[2], y])

    return advance, iv.matrix([[0, 0, 1, -d]])


class TestDCRanges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = dc.certificate()
        cls.iv = MPIntervalContext()
        cls.iv.dps = 60

    def test_classifications(self):
        counts = [[16, 47, 130], [16, 43, 125], [16, 41, 124],
                  [16, 48, 128], [16, 44, 127], [16, 41, 122]]
        for row, expected in zip(self.record['classification'], counts, strict=True):
            self.assertEqual(row['surviving_histories'], expected)
            self.assertEqual(row['cuts'], 17*(1+sum(expected[:-1])))
            self.assertLess(Q(row['upper']['abs_v_from_4']), Q(16, 15))
            ends = row['no_overload']
            self.assertTrue(all(s['left']['included'] for s in ends))
            flags = [False, True, True]
            if row['rc_ratio'] == '51/50':
                flags.insert(0, False)
            self.assertEqual([s['right']['included'] for s in ends], flags)
        nominal = self.record['classification'][1]['no_overload']
        levels, _ = bounded.partition(bounded.enclosed_map(), removed=False, last=3)
        for pair, span in zip(nominal, bounded.union(levels[-1]), strict=True):
            for side, x in [('left', span.lo), ('right', span.hi)]:
                lo, hi = map(Q, pair[side]['enclosure'])
                self.assertLess(max(abs(lo-x), abs(hi-x)), Q('1e-14'))

    def test_half_clock_roots(self):
        iv = self.iv
        for case, row in zip(dc.cases(), self.record['classification'], strict=True):
            advance, c = half_clocks(iv, case)

            def forced(u, words):
                x = iv.zeros(4, 1)
                for k in words:
                    x = advance(x, u, iv.mpf(k)/15)
                return 15*(c*x)[0]

            for span in row['no_overload']:
                for cut in span.values():
                    words = cut['previous_times_15']
                    bias = forced(0, words)
                    slope = forced(1, words)-bias
                    root = (cut['threshold_times_15']-bias)/slope
                    lo, hi = cut['enclosure']
                    self.assertLessEqual(Q(hi)-Q(lo), Q('1e-18'))
                    self.assertIn(root, iv.mpf([lo, hi]))

    def test_replay_recovery(self):
        """Use independent half clocks for the CT prefix and a 20-lag tail."""
        iv = self.iv
        advance, c = half_clocks(iv, dc.Case(False, Q(1)))
        dc_value, x = iv.mpf('0.44'), iv.zeros(4, 1)
        startup = self.record['recovery']['startup']
        sampled = bounded.replay(Q('.44'), removed=False, last=3)
        for n, (step, (decimal, code)) in enumerate(zip(startup, sampled, strict=True)):
            v = (c*x)[0]
            lo, hi = step['v']
            self.assertIn(v, iv.mpf([lo, hi]))
            self.assertTrue(Q(lo) <= decimal <= Q(hi))
            k = -15 + 2*sum(15*v >= t for t in range(-14, 15, 2))
            self.assertEqual(k, code)
            self.assertEqual(k, step['code_times_15'])
            self.assertTrue(abs(15*v) > 16 if n == 2 else abs(15*v) < 16)
            word = iv.mpf(k)/15
            self.assertLess(abs(word-v), iv.mpf('.076'))
            x = advance(x, dc_value, word)

        zero = iv.zeros(4, 1)
        u, b = advance(zero, 1, 0), advance(zero, 0, 1)
        a = iv.zeros(4)
        for i in range(4):
            a[:, i] = advance(iv.eye(4)[:, i], 0, c[i])
        power, step, gain, norm_sum = iv.eye(4), 0, 0, 0
        for i in range(20):
            lag = c*power
            norm_sum += sum(abs(z) for z in lag)
            step += (lag*u)[0]
            gain += abs((lag*b)[0])
            if i >= 3:
                self.assertLess(abs(step), iv.mpf('1.069'))
            power *= a
        self.assertLess(iv.mnorm(power, 'inf'), iv.mpf('0.00001'))
        self.assertLess(iv.norm(b, 'inf'), 2)
        self.assertLess(iv.norm(u, 'inf'), 2)
        tail = 2*norm_sum/99999
        self.assertLess(tail, iv.mpf('0.001'))
        self.assertLess(gain+tail, iv.mpf('4.5'))
        self.assertEqual(Q(self.record['recovery']['abs_v_from_4_lt']),
                         Q('.44')*Q('1.07') + Q('.076')*Q('4.5'))

    def test_negative_controls(self):
        for words, cap, issue in [((1, 5, 15, 13), '.076', 'word'),
                                  ((1, 3, 15, 13), '.075', 'error cap'),
                                  ((1, 3, 15, 13), '.14', 'induction')]:
            with self.assertRaisesRegex(ArithmeticError, issue):
                dc.recovery(Q('.44'), words, Q(cap))
        with self.assertRaisesRegex(ArithmeticError, 'word'):
            dc.recovery(Q('.45'), (1, 3, 15, 13), Q('.076'))
        model = dc.Case(True, Q(1)).flow()
        model.drive[2] = dc.ct.I('0.8', '1.2')
        with self.assertRaisesRegex(ArithmeticError, 'cut'):
            model.partition()

    def test_corrupt_endpoint_rejected(self):
        bad = deepcopy(self.record)
        bad['classification'][0]['no_overload'][0]['right']['included'] = True
        with self.assertRaisesRegex(ArithmeticError, 'mismatch'):
            dc.check(bad)

    def test_grid_labels_and_uncertainty(self):
        expected = [2106, 2174, 2219, 2104, 2155, 2189]
        for row, n in zip(self.record['classification'], expected, strict=True):
            intervals = row['no_overload']
            self.assertEqual(len(dc.grid_membership(intervals, 2000)), n)
        bad = deepcopy(intervals)
        bad[0]['left']['enclosure'] = ['-.6081', '-.6079']
        with self.assertRaisesRegex(ArithmeticError, 'grid too near a cut'):
            dc.grid_membership(bad, 2000)
