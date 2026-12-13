"""All-real DC startup classification, a recovery certificate and a separate grid study."""
import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
import json
from math import floor, sqrt
from pathlib import Path

from formal import bounded, ctsdm_bound as ct


@dataclass(frozen=True)
class Case:
    pair: bool
    rc_ratio: Q

    def generator(self):
        """Retune once at nominal. Then scale both DAC currents by reciprocal RC."""
        ct.require(type(self.pair) is bool and isinstance(self.rc_ratio, Q)
                   and self.rc_ratio > 0, 'expected a topology and positive rational RC')
        k = ct.I(1 / self.rc_ratio)
        m, h, a, sense, _ = ct.model(self.pair)
        m[1][0] *= k*k*k
        m[1][2] *= k*k
        m[2][0] *= k*k
        h[2] *= k
        a[2] *= k
        return m, h, a, sense

    def flow(self):
        m, h, a, sense = self.generator()
        prop = ct.propagator(m)
        integral = prop(ct.I(1), integrated=True)
        old = ct.mv(integral, h)
        feedback = ct.mv(prop(ct.I('0.5'), integrated=True), a) + [ct.I(1)]
        free = [row + [old[i]-feedback[i]] for i, row in enumerate(prop(ct.I(1)))]
        return Map(free + [[ct.I(0)]*4], [r[0] for r in integral] + [ct.I(0)],
                   feedback, sense)


@dataclass(frozen=True)
class Map:
    """x' = free*x + drive*u + feedback*y, v = sense*x, x[3] stores the old word."""
    free: list
    drive: list
    feedback: list
    sense: list

    def linear(self):
        return [[v + b*c for v, c in zip(row, self.sense, strict=True)]
                for row, b in zip(self.free, self.feedback, strict=True)]

    def partition(self):
        """Survivors through decision 3. Lower enclosure ends label exact cuts."""
        active = [(None, (1,))]  # All real u, flash drive zero at reset.
        cuts, counts = {}, []
        row, slope, weights = self.sense, ct.I(0), []
        for _ in range(3):
            slope += 15*ct.dot(row, self.drive)
            ct.require(slope.lo > 0, 'nonpositive DC slope')
            weights = [ct.dot(row, self.feedback), *weights]
            children = []
            for parent, words in active:
                offset = ct.dot(weights, words)
                edges = []
                for t in range(-16, 17, 2):
                    root = (t-offset)/slope
                    key = Q(root.lo, ct.S)
                    ct.require(key not in cuts, 'ambiguous cut')
                    cuts[key] = (root, words, t)
                    edges.append(key)
                for k, lo, hi in zip(range(-15, 16, 2), edges[:-1], edges[1:], strict=True):
                    cell = bounded.Span(lo, hi, k == 15)
                    part = cell if parent is None else parent.intersect(cell)
                    if part is not None:
                        children.append((part, words + (k,)))
            active = children
            counts.append(len(active))
            row = ct.mm([row], self.free)[0]
        # All comparisons must have been strict except for reusing the very same
        # cut. No result is returned if ordering by enclosure lower ends was unsafe.
        previous = None
        for key in sorted(cuts):
            root, _, _ = cuts[key]
            ct.require(previous is None or previous < root.lo, 'unresolved cut order')
            previous = root.hi
        return bounded.union(active), cuts, counts


def enclosure(x):
    """Fixed-point integer endpoints, encoded as exact decimals."""
    def decimal(n):
        places = len(str(ct.S))-1
        ct.require(10**places == ct.S, 'expected decimal scale')
        whole, digits = divmod(abs(n), ct.S)
        return f"{'-' if n < 0 else ''}{whole}.{digits:0{places}d}"
    return [decimal(x.lo), decimal(x.hi)]


def classify(case):
    model = case.flow()
    spans, cuts, counts = model.partition()
    peak = max(cuts[key][0].mag() for s in spans for key in (s.lo, s.hi))
    system = (model.linear(), model.drive, model.feedback)
    rho, step, error = bounded.tail_bounds(system, sense=model.sense)
    bound = step*peak + error/15
    ct.require(bound < Q(16, 15), 'DC tail does not close')

    def endpoint(key, included):
        x, words, t = cuts[key]
        return dict(enclosure=enclosure(x), included=included, previous_times_15=list(words),
                    threshold_times_15=t)

    return dict(design='tracking_pair' if case.pair else 'direct',
                rc_ratio=str(case.rc_ratio), surviving_histories=counts, cuts=len(cuts),
                no_overload=[dict(left=endpoint(s.lo, True), right=endpoint(s.hi, s.closed))
                             for s in spans],
                upper=dict(abs_input=ct.upper(peak), norm_A16=ct.upper(rho),
                           step_gain_from_4=ct.upper(step), error_gain=ct.upper(error),
                           abs_v_from_4=ct.upper(bound)))


def recovery(dc, words, error_cap):
    """Verify exactly one excursion, at n=2, in both nominal direct models."""
    ct.require(isinstance(dc, Q) and isinstance(error_cap, Q) and error_cap >= Q(1, 15),
               'invalid induction hypothesis')
    ct.require(len(words) == 4, 'four decisions needed')
    # Cover both exact CT and sampled.json decimals with the same enclosure.
    a, drive, feedback = bounded.enclosed_map()
    sense = ct.model(False)[3]
    free = [[v - b*c for v, c in zip(row, sense, strict=True)]
            for row, b in zip(a, feedback, strict=True)]
    state = [ct.I(0)]*4
    trace = []
    for n, k in enumerate(words):
        v = ct.dot(sense, state)
        t = 15*v
        ct.require(k in range(-15, 16, 2)
                   and (k == -15 or t.lo >= (k-1)*ct.S)
                   and (k == 15 or t.hi < (k+1)*ct.S), 'wrong or unresolved word')
        if n == 2:
            ct.require(t.lo > 16*ct.S, 'missing positive excursion')
        else:
            ct.require(t.mag() <= 16, 'extra or unresolved excursion')
        e = Q(k, 15) - v
        ct.require(e.mag() < error_cap, 'error cap violated')
        trace.append(dict(v=enclosure(v), code_times_15=k, abs_error_upper=ct.upper(e.mag())))
        state = [ct.dot(row, state) + b*dc + y*Q(k, 15)
                 for row, b, y in zip(free, drive, feedback, strict=True)]
    _, step, error = bounded.tail_bounds((a, drive, feedback), sense=sense)
    ct.require(step < Q('1.07') and error < Q('4.5'), 'nominal gains')
    bound = Q('1.07')*abs(dc) + Q('4.5')*error_cap
    ct.require(bound < Q(16, 15), 'recovery induction does not close')
    return dict(models=['direct_nominal_CT', 'direct_nominal_sampled.json'], dc=str(dc),
                startup=trace, sole_overload_index=2, error_cap=str(error_cap),
                abs_v_from_4_lt=ct.upper(bound))


def cases():
    return [Case(pair, Q(rc)) for pair in (False, True) for rc in ('0.98', '1', '1.02')]


def certificate():
    return dict(model='E1 frozen CT decimals, nominal retuning before common RC scaling',
                input='all real constants from t=0 in DAC peak units',
                initial_state_and_previous_word=[0, 0, 0, 0], first_decision=0,
                timing_in_clocks=dict(sample=0, main='1/2', delayed_copy=1),
                quantizer='nearest odd numerator over 15, saturated, upper ties, zero offset',
                overload='abs(v) > 16/15', first_overload_deadline_if_any=3,
                tail_block=16, interval_scale=str(ct.S),
                classification=[classify(case) for case in cases()],
                recovery=recovery(Q('.44'), (1, 3, 15, 13), Q('.076')))


def floating_plant(case):
    """Use engine.run for the empirical rows only, starting from the same CT decimals."""
    from engine import Plant

    def mid(x):
        return (x.lo+x.hi)/(2*ct.S)

    m, h, a, sense = case.generator()
    return Plant(p=mid(m[1][0]), q=mid(m[2][0]), r=mid(-h[2]),
                 d=mid(-sense[3]), w=sqrt(mid(-m[1][2])), j=mid(h[2]-a[2]))


def observe(plant, dc, clocks):
    """Overload indices count from 0. A state stop is logged after a completed clock."""
    from engine import run
    import numpy as np
    result = run(plant, clocks, amp=0., freq=0., dc=float(dc), record=True)
    ct.require(np.isfinite(result.peak).all() and np.isfinite(result.trace).all(),
               'nonfinite simulation')
    hits = np.flatnonzero(abs(result.trace[:, 3]) > 16/15)
    ct.require(len(hits) == result.over and result.escaped == (max(result.peak) > 32),
               'inconsistent simulation events')
    return dict(dc=float(dc), first=int(hits[0]) if hits.size else None,
                last=int(hits[-1]) if hits.size else None, overloads=len(hits),
                stop_clock=len(result.codes) if result.escaped else None)


def grid_membership(intervals, denominator):
    """Integer grid indices inside certified spans. Reject any ambiguous grid point."""
    def gap(endpoint):
        lo, hi = [Q(z)*denominator for z in endpoint['enclosure']]
        ct.require(floor(lo) < lo <= hi < floor(lo)+1, 'grid too near a cut')
        return floor(lo)

    return {i for s in intervals
            for i in range(gap(s['left'])+1, gap(s['right'])+1)}


def grid(case, classification, clocks, denominator):
    from itertools import groupby
    plant = floating_plant(case)
    observations = [observe(plant, i/denominator, clocks)
                    for i in range(-denominator, denominator+1)]
    predicted = grid_membership(classification['no_overload'], denominator)
    matches = sum((r['first'] is None) == (i in predicted)
                  for i, r in enumerate(observations, -denominator))

    def runs(field):
        groups = []
        for event, run in groupby(observations, key=lambda r: r[field] is not None):
            rows = list(run)
            groups.append(dict(event=event, points=len(rows), left=rows[0], right=rows[-1]))
        return groups

    complete = [r for r in observations if r['stop_clock'] is None]
    excursions = [r for r in complete if r['overloads']]
    stopped = [r for r in observations if r['stop_clock'] is not None]
    return dict(design='tracking_pair' if case.pair else 'direct', rc_ratio=str(case.rc_ratio),
                no_overload_status_matches=matches, completed=len(complete),
                completed_with_overload=len(excursions),
                latest_overload_among_completed=max(excursions, key=lambda r: r['last']),
                latest_stop=max(stopped, key=lambda r: r['stop_clock']),
                guard_runs=runs('stop_clock'), overload_runs=runs('first'),
                examples=[observe(plant, x, clocks) for x in (.44, .45)])


def survey(proof):
    clocks, denominator = 50000, 2000
    return dict(arithmetic='binary64 engine.run, DC only, no protection',
                input_grid='i/2000, i=-2000,...,2000', clocks=clocks,
                guard='stop after a clock if any absolute state exceeds 32',
                indices='first and last are zero-based overload decisions, stop_clock counts clocks',
                rows=[grid(case, row, clocks, denominator)
                      for case, row in zip(cases(), proof['classification'], strict=True)])


def plot(data):
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.ticker import FormatStrFormatter
    from figures import sheet, finish, ink, blue, line, orange, soft, teal

    fig = sheet('DC startup depends on both RC and the feedback path',
                'E1 from idle    /    exact timing and thresholds    /    upper ties    /    '
                'constant input in units of DAC peak    /    two detail views per row', 9.6)
    fig.text(.055, .832, 'A    Flash in range for all time', size=15, weight='bold')
    fig.text(.055, .799, 'Proof for each fixed RC value. The two central bars in each row '
             'join across zero. Gaps mark an overload by decision 3.', color=soft, size=11)
    fig.text(.055, .448, 'B    State guard on a finite DC grid', size=15, weight='bold')
    fig.text(.055, .415, 'Simulation at steps of 0.0005. Each strip shows individual grid points '
             'near the first stops on either side of zero.', color=soft, size=11)
    keys = [Line2D([], [], color=c, lw=6, label=t) for c, t in
            ((blue, 'Ideal summer'), (teal, 'Tracking pair'))]
    keys += [Line2D([], [], color=ink, lw=0, marker='o', mfc=fc, label=t) for fc, t in
             ((ink, 'Included'), ('white', 'Excluded'))]
    fig.legend(handles=keys, loc='center right', bbox_to_anchor=(.958, .839),
               ncols=4, fontsize=10.5, handlelength=1.3, columnspacing=1.5)
    complete = '#b7d4e7'
    fig.legend(handles=[Patch(fc=complete, label='Completed 50,000 clocks'),
                        Patch(fc=orange, label='Stopped at |state| > 32')],
               loc='center right', bbox_to_anchor=(.958, .455),
               ncols=2, fontsize=10.5, handlelength=1.3, columnspacing=1.5)

    labels = ['−2%', 'Nominal', '+2%']*2
    levels = [5.4, 4.4, 3.4, 2, 1, 0]
    lefts = (.177, .587)
    width = .366

    def axes(col, bottom, limits, ticks):
        ax = fig.add_axes([lefts[col], bottom, width, .239])
        ax.set(xlim=limits, ylim=(-.56, 5.96), xticks=ticks, yticks=levels)
        ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'))
        ax.set_yticklabels(labels if col == 0 else [])
        ax.tick_params(axis='both', pad=6, labelsize=10.5)
        ax.spines[:].set_visible(False)
        ax.grid(axis='x')
        ax.axhline(2.7, lw=.9, color=line)
        if col == 0:
            for y, label, color in ((4.4, 'Summer', blue), (1, 'Pair', teal)):
                ax.text(-.33, y, label, ha='left', va='center', weight='bold', size=10.5,
                        color=color, transform=ax.get_yaxis_transform())
        return ax

    for col, (limits, ticks) in enumerate([
            ((-.63, -.49), [-.62, -.60, -.58, -.56, -.54, -.52, -.50]),
            ((.405, .545), [.42, .44, .46, .48, .50, .52, .54])]):
        ax = axes(col, .525, limits, ticks)
        for row, y in zip(data['proof']['classification'], levels, strict=True):
            color = blue if row['design'] == 'direct' else teal
            ax.plot(limits, [y, y], color=line, lw=1.5)
            for span in row['no_overload']:
                lo, hi = [float(e['enclosure'][0]) for e in span.values()]
                ax.plot([lo, hi], [y, y], color=color, lw=5.5, solid_capstyle='butt')
                for x, end in zip((lo, hi), span.values(), strict=True):
                    ax.plot(x, y, 'o', ms=5.5, mec=color, mew=1.4,
                            mfc=color if end['included'] else 'white')
        if col:
            ax.axvline(.44, color=ink, ls=':', lw=1.6, zorder=4)
            ax.text(.44, 5.97, '0.44', ha='center', fontsize=10, weight='bold')

    for col, (limits, ticks) in enumerate([
            ((-.77, -.67), [-.76, -.74, -.72, -.70, -.68]),
            ((.63, .73), [.64, .66, .68, .70, .72])]):
        ax = axes(col, .14, limits, ticks)
        for row, y in zip(data['observations']['rows'], levels, strict=True):
            for run in row['guard_runs']:
                lo, hi = run['left']['dc']-.00025, run['right']['dc']+.00025
                ax.barh(y, hi-lo, height=.58, left=lo, lw=0,
                        color=orange if run['event'] else complete)
    fig.text(.055, .065, 'At 0.44 the nominal summer crosses 16/15 once, at decision 2. '
             'The proof bounds every decision from 4 onward below 0.8128 in magnitude.',
             size=10.6, weight='bold')
    finish(fig, 'dc-sensitivity', 'The grid uses a wider input range than the proof details above. '
           'Completing a run allows flash overload and gives no guarantee beyond the simulated horizon.')


def check(proof):
    """Recompute the mathematical record only. The grid is separate evidence."""
    ct.require(json.dumps(proof, sort_keys=True) == json.dumps(certificate(), sort_keys=True),
               'DC certificate mismatch')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='recompute and compare just the proof')
    args = parser.parse_args()
    target = Path('results/dc_ranges.json')
    if args.check:
        check(json.loads(target.read_text(encoding='utf-8'))['proof'])
        print('DC classification and recovery certificates match. Grid excluded.')
    else:
        target.parent.mkdir(exist_ok=True)
        Path('figures').mkdir(exist_ok=True)
        proof = certificate()
        data = dict(proof=proof, observations=survey(proof))
        target.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf-8')
        plot(data)
        print('Wrote', target, 'and figures/dc-sensitivity.png')
