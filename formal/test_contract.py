from dataclasses import FrozenInstanceError, replace
from fractions import Fraction as Q
import subprocess
import sys
import unittest
from unittest.mock import patch

from extensions import rc
from formal import contract, ctsdm_bound as ct, smt


class Inputs(unittest.TestCase):
    def test_pins_and_units(self):
        spec = contract.smooth(True, ct.DEFAULT, Q(1, 30))
        for k, v in [('sample_radius', '0.001'), ('model', dict(spec['model'], clock_hz=640))]:
            self.assertNotEqual(contract.fingerprint(spec), contract.fingerprint(dict(spec, **{k: v})))
        with patch.object(ct, 'E1', ('0', *ct.E1[1:])), self.assertRaises(ArithmeticError):
            contract.model()
        with self.assertRaises(FrozenInstanceError):
            ct.DEFAULT.peak = Q(2)
        for kwargs in (dict(rate=.1), dict(delta=Q(-1)), dict(cells=0), dict(block=Q(1))):
            with self.assertRaises(ValueError):
                replace(ct.DEFAULT, **kwargs)

    def test_isolated_configuration(self):
        other = replace(ct.DEFAULT, peak=Q(63, 100), rate=Q(1, 50), delta=Q(0), cells=8)
        def collect(p):
            return (ct.check(False, policy=p), smt.check(False, policy=p),
                    rc.bound('direct', Q(1), Q(1), policy=replace(p, delta=Q(0))))
        baseline = collect(ct.DEFAULT)
        changed = collect(other)
        self.assertTrue(all(x != y for x, y in zip(baseline, changed, strict=True)))
        with patch.multiple(ct, U=-1, RATE=-1, DELTA=-1, BLOCK=-1, CELLS=-1):
            self.assertEqual(collect(other), changed)
            self.assertEqual(collect(ct.DEFAULT), baseline)
        with self.assertRaises(ArithmeticError):
            rc.bound('direct', Q(1), Q(1), policy=ct.DEFAULT)

    def test_import_order(self):
        def run(modules):
            code = ('from formal import ' + modules + '\n'
                    'from extensions import rc\n'
                    'from formal.ctsdm_bound import check, upper\n'
                    'print([upper(sum(check(i)[1])) for i in [False, True]])')
            return subprocess.check_output([sys.executable, '-c', code])
        self.assertEqual(run('bounded, smt, invariant'), run('invariant, smt, bounded'))
