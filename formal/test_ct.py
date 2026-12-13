"""Independent numerical regressions for the CT bound. No compiled kernel needed."""
from fractions import Fraction as Q
from itertools import product
import unittest

from mpmath import mp
import numpy as np

import engine
import exact
from formal import ctsdm_bound as cert


# Frozen E1 decimal record in Loop order (a, b, c, w2, r). Do not regenerate
# the last bits with a local floating-point optimizer.
E1 = ('2.3212912842376277', '1.6875583496182172', '0.6131436144012371',
      '0.023131885315053186', '0.9614542784091373')


def reference(pair):
    """Propagate both constant-current segments with the old and new words
    in distinct columns. Last two states represent an affine input and slope.
    """
    a, b, c, w2, d = map(mp.mpf, E1)
    w = mp.sqrt(w2)
    g2 = g3 = 0
    if pair:
        g2, g3 = d*w*mp.cot(w/2), d*w*mp.csc(w/2)
        b += d*w2
        d = 0
    C = mp.matrix([[0, 0, 1, -d]])
    early = mp.zeros(7)
    early[0, 3], early[0, 5], early[5, 6] = -1, 1, 1
    early[1, 0], early[1, 2] = c, -w2
    early[2, 0], early[2, 1], early[2, 3] = b, 1, -a-g2+g3
    late = early.copy()
    late[0, 3], late[0, 4] = 0, -1
    late[2, 3], late[2, 4] = g3, -a-g2

    def switched(offset):
        t = mp.mpf('0.5') + offset
        return (mp.expm((1-t)*late) * mp.expm(t*early))[:3, :]

    # M^3 = -w² M reduces exp(M t) and its first two integrals to quadratics in M.
    M = early[:3, :3]

    def kernels(t):
        a1 = mp.sin(w*t)/w
        a2 = (1-mp.cos(w*t))/w2
        a3 = (t-a1)/w2
        a4 = (t*t/2-a2)/w2
        return (mp.eye(3)+a1*M+a2*M**2,
                t*mp.eye(3)+a2*M+a3*M**2,
                t*t/2*mp.eye(3)+a3*M+a4*M**2)

    return early, late, C, switched, kernels


def extend(col, last=0):
    return mp.matrix([*col, last])


def sampled(event, sense):
    B = extend(event[:, 4], 1)
    A = B*sense
    A[:3, :] += event[:, :4]
    steady = mp.lu_solve(mp.eye(4)-A, extend(event[:, 5]))
    return A, B, steady


class CTReview(unittest.TestCase):
    def inside(self, boxes, values):
        for box, value in zip(boxes, values, strict=True):
            # Compare at 55 significant digits, well beyond the interval grid.
            scaled = Q(mp.nstr(value, 55))*cert.S
            self.assertLessEqual(box.lo, scaled)
            self.assertLessEqual(scaled, box.hi)

    def test_quantizer_cells(self):
        levels = [Q(i, 15) for i in range(-15, 16, 2)]
        cuts = [(a+b)/2 for a, b in zip(levels, levels[1:])]
        np.testing.assert_array_equal(exact.LEVELS, list(map(float, levels)))
        np.testing.assert_array_equal(exact.THRESHOLDS, list(map(float, cuts)))
        radius = Q(1, 15)
        edges = [-1-radius, *cuts, 1+radius]
        for i, level in enumerate(levels):
            # The farthest point in the closed cell is an endpoint. Adjacent
            # cells include the shared tie, so both choices are exercised.
            self.assertEqual((edges[i], edges[i+1]), (level-radius, level+radius))

    def test_signed_rounding_and_guards(self):
        bounds = [(Q(-7, 3), Q(-1, 7)), (Q(-3, 11), Q(2, 7)), (Q(1, 17), Q(5, 3))]
        for left, right in product(bounds, repeat=2):
            x, y = cert.I(*left), cert.I(*right)
            for a, b in product(left, right):
                cases = [(x*y, a*b), (x-y, a-b), (x+y, a+b)]
                if min(right) > 0:
                    cases.append((x/y, a/b))
                for z, exact in cases:
                    self.assertLessEqual(Q(z.lo, cert.S), exact)
                    self.assertLessEqual(exact, Q(z.hi, cert.S))
                    self.assertGreaterEqual(z.mag(), abs(exact))
        with self.assertRaises(ArithmeticError):
            cert.I(1)/cert.I(-1, 1)
        with self.assertRaises(ArithmeticError):
            cert.check(True, delta=0.00128)
        with self.assertRaises(ArithmeticError):
            cert.check(False, block=1, cells=1)

    @mp.workdps(75)
    def test_switched_flows_and_shift(self):
        a, b, c, w2, d = map(float, E1)
        direct = engine.Plant(c, b, a, d, np.sqrt(w2))
        for pair in (False, True):
            early, late, C, switched, kernels = reference(pair)
            M, h, k, sense, s = cert.model(pair)
            self.inside(sum(M, []), early[:3, :3])
            self.inside(h, early[:3, 3])
            self.inside(k, late[:3, 4])
            self.inside(sense, C)
            nominal = switched(0)
            A, B, steady = sampled(nominal, C)
            boxes_A, boxes_B, boxes_C, R, K = cert.kernels(pair)
            self.inside(sum(boxes_A, []), A)
            self.inside(boxes_B, B)
            self.inside(boxes_C, C)
            self.inside(s, steady)
            self.assertLess(abs((C*steady)[0]-1), mp.eps*10000)
            self.assertEqual(len(R), cert.CELLS)
            for i, enclosure in enumerate(R):
                for j in (0, 1, 2):
                    t = mp.mpf(2*i+j)/(2*cert.CELLS)
                    self.inside(enclosure, extend(kernels(t)[1][:, 0])-steady)

            half = mp.mpf('0.5')
            # Check the complete affine map by columns, including the slope,
            # and the sign of both early and late edge perturbations.
            F, L, H = kernels(mp.mpf(1))
            self.assertLess(mp.norm(nominal[:, :3]-F), mp.eps*10000)
            self.assertLess(mp.norm(nominal[:, 5]-L[:, 0]), mp.eps*10000)
            self.assertLess(mp.norm(nominal[:, 6]-H[:, 0]), mp.eps*10000)
            plant = direct.physical() if pair else direct
            for eps in map(mp.mpf, ('-0.00128', '0', '0.00128')):
                self.inside(K, extend(kernels(half-eps)[0]*late[:3, 4]))
                event = switched(eps)
                sample = engine.maps(plant, float(half+eps), 0)
                np.testing.assert_allclose(sample[:, [0, 1, 2, 3, 4, 7]],
                                           np.array(event[:, :6].tolist(), float),
                                           rtol=0, atol=5e-14)
                jump = (kernels(half-eps)[1]-kernels(half)[1])*late[:3, 4]
                for j, sign in ((3, -1), (4, 1)):
                    error = event[:, j]-nominal[:, j]-sign*jump
                    self.assertLess(mp.norm(error), mp.eps*10000)

    @mp.workdps(60)
    def test_gain_estimates(self):
        """Check the certificate against longer, point-valued impulse responses."""
        self.assertEqual((cert.U, cert.RATE, cert.DELTA), (Q(16, 25), Q(13, 500), Q(4, 3125)))
        for pair in (False, True):
            _, _, C, switched, kernels = reference(pair)
            E = switched(0)
            A, B, steady = sampled(E, C)
            rho, parts = cert.check(pair)
            self.assertEqual(parts[0], cert.U)
            self.assertLess(sum(parts), Q(16, 15))
            self.assertLessEqual(sum(parts), Q(cert.upper(sum(parts))))
            reference_norm = mp.mnorm(A**cert.BLOCK, mp.inf)
            self.assertLessEqual(Q(mp.nstr(reference_norm, 50)), rho)
            self.assertLess(float(rho), 2e-7)

            rows = mp.matrix(96, 4)
            rows[0, :] = C
            for i in range(1, rows.rows):
                rows[i, :] = rows[i-1, :]*A
            quant = mp.norm(rows*B, 1)/15
            steps = 128
            slew = mp.mpf(0)
            for i in range(steps):
                t = mp.mpf(2*i+1)/(2*steps)
                slew += mp.norm(rows*(extend(kernels(t)[1][:, 0])-steady), 1)
            slew *= mp.mpf('0.026')/steps
            jumps = [extend(switched(mp.mpf(e))[:, 4]-E[:, 4]) for e in ('-0.00128', '0.00128')]
            early, late = (rows*j for j in jumps)
            edge = 2*sum(max(abs(a), abs(b)) for a, b in zip(early, late, strict=True))
            # Numerical diagnostics only. Midpoint quadrature is an estimate.
            for bound, estimate, slack in zip(parts[1:], (quant, slew, edge),
                                              (3e-7, .003, 2e-5), strict=True):
                self.assertLessEqual(float(estimate), float(bound))
                self.assertLess(float(bound)-float(estimate), slack)
