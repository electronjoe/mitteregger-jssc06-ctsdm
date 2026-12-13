"""Check arbitrary held inputs from idle for E1 and its tracking DAC pair.

Verification uses only rational and outward-rounded interval arithmetic.
The optional --search command runs the untrusted optimizers in held_search.py.
"""
import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
import hashlib
import json
from math import ceil, floor
from pathlib import Path

from . import ctsdm_bound as ct, invariant as inv
from .invariant import decimal, dot, require


@dataclass(frozen=True)
class Case:
    name: str
    pair: bool
    safe: Q
    unsafe: Q
    holds: int


DIRECT = Case('direct', False, inv.HELD_PEAK, Q('0.254485'), 19)
PAIR = Case('tracking_pair', True, Q('0.251520'), Q('0.251521'), 22)
PAIR_FILE = Path(__file__).with_name('held_pair.json')


def sampled(case):
    """A, input column, error column, sense row. Round the pair only once."""
    if not case.pair:
        return inv.model()

    # Full-clock propagation with the old code, plus the main edge correction.
    M, h, k, sense, _ = ct.model(True)
    flow = ct.propagator(M)
    F, L = flow(ct.I(1)), flow(ct.I(1), integrated=True)
    old = ct.mv(L, h)
    current = ct.mv(flow(ct.I('0.5'), integrated=True), k)
    B = [r[0] for r in L] + [ct.I(0)]
    D = current + [ct.I(1)]
    A = [row + [g-t] for row, g, t in zip(F, old, current, strict=True)]
    A = [[x + d*c for x, c in zip(row, sense, strict=True)]
         for d, row in zip(current, A, strict=True)] + [sense]

    def rounded(row):
        scale = 10**16
        out = []
        for x in row:
            a, b = (round(Q(k*scale, ct.S)) for k in (x.lo, x.hi))
            require(a == b, 'ambiguous rounding of pair sample map')
            out.append(Q(a, scale))
        return out

    C = rounded(sense)
    require(C == [0, 0, 1, 0], 'tracking pair sense')
    return list(map(rounded, A)), rounded(B), rounded(D), C


def direct_certificate():
    """Express the original one-pivot chain in the branching tree format."""
    nodes, prefix = [], []
    for i, (p, (low, high)) in enumerate(zip(inv.PIVOTS, inv.DUALS, strict=True)):
        last = i+1 == len(inv.PIVOTS)
        nodes.append(dict(prefix=prefix, through=p if last else p-2, start=p+2,
                          low=list(low), high=list(high)))
        prefix = prefix + [p]
    return dict(nodes=nodes, inputs=list(inv.WITNESS), words=list(inv.witness()[0]))


def integers(seq):
    require(all(type(x) is int for x in seq), 'integer certificate data required')


def check_tree(system, amplitude, nodes):
    """Check every lower/upper group, middle child and possible stop at idle."""
    require(isinstance(amplitude, Q) and amplitude >= 0, 'rational amplitude')
    states, tail = inv.envelope(system, amplitude)
    pending, bounds = {()}, []
    for node in nodes:
        prefix = tuple(node['prefix'])
        lo, hi = node['through'], node['start']
        low, high = node['low'], node['high']
        integers((*prefix, lo, hi, *low, *high))
        require(prefix in pending, 'duplicate, unreachable or out-of-order node')
        pending.remove(prefix)
        require(lo in inv.WORDS and hi in inv.WORDS and lo < hi, 'invalid split')
        require(len(low) == len(high) == len(prefix)+1, 'dual length')
        pending.update(prefix+(k,) for k in inv.WORDS if lo < k < hi)
        codes = [(k,) for k in prefix]
        # If the next older word does not exist, the suffix starts at idle.
        bounds.append(inv.bound(system, amplitude, codes, low[:-1], startup=True))
        for group, weights in [(tuple(k for k in inv.WORDS if k <= lo), low),
                               (tuple(k for k in inv.WORDS if k >= hi), high)]:
            bounds.append(inv.bound(system, amplitude, codes+[group], weights))
        require(max(bounds[-3:]) < inv.LIMIT, f'flash bound failed after {prefix}')
    require(not pending, 'incomplete suffix tree')
    return states, tail, max(bounds)


def halves(pair):
    M, h, k, sense, _ = ct.model(pair)
    flow = ct.propagator(M)
    F, L = flow(ct.I('0.5')), flow(ct.I('0.5'), integrated=True)
    return F, [row[0] for row in L], ct.mv(L, h), ct.mv(L, k), sense


def transfer(system, amplitude, states, half):
    """Compare two half holds to the sampled relation throughout its envelope."""
    A, b, d, C = system
    F, s, g, t, sense = half
    require(all((x-y).mag() == 0 for x, y in zip(sense, C, strict=True)), 'CT sense')
    require(A[-1] == C and b[-1] == 0 and d[-1] == 1, 'word memory')
    residual = Q(0)
    for i, row in enumerate(ct.mm(F, F)):
        # First hold g*previous. Second hold (g-t)*previous + t*current.
        open_row = row + [ct.dot(F[i], g) + g[i] - t[i]]
        delta = [(r + t[i]*c - a).mag()
                 for r, c, a in zip(open_row, C, A[i], strict=True)]
        db = (ct.dot(F[i], s) + s[i] - b[i]).mag()
        dd = (t[i] - d[i]).mag()
        residual = max(residual, dot(delta, states) + db*amplitude + dd*inv.HALF_STEP)
    require(residual <= inv.DISTURBANCE, 'CT map outside invariant allowance')
    return residual


def replay(system, half, peak, inputs, words):
    """Require the stated words and a strict first crossing in *both* models."""
    integers((*inputs, *words))
    require(inputs and len(inputs) == len(words), 'incomplete witness')
    require(max(map(abs, inputs)) == peak*10**10, 'witness peak')
    A, b, d, C = system
    F, s, g, t, sense = half
    x, analog, prev = [Q(0)]*4, [ct.I(0)]*3, Q(0)
    for raw, j in zip(inputs, words, strict=True):
        u, y = Q(raw, 10**10), Q(j, 15)
        v = dot(C, x)
        require(j in inv.WORDS and j-1 <= 15*v < j+1, 'sampled code cell')
        interval = ct.dot(sense, analog+[prev])
        require((j-1)*ct.S <= 15*interval.lo and 15*interval.hi < (j+1)*ct.S,
                'CT code cell')
        x = [dot(row, x) + bi*u + di*(y-v)
             for row, bi, di in zip(A, b, d, strict=True)]
        for main in (prev, y):
            analog = [ct.dot(row, analog) + si*u + gi*prev + ti*(main-prev)
                      for row, si, gi, ti in zip(F, s, g, t, strict=True)]
        prev = y
    sampled_peak = dot(C, x)
    ct_lower = Q(ct.dot(sense, analog+[prev]).lo, ct.S)
    require(min(sampled_peak, ct_lower) > inv.LIMIT, 'no strict overload')
    return sampled_peak, ct_lower


def fingerprint(data):
    encoded = json.dumps(data, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(encoded).hexdigest()


def contract(case, system):
    """Fingerprint the exact map, held-input assumptions and enclosed CT plant."""
    A, b, d, C = system
    M, h, k, sense, _ = ct.model(case.pair)
    assumptions = dict(
        design=case.name, rc_scale='1', clock_hz=640_000_000,
        sample='n', main_edge='n+1/2', delayed_edge='n+1' if case.pair else None,
        reset='three zero states and idle previous word at decision 0',
        input='arbitrary real, held on [n,n+1), units of DAC endpoint',
        safe_peak=str(case.safe), witness_peak=str(case.unsafe), holds=case.holds,
        safety='all decisions, either tie', witness='upper ties, first positive crossing',
        overload='abs(v) > 16/15', code_numerators=list(inv.WORDS), denominator=15,
        threshold_shift='0', timing_error='0', noise='0', depth=inv.DEPTH,
        padding=str(inv.PAD), map_allowance=str(inv.DISTURBANCE),
        interval_scale=ct.S, taylor_degree=ct.N)
    exact_map = dict(A=[list(map(str, r)) for r in A], b=list(map(str, b)),
                     d=list(map(str, d)), C=list(map(str, C)))
    intervals = [[[z.lo, z.hi] for z in r] for r in [*M, h, k, sense]]
    return dict(assumptions=assumptions, sampled_map=exact_map,
                model_sha256=fingerprint([assumptions, exact_map, intervals]))


def verify(case, certificate):
    require(inv.WORDS == tuple(range(-15, 16, 2))
            and (inv.HALF_STEP, inv.LIMIT) == (Q(1, 15), Q(16, 15)), 'flash contract')
    require(isinstance(case.safe, Q) and isinstance(case.unsafe, Q)
            and 0 < case.safe < case.unsafe and len(certificate['inputs']) == case.holds,
            'invalid bracket or horizon')
    system = sampled(case)
    states, tail, flash = check_tree(system, case.safe, certificate['nodes'])
    half = halves(case.pair)
    residual = transfer(system, case.safe, states, half)
    inputs, words = certificate['inputs'], certificate['words']
    v, ct_lower = replay(system, half, case.unsafe, inputs, words)
    return dict(
        **contract(case, system), certificate_sha256=fingerprint(certificate),
        safe_peak=decimal(case.safe, floor, 6),
        witness_peak=decimal(case.unsafe, ceil, 6),
        gap_upper=decimal(case.unsafe-case.safe, ceil, 6),
        split_count=len(certificate['nodes']),
        max_suffix_length=1+max(len(n['prefix']) for n in certificate['nodes']),
        state_upper_at_samples=[decimal(x, ceil) for x in states[:3]],
        terminal_block_upper=decimal(tail, ceil, 14), v_upper=decimal(flash, ceil),
        CT_map_discrepancy_upper=decimal(residual, ceil, 18),
        first_overload_index=len(words), input_times_10_pow_10=inputs,
        code_times_15=words, v_lower=decimal(v, floor), CT_v_lower=decimal(ct_lower, floor))


def record():
    return {DIRECT.name: verify(DIRECT, direct_certificate()),
            PAIR.name: verify(PAIR, json.loads(PAIR_FILE.read_text(encoding='utf-8')))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--check', action='store_true', help='compare to results/held.json')
    modes.add_argument('--search', action='store_true', help='generate and verify fresh proposals')
    parser.add_argument('--output', type=Path, help='save --search proposals here')
    args = parser.parse_args()
    if args.search:
        from .held_search import search
        fresh = {}
        for case in (DIRECT, PAIR):
            candidate = search(case, sampled(case))
            data = verify(case, candidate)
            print(case.name, data['safe_peak'], data['witness_peak'], data['v_upper'],
                  data['CT_v_lower'])
            fresh[case.name] = candidate
        if args.output:
            args.output.write_text(json.dumps(fresh, indent=2)+'\n', encoding='utf-8')
        print('Direct certificate matches archive', fresh[DIRECT.name] == direct_certificate())
        if PAIR_FILE.exists():
            saved = json.loads(PAIR_FILE.read_text(encoding='utf-8'))
            print('Pair certificate matches archive', fresh[PAIR.name] == saved)
        return
    if args.output:
        parser.error('--output requires --search')
    target = Path('results/held.json')
    encoded = json.dumps(record(), indent=2)+'\n'
    if args.check:
        require(target.read_text(encoding='utf-8') == encoded, 'held-input record differs')
        print('Checked', target)
    else:
        target.parent.mkdir(exist_ok=True)
        target.write_text(encoded, encoding='utf-8')
        print('Wrote', target)


if __name__ == '__main__':
    main()
