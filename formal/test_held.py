"""Held-input checks from the certificate inputs alone, including failed mutations."""
from copy import deepcopy
from fractions import Fraction as Q
import json
from math import floor
import unittest

from formal import held
from formal.held import DIRECT, PAIR


class Held(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = json.loads(held.PAIR_FILE.read_text(encoding='utf-8'))
        cls.system, cls.half = held.sampled(PAIR), held.halves(True)
        cls.records = held.record()

    def test_brackets(self):
        for case, gap, flash, peak, nodes, depth in (
                (DIRECT, '0.000005', '1.0666645926', '1.0666677139', 12, 12),
                (PAIR, '0.000001', '1.0666628482', '1.0666675797', 9, 8)):
            row = self.records[case.name]
            self.assertEqual(row['gap_upper'], gap)
            self.assertEqual(Q(row['witness_peak'])-Q(row['safe_peak']), Q(gap))
            self.assertEqual(row['v_upper'], flash)
            self.assertLess(Q(flash), Q(16, 15))
            self.assertEqual((row['v_lower'], row['CT_v_lower']), (peak, peak))
            self.assertGreater(Q(peak), Q(16, 15))
            self.assertEqual(row['first_overload_index'], case.holds)
            self.assertEqual((row['split_count'], row['max_suffix_length']), (nodes, depth))
            self.assertLess(Q(row['CT_map_discrepancy_upper']), Q('1e-15'))

    def test_branch_coverage_and_changed_multiplier(self):
        nodes = self.pair['nodes']
        self.assertEqual(nodes[-1]['prefix'], [1, -11, -11, -1])
        with self.assertRaisesRegex(ArithmeticError, 'incomplete suffix'):
            held.check_tree(self.system, PAIR.safe, nodes[:-1])
        with self.assertRaisesRegex(ArithmeticError, 'duplicate'):
            held.check_tree(self.system, PAIR.safe, nodes[:1]*2)
        broken = deepcopy(nodes)
        broken[0]['low'][0] = 0
        with self.assertRaisesRegex(ArithmeticError, 'flash bound'):
            held.check_tree(self.system, PAIR.safe, broken)
        with self.assertRaisesRegex(ArithmeticError, 'flash bound'):
            held.check_tree(self.system, PAIR.unsafe, nodes)

    def test_words_peak_and_overload(self):
        inputs, words = self.pair['inputs'], self.pair['words']
        for k in (0, 12):
            changed = words.copy()
            changed[k] -= 2
            with self.assertRaisesRegex(ArithmeticError, 'sampled code cell'):
                held.replay(self.system, self.half, PAIR.unsafe, inputs, changed)
        with self.assertRaisesRegex(ArithmeticError, 'witness peak'):
            held.replay(self.system, self.half, PAIR.unsafe-Q('1e-10'), inputs, words)
        # Lower the last hold. Let the checker use the new peak so that
        # the strict crossing itself must fail.
        shortened = inputs[:-1]+[inputs[-1]-20000]
        new_peak = Q(max(map(abs, shortened)), 10**10)
        with self.assertRaisesRegex(ArithmeticError, 'no strict overload'):
            held.replay(self.system, self.half, new_peak, shortened, words)

    def test_map_mismatch(self):
        A, b, d, C = self.system
        direct = held.sampled(DIRECT)
        F, s, g, t, sense = self.half
        states, _ = held.inv.envelope(self.system, PAIR.safe)
        with self.assertRaisesRegex(ArithmeticError, 'CT sense'):
            held.transfer((A, b, d, direct[-1]), PAIR.safe, states, self.half)
        with self.assertRaisesRegex(ArithmeticError, 'CT map'):
            held.transfer((A, direct[1], d, C), PAIR.safe, states, self.half)
        # Removing the paired pulse by making both DAC forcings equal fails.
        with self.assertRaisesRegex(ArithmeticError, 'CT map'):
            held.transfer(self.system, PAIR.safe, states, (F, s, g, g, sense))
        change = (A, [b[0], b[1], b[2]+Q('1e-16'), b[3]], d, C)
        self.assertNotEqual(held.contract(PAIR, change)['model_sha256'],
                            self.records[PAIR.name]['model_sha256'])

    def test_pair_by_impulse_columns(self):
        # Expand each adjusted objective in the original generator columns
        # instead of updating the support direction as in invariant.bound.
        import sympy as sp

        A, b, d, C = map(sp.Matrix, self.system)
        G = b.row_join(d).row_join(sp.eye(4))
        impulses = [C.T*A**i*G for i in range(24+8)]

        def objective(groups, integers, idle):
            mu = [sp.Rational(k, 10**8) for k in integers]
            total = sum(max(m*c/15 for c in group)
                        for m, group in zip(mu, groups, strict=True))
            for i in range(len(mu)+(0 if idle else 24)):
                row = impulses[i].copy()
                for j, m in enumerate(mu[:i]):
                    row -= m*impulses[i-j-1]
                if i < len(mu):
                    row[1] -= mu[i]
                noise = Q('1e-10') if i < len(mu) else Q('1e-8')
                total += PAIR.safe*abs(row[0]) + abs(row[1])/15 + noise*sum(map(abs, row[2:]))
            self.assertLess(Q(total), Q(16, 15))
            return Q(total)

        bounds = []
        for node in self.pair['nodes']:
            prefix = [(j,) for j in node['prefix']]
            low = range(-15, node['through']+1, 2)
            high = range(node['start'], 16, 2)
            bounds.append(objective(prefix, node['low'][:-1], True))
            bounds.append(objective(prefix+[low], node['low'], False))
            bounds.append(objective(prefix+[high], node['high'], False))
        self.assertEqual(max(bounds), held.check_tree(self.system, PAIR.safe, self.pair['nodes'])[2])

    def test_resynthesized_map(self):
        # Independent numerical diagnostic only. Recompute the plant and use
        # engine's augmented exponential and explicit old/new DAC columns.
        import numpy as np
        from engine import candidate, maps

        for case in (DIRECT, PAIR):
            row = self.records[case.name]
            plant = candidate()
            if case.pair:
                plant = plant.physical()
            matrix = maps(plant, .5, 0)
            state, prev = np.zeros(3), 0.
            for raw, j in zip(row['input_times_10_pow_10'], row['code_times_15'], strict=True):
                v = state[2]-plant.d*prev
                self.assertLess(abs(v), 16/15)
                self.assertEqual(2*floor(7.5*v)+1, j)
                state = matrix @ np.r_[state, prev, j/15, 0., 0., raw/10**10]
                prev = j/15
            v = state[2]-plant.d*prev
            self.assertGreater(v, 16/15)
            self.assertAlmostEqual(v, float(row['CT_v_lower']), delta=2e-10)
            self.assertLess(v-2e-6*matrix[2, 7], 16/15)
