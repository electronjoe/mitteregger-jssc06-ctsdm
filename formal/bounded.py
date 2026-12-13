"""Classify every constant input to the E1 loop from idle. See bounded.md."""
import argparse
import json
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path

if __package__:
    from . import ctsdm_bound as ct
else:
    import ctsdm_bound as ct

SOURCE = Path(__file__).with_name('sampled.json')
LINEAR = json.loads(SOURCE.read_text(encoding='utf-8'), parse_float=Q, parse_int=Q)
A = LINEAR['A']
INPUT, Y = zip(*LINEAR['B'], strict=True)
C, = LINEAR['C']
RAW = (0, 0, 1, 0)


def enclosed_map():
    """Enclose both the decimal sample map and exact nominal CT flow."""
    a, y, c, _, _ = ct.kernels(False, cells=1)
    M = ct.model(False)[0]
    integral = ct.propagator(M)(ct.I(1), integrated=True)
    u = [r[0] for r in integral] + [ct.I(0)]
    ct.require(all(z.lo == z.hi == q*ct.S for z, q in zip(c, C, strict=True)),
               'The sense row must match exactly')

    def hull(row, reference):
        return [ct.I.raw(min(z.lo, ct.I(q).lo), max(z.hi, ct.I(q).hi))
                for z, q in zip(row, reference, strict=True)]

    return [hull(r, s) for r, s in zip(a, A, strict=True)], hull(u, INPUT), hull(y, Y)


@dataclass(frozen=True)
class Span:
    """DC interval with closed left endpoint. A closed singleton is valid."""
    lo: Q
    hi: Q
    closed: bool  # right endpoint only

    def intersect(self, other):
        lo, hi = max(self.lo, other.lo), min(self.hi, other.hi)
        closed = (hi < self.hi or self.closed) and (hi < other.hi or other.closed)
        if lo < hi or (lo == hi and closed):
            return Span(lo, hi, closed)
        return None


def forms(model, removed, last):
    """15*v_n = slope*u + dot(weights, 15*y[0:n]). Use exact or interval data."""
    a, u, y = model
    # Undo y = Cx + e *before* changing the sense row.
    f = [[v - b*c for v, c in zip(row, C, strict=True)]
         for row, b in zip(a, y, strict=True)]
    row = RAW if removed else C
    slope, weights = 0, []
    for _ in range(last):
        slope += 15*ct.dot(row, u)
        weights = [ct.dot(row, y), *weights]
        yield slope, weights
        row = ct.mm([row], f)[0]


def partition(model, *, removed, last):
    """Split all real DC inputs and certify every comparison for both models."""
    exact = forms((A, INPUT, Y), removed, last)
    enclosed = forms(model, removed, last)
    cuts, levels = {}, []
    active = [(None, (1,))]  # all real u, v_0 = 0, upper tie gives y_0 = 1/15
    for (slope, w), (rate, h) in zip(exact, enclosed, strict=True):
        ct.require(slope > 0 and rate.lo > 0, 'Need increasing flash drive')
        children = []
        for prior, history in active:
            bias, offset = ct.dot(w, history), ct.dot(h, history)
            endpoints = []
            for t in range(-16, 17, 2):
                x = (t-bias)/slope
                ct.require(x not in cuts, 'Distinct cuts must be strictly ordered')
                cuts[x] = (t-offset)/rate
                endpoints.append(x)
            for k, lo, hi in zip(range(-15, 16, 2), endpoints[:-1], endpoints[1:], strict=True):
                cell = Span(lo, hi, k == 15)
                part = cell if prior is None else prior.intersect(cell)
                if part is not None:
                    children.append((part, history + (k,)))
        active = children
        levels.append(active)

    # All comparisons in the tree involve only these cuts. Disjoint ordered
    # enclosures imply the same surviving paths and endpoint flags in CT.
    previous = None
    for x in sorted(cuts):
        box = cuts[x]
        ct.require(box.lo <= x*ct.S <= box.hi, 'Lost reference cut')
        ct.require(previous is None or previous < box.lo, 'Unresolved ordering')
        previous = box.hi
    return levels, cuts


def union(paths):
    """Merge adjacent intervals from the ordered, disjoint partition."""
    result = []
    for cell, _ in paths:
        if result and cell.lo < result[-1].hi:
            raise ArithmeticError('Overlapping or unsorted path intervals')
        if result and cell.lo == result[-1].hi:
            prior = result.pop()
            ct.require(not prior.closed, 'A threshold was assigned twice')
            cell = Span(prior.lo, cell.hi, cell.closed)
        result.append(cell)
    return result


def tail_bounds(model, sense=None):
    """Upper bounds on ||A^16||_inf, step gain from n=4, error impulse l1 gain."""
    a, u, y = model
    power, step = ct.eye(4), ct.I(0)
    row_sum = error = largest = Q(0)
    for n in range(1, 17):
        row = ct.mm([C if sense is None else sense], power)[0]
        row_sum += ct.one(row)
        step += ct.dot(row, u)
        if n >= 4:
            largest = max(largest, step.mag())
        error += ct.dot(row, y).mag()
        power = ct.mm(power, a)
    rho = ct.norm(power)
    ct.require(rho < 1, 'No geometric tail certificate')
    tail = row_sum*rho/(1-rho)
    return rho, largest + tail*ct.inf(u), error + tail*ct.inf(y)


def replay(u, *, removed, last):
    """Point evaluation using A, independent of the path convolution."""
    x = [Q(0)]*4
    for _ in range(last+1):
        nominal = ct.dot(C, x)
        v = x[2] if removed else nominal
        k = max(-15, min(15, 2*((15*v)//2)+1))
        yield v, k
        x = [ct.dot(row, x) + b*u + y*(Q(k, 15)-nominal)
             for row, b, y in zip(A, INPUT, Y, strict=True)]


def display(x):
    """Twelve decimal places using integer arithmetic."""
    n = round(10**12*x)
    whole, fraction = divmod(abs(n), 10**12)
    return f"{'-' if n < 0 else ''}{whole}.{fraction:012d}"


def check():
    model = enclosed_map()
    direct, cuts = partition(model, removed=False, last=3)
    safe = union(direct[-1])
    endpoints = [x for s in safe for x in (s.lo, s.hi)]
    ct.require(endpoints and max(cuts[x].mag() for x in endpoints) < Q(3, 5),
               'DC range for the tail proof failed')
    for x in endpoints:
        ct.require((cuts[x]-Q(display(x))).mag() < Q('1e-12'),
                   'Endpoint display accuracy')
    rho, step, error = tail_bounds(model)
    ct.require(rho < Q('0.00008') and step < Q('1.07') and error < Q('4.5')
               and Q(3, 5)*step + error/15 < Q(16, 15), 'Compensated tail')

    removed, cuts = partition(model, removed=True, last=12)
    witness = Q('0.0985')
    trace = list(replay(witness, removed=True, last=12))
    hits = [n for n, (v, _) in enumerate(trace) if abs(v) > Q(16, 15)]
    ct.require(not removed[-1] and hits == [12], 'Sharp deadline for the first overload')
    history = tuple(k for _, k in trace[:-1])
    ct.require(any(h == history and cuts[s.lo].hi < witness*ct.S < cuts[s.hi].lo
                   for s, h in removed[-2]), 'Witness must follow the same path through n=11')
    rate, weights = list(forms(model, removed=True, last=12))[-1]
    v12 = (rate*witness + ct.dot(weights, history))/15
    ct.require(v12.lo > Q(16, 15)*ct.S and (v12-Q(display(trace[-1][0]))).mag() < Q('1e-12'),
               'Overload sign and display accuracy')
    return safe, (rho, step, error), list(map(len, direct)), list(map(len, removed)), trace


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exact', action='store_true', help='print rational DC endpoints')
    args = parser.parse_args()
    safe, bounds, direct, removed, trace = check()
    print('Direct path, safe histories at indices 1..3:', direct)
    detail = 'exact sampled map' if args.exact else 'within 1e-12 for both models'
    print(f'Safe DC intervals for all time ({detail})')
    for s in safe:
        lo, hi = (s.lo, s.hi) if args.exact else (display(s.lo), display(s.hi))
        print(f"  [{lo}, {hi}{']' if s.closed else ')'}")
    print('For n >= 4, |v_n| < 0.6 * 1.07 + 4.5 / 15 = 0.942 on these intervals.')
    print('Direct path removed, safe histories at indices 1..12:', removed)
    print('All DC inputs overload by n=12. At u=0.0985 the first overload is n=12.')
    print('  15*y[0..12] =', [k for _, k in trace])
    print(f'  v[12] = {display(trace[-1][0])} (within 1e-12 for both models)')
