"""Short, file-independent checks. Full interval sweep: python -m formal.joint --check."""
from dataclasses import replace
from fractions import Fraction as Q
from functools import lru_cache
import unittest

from mpmath import mp
import numpy as np

from formal import ctsdm_bound as ct
from formal import joint
from formal.test_ct import E1


BOX = tuple(map(Q, ('.30', '.25', '.60', '.60')))
COARSE = (8, 'range')
REFINED = (32, 'linear')


def real(value):
    return mp.mpf(value.numerator)/value.denominator


def physical(design, reciprocal):
    """Independent forced segments in the X coordinates of docs/rc.md."""
    r, q, p, w2, d = map(mp.mpf, E1)
    k = real(reciprocal)
    j = 0
    if design != 'direct':
        w = mp.sqrt(w2)
        q += d*w2
        r += d*w*(mp.cot(w/2)-mp.csc(w/2))
        j = d*w*mp.csc(w/2)*(k if design == 'coupled' else 1)
    system = mp.matrix([[0, 0, 0, -k, 0],
                        [k*p, 0, -k*w2, 0, 0],
                        [k*q, k, 0, -k*r-j, j],
                        [0]*5, [0]*5])

    @lru_cache(maxsize=None)
    def flow(t):
        return mp.expm(system*real(t))

    def segment(t, main, copy):
        return (flow(t)*mp.matrix([0, 0, 0, real(main), real(copy)]))[:3, :]

    def clock(main, prior, old, eps, shift, previous, end=Q(1)):
        # Integrate the actual held words, including both changes around a
        # clock boundary. No use of the nominal-plus-perturbation recurrence.
        a, b = prior, old if previous > 0 else prior
        event = [(Q(1, 2)+eps, 'a', main)]
        if previous > 0:
            event.append((previous, 'b', prior))
        if 1+shift <= end:
            event.append((1+shift, 'b', main))
        x, start = mp.zeros(3, 1), Q(0)
        for t, which, word in sorted(event+[(end, 'end', 0)]):
            dt = t-start
            x = flow(dt)[:3, :3]*x+segment(dt, a, b)
            if which == 'end':
                break
            if which == 'a':
                a = word
            else:
                b = word
            start = t
        return mp.matrix([x[0]/k, x[1]*k, x[2], 0])

    return clock


class JointTests(unittest.TestCase):
    @mp.workdps(70)
    def test_signed_copy_and_history(self):
        delta = joint.Grid(1).delta
        for design, k in (('direct', Q(1)), ('coupled', Q(50, 49)), ('held', Q(50, 51))):
            clock = physical(design, k)
            M, _, a, b, _, _ = joint.plant(design, ct.I(k))
            edges = joint.edge_kernels(ct.propagator(M), a, b, delta)
            for words in ((Q(1, 15), 0, 0), (-1, 1, Q(-3, 15)), (1, -1, Q(7, 15))):
                current, prior, old = words
                nominal = clock(*words, 0, 0, 0)
                for eps, shift, previous in ((0, -delta, 0), (0, delta, 0), (0, 0, delta),
                                              (delta, -delta, delta), (-delta, delta, -delta),
                                              (delta/2, delta/2, delta/3),
                                              (-delta, -delta, -delta)):
                    forced = clock(*words, eps, shift, previous)-nominal
                    enclosure = edges.step(current-prior, prior-old, eps, shift, previous)
                    for value, bound in zip(forced, enclosure, strict=True):
                        point = Q(mp.nstr(value, 55))*ct.S
                        # 70-digit integration can leave a tiny residual at exact zero.
                        if abs(point) < Q(ct.S, 10**60):
                            point = Q(0)
                        self.assertLessEqual(bound.lo, point)
                        self.assertLessEqual(point, bound.hi)
                    if eps == 0 and shift == delta and previous == 0:
                        self.assertEqual(mp.norm(forced), 0)

    @mp.workdps(70)
    def test_sampling_either_side_of_copy(self):
        # The first sample is fixed. The next sample straddles an early
        # or late copy. Both endpoints and the zero-width limit are tested.
        k, grid = Q(50, 49), joint.Grid(320)
        delta = grid.delta
        clock = physical('coupled', k)
        cell = joint.Cell('coupled', grid, 319, (COARSE,))
        jump = Q(1, 15)
        for shift in (-delta, -delta/2, 0, delta/2, delta):
            # Explicitly integrate beyond the nominal clock for a late copy.
            def at(offset):
                return clock(jump, 0, 0, 0, shift, 0, 1+offset)[2]

            x = clock(jump, 0, 0, 0, shift, 0)
            slope = (cell.M[2][0].mag()*BOX[0]+BOX[1]+cell.h[2].mag()*BOX[3])
            cap = cell.aperture(BOX, jump, Q(0), slope)
            self.assertTrue(all(abs(x[i]) < real(BOX[i]) for i in range(3)))
            for sample in (-delta, 0, delta):
                self.assertLessEqual(abs(at(sample)-x[2]), real(cap))

    def test_archived_cells_and_box_search(self):
        for design, old, fine in (('direct', '1.064498522', '1.040432028'),
                                  ('coupled', '1.055399200', '1.030893923'),
                                  ('held', '1.062173465', '1.041219595')):
            for size, value in ((20, old), (320, fine)):
                cell = joint.Cell(design, joint.Grid(size), size-1, (COARSE,))
                case = joint.Case('exact', rails=True)
                result = cell.check(case, COARSE, BOX)
                self.assertEqual(joint.upper(result['flash']), value)
                self.assertGreater(min(result['state_margins']), 0)
                if design == 'direct' and size == 20:
                    self.assertEqual(joint.search_box([cell], COARSE, case)[-1], BOX)

    def test_nominal_legacy_and_zero_motion(self):
        for design, value in (('direct', '1.025925'), ('coupled', '1.042281')):
            grid = joint.Grid(1, Q(1), Q(1))
            ranges = (32, 'range')
            cell = joint.Cell(design, grid, 0, (ranges, REFINED))
            case = joint.Case('main', rails=True)
            old = cell.check(case, ranges, BOX)
            self.assertEqual(ct.upper(old['flash']), value)
            self.assertLess(cell.slew[REFINED][4], cell.slew[ranges][4])
            fixed = joint.Cell(design, replace(grid, edge_ps=0), 0, (ranges,))
            self.assertEqual(fixed.check(joint.Case('independent', aperture=True, rails=True),
                                         ranges, BOX),
                             cell.check(joint.Case('exact', rails=True), ranges, BOX))

    def test_interpolated_slew_against_dense_midpoints(self):
        # Diagnostic only. Use the analytic quadratic-in-M integral instead
        # of Taylor interpolation, keeping the same nominal projection rows.
        def midpoint(value):
            return (value.lo+value.hi)/(2*ct.S)

        t = (np.arange(8192)+.5)/8192
        for design in ('direct', 'coupled'):
            cell = joint.Cell(design, joint.Grid(1, 1, 1), 0, (REFINED,))
            M, _, _, _, _, s = joint.plant(design, ct.I(1))
            M = np.vectorize(midpoint)(M)
            w2, w = -M[1, 2], np.sqrt(-M[1, 2])
            R = np.zeros((4, len(t)))
            R[0] = t
            R[:3] += np.outer(M[:, 0], (1-np.cos(w*t))/w2)
            R[:3] += np.outer((M@M)[:, 0], (t-np.sin(w*t)/w)/w2)
            R -= np.vectorize(midpoint)(s)[:, None]
            for (rows, _), estimate in zip(cell.rows, cell.slew[REFINED], strict=True):
                samples = np.vectorize(midpoint)(rows)@R
                gap = float(estimate)-np.abs(samples).mean(axis=1).sum()
                self.assertTrue(0 < gap < .002, (design, gap))

    def test_one_sided_vs_mixed_copy_lags(self):
        grid = joint.Grid(1, 1, 1)
        cell = joint.Cell('coupled', grid, 0, (COARSE,))
        M, _, a, b, _, _ = joint.plant('coupled', ct.I(1))
        edges = joint.edge_kernels(ct.propagator(M), a, b, grid.delta)
        rows, tail = cell.rows[4]
        early = 2*grid.delta*joint.gain(rows, tail, edges.early)
        late = 2*grid.delta*joint.gain(rows, tail, edges.late)
        both = 2*(cell.timing[4]['independent']-cell.timing[4]['main'])
        self.assertEqual(tuple(map(joint.upper, (early, late, both))),
                         ('0.015502729', '0.015478248', '0.023314597'))
        self.assertLess(max(early, late), both)
        self.assertLess(both, early+late)

    def test_joint_closure_and_negative_controls(self):
        grid = joint.Grid(320)
        cell = joint.Cell('coupled', grid, 319, (REFINED,))
        independent = joint.Case('independent', Q('.004'))
        result = cell.check(independent, REFINED, BOX)
        self.assertEqual(result['jump'], Q(4, 5))
        self.assertGreater(result['jump_margin'], 0)
        self.assertGreater(result['flash_margin'], 0)
        self.assertLess(cell.timing[4]['common'], cell.timing[4]['independent'])
        self.assertLess(cell.timing[4]['main'], cell.timing[4]['independent'])
        self.assertGreater(cell.check(joint.Case('independent', aperture=True),
                                      REFINED, BOX)['flash_margin'], 0)
        self.assertLess(cell.check(replace(independent, eta=Q(1, 30)),
                                   REFINED, BOX)['flash_margin'], 0)
        self.assertLess(min(cell.check(independent, REFINED, (Q('.1'),)*4)['state_margins']), 0)
        self.assertEqual(result, cell.check(independent, REFINED, BOX))
        with self.assertRaises(ArithmeticError):
            joint.summarize([cell], independent, REFINED, BOX)
        nominal = joint.Cell('direct', joint.Grid(1, 1, 1), 0, (COARSE,))
        negative = joint.summarize([nominal], joint.Case('main', peak=Q(1)), COARSE, BOX)
        self.assertEqual(negative['status'], 'inconclusive')

    def test_reject_invalid_grids_and_budgets(self):
        for kwargs in (dict(parts=0), dict(parts=1, clock_ps=1562.5),
                       dict(parts=1, edge_ps=400), dict(parts=1, lags=-1)):
            with self.assertRaises(ArithmeticError):
                joint.Grid(**kwargs)
        for eta in (.004, Q(1, 15), Q(-1, 100)):
            with self.assertRaises(ArithmeticError):
                joint.Case('independent', eta)
        with self.assertRaises(ArithmeticError):
            joint.Cell('direct', joint.Grid(1, 1, 1, lags=1), 0, (COARSE,))
