"""Numerical cross-check of the multi-clock timing gains in formal.joint.

Shares the frozen E1 data. Uses switched matrix exponentials in the original
X coordinates and a unit word step. No interval or gain routines enter the
reference calculation. These finite floating-point comparisons are tests.
"""
from fractions import Fraction as Q
from itertools import product
import unittest

import numpy as np
from scipy.linalg import expm

from formal import joint
from formal.test_ct import E1


def step_response(design, k):
    """Return the seven projections of a single shifted pair of edges."""
    r, q, p, w2, d = map(float, E1)
    j = 0.
    if design != 'direct':
        w = np.sqrt(w2)
        q += d*w2
        r -= d*w*np.tan(w/4)
        j = d*w/np.sin(w/2) * (k if design == 'coupled' else 1.)
        d = 0.
    # X1, X2, X3, main hold, delayed hold
    M = np.array([[0., 0., 0., -k, 0.],
                  [k*p, 0., -k*w2, 0., 0.],
                  [k*q, k, 0., -k*r-j, j], [0.]*5, [0.]*5])
    F, H = expm(M), expm(.5*M)
    C = np.array([0., 0., 1., -d])
    sense = np.vstack((np.diag([1/k, k, 1., 1.]), C, C-[0., 0., 0., 1.],
                       [k*q, k, 0., -k*r]))

    # Nominal unity feedback for propagating the two forced disturbances.
    # The old word drives both holds initially, and only the copy after T/2.
    first = H[:3, :3] @ H[:3, 3:].sum(axis=1)
    A = np.zeros((4, 4))
    A[:3, :3] = H[:3, :3] @ H[:3, :3]
    A[:3, 3] = first + H[:3, 4]
    A += np.outer(np.r_[H[:3, 3], 1.], C)

    def step(t, main, copy):
        # Unit word arrives at main, then copy. Sample the forced solution
        # at both decisions, including a copy that arrives after decision 1.
        x = expm(M*(min(t, copy)-main))[:, 3]
        if t > copy:
            x[4] = 1.
            x = expm(M*(t-copy)) @ x
        return x[:3]

    nominal = [step(t, .5, 1.) for t in (1., 2.)]

    def response(eps, shift):
        x1, x2 = [step(t, .5+eps, 1.+shift)-ref
                  for t, ref in zip((1., 2.), nominal, strict=True)]
        # Remove the free evolution already counted at the preceding grid.
        late = x2-F[:3, :3] @ x1
        x = np.r_[x1, 0.]
        out = [sense @ x]
        x = A @ x + np.r_[late, 0.]
        for _ in range(79):
            out.append(sense @ x)
            x = A @ x
        return np.array(out)
    return response


class ProjectionTests(unittest.TestCase):
    def test_accumulated_edge_motion(self):
        offsets = np.linspace(-2/1562.5, 2/1562.5, 5)
        for design, k in product(('direct', 'coupled', 'held'), (Q(50, 51), Q(1), Q(50, 49))):
            cell = joint.Cell(design, joint.Grid(1, k, k), 0, ((8, 'range'),))
            response = step_response(design, float(k))
            samples = {(a, b): abs(response(a, b)) for a, b in product(offsets, repeat=2)}
            for mode in ('main', 'common', 'independent'):
                with self.subTest(design=design, k=k, mode=mode):
                    # Choose the worst allowed sign and instant separately at
                    # each lag, including those beyond the explicit 24 terms.
                    eligible = [v for (a, b), v in samples.items()
                                if mode == 'independent' or b == (a if mode == 'common' else 0)]
                    estimate = np.max(eligible, axis=0).sum(axis=0)
                    bound = np.array([float(r[mode]) for r in cell.timing])
                    self.assertTrue(np.all(estimate <= bound+1e-12), (estimate, bound))

    def test_aperture_needs_copy_and_state_evolution(self):
        # Exercise the local inequality at a box corner. This is a forced
        # initial condition, with no claim that the quantizer reaches it.
        cell = joint.Cell('coupled', joint.Grid(1, 1, 1), 0, ((8, 'range'),))
        r, q, p, w2, d = map(float, E1)
        w = np.sqrt(w2)
        q += d*w2
        r -= d*w*np.tan(w/4)
        j = d*w/np.sin(w/2)
        box = tuple(map(Q, ('.30', '.25', '.60', '.60')))
        slope = cell.M[2][0].mag()*box[0]+box[1]+cell.h[2].mag()*box[3]
        jump = Q(2, 15)
        cap = cell.aperture(box, jump, 0, slope)
        # Keep u constant. The previous word is -1/15, the older +1/15,
        # and u=8/15, so z4=-3/5. Let the copy switch at +delta.
        # Centering at the DC solution leaves both holds constant relative
        # to u throughout the sample window.
        system = np.array([[0., 0., 0., .6],
                           [p, 0., -w2, 0.],
                           [q, 1., 0., .6*r+2*j/15],
                           [0., 0., 0., 0.]])
        x = np.array([.3, .25, -.6, 1.])
        delta = 2/1562.5
        for t in (-delta, delta):
            motion = abs((expm(system*t) @ x)[2]-x[2])
            self.assertLess(motion, float(cap))
            if t > 0:
                # Both the extra copy term and evolution of the states matter.
                self.assertGreater(motion, float(cell.aperture(box, 0, 0, slope)))
                self.assertGreater(motion, delta*(float(slope)+j*float(jump)))
