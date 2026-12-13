"""Untrusted LP and MILP certificate generators. See held.md for the reductions."""
from fractions import Fraction as Q
import warnings

import numpy as np
import sympy as sp
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

from . import invariant as inv


def output_rows(system, steps, depth):
    """Express v[steps] and y[0:steps] in generators (u,e,xi_1,...,xi_4)."""
    A, b, d, C = (np.asarray(x, dtype=float) for x in system)
    G = np.column_stack((b, d, np.eye(4)))
    state = np.zeros((4, (steps+depth)*6))
    rows = []
    for i in range(steps+depth):
        if i >= depth:
            y = C @ state
            y[i*6+1] += 1
            rows.append(y)
        state = A @ state
        state[:, i*6:i*6+6] += G
    return C @ state, np.array(rows[::-1])


def split(system, amplitude, prefix):
    """Find the largest certifiable lower group, then the largest disjoint upper group."""
    steps = len(prefix)+1
    c, Y = output_rows(system, steps, inv.DEPTH)
    generators = [float(amplitude), float(inv.HALF_STEP)]
    box = (generators+[float(inv.PAD)]*4)*inv.DEPTH
    box += (generators+[float(inv.DISTURBANCE)]*4)*steps
    radii = np.array(box)

    def group(cuts, words):
        for cut in cuts:
            codes = words(cut)
            lo = np.array([*prefix, min(codes)])/15
            hi = np.array([*prefix, max(codes)])/15
            # The code multipliers are differences of the two inequality prices.
            result = linprog(-c, np.vstack((Y, -Y)), np.r_[hi, -lo],
                             bounds=np.column_stack((-radii, radii)),
                             options=dict(threads=1, dual_feasibility_tolerance=1e-9,
                                          primal_feasibility_tolerance=1e-9))
            if not result.success:
                raise ArithmeticError(f'LP search failed at {prefix}: {result.message}')
            if -result.fun < float(inv.LIMIT)-1e-7:
                prices = result.ineqlin.marginals
                weights = prices[steps:]-prices[:steps]
                return cut, np.rint(weights*10**8).astype(int).tolist()
        raise ArithmeticError(f'no split found after {prefix}')

    W = inv.WORDS
    left, low = group(range(len(W)-1, 0, -1), lambda i: W[:i])
    right, high = group(range(left, len(W)), lambda i: W[i:])
    node = dict(prefix=prefix, through=W[left-1], start=W[right], low=low, high=high)
    return node, W[left:right]


def tree(system, amplitude, prefix=()):
    if len(prefix) >= 20:
        raise ArithmeticError('suffix search depth exhausted')
    node, children = split(system, amplitude, list(prefix))
    yield node
    for k in children:
        yield from tree(system, amplitude, prefix+(k,))


def rounded_vertex(system, values, words, errors, margin):
    """Re-solve the proposed active constraints over Q before rounding to 1e-10."""
    A, b, d, C = map(sp.Matrix, system)
    inputs = sp.symbols(f'u0:{len(words)}')
    radius = sp.Symbol('r')
    eq = []
    peak = max(abs(values))
    x = sp.zeros(4, 1)
    for i, (value, j) in enumerate(zip(values, words, strict=True)):
        # A feasibility tolerance identifies likely active constraints only.
        if abs(abs(value)-peak) < 1e-7:
            eq.append(inputs[i] - (radius if value > 0 else -radius))
        if i and abs(abs(errors[i])-float(1-margin)) < 1e-7:
            edge = (1-margin) if errors[i] > 0 else -(1-margin)
            eq.append(x.dot(C)-j-edge)
        x = (A-d*C.T)*x + b*inputs[i] + d*j
    eq.append(x.dot(C)-16-margin)
    points = list(sp.linsolve(eq, (*inputs, radius)))
    if len(points) != 1 or any(x.free_symbols for x in points[0]):
        raise ArithmeticError('could not identify MILP vertex')
    return [round(Q(x)*10**10/15) for x in points[0][:-1]]


def witness(system, peak, steps):
    """Minimize the input peak with a strict cell and overload margin from idle."""
    A, b, d, C = (np.asarray(x, dtype=float) for x in system)
    # Undo y=Cx+e. Compute open-loop coefficients for 15*v from 15*u and 15*y.
    open_map = A-np.outer(d, C)
    state = np.zeros((4, 2*steps))
    rows = []
    for i in range(steps):
        row = C @ state
        row[steps+i] -= 1  # 15*(v_i-y_i) must lie inside the stated cell
        rows.append(row)
        state = open_map @ state
        state[:, i], state[:, steps+i] = b, d
    rows.append(C @ state)  # 15*v[steps], after all holds
    rows = np.array(rows)
    U, V = rows[:, :steps], rows[:, steps:]

    # Variables (15*u, index in [0,15], 15*peak), with 15*y = 2*index-15.
    shifted = V @ np.full(steps, 15.)
    D = np.column_stack((U, 2*V, np.zeros(steps+1)))
    exact_margin = Q(15, 1_200_000)
    margin = float(exact_margin)
    lo = shifted + np.r_[-1, np.full(steps-1, -1+margin), 16+margin]
    hi = shifted + np.r_[1, np.full(steps-1, 1-margin), np.inf]
    I = np.eye(steps)
    cap = np.column_stack((np.vstack((I, -I)), np.zeros((2*steps, steps)), -np.ones(2*steps)))
    bound = float(peak*15)
    lower = np.r_[np.full(steps, -bound), np.zeros(steps), 0]
    upper = np.r_[np.full(steps, bound), np.full(steps, 15), bound]
    lower[steps] = upper[steps] = 8  # zero at reset selects the upper word
    result = milp(np.r_[np.zeros(2*steps), 1],
                  integrality=np.r_[np.zeros(steps), np.ones(steps), 0],
                  bounds=Bounds(lower, upper),
                  constraints=[LinearConstraint(D, lo, hi), LinearConstraint(cap, -np.inf, 0)],
                  options=dict(threads=1, mip_rel_gap=1e-9, mip_feasibility_tolerance=1e-9,
                               time_limit=30))
    if not result.success:
        raise ArithmeticError(f'MILP search failed: {result.message}')
    words = np.rint(2*result.x[steps:-1]-15).astype(int).tolist()
    values = result.x[:steps]
    inputs = rounded_vertex(system, values, words, U @ values + V @ words, exact_margin)
    inputs[-1] = int(peak*10**10)  # final positive hold can only raise the last sample
    return inputs, words


def search(case, system):
    with warnings.catch_warnings():
        # SciPy forwards these HiGHS options and warns that they are not SciPy options.
        warnings.filterwarnings('ignore', message='Unrecognized options .*passed to HiGHS.*')
        nodes = list(tree(system, case.safe))
        inputs, words = witness(system, case.unsafe, case.holds)
    return dict(nodes=nodes, inputs=inputs, words=words)
