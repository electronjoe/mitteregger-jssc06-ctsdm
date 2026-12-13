import csv
from fractions import Fraction as Q
from io import StringIO
import unittest

from mpmath import mp
import numpy as np

from engine import candidate, maps
from extensions import retune
from formal import region as rg, ctsdm_bound as ct


class Region(unittest.TestCase):
    def test_jumps_against_constant_forced_holds(self):
        # Compare a sequence of centered sampled transitions with an
        # independently integrated forced-word map in physical coordinates.
        def arr(v):
            return np.array([float(Q(x.hi+x.lo, 2*ct.S)) for x in v])

        for pair in [False, True]:
            plant = candidate()
            m = maps(plant.physical() if pair else plant, .5, 0.)
            A, B, C, _, _ = ct.kernels(pair)
            A, B, C = np.array(list(map(arr, A))), arr(B), arr(C)
            s = arr(ct.model(pair)[-1])
            w, z, u = np.zeros(4), np.zeros(4), 0.
            for j, following in zip([1, -3, 5, 3], [.1, -.08, 0., 0.], strict=True):
                y = j/15
                z = A@z+B*(y-C@w)-s*(following-u)
                w = np.r_[m@np.r_[w, y, 0., 0., u], y]
                np.testing.assert_allclose(z, w-s*following, atol=1e-12, rtol=0)
                u = following

    def test_grid_and_signs(self):
        rows = list(csv.DictReader(StringIO(rg.coverage())))
        self.assertEqual((retune.START, retune.PHASES, retune.TONE), (4096, 64, 4.013e6))
        self.assertEqual(set(retune.models()), {r['design'] for r in rows})
        self.assertEqual(len(rows), 640)
        self.assertEqual(sum(r['region_0.03_LSB'] in ('smooth', 'staircase') for r in rows), 132)
        self.assertAlmostEqual(retune.DRIVE, 10**(-.2))
        n = np.arange(rg.RAMP+2)
        gain = np.minimum(n/rg.RAMP, 1.)
        for phase in [0., np.pi]:
            jumps = np.diff(gain)*np.sin(n[1:]*float(rg.omega('4.013'))+phase)
            self.assertNotEqual(jumps[0]*jumps[-2], 0)
            self.assertEqual(jumps[-1], 0)
            self.assertLessEqual(max(abs(jumps)), 1/rg.RAMP)
            self.assertLess(min(jumps), 0)
            self.assertGreater(max(jumps), 0)

    def test_printed_points_and_controls(self):
        for pair in [False, True]:
            g = rg.gains(pair)
            self.assertEqual(g.budget(Q(0), ct.DEFAULT.peak, ct.DEFAULT.rate),
                             sum(ct.check(pair)[1]))
            self.assertGreater(g.budget(Q(1, 30), Q('0.6309'), Q(0)), rg.smt.LIMIT)
            for f in rg.FREQUENCIES:
                for eta in rg.OFFSETS:
                    for ramp in [False, True]:
                        row = g.tone(eta, f, ramp)
                        p, r, j, b = map(Q, row.values())
                        self.assertLess(b, rg.smt.LIMIT)
                        self.assertGreaterEqual(b, g.budget(eta, p, r, j))
                        self.assertGreater(float(r), float(2*mp.pi*mp.mpf(f)/640)*float(p))
                        self.assertGreaterEqual(j, p*int(ramp)/4096)
