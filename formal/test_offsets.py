import unittest
from formal import offsets as off, saturation as sat


class Offsets(unittest.TestCase):
    def test_shifted_outer_cells_and_ties(self):
        d = sat.D
        for i in range(15):
            x = (2*i-14)*(d//15)
            for edge in (-off.SHIFT, off.SHIFT):
                legal = [j for j, _ in sat.cells([(0, x+edge)], 0, 0, shift=off.SHIFT)]
                self.assertEqual(legal, [2*i-15, 2*i-13])
        with self.assertRaises(ArithmeticError):
            list(sat.cells([(0, 0)], 0, 0, shift=d//15))

    def test_period_and_return(self):
        for pair, expected in [(False, '1.049280'), (True, '1.048425')]:
            m = sat.model(pair, -40, 0, mhz=4)
            self.assertEqual([m.at(i) for i in range(160)], [m.at(i+160) for i in range(160)])
            result = off.certify(pair)
            self.assertEqual(result['peak_flash_upper'], expected)
            self.assertEqual(result['stronger_test'], 'inconclusive')
            self.assertEqual(result['return_slack_lower'], '0.001000')
            with self.assertRaises(ArithmeticError):
                sat.certificate(m)

    def test_exact_witness_and_negative_controls(self):
        for pair, mask, n in off.CASES:
            hit = off.witness(pair, mask, n)
            self.assertEqual(len(hit['words']), n)
            with self.assertRaises(ArithmeticError):
                off.witness(pair, mask, n-1)
            with self.assertRaises(ArithmeticError):
                off.witness(pair, mask, n, shift=off.SHIFT)
            with self.assertRaises(ArithmeticError):
                off.witness(pair, mask, n, shift=off.STATIC//2)

    def test_inclusion_requires_strict_slack(self):
        table = {(0, 0): [(0, 0)]}
        rectangles = off.inflate(table)
        with self.assertRaises(ArithmeticError):
            sat._contain(rectangles, rectangles)
