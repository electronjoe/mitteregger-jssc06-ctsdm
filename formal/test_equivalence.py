"""Regression checks for the sampled two-DAC certificate."""
from fractions import Fraction as F
import unittest
from unittest.mock import patch

if __package__:
    from . import equivalence as eq
else:
    import equivalence as eq


class TestEquivalence(unittest.TestCase):
    def test_certificate(self):
        eq.check()

    def test_exact_coefficients(self):
        x, y = eq.symbols("x y")
        self.assertEqual((2*x-y)*(y+2*x), {("x", "x"): 4, ("y", "y"): -1})
        with self.assertRaisesRegex(ArithmeticError, "circle"):
            eq.identity("circle", x*x + y*y, 1)

    def test_reversed_delayed_dac_rejected(self):
        clock = eq.clock

        def reversed_dac(c, s, k, g, j, *args):
            return clock(c, s, k, g, -j, *args)

        with patch.object(eq, "clock", reversed_dac):
            with self.assertRaisesRegex(ArithmeticError, "clock u"):
                eq.check()

    def test_two_observations_are_insufficient(self):
        c, s = F(4, 5), F(3, 5)
        tuned = eq.step_errors(c, s, 1, F(4, 3), F(5, 3), 1)
        other = eq.step_errors(c, s, 0, F(5, 3), F(7, 12), 1)
        self.assertEqual(tuple(tuned), (0, 0, 0))
        self.assertEqual(tuple(other), (0, 0, F(36, 25)))
