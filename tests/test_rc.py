"""RC perturbations in physical coordinates, sampled return and trim bounds."""
from fractions import Fraction as Q
import unittest

import numpy as np
from scipy.linalg import expm

from engine import FS, candidate, maps, response, run
from extensions import rc
from formal import ctsdm_bound as ct
from study import radius


class CommonRC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = candidate()

    def test_static_scaling(self):
        self.assertEqual(rc.plant(self.g, 'direct', 1.), self.g)
        for kind in ('held', 'coupled'):
            self.assertEqual(rc.plant(self.g, kind, 1.), self.g.physical())
        self.assertTrue({.6, .98, 1., 1.02, 1.4, 1/1.2, 1/1.3} <= set(rc.RATIOS))
        for bad in (0, -1, np.inf, np.nan):
            with self.assertRaises(ValueError):
                rc.plant(self.g, 'direct', bad)
        with self.assertRaises(ValueError):
            rc.plant(self.g, 'unknown', 1.)

    def test_integrator_coordinates(self):
        # Scale physical derivatives directly. Compare the two independent
        # old/new code columns and DC drive after the change of coordinates.
        for kind in rc.DESIGNS:
            g = self.g if kind == 'direct' else self.g.physical()
            for ratio in (.6, .98, 1.02, 1.4):
                k = 1/ratio
                j = g.j if kind == 'held' else k*g.j
                first = np.zeros((6, 6))
                first[:3, :3] = k*g.A
                first[0, 3], first[2, 3], first[0, 5] = -k, -k*g.r, k
                second = first.copy()
                second[0, 3:5] = [0., -k]
                second[2, 3:5] = [j, -k*g.r-j]
                T = np.diag([k, 1/k, 1., 1., 1., 1.])
                m = np.linalg.solve(T, expm(second/2) @ expm(first/2) @ T)
                h = rc.plant(self.g, kind, ratio)
                np.testing.assert_allclose(m[:3], maps(h, .5, 0)[:, [0, 1, 2, 3, 4, 7]],
                                           rtol=0, atol=2e-14)

    def test_alternating_codes(self):
        for kind in rc.DESIGNS:
            for ratio in rc.RATIOS:
                h = rc.plant(self.g, kind, ratio)
                inv = 1/response(h, .5, FS/2)[0]
                self.assertLess(abs(inv-rc.inverse_nyquist(h)), 2e-13)
                if ratio == 1.:
                    self.assertAlmostEqual(rc.inverse_nyquist(h), .25, places=11)

    def test_stops_and_overloads(self):
        direct = rc.plant(self.g, 'direct', 1/1.2)
        pair = rc.plant(self.g, 'coupled', 1/1.2)
        self.assertLess(radius(direct, .5), 1.)
        self.assertLess(radius(pair, .5), .6)
        self.assertGreater(radius(rc.plant(self.g, 'coupled', .6), .5), 1.)
        stopped = rc.group(direct, rc.DRIVE, phases=[0.])
        self.assertEqual(stopped['stops'], 1)
        self.assertIsNone(stopped['mean_db'])
        self.assertIsNone(stopped['sd_db'])
        ramp = rc.group(pair, rc.RAMP, phases=rc.PHASES[::4])
        self.assertEqual((ramp['stops'], ramp['overloads']), (0, 0))
        self.assertGreater(ramp['mean_db'], 85)
        self.assertGreater(ramp['sd_db'], 0)
        nominal = rc.group(self.g, rc.DRIVE)
        self.assertEqual(nominal['stops'], 0)
        self.assertGreater(nominal['overloads'], 0)
        self.assertEqual(nominal['overloads'], nominal['finished_over'])

    def test_added_phase_exposes_an_early_stop(self):
        h = rc.plant(self.g, 'coupled', 1/1.2)
        # Even indices reproduce the eight initial phases in review item 8.
        original = rc.group(h, rc.DRIVE, phases=rc.PHASES[::2])
        self.assertEqual(original['stops'], 0)
        self.assertAlmostEqual(original['mean_db'], 89.65, delta=.05)
        extra = run(h, 128, rc.DRIVE, rc.FREQ, phase=rc.PHASES[3])
        self.assertTrue(extra.escaped)
        self.assertEqual(len(extra.codes), 35)

    def test_interval_kernels(self):
        # Numerical diagnostic against the event maps and DC fixed point.
        # Exact interval arithmetic in bound() is responsible for the proof.
        def inside(boxes, values):
            for x, actual in zip(boxes, values, strict=True):
                self.assertLessEqual(x.lo/ct.S-2e-13, actual)
                self.assertGreaterEqual(x.hi/ct.S+2e-13, actual)

        for kind in rc.DESIGNS:
            for num in (49, 51):
                A, B, C, R = rc.enclosure(kind, ct.I(Q(50, num)))
                h = rc.plant(self.g, kind, num/50)
                m = maps(h, .5, 0)
                b, c = np.r_[m[:, 4], 1.], np.array([0., 0., 1., -h.d])
                a = np.vstack((m[:, :4], np.zeros(4))) + np.outer(b, c)
                inside(sum(A, []), a.ravel())
                inside(B, b)
                inside(C, c)
                s = np.linalg.solve(np.eye(4)-a, np.r_[m[:, 7], 0.])
                M = np.zeros((4, 4))
                M[:3, :3] = h.A
                M[0, 3] = 1.
                for i, cell in enumerate(R):
                    for u in (0., .5, 1.):
                        H = expm(M*(i+u)/rc.CELLS)
                        inside(cell, np.r_[H[:3, 3], 0.]-s)

    def test_upper_gain_cell(self):
        lo, hi = Q(50, 51), Q(50, 49)
        for kind in rc.DESIGNS:
            *z, flash, contraction = rc.bound(kind, hi-(hi-lo)/rc.PARTS, hi)
            self.assertLess(flash, Q(16, 15))
            self.assertLess(contraction, Q(1, 10**6))
            self.assertTrue(all(x < b for x, b in zip(z, rc.BOX)))
        with self.assertRaises(ArithmeticError):
            rc.bound('direct', lo, hi)  # one coarse cell cannot close the box


if __name__ == '__main__':
    unittest.main()
