"""All-time RC and timing bounds. Run python -m formal.joint from the root.

Each k cell encloses its own transition, continuous kernels and geometric
tail. See joint.md for the boundary indexing and first-exit argument.
"""
import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
import json
from math import ceil, floor
from pathlib import Path

from formal import ctsdm_bound as ct
from formal.ctsdm_bound import I, require


@dataclass(frozen=True)
class Grid:
    parts: int
    lo: Q = Q(50, 51)
    hi: Q = Q(50, 49)
    lags: int = 24
    edge_ps: Q = Q(2)
    clock_ps: Q = Q('1562.5')

    def __post_init__(self):
        require(all(type(x) in (int, Q) for x in
                    (self.lo, self.hi, self.edge_ps, self.clock_ps)), 'exact data required')
        require(type(self.parts) is int and self.parts > 0 and
                type(self.lags) is int and self.lags > 0, 'invalid grid')
        require(0 < self.lo <= self.hi and self.clock_ps == Q('1562.5')
                and 0 <= self.delta < Q(1, 4), 'invalid RC or event ordering')

    @property
    def delta(self):
        return Q(self.edge_ps, self.clock_ps)

    def bounds(self, i):
        require(type(i) is int and 0 <= i < self.parts, 'invalid RC cell')
        width = Q(self.hi-self.lo, self.parts)
        return self.lo + width*i, self.lo + width*(i+1)


@dataclass(frozen=True)
class Case:
    mode: str  # exact, main, independent, common
    eta: Q = Q(0)
    peak: Q = Q('.64')
    slew: Q = Q('.026')
    aperture: bool = False
    rails: bool = False  # use |jump| <= 2 without proving a tighter limit

    def __post_init__(self):
        require(self.mode in ('exact', 'main', 'independent', 'common'), 'unknown edge policy')
        require(all(type(x) in (int, Q) for x in (self.eta, self.peak, self.slew)),
                'exact budget required')
        require(0 <= self.eta < Q(1, 15) and min(self.peak, self.slew) >= 0, 'invalid budget')
        require(type(self.rails) is bool and type(self.aperture) is bool, 'invalid policy')


def plant(design, k):
    """Common static reciprocal RC k, with compensation set once at k=1."""
    require(design in ('direct', 'coupled', 'held') and k.lo > 0, 'invalid plant')
    M, h, a, C, s = ct.model(design != 'direct')
    M[1][0] *= k*k*k
    M[1][2] *= k*k
    M[2][0] *= k*k
    s[0] /= k
    s[1] *= k
    # a and b multiply the two held words. Their sum is h.
    b = [I(0), I(0), (h[2]-a[2])*(1 if design == 'held' else k)]
    h[2] *= k
    a[2] = h[2]-b[2]
    return M, h, a, b, C, s


@dataclass(frozen=True)
class Edges:
    delta: Q
    main: list
    early: list
    late: list

    def step(self, jump, prior_jump, eps, shift, prior_shift):
        """Signed enclosure of the additional forcing from clock n to n+1.

        eps and shift move the main and copy edges for jump n. The late
        part belongs to jump n-1. For reset take prior_jump=prior_shift=0.
        """
        require(all(type(x) in (int, Q) for x in (jump, prior_jump, eps, shift, prior_shift))
                and max(map(abs, (eps, shift, prior_shift))) <= self.delta, 'invalid edge')
        return [m*(-eps*jump) + e*(max(0, -shift)*jump) - l*(max(0, prior_shift)*prior_jump)
                for m, e, l in zip(self.main, self.early, self.late, strict=True)]

    def gains(self, rows, tail):
        """Per unit jump. Group the copy's two possible arrival lags by word."""
        main = copy = common = 0
        previous = I(0)
        for row in rows:
            m, e = ct.dot(row, self.main), ct.dot(row, self.early)
            main += m.mag()
            copy += max(e.mag(), previous.mag())
            # Equal shifts have the same oriented factor on both integrals.
            common += max((m+e).mag(), (m+previous).mag())
            previous = ct.dot(row, self.late)
        # In the late case lag 'block' still uses the final explicit row.
        m_tail = tail*ct.inf(self.main)
        b_tail = previous.mag() + tail*(ct.inf(self.early)+ct.inf(self.late))
        return dict(exact=Q(0), main=self.delta*(main+m_tail),
                    independent=self.delta*(main+copy+m_tail+b_tail),
                    common=self.delta*(common+m_tail+b_tail))


def edge_kernels(flow, a, b, delta):
    require(0 <= delta < Q(1, 4), 'overlapping events')
    half = Q(1, 2)
    main = ct.mv(flow(I(half-delta, half+delta)), a) + [I(0)]
    early = ct.mv(flow(I(0, delta)), b) + [I(0)]
    late = ct.mv(flow(I(1-delta, 1)), b) + [I(0)]
    return Edges(delta, main, early, late)


def gain(rows, tail, vector):
    return sum(ct.dot(row, vector).mag() for row in rows) + tail*ct.inf(vector)


class Cell:
    """Reuse a plant enclosure only within a single closed k interval."""
    def __init__(self, design, grid, index, times):
        require(times and all(type(t) is int and t > 0 and rule in ('range', 'linear')
                              for t, rule in times), 'invalid time grid')
        self.grid, self.index = grid, index
        self.design = design
        self._residual = {}
        self.M, self.h, a, self.b, C, s = plant(design, I(*grid.bounds(index)))
        flow = ct.propagator(self.M)
        F = flow(I(1))
        H = ct.mv(flow(I(1), True), self.h)
        B = ct.mv(flow(I('.5'), True), a) + [I(1)]
        open_loop = [row + [H[i]-B[i]] for i, row in enumerate(F)] + [[I(0)]*4]
        A = [[x+B[i]*C[j] for j, x in enumerate(row)] for i, row in enumerate(open_loop)]
        mid = [[I.raw((x.lo+x.hi)//2, (x.lo+x.hi)//2) for x in row] for row in A]
        self.E = [[x-y for x, y in zip(row, center, strict=True)]
                  for row, center in zip(A, mid, strict=True)]
        edges = edge_kernels(flow, a, self.b, grid.delta)
        R = {}
        for t, rule in times:
            R[t, rule] = []
            for i in range(t + (rule == 'linear')):
                L = flow(I(Q(i, t), Q(i+(rule == 'range'), t)), True)
                R[t, rule].append([row[0]-s[j] for j, row in enumerate(L)] + [-s[3]])
        # R''(t) = (M exp(Mt) b_input, 0) throughout [0,1].
        curvature = ct.mv(self.M, [row[0] for row in flow(I(0, 1))])+[I(0)]
        slope = [self.M[2][0], I(1), I(0), self.h[2]]

        P, projections = ct.eye(4), []
        for _ in range(grid.lags):
            flash = ct.mm([C], P)[0]
            diff = [x-y for x, y in zip(flash, P[3], strict=True)]
            projections.append([*P, flash, diff, ct.mm([slope], P)[0]])
            P = ct.mm(P, mid)
        self.rho = ct.norm(P)
        require(self.rho < 1, 'contraction inconclusive')
        self.rows, self.error, self.timing = [], [], []
        self.slew = {t: [] for t in times}
        for rows in zip(*projections, strict=True):
            tail = sum(map(ct.one, rows))*self.rho/(1-self.rho)
            self.rows.append((rows, tail))
            self.error.append(gain(rows, tail, B))
            self.timing.append(edges.gains(rows, tail))
            for t, rule in times:
                values = [gain(rows, tail, v) for v in R[t, rule]]
                if rule == 'range':
                    integral = sum(values)/t
                else:
                    # Linear interpolation and its integrated remainder.
                    integral = (sum(values)-(values[0]+values[-1])/2)/t
                    integral += gain(rows, tail, curvature)/(12*t*t)
                self.slew[t, rule].append(integral)

    def residual(self, box):
        require(len(box) == 4 and all(type(x) in (int, Q) and x >= 0 for x in box),
                'invalid state box')
        if box not in self._residual:
            vector = ct.mv(self.E, [I(-x, x) for x in box])
            self._residual[box] = tuple(gain(rows, tail, vector) for rows, tail in self.rows)
        return self._residual[box]

    def aperture(self, box, jump, slew, slope):
        """Absolute change in x3 from ideal grid to an earlier/later sample."""
        delta = self.grid.delta
        mag = ct.norm(self.M)
        require(delta*mag < 1, 'aperture estimate inconclusive')
        z1, _, z3, z4 = box
        speed = max(z4+slew*delta,
                    self.M[1][0].mag()*z1+self.M[1][2].mag()*z3,
                    slope+self.b[2].mag()*jump)
        return delta*speed/(1-delta*mag)

    def check(self, case, time_cells, box):
        """Return independent inequalities for one fixed cell and one budget."""
        residual = self.residual(box)

        def terms(i):
            return (self.error[i]*error, self.slew[time_cells][i]*case.slew,
                    self.timing[i][case.mode]*jump, residual[i])

        # The first jump has magnitude 1/15. Later jumps are multiples of
        # 2/15. A strict upper bound below the next multiple closes induction.
        for j in range(15 if case.rails else 1, 16):
            jump = Q(2*j, 15)
            error = Q(1, 15)+case.eta
            aperture = Q(0)
            if case.aperture:
                # First use the box, then the projected slope at the grid.
                crude = self.M[2][0].mag()*box[0]+box[1]+self.h[2].mag()*box[3]
                outer = self.aperture(box, jump, case.slew, crude)
                projected = sum(terms(6))+outer*self.error[6]
                aperture = self.aperture(box, jump, case.slew, min(crude, projected))
                error += aperture
            jump_bound = sum(terms(5))+error
            if j == 15 or jump_bound < jump+Q(2, 15):
                break
        state = tuple(sum(terms(i)) for i in range(4))
        contributions = terms(4)
        flash = case.peak + sum(contributions) + aperture
        return dict(state=state, rho=self.rho, flash=flash, aperture=aperture,
                    jump=jump, jump_bound=jump_bound, contributions=contributions,
                    jump_margin=None if j == 15 else jump+Q(2, 15)-jump_bound,
                    state_margins=tuple(x-y for x, y in zip(box, state, strict=True)),
                    flash_margin=Q(16, 15)-case.eta-flash)


def search_box(cells, time_cells, case):
    """Monotone grid search for a shared state box. No safety inference here."""
    quantum = tuple(map(Q, ('.05', '.05', '.1', '.1')))
    box = (Q(0),)*4
    path = []
    for _ in range(20):
        states = [cell.check(case, time_cells, box)['state'] for cell in cells]
        worst = [max(vals) for vals in zip(*states, strict=True)]
        if all(v < x for v, x in zip(worst, box, strict=True)):
            return path
        box = tuple(max(x, (1+floor(v/g))*g) for v, g, x in zip(worst, quantum, box, strict=True))
        path.append(box)
    raise ArithmeticError('no box found')


def lower(x):
    value = floor(x*10**9)
    return ('-' if value < 0 else '') + f'{abs(value)//10**9}.{abs(value)%10**9:09d}'


def upper(x):
    value = ceil(x*10**9)
    require(value >= 0, 'negative magnitude')
    return f'{value//10**9}.{value%10**9:09d}'


def summarize(cells, case, time_cells, box):
    """A positive result requires every inequality in every cell."""
    require(bool(cells), 'no cells')
    grid = cells[0].grid
    require(len(cells) == grid.parts and all(c.grid == grid and c.design == cells[0].design
            and c.index == i for i, c in enumerate(cells)), 'incomplete parameter cover')
    answers = [c.check(case, time_cells, box) for c in cells]
    margins = {}
    indices = {}
    bounds = {}

    def save(name, values, target):
        index = max(range(len(values)), key=values.__getitem__)
        indices[name] = index
        bounds[name] = upper(values[index])
        margins[name] = lower(target-values[index])

    save('rho', [a['rho'] for a in answers], 1)
    for i in range(4):
        save(f'z{i+1}', [a['state'][i] for a in answers], box[i])
    save('flash_plus_eta', [a['flash']+case.eta for a in answers], Q(16, 15))
    jumps = [a['jump_margin'] for a in answers]
    if not case.rails:
        require(None not in jumps, 'jump closure needs rail fallback')
        indices['jump'] = jumps.index(min(jumps))
        margins['jump'] = lower(min(jumps))
    bounds['flash'] = upper(max(a['flash'] for a in answers))
    bounds['jump'] = str(max(a['jump'] for a in answers))
    bounds['aperture'] = upper(max(a['aperture'] for a in answers))
    worst = indices['flash_plus_eta']
    flash = answers[worst]
    # Even after rounding down, require strictly positive displayed margins.
    status = 'certified' if all(Q(m) > 0 for m in margins.values()) else 'inconclusive'
    return dict(status=status, design=cells[0].design, k_cells=grid.parts,
                time_cells=time_cells[0], integration=time_cells[1],
                peak=str(case.peak), slew=str(case.slew), eta=str(case.eta),
                edge_policy=case.mode, moving_sample=case.aperture,
                jump_policy='rails' if case.rails else 'lattice',
                box=list(map(str, box)), upper=bounds, margin_lower=margins,
                worst_cell=indices, flash_cell_k=list(map(str, grid.bounds(worst))),
                flash_cell_terms=dict(zip(('error', 'slew', 'timing', 'residual', 'aperture'),
                                          map(upper, (*flash['contributions'], flash['aperture'])),
                                          strict=True)))


def scenarios(design, parts):
    """Named comparisons. All peaks, rates and threshold allowances are exact."""
    coarse, refined = (8, 'range'), (32, 'linear')
    yield coarse, Case('exact', rails=True)
    yield refined, Case('exact', rails=True)
    if parts == 20:
        return
    shift = Q('.004')
    mode = 'main' if design == 'direct' else 'independent'
    if parts == 1:
        yield (32, 'range'), Case('exact', rails=True)
        for eta in (0, shift):
            yield (32, 'range'), Case('main', eta, rails=True)
            if mode == 'independent':
                yield (32, 'range'), Case(mode, eta, rails=True)
                yield (32, 'range'), Case(mode, eta)
        return
    yield refined, Case('main', rails=True)
    if mode == 'independent':
        yield refined, Case(mode, rails=True)
        for eta in (0, shift):
            yield refined, Case('main', eta)
            yield refined, Case('common', eta)
    for aperture in (False, True):
        for eta in (0, shift, Q(1, 30)):
            yield refined, Case(mode, eta, aperture=aperture)
        yield refined, Case(mode, shift, Q('.631'), Q('.02487'), aperture)
        # Examples at 4 MHz, with the normalized slope rounded up.
        peak, rate = {
            ('direct', False): ('.48', '.01885'), ('direct', True): ('.47', '.01846'),
            ('coupled', False): ('.48', '.01885'), ('coupled', True): ('.45', '.01768'),
            ('held', False): ('.46', '.01807'), ('held', True): ('.44', '.01728'),
        }[design, aperture]
        yield refined, Case(mode, Q(1, 30), Q(peak), Q(rate), aperture)


def record():
    designs = ('direct', 'coupled', 'held')
    grids = (Grid(20), Grid(1, Q(1), Q(1)), Grid(320))

    def build(design, grid):
        times = sorted({time for time, _ in scenarios(design, grid.parts)})
        return [Cell(design, grid, i, times) for i in range(grid.parts)]

    # Search on all three 20-cell runs. Fix the selected box, then verify
    # the inequalities again, including the flash and contraction checks.
    coarse = {d: build(d, grids[0]) for d in designs}
    path = search_box([cell for group in coarse.values() for cell in group],
                      (8, 'range'), Case('exact', rails=True))
    box = path[-1]
    rows = []
    for grid in grids:
        for design in designs:
            if grid.parts == 1 and design == 'held':
                continue  # identical to the tracking pair at k=1
            cells = coarse[design] if grid == grids[0] else build(design, grid)
            for time, case in scenarios(design, grid.parts):
                selected = tuple(2*x for x in box) if case.eta == Q(1, 30) else box
                rows.append(summarize(cells, case, time, selected))
    return dict(model='E1 decimal continuous generator, nominal pair tuning before RC scaling',
                horizon='all decisions from zero states, past words and input',
                input='Lipschitz, peak in DAC endpoints and slew per clock',
                thresholds='independent shifts of all 15 thresholds at every decision, either tie',
                clock_ps=str(grids[0].clock_ps), event_radius_ps=str(grids[0].edge_ps),
                sample='fixed except moving_sample rows, sample zero always fixed',
                k='static common reciprocal RC, closed uniform cells indexed from zero',
                grids={str(g.parts): [str(g.lo), str(g.hi)] for g in grids},
                lags=grids[0].lags, state_box_search=[list(map(str, b)) for b in path],
                rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='compare with the saved result')
    args = parser.parse_args()
    path = Path('results/joint.json')
    data = record()
    content = json.dumps(data, indent=2)+'\n'
    if args.check:
        require(path.read_text() == content, 'joint certificate differs')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    print(len(data['rows']), 'joint rows,', sum(r['status'] == 'certified' for r in data['rows']),
          'certified')
