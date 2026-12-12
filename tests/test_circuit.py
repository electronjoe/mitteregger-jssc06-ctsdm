"""Regression and falsification checks for the independently forced circuit."""
import unittest

import numpy as np

import circuit as c


class SwitchedCurrentTest(unittest.TestCase):
    def test_every_transition_exact_and_si(self):
        self.assertEqual(c.exact_pairs(), (256, 0))
        for i in range(16):
            for j in range(16):
                q = c.levels([i, j])
                x = c.charge(q)
                self.assertLess(c.peak(x.residual), 1e-10)
                self.assertAlmostEqual(x.v[-1], -c.ORD * np.mean(q) - c.D * q[-1])
                self.assertAlmostEqual(x.v_extra[1] - x.direct[1], c.D * (q[1] - q[0]))

    def test_step_alternating_and_seeded(self):
        records = [c.levels([0] + [15] * 64), c.levels([0, 15] * 32 + [0])]
        records.extend(c.history(s, n) for n in c.LENGTHS for s in c.SEEDS)
        for q in records:
            self.assertLess(c.peak(c.charge(q).residual), 1e-10)

    def test_forced_step_and_negative_controls(self):
        q = c.levels([0, 15, 15])
        x = c.charge(q)
        np.testing.assert_allclose(x.t, [0, .5, 1, 1.5, 2])
        np.testing.assert_allclose(x.i2 - x.i_ordinary_ref - x.i3, [0, 4, 0, 0, 0])
        np.testing.assert_allclose(x.v_extra, [1, 1, -1, -1, -1])
        np.testing.assert_allclose(x.direct, [1, -1, -1, -1, -1])
        self.assertAlmostEqual(c.charge(q, c.Cell(pair=.5)).residual[1], 1)
        self.assertAlmostEqual(c.charge(q, c.Cell(pair=-1)).residual[1], 4)
        self.assertAlmostEqual(c.charge(q, subtract_ordinary=False).residual[2], -.75)
        x0 = c.charge(q, c.Cell(preload_error=.125))
        np.testing.assert_allclose(x0.residual, .125)

    def test_skew_changes_sample_index_at_late_DAC3_edge(self):
        q = c.history(2643, 64)
        for shift in (-10, 10):
            eps = shift / c.TICKS
            for a, b in ((shift, 0), (0, shift), (shift, shift)):
                # At n, late DAC3 still misses the last transition.
                old = q[:-1] if b > 0 else q[1:]
                expected = eps * ((c.ORD + 2*c.D) * (q[1:] - q[0]) * bool(a)
                                  - 2*c.D * (old - q[0]) * bool(b))
                observed = c.charge(q, c.Cell(skew2=a, skew3=b)).residual[1:]
                np.testing.assert_allclose(observed, expected, atol=1e-10, rtol=0)

    def test_gain_and_capacitance_confounding(self):
        q = c.history(2006, 64)
        balanced = c.Cell(dac2=1.1, dac3=1.1, c=1.1)
        self.assertLess(c.peak(c.charge(q, balanced).residual), 1e-10)
        # Same extra pulse area on a 0.4 T window, unchanged ordinary reference.
        narrower = c.Cell(pair=1.25, skew3=-100)
        self.assertLess(c.peak(c.charge(q, narrower).residual), 1e-10)

    def test_sensitivity_recomputed(self):
        for n, rows in c.sensitivity().items():
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["parameter"], "DAC2_gain")
            for row in rows:
                self.assertAlmostEqual(row["rms"], c.rms(row["rms_by_sign_seed"]))
                self.assertGreater(row["peak"], row["rms"])
                if row["parameter"] == "DAC2_delay":
                    self.assertAlmostEqual(row["peak"], .055, msg=n)


class ResonatorTest(unittest.TestCase):
    def test_convergence_and_impulse(self):
        rows = c.check_resonator()
        for lo, hi in zip(rows, rows[1:]):
            for metric in ("retuned_peak", "local_impulse_formula_error"):
                ratio = lo[metric] / hi[metric]
                self.assertGreater(ratio, 12)
                self.assertLess(ratio, 20)
        self.assertLess(rows[-1]["retuned_peak"], 1e-4)
        self.assertLess(rows[-1]["local_impulse_formula_error"], 1e-4)
        self.assertGreater(rows[-1]["local_peak"], .1)

    def test_limit_and_other_resonances(self):
        q = c.history(640, 32)
        self.assertEqual(c.gains("retuned", 0), c.gains("local"))
        for w in (0., .04, .19, .27):
            ref = c.resonator(q, "external", 128, w)
            actual = c.resonator(q, "retuned", 128, w)
            np.testing.assert_allclose(actual, ref, atol=1e-4, rtol=0)

    def test_feedforward_adjustment_changes_signal_response(self):
        # Unit input in a linear block, both feedback drives clamped to zero.
        q, u = np.zeros(2), np.ones(1)
        before = c.resonator(q, "external", 128, u=u)
        after = c.resonator(q, "retuned", 128, u=u)
        self.assertAlmostEqual(after[1] - before[1], c.D * (1 - np.cos(c.W)), places=7)


if __name__ == "__main__":
    unittest.main()
