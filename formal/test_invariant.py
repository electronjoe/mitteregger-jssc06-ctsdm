"""Positive and negative checks for the arbitrary held-input safety bracket."""
from fractions import Fraction as Q
import unittest
from unittest.mock import patch

if __package__:
    from . import invariant as inv
else:
    import invariant as inv


class TestInvariant(unittest.TestCase):
    def test_certificate(self):
        states, tail, flash = inv.check()
        self.assertEqual(inv.U, Q("0.254480"))
        self.assertEqual(inv.WORDS, tuple(range(-15, 16, 2)))
        self.assertLessEqual(tail, Q("9.4e-9"))
        for radius, limit in zip(states[:3], (".9273501298", ".6577510806", "1.6493345353"),
                                 strict=True):
            self.assertLessEqual(radius, Q(limit))
        self.assertLessEqual(flash, Q("1.0666645926"))
        self.assertLess(flash, Q(16, 15))

    def test_unconstrained_error_box_is_insufficient(self):
        system = inv.model()
        self.assertGreater(inv.support(system[-1], system, inv.U)[0], Q("1.07933"))
        self.assertLess(inv.support(system[-1], system, Q(1, 4))[0], Q(16, 15))

    def test_shorter_generator_chain_fails(self):
        with patch.object(inv, "DEPTH", 23), self.assertRaisesRegex(ArithmeticError, "close"):
            inv.envelope(inv.model(), inv.U)

    def test_broken_suffix_proofs_fail(self):
        with self.assertRaisesRegex(ArithmeticError, "incomplete"):
            inv.check(duals=inv.DUALS[:-1])
        # Zero multipliers throw away the code information in the first split.
        invalid = (((0,), (0,)),) + inv.DUALS[1:]
        with self.assertRaisesRegex(ArithmeticError, "flash"):
            inv.check(duals=invalid)
        with self.assertRaisesRegex(ArithmeticError, "flash"):
            inv.check(Q("0.254485"))

    def test_overload_and_control(self):
        words, peak = inv.witness()
        self.assertEqual(words, (1, -5, 3, 9, 1, -11, -3, 9, 11, -1,
                                 -11, -7, 7, 9, 9, -3, -11, -11, 1))
        self.assertEqual(max(map(abs, inv.WITNESS)), 2544850000)
        self.assertGreater(peak, Q("1.0666677139"))
        with self.assertRaisesRegex(ArithmeticError, "failed to overload"):
            inv.witness(inv.WITNESS[:-1] + (2544800000,))

    def test_continuous_time_enclosure(self):
        discrepancy, lower = inv.transfer()
        self.assertLessEqual(discrepancy, Q("8.25e-16"))
        self.assertGreater(lower, Q("1.0666677139"))
        # Smaller artificial error budget must be detected.
        with patch.object(inv, "DISTURBANCE", Q(0)):
            with self.assertRaisesRegex(ArithmeticError, "CT map"):
                inv.transfer()
