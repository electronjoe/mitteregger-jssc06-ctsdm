"""Behavior and numerical guardrails, including the compiled inner loop."""
import unittest
from dataclasses import replace

import numpy as np
from scipy.linalg import expm
from scipy.signal import convolve

from compare import gains, support_proof
from engine import FS, candidate, maps, response, run
from study import DRIVE, START, decimate, fir, metrics, radius
import ode
import exact


class Integrated(unittest.TestCase):
    def setUp(self):
        self.g = candidate()
        self.words = (2*np.random.default_rng(2006).integers(0, 16, 256)-15)/15

    def test_exact_c_and_independent_ode(self):
        for h, mode in [(self.g,'ideal'), (self.g.physical(False),'rz')]:
            a = run(h, 256, amp=.3, dc=.05, phase=.7, forced=self.words, record=True)
            b = ode.simulate(gains(self.g), 256, amplitude=.3, dc=.05, phase=.7,
                             forced=self.words, kind=mode, steps=64)
            self.assertLess(np.max(abs(a.trace[:,3]-b.v)), 1e-8)
            self.assertLess(np.max(abs(a.trace[:,:3]-b.state[:-1])), 1e-8)

    def test_closed_prefix(self):
        a = run(self.g, 256, record=True)
        b = exact.simulate(exact.design(), amp=.5, omega=2*np.pi/160)
        np.testing.assert_allclose(a.trace, b[:,:4], atol=1e-10, rtol=0)
        np.testing.assert_array_equal(a.codes, b[:,4])

    def test_ties_and_clipping(self):
        for x in np.r_[-2., exact.THRESHOLDS, 2.]:
            a = run(self.g, 1, initial=(0.,0.,x))
            self.assertEqual(a.codes[0], ode.quantize(x))

    def test_support(self):
        support_proof()
        z = []
        for g in [self.g, self.g.physical(False), self.g.physical()]:
            z.append(run(g, 256, amp=0., forced=self.words, record=True).trace[:,3])
        self.assertLess(np.max(abs(z[0]-z[2])), 1e-9)
        self.assertGreater(np.max(abs(z[0]-z[1])), .1)
        self.assertGreater(abs(response(self.g,.5,20e6)[1]-
                               response(self.g.physical(),.5,20e6)[1]), .001)

    def test_first_markov(self):
        # ZOH pulse on a coarse grid includes both half periods.
        r = exact.design()
        coarse = exact.simulate(exact.design(delay=0), length=2,
                                delay=0., forced=[1.,0.])
        fine = exact.simulate(r, length=2, forced=[1.,0.])
        self.assertAlmostEqual(-coarse[1,3], -fine[1,3], places=10)
        primed = exact.multirate()['direct']
        self.assertAlmostEqual(r.r, primed, places=11)
        self.assertGreater(-coarse[1,3]-primed, .5*r.a*np.cos(self.g.w/2))

    def test_fir_alignment(self):
        y = np.random.default_rng(1).normal(size=8192)
        for name in ('wide','early'):
            z = convolve(y, fir(name), mode='same', method='direct')
            np.testing.assert_allclose(decimate(y, 100, name),z[START:START+1600:16],atol=2e-14)

    def test_edge_jitter_against_shifted_events(self):
        shifts = np.linspace(-.002,.002,32)
        y = run(self.g, 32, amp=.5, edge=shifts, forced=self.words[:32], record=True)
        state = np.zeros(3)
        for i, e in enumerate(shifts):
            a = 2*np.pi/160
            m = maps(self.g, .5+e, a)
            state = m @ np.r_[state, 0. if i==0 else self.words[i-1],
                               self.words[i], .5*np.sin(a*i), .5*np.cos(a*i), 0.]
        np.testing.assert_allclose(state, y.final, rtol=0, atol=1e-11)

    def test_aperture_taylor_against_exponential(self):
        g = self.g
        m = np.zeros((6,6))
        m[:3,:3] = g.A
        m[:3,3] = [-1.,0.,-g.r]
        m[0,4], m[4,5], m[5,4] = 1., 2*np.pi/160, -2*np.pi/160
        for e in [-.005,-.002, .001,.005]:
            x = [.1,.2,.3]
            v = run(g, 1, initial=x, previous=-.6, sample=e, record=True).trace[0,3]
            true = (expm(e*m) @ np.r_[x,-.6,0.,.5])[2]+.6*g.d
            self.assertLess(abs(v-true), 3e-12)

    def test_clamp(self):
        g = self.g
        t = run(g, 1, initial=(.2,.3,1.1), rescue=1., hold=True)
        b = run(replace(g,p=0.,w=0.), 1, initial=(.2,0.,1.1))
        self.assertEqual(t.resets,1)
        np.testing.assert_array_equal(t.final,b.final)

    def test_control(self):
        a = run(self.g, START+32768, DRIVE)
        h = replace(self.g, d=0.)
        b = run(h, START+32768, DRIVE)
        self.assertFalse(a.escaped)
        self.assertGreater(metrics(a.codes[START:])['sndr_db'],80.)
        self.assertTrue(b.escaped)
        self.assertLess(len(b.codes),128)
        self.assertLess(radius(self.g,.5),.5)
        self.assertGreater(radius(h,.5),1.4)

    def test_zero_locations(self):
        ntf, stf = response(self.g, .5, 0.)
        self.assertLess(abs(ntf), 1e-14)
        self.assertLess(abs(stf-1), 1e-14)
        self.assertLess(abs(response(self.g,.5,self.g.w*FS/(2*np.pi))[0]), 1e-14)

    def test_original_frequency_preserved(self):
        for mhz in (4.,16.,20.,620.):
            ref = exact.tone_response(exact.design(), 2*np.pi*mhz/640)
            self.assertLess(abs(ref-response(self.g,.5,mhz*1e6)[1]), 1e-10)

    def test_ct_frequency_formula_near_resonance(self):
        from registration import analytical
        for f in [1e-5,4.,self.g.w*640/(2*np.pi),20.,620.]:
            n,s = analytical([f])
            np.testing.assert_allclose([n[0],s[0]],response(self.g,.5,f*1e6),atol=1e-11,rtol=1e-11)
