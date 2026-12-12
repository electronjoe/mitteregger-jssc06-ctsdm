"""Known-answer tests, requiring no converter simulator or measured data."""
import unittest

import numpy as np

from meter import alias_hz, analyze, periodogram


class Metrology(unittest.TestCase):
    def test_power_and_one_sided_endpoints(self):
        n = 256
        i = np.arange(n)
        x = 2. + 3*np.cos(2*np.pi*19*i/n) + 4*(-1.)**i
        f, p, gain, enbw = periodogram(x, n, 0)
        np.testing.assert_allclose(p[[0, 19, -1]], [4., 4.5, 16.], atol=1e-13)
        self.assertEqual((f[-1], gain, enbw), (128., 1., 1.))
        self.assertAlmostEqual(p.sum(), np.mean(x*x))
        # The last bin of an odd record is not Nyquist.
        n -= 1
        x = np.cos(2*np.pi*127*i[:n]/n)
        f, p, _, _ = periodogram(x, n, 0)
        self.assertEqual(f[-1], 127.)
        self.assertAlmostEqual(p[-1], .5, places=12)

    def test_window_normalization_and_line_display(self):
        n = 32768
        x = np.random.default_rng(27).normal(size=n)
        _, p, g, e = periodogram(x, 40e6)
        w = np.kaiser(n, 17.)
        self.assertAlmostEqual(p.sum(), np.sum((x*w)**2)/np.sum(w**2), places=13)
        self.assertAlmostEqual(g, .30166755359, places=10)
        self.assertAlmostEqual(e, 2.3712469043, places=9)
        x = 2*np.cos(2*np.pi*1000*np.arange(n)/n)
        a = analyze(x, n, 1000, n/2, full_scale=2., spectrum=True)
        self.assertAlmostEqual(a["spectrum_dbfs"][1000], 0., places=7)
        self.assertAlmostEqual(a["power"][1000]*e, 2., places=7)
        self.assertAlmostEqual(a["dbfs"], 0., places=8)

    def test_coherent_ratios_band_limits_and_settling(self):
        n = 4096
        phase = 2*np.pi*np.arange(n)/n
        # 3rd harmonic is outside the band. Another nonharmonic line lies
        # precisely on its upper edge, followed by a large out-of-band spur.
        x = (1.5 + np.sin(257*phase) + .01*np.cos(514*phase) +
             .2*np.cos(771*phase) + .001*np.sin(600*phase) + .4*np.sin(601*phase))
        a = analyze(np.r_[np.full(31, 999.), x], n, 257, 600, 2., 0,
                    discard=31, spectrum=True)
        self.assertEqual((a["n"], a["noise_bins"], a["harmonic_bins"]), (4096, 598, 1))
        self.assertAlmostEqual(a["dc"], 1.5)
        self.assertAlmostEqual(a["dbfs"], 20*np.log10(.5))
        self.assertAlmostEqual(a["thd_db"], -40.)
        self.assertAlmostEqual(a["snr_db"], 60.)
        self.assertAlmostEqual(a["sndr_db"], -10*np.log10(.01**2+.001**2))
        self.assertAlmostEqual(a["sfdr_db"], 40.)
        self.assertAlmostEqual(a["enob_corrected"]-a["enob"], 1.)
        self.assertAlmostEqual(a["enob"], (a["sndr_db"]-10*np.log10(1.5))/(20*np.log10(2)))
        self.assertAlmostEqual(a["signal"]+a["noise"]+a["distortion"], a["power"][1:601].sum())
        self.assertEqual(a["mask"][[0, 257, 514, 600, 601]].tolist(), [0, 1, 2, 3, 0])

    def test_fold_into_repeated_bins(self):
        n = 5000
        a = 2*np.pi*.4*np.arange(n)
        # H2/H3 reinforce, H4 is coincident with the tone and H5 is DC.
        x = np.cos(a) + .02*np.cos(2*a) + .03*np.cos(3*a) + .1*np.cos(4*a) + .2*np.cos(5*a)
        m = analyze(x, 40., 16., 20., spectrum=True)
        self.assertEqual([alias_hz(16.*k, 40) for k in range(1, 6)], [16., 8., 8., 16., 0.])
        self.assertEqual(m["harmonic_bins"], 13)
        self.assertAlmostEqual(m["signal"], 1.1**2/2)
        self.assertAlmostEqual(m["distortion"], .05**2/2)
        self.assertAlmostEqual(m["dc"], .2)
        self.assertAlmostEqual(m["thd_db"], 20*np.log10(.05/1.1))
        self.assertAlmostEqual(m["sndr_db"], -m["thd_db"], places=6)

    def test_kaiser_noncoherence_nyquist_and_sndr(self):
        n = 32768
        phase = 2*np.pi*.1*np.arange(n)
        # Nyquist cosine power is A², not A²/2.
        x = np.sin(phase+.13) + 1e-4*np.cos(3*phase) + 1e-4*np.cos(5*phase)
        a = analyze(x, 40e6, 4e6, 20e6, spectrum=True)
        self.assertEqual((a["guard"], a["harmonic_bins"], a["mask"][-1]), (6, 46, 2))
        self.assertAlmostEqual(a["bin_hz"], 1220.703125)
        self.assertAlmostEqual(a["enbw_hz"], 2894.58851, places=4)
        self.assertAlmostEqual(a["distortion"], 1.5e-8, delta=1.e-13)
        self.assertAlmostEqual(a["sndr_db"], -10*np.log10(3e-8), places=4)
        b = analyze(x, 40e6, 4e6, 20e6, harmonics=1)
        self.assertAlmostEqual(a["sndr_db"], b["sndr_db"], places=10)
        self.assertAlmostEqual(b["snr_db"], b["sndr_db"])

    def test_fractional_bin_offsets_against_time_fit(self):
        n = 8192
        t = 2*np.pi*np.arange(n)/n
        for offset in (0, .125, .49, .5, .88):
            with self.subTest(offset=offset):
                tone = 821+offset
                # Independently recover DC and both quadratures at each
                # known physical line, including the nonharmonic spur.
                a, b, c = tone*t, 2*tone*t, (2715.37+offset)*t
                x = .7+.81*np.cos(a+.25)+.00014*np.sin(b-.1)+.00023*np.sin(c+.4)
                design = np.column_stack([np.ones(n), np.cos(a), np.sin(a),
                                          np.cos(b), np.sin(b), np.cos(c), np.sin(c)])
                coefs = np.linalg.lstsq(design, x, rcond=None)[0]
                s, d, u = np.sum(coefs[1:].reshape(3, 2)**2, axis=1)/2
                m = analyze(x, n, tone, n/2)
                self.assertAlmostEqual(m["sndr_db"], 10*np.log10(s/(u+d)), delta=1e-4)
                self.assertAlmostEqual(m["thd_db"], 10*np.log10(d/s), delta=1e-4)
                self.assertAlmostEqual(m["snr_db"], 10*np.log10(s/u), delta=1e-4)
                self.assertAlmostEqual(m["sfdr_db"], 10*np.log10(s/u), delta=1e-4)
                # A narrow mask with the wrong carrier must fail badly.
                self.assertLess(analyze(x, n, tone+4, n/2)["sndr_db"], 50.)

    def test_seeded_white_noise_against_residual(self):
        n = 131072
        t = 2*np.pi*np.arange(n)/n
        tone = 3247.13
        x = (.9*np.cos(tone*t)+.00011*np.cos(3*tone*t)
             + np.random.default_rng(2006).normal(0., .0001, n))
        design = np.column_stack([np.ones(n)]+[func(k*tone*t) for k in range(1, 6)
                                               for func in (np.sin, np.cos)])
        params = np.linalg.lstsq(design, x, rcond=None)[0]
        sig = np.sum(params[1:3]**2)/2
        residual = np.mean((x-design@params)**2)
        self.assertAlmostEqual(residual, 1e-8, delta=.02e-8)
        m = analyze(x, n, tone, n/2)
        # Different time weights and censored bins for the two estimators.
        self.assertAlmostEqual(m["snr_db"], 10*np.log10(sig/residual), delta=.15)
        self.assertAlmostEqual(m["noise"]*n/2/m["noise_bins"], 1e-8, delta=.035e-8)

    def test_white_noise_per_bin_and_record_length(self):
        x = np.random.default_rng(640).standard_normal(2**18)
        small = periodogram(x[:2**14], 40e6)[1][1:-1]
        large = periodogram(x, 40e6)[1][1:-1]
        self.assertAlmostEqual(10*np.log10(small.mean()/large.mean()),
                               10*np.log10(16.), delta=.4)
        self.assertAlmostEqual(10*np.log10(small.sum()/large.sum()), 0., delta=.4)

    def test_range_zero_crossing(self):
        n = 8192
        t = 2*np.pi*np.arange(n)/n
        for level in (-86., -83., -80., -37., -3.):
            x = 10**(level/20)*np.sin(717*t) + 10**(-83./20)*np.cos(1713*t)
            m = analyze(x, n, 717, n/2)
            self.assertAlmostEqual(m["snr_db"], level+83., delta=.0001)

    def test_reject_unresolved_and_invalid_inputs(self):
        x = np.ones(512)
        for kwargs in [dict(discard=510), dict(guard=-1), dict(guard=31),
                       dict(full_scale=0), dict(harmonics=0), dict(beta=-1)]:
            with self.assertRaises(ValueError):
                analyze(x, 512, 60, 256, **kwargs)
        for v in (x*1j, x*np.nan, x.reshape(2, -1)):
            with self.assertRaises(ValueError):
                analyze(v, 512, 60, 256)
        for bad_tone in (0, 256, 270, 2, 101):
            with self.assertRaises(ValueError):
                analyze(x, 512, bad_tone, 256)


if __name__ == "__main__":
    unittest.main()
