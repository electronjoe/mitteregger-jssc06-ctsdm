"""Saturation geometry, staircase map and negative controls. No saved data required."""
from dataclasses import replace
from fractions import Fraction as Q
import unittest

from mpmath import mp

from formal import saturation as sat

D = sat.D


def reference(pair):
    """High-precision two-switch propagation, separate from the Taylor drive builder."""
    M, h, _, C, _ = sat.ct.model(False)

    def exact(v):
        if v.lo != v.hi:
            raise ArithmeticError('expected an exact decimal')
        return mp.mpf(v.lo)/sat.ct.S

    p, q, r, w2, d = map(exact, (M[1][0], M[2][0], -h[2], -M[1][2], -C[3]))
    j = 0
    if pair:
        w = mp.sqrt(w2)
        q += d*w2
        j = d*w/mp.sin(w/2)
        r += d*w*mp.cot(w/2)-j
        d = 0
    omega = 2*mp.pi*3680000/640000000
    early = mp.zeros(7)
    early[1, 0], early[1, 2] = p, -w2
    early[2, 0], early[2, 1] = q, 1
    early[0, 3], early[2, 3] = -1, -r
    early[0, 5], early[5, 6], early[6, 5] = 1, omega, -omega
    late = early.copy()
    late[0, 3], late[0, 4] = 0, -1
    late[2, 3], late[2, 4] = j, -r-j
    return mp.expm(late/2)*mp.expm(early/2), omega, d


class Saturation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = sat.model(False), sat.model(True)

    @mp.workdps(65)
    def test_staircase_and_holds(self):
        for m in (*self.maps, sat.model(False, -4, 2)):
            F, omega, d = reference(m.pair)
            self.assertLessEqual(abs(D*d-m.delay), 1)
            for i in (1, 2):
                expected = (F[i, 1], F[i, 2], F[i, 0], F[i, 3]+F[i, 0]/2, F[i, 4])
                for val, actual in zip(expected, m.rows[i-1], strict=True):
                    self.assertLessEqual(abs(D*val-actual), 1)
            a, phi = mp.power(10, mp.mpf(m.tenths)/200), m.phase_index*mp.pi/32
            for n in (0, 1, 2, 3953, 4095, 4096, 4097, 4174, 8095, 8096, 8174, 1258781):
                # Integration by parts for a step envelope, then the cosine sum.
                count = min(n, 4096)
                cosines = mp.sin(count*omega/2)*mp.cos(phi+(count+1)*omega/2)/mp.sin(omega/2)
                angle = phi+n*omega
                total = a*(cosines-count*mp.cos(angle))/(4096*omega)
                ref = [total]+[F[i, 0]*total+a*count/4096*(
                    F[i, 5]*mp.sin(angle)+F[i, 6]*mp.cos(angle)) for i in (1, 2)]
                for val, actual in zip(ref, m.at(n), strict=True):
                    self.assertLessEqual(abs(D*val-actual), 1)

    def test_upper_and_lower_startup(self):
        for m, expected in zip(self.maps, (((3780, 3), (3953, 4)), ((4036, 4), (3692, 4))),
                               strict=True):
            base = sat._base(m)
            self.assertEqual(len(base), 24)
            neg = sat.model(m.pair, -6, 32)
            for tie, events in zip((-1, 1), expected, strict=True):
                t = sat.restart(m, base, tie)
                opposite = sat.replay(neg, sat.BASE, -tie)
                for row in (t, opposite):
                    self.assertEqual((row['first_over_index'], row['excursions']), events)
                    self.assertIsNone(row['stop_clock'])
                with self.assertRaisesRegex(ArithmeticError, 'missing base'):
                    key = t['state'][:2]
                    sat.restart(m, {k: v for k, v in base.items() if k != key}, tie)

    def test_closed_cells_both_outer_rays(self):
        for m in self.maps:
            for p in (-15, -1, 1, 15):
                # The exact location of a shifted tie is covered on either side.
                for j in range(-14, 15, 2):
                    y = (p*m.delay+j*D)//15
                    cells = dict(sat.cells([(0, y)], m.delay, p))
                    self.assertEqual(set(cells), {j-1, j+1})
                for sign in (-1, 1):
                    cells = dict(sat.cells([(0, 30*D*sign)], m.delay, p))
                    self.assertEqual(set(cells), {15*sign})
            table = {(0, 1): sat._rectangle(-D, D, -5*D, 5*D)}
            following, peaks, branches = sat.step(m, sat.BASE, table)
            self.assertGreater(peaks[-1], sat.LIMIT)
            self.assertEqual(branches, 16)
            self.assertEqual(set(following), {(-j, j) for j in range(-15, 16, 2)})

    def test_signed_fractional_cuts_and_hulls(self):
        a, b = (-11, -7), (8, 5)
        x = Q(-11)+Q(19*7, 12)
        for edge in ((a, b), (b, a)):
            cuts = list(sat._clip(edge, 0, 0))
            self.assertLess(min(c[0] for c in cuts), x)
            self.assertGreater(max(c[0] for c in cuts), x)
            self.assertEqual(sat.hull(cuts), [(0, 0), (1, 0)])
        self.assertEqual(sat.hull([(3, 2)]*4), [(3, 2)])
        self.assertEqual(sat.hull([(0, 0), (-2, -2), (3, 3)]), [(-2, -2), (3, 3)])
        self.assertEqual(list(sat._clip([a, b], 6, None)), [])

    def test_mandatory_excursions_are_strict(self):
        m = self.maps[1]
        for sign in (-1, 1):
            exact_limit = {(0, 1): [(0, sign*sat.LIMIT)]}
            with self.assertRaisesRegex(ArithmeticError, 'recurrence inconclusive'):
                sat.recurrence(m, 4200, exact_limit, 1)
            far = {(0, 1): [(0, sign*2*D)]}
            self.assertEqual(sat.recurrence(m, 4200, far, 1)['last_index'], 4200)
            # The unconditional transition still includes that saturated branch.
            out, *_ = sat.step(m, 4200, far)
            self.assertIn((-15*sign, 15*sign), out)

    def test_mutations_do_not_pass(self):
        m = self.maps[1]
        tied = replace(m, rows=(m.rows[0], (0,)*5))
        with self.assertRaisesRegex(ArithmeticError, 'ambiguous quantizer'):
            sat.replay(tied, 3)
        with self.assertRaisesRegex(ArithmeticError, 'outside base'):
            sat._contain({(0, 1): [(1, 1)]}, {(0, 1): sat._rectangle(-1, 1, -1, 1)})
        with self.assertRaisesRegex(ArithmeticError, 'polygon guard'):
            sat.step(m, sat.BASE, {(0, -1): [(0, 32*D)]})
        with self.assertRaisesRegex(ArithmeticError, 'coefficient radius'):
            sat._scaled(sat.I(-1, 1))
        with self.assertRaisesRegex(ArithmeticError, 'intersample'):
            sat.intersample(False, (31*D, 31*D, 31*D))


if __name__ == '__main__':
    unittest.main()
