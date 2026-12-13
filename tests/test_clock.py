"""Checks for the integration, clock synthesis and paired E1 timing tests."""
import unittest

import numpy as np

from engine import FS
from extensions import clock


class Clock(unittest.TestCase):
    def test_two_sidebands_and_units(self):
        flat = np.array([[100., 1100.], [-100., -100.]])
        expected = np.sqrt(2*1000*1e-10)/(2*np.pi*640e6)*1e15
        self.assertAlmostEqual(clock.rms_fs(flat, 100, 1100), expected, places=10)
        with self.assertRaises(ValueError):
            clock.rms_fs(flat, 10, 1100)
        with self.assertRaises(ValueError):
            clock.rms_fs(flat, 1100, 100)

    def test_inverse_frequency_limit_and_partial_intervals(self):
        points = np.array([[10, 100, 1000], [-10, -20, -30]])
        offsets = np.array([10, 20, 100, 400, 1000])
        np.testing.assert_allclose(clock.power_below(points, offsets), np.log(offsets/10),
                                   atol=1e-14, rtol=0)

    def test_review_check_by_direct_quadrature(self):
        points = clock.readings()
        self.assertEqual(points.shape, (2, 17))
        info = clock.integration(points)
        f = np.geomspace(100, FS/2, 100001)
        linear = 10**(np.interp(np.log(f), np.log(points[0]), points[1])/10)
        area = np.trapezoid(linear, f)
        estimate = np.sqrt(2*area)/(2*np.pi*FS)*1e15
        self.assertAlmostEqual(info['rms_fs'], estimate, places=4)
        rho = np.trapezoid(linear*np.cos(2*np.pi*f/FS), f)/area
        self.assertAlmostEqual(info['lag1_correlation'], rho, places=6)
        self.assertAlmostEqual(np.hypot(info['below_10mhz_fs'], info['above_10mhz_fs']),
                               info['rms_fs'], places=10)
        self.assertEqual([round(info[k]) for k in ('rms_fs', 'shift_low_fs', 'shift_high_fs',
                                                   'below_10mhz_fs', 'above_10mhz_fs')],
                         [337, 284, 401, 307, 139])
        self.assertLessEqual(info['max_anchor_disagreement_db'], info['shift_db'])

    def test_flat_spectrum_preserves_white_noise_except_dc(self):
        flat = np.array([[100., FS/2], [-153., -153.]])
        gains = clock.shaping_filter(flat, 32768)
        self.assertEqual(gains[0], 0.)
        np.testing.assert_allclose(gains[1:], 1., rtol=1e-9)

    def test_retained_shape_and_rms(self):
        n = 131072+clock.START
        p = clock.readings()
        gain = clock.shaping_filter(p, n)
        raw = np.random.default_rng(2006).normal(size=n)
        x = dict(clock.histories(raw, gain, 400))
        stats = {}
        for key, trace in x.items():
            self.assertAlmostEqual(trace[clock.START:].mean(), 0., places=14)
            stats[key] = clock.timing_stats(trace)
            self.assertAlmostEqual(stats[key]['rms_fs'], 400., places=10)
        self.assertLess(abs(stats['white']['lag1']), .02)
        self.assertAlmostEqual(stats['pole']['lag1'], clock.POLE, delta=.002)
        self.assertAlmostEqual(stats['fig14']['lag1'], clock.integration(p)['lag1_correlation'],
                               delta=.04)
        # Check the power split on the actual retained time series.
        bins = np.fft.rfftfreq(n-clock.START, 1/FS)
        power = abs(np.fft.rfft(x['fig14'][clock.START:]))**2
        power[-1] *= .5
        fraction = power[bins > 10e6].sum()/power.sum()
        self.assertAlmostEqual(fraction, (139/337)**2, delta=.04)

    def test_paired_trials(self):
        rows = list(clock.trials(clock.readings(), 400, lengths=[32768], tones=[4e6],
                                 phases=[0.], seeds=[2006, 640]))
        self.assertEqual(len(rows), 1+3*4*2)
        self.assertEqual(sum(r['escaped'] for r in rows), 0)
        for r in rows:
            self.assertAlmostEqual(r['loss_db'], rows[0]['sndr_db']-r['sndr_db'])
            if r['path'] == 'shared':
                self.assertAlmostEqual(r['edge_aperture_corr'], 1.)
            elif r['path'] == 'independent':
                self.assertLess(abs(r['edge_aperture_corr']), .5)
        group = {r['shape']: r for r in clock.summarize(rows) if r['path'] == 'edge'}
        self.assertEqual(group['fig14']['trials'], 2)
        self.assertEqual(group['fig14']['white_pairs'], 2)
        self.assertGreater(group['fig14']['mean_over_white_db'], 0.)
        self.assertAlmostEqual(group['fig14']['mean_over_white_db'],
                               group['white']['mean_loss_db']-group['fig14']['mean_loss_db'])


if __name__ == '__main__':
    unittest.main()
