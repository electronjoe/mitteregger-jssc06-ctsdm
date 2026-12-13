#!/usr/bin/env python3
"""Check a rational inductive invariant for the two sampled CT loops.

See smt.md for the continuous assumptions and the interval-to-SMT interface.
Run python -m formal.smt [--smt2 FILE] at the repository root.
"""
import argparse
from contextlib import nullcontext
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path

import z3

if __package__:
    from . import ctsdm_bound as ct
else:
    import ctsdm_bound as ct

OFFSET = Q('0.004')       # each of the 15 thresholds, in normalized input units
LIMIT = Q(16, 15)
STATE_CAP = 16            # intermediate lemma on z, checked by Z3


@dataclass(frozen=True)
class Strip:
    """One normal H and enclosures of HA, HB, integrated slew and edge gains."""
    H: tuple
    HA: tuple
    HB: ct.I
    slew: Q
    edge: Q


def midpoint(a):
    return Q(a.lo+a.hi, 2*ct.S)


def strips(pair, *, policy=ct.DEFAULT):
    """Choose rational normals, keeping all rounding errors in the transitions."""
    A, B, C, R, K = ct.kernels(pair, policy=policy)
    ct.require(all(c.lo == c.hi for c in C), 'C must be exact')
    H = tuple(Q(c.lo, ct.S) for c in C)
    rows = []
    for _ in range(policy.block):
        HA = tuple(ct.mm([H], A)[0])
        slew = sum(ct.dot(H, r).mag() for r in R)/len(R)
        rows.append(Strip(H, HA, ct.dot(H, B), slew, ct.dot(H, K).mag()))
        H = tuple(map(midpoint, HA))
    return rows


def radii(rows, offset, *, policy=ct.DEFAULT):
    """Propose |H_i z| <= b_i backwards. No assumption that H_(i+1) = H_i A."""
    tail = (0,)*4
    b = [Q(0)]*(len(rows)+1)
    for i in reversed(range(len(rows))):
        r = rows[i]
        residual = ct.one([a-x for a, x in zip(r.HA, tail, strict=True)])
        b[i] = b[i+1] + STATE_CAP*residual + (
            r.HB.mag()*(Q(1, 15)+offset) + policy.rate*r.slew + 2*policy.delta*r.edge)
        tail = r.H
    return b[:-1]


def inside(x, b):
    return z3.And(-b <= x, x <= b)


def cells(v, thresholds):
    """Outer cells extend to infinity. At a threshold both neighbors are legal."""
    return [z3.And(v >= thresholds[i-1] if i else True,
                   v <= thresholds[i] if i < 15 else True)
            for i in range(16)]


def obligations(rows, b, offset, *, policy=ct.DEFAULT):
    """Yield independent QF_LRA queries. Proof obligations search for violations."""
    z = z3.Reals('z1 z2 z3 z4')
    u, y = z3.Reals('u y')
    v, prev = u + ct.dot(rows[0].H, z), u + z[3]
    strips_ok = [inside(ct.dot(r.H, z), radius)
                 for r, radius in zip(rows, b, strict=True)]
    inv = z3.And(inside(u, policy.peak), inside(prev, 1), *strips_ok)
    reset = z3.And(u == 0, *[x == 0 for x in z])
    yield 'reset', z3.unsat, z3.And(reset, z3.Not(inv))
    state = z3.And(*[inside(x, STATE_CAP) for x in z])
    yield 'bounded state', z3.unsat, z3.And(inv, z3.Not(state))
    unsafe = z3.Or(z3.Abs(v) > policy.peak+b[0], z3.Abs(v)+offset >= LIMIT)
    yield 'overload', z3.unsat, z3.And(inv, unsafe)

    thresholds = [z3.Real(f't{i}') for i in range(1, 16)]
    bands = z3.And(*[inside(t-Q(2*i-16, 15), offset)
                     for i, t in enumerate(thresholds, 1)])
    ordered = z3.And(*[a < c for a, c in zip(thresholds, thresholds[1:])])
    yield 'threshold order', z3.unsat, z3.And(bands, z3.Not(ordered))
    guards = cells(v, thresholds)
    yield 'cell coverage', z3.unsat, z3.And(bands, z3.Not(z3.Or(*guards)))
    flash = z3.Or(*[z3.And(g, y == Q(2*i-15, 15)) for i, g in enumerate(guards)])
    decision = z3.And(inv, bands, flash)
    for i in range(16):
        yield f'cell {i}', z3.sat, z3.And(decision, y == Q(2*i-15, 15))
    error = Q(1, 15)+offset
    good = z3.And(inside(y, 1), inside(y-v, error), inside(y-prev, 2))
    yield 'flash error and jump', z3.unsat, z3.And(decision, z3.Not(good))

    # Use the lemmas above. Forget correlations to check a larger transition set.
    # For each strip only its successor strip is needed, plus the state cap.
    e, jump, slew, edge = z3.Reals('error jump slew edge')
    for i, r in enumerate(rows):
        known = strips_ok[i+1] if i+1 < len(rows) else True
        # Project A and B before allowing independent disturbances. Each uncertain
        # coefficient times a bounded variable differs from its center product by
        # at most the interval half-width times the variable's magnitude bound.
        centers = tuple(map(midpoint, r.HA))
        spread = sum(Q(a.hi-a.lo, 2*ct.S) for a in r.HA)*STATE_CAP
        spread += Q(r.HB.hi-r.HB.lo, 2*ct.S)*error
        rem = z3.Real('remainder')
        value = ct.dot(centers, z) + midpoint(r.HB)*e + rem + slew + edge
        dynamics = z3.And(state, known, inside(e, error), inside(jump, 2),
                          inside(rem, spread), inside(slew, policy.rate*r.slew),
                          inside(edge, policy.delta*r.edge*z3.Abs(jump)))
        yield f'induction {i}', z3.unsat, z3.And(dynamics, z3.Not(inside(value, b[i])))


def check(pair, offset=OFFSET, emit=None, *, policy=ct.DEFAULT):
    ct.require(isinstance(offset, (int, Q)) and offset >= 0, 'exact nonnegative offset')
    rows = strips(pair, policy=policy)
    b = radii(rows, offset, policy=policy)
    for label, expected, query in obligations(rows, b, offset, policy=policy):
        solver = z3.SolverFor('QF_LRA')
        solver.add(query)
        if emit is not None:
            print(f'; pair={pair}, offset={offset}, {label}: expect {expected}',
                  '(set-logic QF_LRA)', solver.sexpr(), '(check-sat)', '(reset)',
                  sep='\n', file=emit)
        result = solver.check()
        if result != expected:
            detail = solver.model() if result == z3.sat else solver.reason_unknown()
            raise ArithmeticError(f'{label}: expected {expected}, got {result} {detail}')
    return policy.peak+b[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smt2', type=Path, help='also export all queries for z3 FILE')
    args = parser.parse_args()
    with (args.smt2.open('w') if args.smt2 else nullcontext()) as output:
        for pair, name in [(False, 'Direct'), (True, 'Retuned pair')]:
            for offset in (Q(0), OFFSET):
                bound = check(pair, offset, output)
                print(f'{name}, offset <= {offset}: |v| <= {ct.upper(bound)}, '
                      f'|v| + offset <= {ct.upper(bound+offset)} < 16/15')


if __name__ == '__main__':
    main()
