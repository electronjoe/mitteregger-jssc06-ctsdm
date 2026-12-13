"""Independent numeric and symbolic checks of the gain certificate."""
import unittest
import numpy as np
import sympy as sp

from formal.gain import certificate, coefficients
from engine import candidate
from study import radius


class GainTest(unittest.TestCase):
    def test_crossings_and_interior(self):
        r = certificate()
        lo, hi = r['lower_approx'], r['upper_approx']
        self.assertLess(abs(lo-.4464), .0001)
        for k in (lo, hi):
            self.assertAlmostEqual(radius(candidate(), .5, k), 1., places=11)
        for k in (.01, lo-.0001, lo+.0001, 1., hi-.0001, hi+.0001, 2.):
            self.assertEqual(radius(candidate(), .5, k) < 1, lo < k < hi)

    def test_routh_against_sampled_map(self):
        from engine import maps
        p = coefficients()[:5]
        for k in (sp.Rational(1, 2), sp.Rational(6, 5)):
            f = maps(candidate(), .5, 0.)
            m = np.vstack((f[:, :4], np.zeros(4))) + np.outer(
                np.r_[f[:, 4], 1.], [0, 0, float(k), -float(k)*candidate().d])
            q = [float(c.eval(k)) for c in p]
            for s in (-.5, -.125, 0, .75):
                self.assertAlmostEqual(np.polyval(q, s),
                    np.linalg.det((1+s)*np.eye(4)-(1-s)*m), places=12)
