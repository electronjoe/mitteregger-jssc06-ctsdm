"""Regression checks for the printed-value audit and the full-length tones."""
import unittest

import numpy as np

from anchor_checks import audit, read_points
from meter import analyze


class AnchorChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = audit()

    def test_units_and_censoring(self):
        p = read_points()
        for series in p.values():
            self.assertTrue(np.all(np.diff(series[:, 0]) > 0))
            self.assertTrue(np.all(series[:, [1, 3]] > 0))
        np.testing.assert_array_equal(p["pll"][:, 0], p["upper"][:, 0])
        self.assertEqual(p["ntf"][np.argmin(p["ntf"][:, 2]), 0], 15.5)

    def test_both_record_lengths_against_direct_projection(self):
        for n, tone in [(32768, 4e6), (2097152, 16e6)]:
            with self.subTest(n=n):
                # Arbitrary phase instead of the centered reference cosine.
                x = np.sin(np.arange(n)*(2*np.pi*tone/40e6)+.31)
                m = analyze(x, 40e6, tone, 20e6, spectrum=True)
                a = self.result[f"N{n}"]
                self.assertAlmostEqual(a["offset_bins"], -.2, places=8)
                self.assertAlmostEqual(m["dbfs"], 0., places=7)
                self.assertAlmostEqual(m["enbw_hz"], a["enbw_hz"], places=8)
                self.assertAlmostEqual(m["spectrum_dbfs"].max(),
                                       a["peak_coherent_dbfs"], places=6)
                self.assertAlmostEqual(10*np.log10(2*m["power"].max()),
                                       a["peak_bin_dbfs"], places=6)
                self.assertAlmostEqual(a["peak_bin_dbfs"], -3.845, delta=.001)
                self.assertGreater(m["sndr_db"], 130.)
                del x, m

    def test_ssb_scales(self):
        r = self.result
        self.assertAlmostEqual(r["nominal"]["clock_to_tone_db"], -19.0309, places=5)
        self.assertAlmostEqual(r["coherent"]["clock_to_tone_db"], -15.48726, places=5)
        self.assertAlmostEqual(r["spacing"]["clock_to_tone_db"], -19.23690, places=5)
        normalized = "residual_200k_integrated_carrier_db"
        self.assertAlmostEqual(r["spacing"][normalized], r["coherent"][normalized])
        self.assertAlmostEqual(r["spacing"][normalized], 7.09, delta=.005)

    def test_arithmetic_and_reading_sensitivity(self):
        r = self.result
        self.assertAlmostEqual(r["implied_sndr_db"], 73.87557, places=5)
        self.assertAlmostEqual(r["implied_enob_from_74"], 12., delta=.002)
        self.assertAlmostEqual(r["fig15_H2_H4_db"][0], -78.30, delta=.01)
        self.assertAlmostEqual(r["fig15_H2_H5_db"][0], -77.27, delta=.01)
        for key in ("fig15_H2_H4_db", "fig15_H2_H5_db"):
            self.assertLess(r[key][1], -78.)
            self.assertGreater(r[key][2], -78.)
        span, lo, hi = r["fig17"]["span_to_peak_db"]
        self.assertAlmostEqual(span, 79.68, delta=.01)
        self.assertTrue(lo < 80. < hi)
        self.assertGreater(r["fig17"]["last_observed_positive_snr_db"], 0.)
