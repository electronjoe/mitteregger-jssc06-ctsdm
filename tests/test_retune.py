"""Check frozen controls without any precomputed results or fitted records."""
import unittest
from dataclasses import replace

import numpy as np

from engine import FS, response
from extensions.retune import (CAP, SAMPLES, band_db, extrema, linear, matrix, models,
                               polynomials, summarize, trials)
from study import START, radius


class MatchedStudy(unittest.TestCase):
    def setUp(self):
        self.loops = models()

    def test_return_matches_ct_solve_and_internal_poles(self):
        for name, h in self.loops.items():
            with self.subTest(name=name):
                n, d = polynomials(h)
                self.assertAlmostEqual(max(abs(np.roots(d))), radius(h, .5), places=10)
                hz, gain = extrema(n, d)
                points = np.r_[hz, h.w*FS/(2*np.pi), 4.013e6, np.linspace(0., FS/2, 41)]
                evaluated = matrix(points)
                true = np.array([response(h, .5, f)[0] for f in points])
                np.testing.assert_allclose((evaluated @ n)/(evaluated @ d), true, atol=2e-11, rtol=0)
                np.testing.assert_allclose(gain, abs(true[:len(hz)]), atol=2e-11, rtol=0)

    def test_peak_and_integrated_noise(self):
        for name, expected in [('E1', -54.60063), ('retuned_direct', -61.30572),
                               ('retuned_no_direct', -45.24285)]:
            h = self.loops[name]
            n, d = polynomials(h)
            hz, gain = extrema(n, d)
            self.assertAlmostEqual(band_db(n, d), expected, places=4)
            self.assertAlmostEqual(band_db(n, d), band_db(n, d, 192), places=9)
            self.assertAlmostEqual(max(gain), CAP, places=6)
            if name.startswith('retuned'):
                self.assertLess(max(gain), CAP)
                self.assertEqual(np.count_nonzero(gain > CAP-1e-6), 2)
                self.assertLess(gain[-1], 3.8)
            z = np.exp(1j*np.linspace(0, np.pi, 64001))
            dense = max(abs(np.polyval(n, z) / np.polyval(d, z)))
            self.assertLessEqual(dense, max(gain) + 1e-12)
            self.assertLess(max(gain)-dense, 5e-6)

    def test_off_grid_violation(self):
        h = self.loops['retuned_no_direct']
        bad = replace(h, p=h.p*1.00001)
        n, d = polynomials(bad)
        m = matrix(np.linspace(0., FS/2, 161))
        self.assertLess(max(abs((m @ n)/(m @ d))), CAP)
        self.assertGreater(max(extrema(n, d)[1]), CAP)
        with self.assertRaises(ArithmeticError):
            linear('perturbed', bad)

    def test_gain_and_delay_intervals(self):
        e = self.loops['E1']
        n, d = polynomials(e)
        row = linear('E1', e)
        self.assertAlmostEqual(row['k_lo'], .44635397365, places=9)
        self.assertAlmostEqual(row['k_hi'], CAP/(CAP-1), places=10)
        self.assertAlmostEqual(np.polyval(n + row['k_hi']*(d-n), -1.), 0., places=10)
        self.assertAlmostEqual(row['delay_lo_T'], .3932793355, places=9)
        self.assertAlmostEqual(row['delay_hi_T'], .6682846766, places=9)
        for name, h in self.loops.items():
            r = linear(name, h)
            if name == 'removed':
                self.assertGreater(r['rho'], 1.)
                self.assertNotIn('k_lo', r)
                continue
            self.assertLess(r['rho'], 1.)
            for side, sign in [('lo', -1), ('hi', 1)]:
                k, t = r['k_'+side], r['delay_'+side+'_T']
                self.assertGreater(radius(h, .5, k+sign*1e-5), 1.)
                self.assertLess(radius(h, .5, k-sign*1e-5), 1.)
                if name=='retuned_no_direct' and side=='lo':
                    self.assertEqual(t, 0.)
                    self.assertFalse(r['delay_lo_crossing'])
                    self.assertLess(radius(h, t), 1.)
                else:
                    self.assertGreater(radius(h, t+sign*1e-5), 1.)
                    self.assertLess(radius(h, t-sign*1e-5), 1.)

    def test_paired_completion_and_escapes(self):
        def runs(name, start):
            return list(trials(name, self.loops[name], start, phases=8))

        for start in ('abrupt', 'ramp'):
            no = runs('retuned_no_direct', start)
            removed = runs('removed', start)
            direct = runs('retuned_direct', start)
            failed = summarize(removed, no)
            self.assertEqual(failed['escapes'], 8)
            self.assertEqual(failed['paired'], 0)
            self.assertNotIn('sndr_db_mean', failed)
            self.assertTrue(all('sndr_db' not in r for r in removed))
            joint = summarize(direct, no)
            self.assertGreater(joint['vs_no_direct_db_mean'], 14.)
            self.assertLess(joint['vs_no_direct_db_mean'], 18.)
            if start=='abrupt':
                self.assertGreater(joint['escapes'], 0)
                self.assertGreater(joint['any_over'], joint['escapes'])
                self.assertEqual(joint['escapes'], joint['escapes_by_4096'])
                self.assertLess(joint['paired'], 8)
            else:
                self.assertEqual(joint['paired'], 8)
                self.assertEqual(joint['total_decisions'], 8*(SAMPLES+START))
                self.assertEqual(joint['total_over'], 0)
            with self.assertRaises(ValueError):
                summarize(direct, no[::-1])


if __name__ == '__main__':
    unittest.main()
