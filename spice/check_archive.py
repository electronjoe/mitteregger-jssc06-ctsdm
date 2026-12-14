"""Check every archived row by convolving two pulses at 70 decimal digits.

This file deliberately imports neither the matrix solver nor the deck generator.
Use absolute numerical tolerances in modeled DAC peak units.
"""
import argparse
import csv
from itertools import product
from pathlib import Path

from mpmath import mp

mp.dps = 70
P, Q, R, W2, D, T = map(mp.mpf, (
    '0.6131436144012371', '1.6875583496182172', '2.3212912842376277',
    '0.023131885315053186', '0.9614542784091373', '1562.5'))
W = mp.sqrt(W2)
G2, G3 = D*W*mp.cot(W/2), D*W*mp.csc(W/2)
# Feedforward increment, extra early slope, late slope, late shift (ps), C3 factor.
CASES = {
    'area': (0, 2*D, 2*D, 0, 1),
    'tuned': (D*W2, G2, G3, 0, 1),
    'late': (D*W2, G2, G3, 2, 1),
    'load': (D*W2, G2, G3, 0, mp.mpf('1.01')),
}
COLUMNS = ['edge_ps', 'max_step_ps', 'case', 'sample', 'ngspice', 'matrix_finite_edge',
           'matrix_ideal_edge', 'absolute_solver_difference']


def output(settings, n, width_ps):
    extra, early, late, delay, cap = settings
    k = mp.sqrt(W2/cap)
    d = width_ps/T

    def response(t, copy):
        # Step response at d=0. Otherwise use its integral for box averaging.
        if t <= 0:
            return mp.zero
        s = mp.sin(k*t)/k
        z = (1-mp.cos(k*t))/W2
        if d == 0:
            if copy:
                return late*s/cap
            return -P/W2*(t-s) - (Q+extra)*z - (R+early)*s/cap
        if copy:
            return late*z
        return -P/W2*(t*t/2-cap*z) - (Q+extra)/W2*(t-s) - (R+early)*z

    def onset(t, copy):
        if d == 0:
            return response(t, copy)
        return (response(t+d/2, copy)-response(t-d/2, copy))/d

    def pulse(start, copy):
        return onset(n-start, copy)-onset(n-start-1, copy)

    return pulse(mp.mpf('0.5'), False) + pulse(1+delay/T, True)


def residual(case, n, width_ps):
    direct = output((0, 0, 0, 0, 1), n, width_ps) - (D if n == 1 else 0)
    return output(CASES[case], n, width_ps) - direct


def check(path):
    pending = set(product(map(mp.mpf, ['0.001', '0.0001', '0.00001', '20']),
                          map(mp.mpf, ['0.2', '0.1', '0.05']), CASES, [1, 2, 3]))
    count = len(pending)
    worst = [0, 0, 0]
    with path.open(newline='') as stream:
        rows = csv.reader(stream)
        if next(rows) != COLUMNS:
            raise ValueError('Unexpected CSV schema')
        for width, step, name, index, *values in rows:
            key = (mp.mpf(width), mp.mpf(step), name, int(index))
            if key not in pending:
                raise ValueError(f'Duplicate or unexpected measurement {key}')
            pending.remove(key)
            d, _, case, n = key
            measured, finite, ideal, gap = map(mp.mpf, values)
            if not all(map(mp.isfinite, (measured, finite, ideal, gap))) or gap < 0:
                raise ValueError(f'Invalid numerical value at {key}')
            if abs(abs(measured-finite) - gap) > mp.mpf('2e-15'):
                raise ValueError(f'Inconsistent difference at {key}')
            truth = residual(case, n, d)
            errors = (abs(finite-truth), abs(ideal-residual(case, n, 0)), abs(measured-truth))
            budget = mp.mpf('5e-8' if d < 1 else '5e-7')
            if max(errors[:2]) > mp.mpf('2e-13') or max(errors[2], gap) > budget:
                raise ArithmeticError(f'Outside tolerance at {key} with errors {errors}')
            worst = list(map(max, worst, errors))
    if pending:
        raise ValueError(f'Missing {len(pending)} measurements')
    print(count, 'rows checked. Max errors vs convolution (finite, ideal, ngspice)',
          *(mp.nstr(x, 6) for x in worst))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', nargs='?', type=Path, default=Path(__file__).with_name('results.csv'))
    check(parser.parse_args().csv)
