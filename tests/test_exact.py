"""Behavioral and algebraic regression checks for E1."""
import unittest

import numpy as np
from numpy.testing import assert_allclose
from scipy.signal import lfilter

import exact as m


class TestExact(unittest.TestCase):
    def test_symbolic(self):
        self.assertTrue(all(m.symbolic_checks()))

    def test_target(self):
        n, d = m.target()
        self.assertAlmostEqual(np.polyval(n, -1) / np.polyval(d, -1), 4., places=12)
        self.assertLess(max(abs(np.roots(d))), 0.45)
        theta = 2 * np.pi * m.F0 / m.FS
        assert_allclose(np.polyval(n, np.exp(1j * np.array([-theta, 0, theta]))),
                        0., atol=1e-14)
        self.assertAlmostEqual(m.design().r, 0.96145427840914, places=11)

    def test_half_tick(self):
        for f0, gain in [(m.F0, 4.), (15.1, 3.8), (15.9, 4.2)]:
            conv = m.multirate(f0, gain)
            x = m.design(f0, gain)
            num, den = conv["ct_strict"]
            self.assertLess(conv["augmentation_error"], 1e-12)
            self.assertAlmostEqual(conv["direct"], x.r, places=11)
            assert_allclose(num, [x.a, x.b, x.c], atol=1e-12, rtol=0)
            assert_allclose(den, [1., 0., x.w2, 0.], atol=1e-12, rtol=0)
            n, d = m.target(f0, gain)
            words = m.trials()["forced"]["forced"][:64]
            # Drive each word into two consecutive half-clock holds.
            coarse = lfilter(d - n, n, words)
            half_num, half_den = conv["half"]
            fast = lfilter(np.r_[0., half_num], half_den, np.repeat(words, 2))
            assert_allclose(fast[::2], coarse, atol=1e-9, rtol=0)

    def test_roundtrip(self):
        n, d = m.target()
        impulse = m.trials()["pulse"]["forced"]
        reference = lfilter(d - n, n, impulse)
        for delay in (0., .2, .5, .75, 1.):
            loop = m.design(delay=delay)
            x = m.simulate(loop, forced=impulse, delay=delay)
            assert_allclose(-x[:, 3], reference, atol=1e-10, rtol=0)
            _, ntf, den = m.transfer(loop, delay)
            assert_allclose(ntf, np.r_[n, 0], atol=1e-12, rtol=0)
            assert_allclose(den, np.r_[d, 0], atol=1e-12, rtol=0)

    def test_closed_impulses(self):
        # Compare actual state updates with independent transfer recurrence.
        pulse = np.r_[1., np.zeros(63)]
        for k in (.75, 1., 1.2):
            loop = m.design()
            a, b, c, d = m.linear(loop, k=k)
            stf, ntf, den = m.transfer(loop, k=k)
            for i, num in enumerate((stf, ntf)):
                x = np.zeros(4)
                out = []
                for sample in pulse:
                    out.append((c @ x).item() + d[0, i] * sample)
                    x = a @ x + b[:, i] * sample
                assert_allclose(out, lfilter(num, den, pulse), atol=1e-12, rtol=0)
            self.assertAlmostEqual(sum(stf) / sum(den), 1., places=11)

    def test_ct_tone(self):
        # Integrate a sine in stage 1, then check CT STF by phasor iteration.
        loop = m.design()
        for w in (2 * np.pi / 160, 2 * np.pi * 620 / m.FS):
            tr = m.simulate(loop, forced=np.zeros(256), amp=.5, omega=w, phase=.3)
            expected = .5 * (np.cos(.3) - np.cos(w * np.arange(256) + .3)) / w
            assert_allclose(tr[:, 0], expected, atol=1e-12, rtol=0)
            a, _, c, _ = m.linear(loop)
            *_, gs, gc = m.maps(loop, omega=w)
            x = np.zeros(4)
            for j in range(120):
                x = a @ x + np.r_[gs * np.sin(w * j) + gc * np.cos(w * j), 0]
            pred = np.imag(m.tone_response(loop, w) * np.exp(120j * w))
            self.assertAlmostEqual((c @ x).item(), pred, places=11)

    def test_quantizer(self):
        loop = m.design()
        for i, v in enumerate(m.THRESHOLDS):
            for value, j in ((np.nextafter(v, -np.inf), i), (v, i + 1)):
                tr = m.simulate(loop, 1, initial=(0., 0., value))
                self.assertEqual(tr[0, 4], m.LEVELS[j])
        for v in (-2., 2.):
            tr = m.simulate(loop, 1, initial=(0., 0., v))
            self.assertEqual(tr[0, 4], np.sign(v))
        self.assertEqual(m.simulate(loop, 1)[0, 4], 1 / 15)

    def test_pair_locality(self):
        from dataclasses import replace
        loop = m.design()
        words = m.trials()["forced"]["forced"]
        # Temporary DC prehistory. Physical x3 already includes -r*previous.
        for w2 in (0., loop.w2):
            p = replace(loop, w2=w2)
            settings = {"forced": words, "previous": .2}
            direct = m.simulate(p, **settings)
            pair = m.simulate(p, **settings, initial=(0., 0., -.2 * p.r), physical=True)
            residual = max(abs(pair[:, 3] - direct[:, 3]))
            if w2 == 0.:
                self.assertLess(residual, 1e-9)
            else:
                self.assertGreater(residual, 1e-3)

    def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            m.design(delay=-.001)
        with self.assertRaises(ValueError):
            m.maps(m.design(), delay=1., physical=True)
        with self.assertRaises(ValueError):
            m.simulate(m.design(), forced=[.1])


if __name__ == "__main__":
    unittest.main()
