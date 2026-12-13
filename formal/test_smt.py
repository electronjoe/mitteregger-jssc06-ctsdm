"""Positive and adversarial controls for the inductive flash proof."""
from fractions import Fraction as Q
from io import StringIO
import unittest

import z3

if __package__:
    from . import smt
else:
    import smt


class SMTProof(unittest.TestCase):
    def test_checked_bounds_and_query_counts(self):
        for pair, nominal, shifted in [(False, '1.025925', '1.043903'),
                                       (True, '1.042281', '1.060260')]:
            for offset, expected in [(Q(0), nominal), (smt.OFFSET, shifted)]:
                with self.subTest(pair=pair, offset=offset):
                    output = StringIO()
                    bound = smt.check(pair, offset, output)
                    self.assertEqual(smt.ct.upper(bound), expected)
                    self.assertLess(bound+offset, smt.LIMIT)
                    script = output.getvalue()
                    self.assertEqual(script.count('expect sat'), 16)
                    self.assertEqual(script.count('expect unsat'), 30)
                    self.assertEqual(script.count('(check-sat)'), 46)

    def test_both_ties_and_unbounded_rail_cells(self):
        thresholds = [Q(i, 15) for i in range(-14, 15, 2)]

        def choices(v):
            return [i for i, guard in enumerate(smt.cells(v, thresholds))
                    if z3.is_true(z3.simplify(guard))]

        for i, t in enumerate(thresholds):
            self.assertEqual(choices(t), [i, i+1])
        self.assertEqual(choices(-2), [0])
        self.assertEqual(choices(2), [15])

    def test_wider_threshold_bands_defeat_this_invariant(self):
        # This is a counterexample to a proof obligation, not a CT trajectory.
        with self.assertRaisesRegex(ArithmeticError, 'overload: expected unsat, got sat'):
            smt.check(True, Q('0.01'))

    def test_shrunken_first_strip_breaks_preservation(self):
        rows = smt.strips(False)
        b = smt.radii(rows, smt.OFFSET)
        b[0] /= 2
        checks = smt.obligations(rows, b, smt.OFFSET)
        query = next(q for name, _, q in checks if name == 'induction 0')
        solver = z3.SolverFor('QF_LRA')
        solver.add(query)
        self.assertEqual(solver.check(), z3.sat)


if __name__ == '__main__':
    unittest.main()
