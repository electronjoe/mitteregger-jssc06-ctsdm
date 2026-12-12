"""Independent integration tests. No paper, external service or MATLAB needed."""
from dataclasses import replace
from math import cos, pi, sin, tan
import unittest

import numpy as np

import ode


class StageTests(unittest.TestCase):
    def test_quantization_at_thresholds_and_rails(self):
        for i in range(15):
            threshold = (2*i - 14)/15
            self.assertEqual(ode.quantize(threshold), (2*i-13)/15)
            self.assertEqual(ode.quantize(np.nextafter(threshold, -np.inf)),
                             (2*i-15)/15)
        self.assertEqual(ode.quantize(-200.), -1.)
        self.assertEqual(ode.quantize(200.), 1.)

    def test_dac_edges_and_first_pulse_sign(self):
        # With the local return open, constant DAC integration is polynomial.
        g = ode.Gains(.36, .91, 1.6, .71, 0.)
        for delay in (.33, .5, 1.):
            t = 1.-delay
            tr = ode.simulate(g, 2, forced=[1., 0.], delay=delay, steps=1)
            self.assertAlmostEqual(tr.state[1, 0], -t)
            self.assertAlmostEqual(tr.state[1, 1], -g.p*t*t/2)
            self.assertAlmostEqual(tr.v[1], -(g.d+g.r*t+g.q*t*t/2+g.p*t**3/6))
        no_delay = ode.simulate(g, 1, forced=[1.], delay=0., kind="none")
        self.assertAlmostEqual(no_delay.state[1, 0], -1.)
        with self.assertRaises(ValueError):
            ode.simulate(g, 1, delay=0., kind="ideal")

    def test_local_feedback_from_nonzero_state(self):
        omega = .21
        g = ode.Gains(.35, .1, .4, .75, omega)
        tr = ode.simulate(g, 8, initial=(0., 0., 1.), forced=np.zeros(8))
        t = np.arange(9)
        np.testing.assert_allclose(tr.state[:, 1], -omega*np.sin(omega*t),
                                   rtol=0., atol=5e-11)
        np.testing.assert_allclose(tr.state[:, 2], np.cos(omega*t),
                                   rtol=0., atol=5e-11)

    def test_continuous_sine_without_feedback(self):
        g = ode.Gains(.1, .2, .3, .4, .5)
        tr = ode.simulate(g, 19, amplitude=.4, cycles=.31, phase=.23,
                          forced=np.zeros(19), steps=32)
        angular = 2*pi*.31
        expected = [.4/ angular*(cos(.23)-cos(angular*t+.23)) for t in range(20)]
        np.testing.assert_allclose(tr.state[:, 0], expected, rtol=0., atol=2e-10)

    def test_sampled_area_with_prehistory(self):
        g = ode.Gains(.4, .8, 1.2, .63, 0.)
        previous = -.6
        histories = [
            np.ones(18),
            (-1.)**np.arange(18),
            (2*np.random.default_rng(2006).integers(0, 16, 256)-15)/15,
        ]
        for forced in histories:
            args = dict(forced=forced, previous=previous, steps=1)
            direct = ode.simulate(g, len(forced), **args)
            integrated = ode.simulate(g, len(forced), kind="rz",
                                      initial=(0., 0., -g.d*previous), **args)
            np.testing.assert_allclose(integrated.v, direct.v, rtol=0., atol=2e-10)
        half = ode.simulate(g, 2, kind="half_area", forced=[1., 0.])
        full = ode.simulate(g, 2, kind="rz", forced=[1., 0.])
        self.assertAlmostEqual(half.v[1]-full.v[1], g.d/2)

    def test_same_gains_local_return_changes_pulse(self):
        g = ode.Gains(.4, .8, 1.2, .63, .15)
        # A constant drive integrated inside the resonator gives a sine
        # factor instead of the duration. This check isolates the mismatch.
        delta = ode.pulse(g, 2, "ideal")[1] - ode.pulse(g, 2, "rz")[1]
        self.assertAlmostEqual(delta, g.d*(1-2*sin(g.omega/2)/g.omega), places=10)
        no_return = replace(g, omega=0.)
        self.assertAlmostEqual(ode.pulse(no_return, 2, "ideal")[1],
                               ode.pulse(no_return, 2, "rz")[1])

    def test_divergent_quantization_truncates_comparison(self):
        g = ode.Gains(.4, .8, 1.2, .63, .15)
        a = ode.simulate(g, 8)
        b = ode.simulate(g, 8, initial=(0., 0., -1e-9))
        comparison = ode.compare(a, b)
        self.assertEqual(comparison["first_code_difference_index"], 0)
        self.assertEqual(comparison["max_abs_v"], 1e-9)
        self.assertEqual(comparison["max_abs_state"], 1e-9)


class IndependentFitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = ode.baseline()

    def test_fit_and_interpolation(self):
        fit = self.result["fit"]
        self.assertLess(ode.max_abs(fit["check_residual_dB"]), 1.5)
        self.assertLess(ode.max_abs(fit["fit_residual_dB"]), .6)
        self.assertLess(ode.max_abs(np.roots(fit["ntf_den"])), 1.)
        self.assertAlmostEqual(fit["ideal"]["d"], .9429243, places=6)

    def test_held_out_pulse_and_negative_control(self):
        pulse = self.result["pulse"]
        for key in ("ideal", "rz_refit"):
            self.assertLess(pulse[key]["max_abs_holdout_5_63"], 1e-8)
        self.assertGreater(pulse["rz_unchanged"]["max_abs_holdout_5_63"], .01)
        self.assertGreater(abs(pulse["target_lags_0_7"][1]
                               - pulse["half_area_unchanged"]["return_lags_0_7"][1]), .4)

    def test_convergence(self):
        for name, trial in self.result["cases"].items():
            errors = trial["errors_by_steps"]
            with self.subTest(name=name):
                self.assertIsNone(errors["16"]["first_code_difference_index"])
                self.assertLess(errors["16"]["max_abs_state"], 1e-7)
                self.assertLess(errors["16"]["max_abs_v"], 1e-7)
                for steps in (2, 4, 8):
                    ratio = (errors[str(steps//2)]["max_abs_state"] /
                             errors[str(steps)]["max_abs_state"])
                    self.assertGreater(ratio, 13.)
                    self.assertLess(ratio, 19.)


class ReturnMappingTests(unittest.TestCase):
    """Follow-up on the frozen independent fit. No new tuning data."""

    def test_exact_gain_map_and_consistent_initial_history(self):
        p, q, r, d = .37, .19, 1.07, .54
        levels = (2*np.random.default_rng(2006).integers(0, 16, 64)-15)/15
        for w in (.06, .151, .4):
            ideal = ode.Gains(p, q, r, d, w)
            circuit = ode.Gains(p, q+d*w*w, r-d*w*tan(w/4), d*w/(2*sin(w/2)), w)
            a, b, c = .15, -.25, .05
            previous = -.6
            options = dict(forced=levels, previous=previous, steps=32)
            ref = ode.simulate(ideal, len(levels), initial=(a, b, c), **options)
            updated = (a, b-d*w*w*a+(circuit.r-r)*previous, c-d*previous)
            sim = ode.simulate(circuit, len(levels), kind="rz", initial=updated,
                               **options)
            np.testing.assert_allclose(sim.v, ref.v, atol=1e-8, rtol=0.)
            history = np.r_[previous, levels]
            x1, x2, x3 = ref.state.T
            np.testing.assert_allclose(sim.state[:, 2], x3-d*history,
                                       atol=1e-8, rtol=0.)
            np.testing.assert_allclose(sim.state[:, 1],
                                       x2-d*w*w*x1+(circuit.r-r)*history,
                                       atol=1e-8, rtol=0.)

    def test_equal_return_does_not_imply_equal_signal_transfer(self):
        num, den, w = ode.fit_ntf()
        target = ode.return_impulse(num, den, 64)
        g = ode.identify(w, target, "ideal")
        c = ode.identify(w, target, "rz")
        self.assertAlmostEqual(c.q-g.q, g.d*w*w, places=9)
        self.assertAlmostEqual(c.r-g.r, -g.d*w*tan(w/4), places=9)
        self.assertAlmostEqual(c.d, g.d*w/(2*sin(w/2)), places=9)
        options = dict(forced=np.zeros(16), dc=1., steps=32)
        v1 = ode.simulate(g, 16, **options).v
        v2 = ode.simulate(c, 16, kind="rz", **options).v
        theory = g.d*(1.-np.cos(w*np.arange(16)))
        np.testing.assert_allclose(v2-v1, theory, rtol=0., atol=1e-8)


if __name__ == "__main__":
    unittest.main()
