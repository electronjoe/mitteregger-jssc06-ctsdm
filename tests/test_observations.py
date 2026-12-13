"""Checks for the post-review ledger and its source calculations."""
import unittest
from unittest.mock import patch

from extensions.observations import amplitude_probes, reading_checks, slope_limits, toolbox_check
from report import power


class ReviewTests(unittest.TestCase):
    def test_target_is_the_standard_design(self):
        d = toolbox_check()
        self.assertLess(d['max_coefficient_difference'], 1e-13)
        self.assertAlmostEqual(d['D'][-1], -.05592906844028, places=12)
        self.assertAlmostEqual(sum(d['N']), 0., places=14)

    def test_joint_reading_limits(self):
        p = reading_checks()
        lo, hi = p['slope_range']
        self.assertTrue(.927 < lo < .928 and .987 < hi < .988)
        self.assertAlmostEqual(p['reading_only_db'][0], .9)
        self.assertAlmostEqual(p['reading_only_db'][1], 6.9)
        self.assertLess(p['exponential_bin_mean_log_db'], p['exponential_bin_median_log_db'])
        pts = [dict(x=x, y=y, x_uncertainty=0, y_uncertainty=0)
               for x, y in enumerate((1, 3, 5))]
        self.assertEqual(slope_limits(pts), (2, 2))
        pts[-1]['y'] = 6
        with self.assertRaises(ValueError):
            slope_limits(pts)

    def test_power_rail_boundaries(self):
        a = power()
        self.assertEqual(a['rounding_gap_mw'], [1.5, 6.5])
        self.assertEqual(a['rounding_excluding_io_mw'], [6., 10.])
        rows = [dict(id='P_'+name, value=value) for name, value in
                zip(('MOD','DEC','PLL','IO','TOTAL'), (20,18,12,7,59))]
        with patch('report.read', return_value=rows):
            b = power()
        self.assertEqual((b['gap_mw'], b['gap_excluding_io_mw']), (2, 9))

    def test_amplitude_phase_accounting(self):
        with patch('extensions.observations.anchors', return_value=[dict(id='test', x=-4)]):
            rows = list(amplitude_probes(phases=4, n=4096))
        self.assertEqual({r['offset_hz'] for r in rows}, {0,-13000,13000})
        for r in rows:
            self.assertEqual(r['resolved'], 4)
            self.assertTrue(r['min_db'] <= r['median_db'] <= r['max_db'])
