"""Phase-grid, finite-prefix and low-level tests independent of saved output."""
import unittest

import numpy as np

from engine import BW, FS, candidate, run
from extensions.ensemble import (HORIZONS, OFFSETS, TONE, noise_input, paired_summary,
                                 phases, prefix_events, score, short_cycle, slope_bounds,
                                 summarize_prefixes, tiny_input)
from study import DRIVE, START


class Ensemble(unittest.TestCase):
    def test_paired_differences_use_phase_and_common_completions(self):
        def row(i, value):
            return dict(mhz=4, n=32768, offset_hz=0, path='raw', phase_index=i,
                        escaped=int(value is None), snr_db=value, sndr_db=value,
                        thd_db=-100., enob=12.)

        group = [row(2, 13), row(0, 10), row(1, None), row(3, 11)]
        base = [row(0, 9), row(1, 11), row(2, 15), row(3, None)]
        s = paired_summary(group, base)
        self.assertEqual((s['pairs'], s['escapes'], s['higher']), (2, 1, 1))
        self.assertEqual((s['sndr_median'], s['delta_median']), (11., -.5))
        base[1]['offset_hz'] = 13000
        with self.assertRaises(ValueError):
            paired_summary(group, base)

    def test_nominal_and_offset_masks(self):
        self.assertEqual(len(set(phases(32) % (2*np.pi))), 32)
        for offset in OFFSETS:
            f = 16e6 + offset
            t = run(candidate(), START+16*32768+1024, DRIVE, f)
            m = score(t, 'wide', 32768, f)
            self.assertEqual(m['escaped'], 0)
            self.assertGreater(m['sndr_db'], 82)
            self.assertGreaterEqual(m['snr_db'], m['sndr_db'])

    def test_prefix_matches_separate_runs_including_stop_clock(self):
        g = candidate()
        args = dict(amp=10**(-.4/20), freq=TONE, phase=np.pi/4, record=True)
        t = run(g, 2048, **args)
        self.assertTrue(t.escaped)
        stop = len(t.codes)
        horizons = (stop-1, stop, 2048)
        row = prefix_events(t, horizons)
        self.assertLess(row['first_over_clock'], stop)
        for n, s in zip(horizons, summarize_prefixes([row], horizons)):
            prefix = run(g, n, **args)
            self.assertEqual(s['total_over'], prefix.over)
            self.assertEqual(s['total_decisions'], len(prefix.codes))
            self.assertEqual(s['escapes'], int(prefix.escaped))
            self.assertEqual(s['completed_with_over'], int(n < stop))

    def test_full_length_can_have_overloads_without_stop(self):
        n = HORIZONS[0]
        envelope = np.minimum(1., np.arange(n)/START)
        t = run(candidate(), n, 10**(-1/20)*envelope, TONE, record=True)
        row = prefix_events(t, (n,))
        self.assertIsNone(row['stop_clock'])
        self.assertGreater(row[f'over_{n}'], 0)
        with self.assertRaises(ValueError):
            prefix_events(t, (n+1,))

    def test_suffix_ignores_early_transient_and_detects_late_break(self):
        x = np.r_[7, 9, np.tile([1, 1, -1, -1], 4096)]
        self.assertEqual(short_cycle(x), (4, 2))
        x[-1] = 0
        self.assertEqual(short_cycle(x), (None, None))

    def test_initial_tie_and_zero_input_reflection(self):
        g = candidate()
        up = tiny_input(g, 0., 0., 0, 'continuous', 8192)
        down = tiny_input(g, 0., 0., 0, 'lower_tie', 8192)
        self.assertEqual(up.codes[0], 1/15)
        np.testing.assert_array_equal(up.codes, -down.codes)
        self.assertEqual(short_cycle(up.codes[START:]), short_cycle(down.codes[START:]))

    def test_white_noise_scale_and_repeatability(self):
        x = noise_input(2**17, 3)
        np.testing.assert_array_equal(x, noise_input(len(x), 3))
        self.assertFalse(np.array_equal(x, noise_input(len(x), 4)))
        ratio = np.var(x) * (2*BW/FS) / (.5*DRIVE**2)
        self.assertAlmostEqual(10*np.log10(ratio), -76., delta=.1)

    def test_slope_boxes_require_common_intercept(self):
        bounds = slope_bounds([(0, 0, .5, 1), (10, 8, .5, 1)])
        np.testing.assert_allclose(bounds, [6/11, 10/9])
        self.assertIsNone(slope_bounds([(0, 0, 0, 0), (1, 1, 0, 0), (2, 4, 0, 0)]))
