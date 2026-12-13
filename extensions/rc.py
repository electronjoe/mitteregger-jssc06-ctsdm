"""Sensitivity to static, common RC errors with the 640 MHz clock held fixed."""
from dataclasses import replace
from fractions import Fraction as Q
from pathlib import Path

import numpy as np

from engine import candidate, run
from formal import ctsdm_bound as ct
from study import DRIVE, OUT, START, dump, metrics, radius, save

DESIGNS = ('direct', 'coupled', 'held')
FREQ = 4.013e6
PHASES = 2*np.pi*np.arange(16)/16
N = START + 32768
RAMP = DRIVE*np.minimum(np.arange(N)/START, 1.)
# Uniform RC grid, plus the trim band, transition details and gain landmarks.
RATIOS = sorted({x/100 for x in (*range(60, 141, 5), 72, 74, 76, 78, 82, 84, 86, 88,
                                 98, 99, 101, 102)}
                | {1/k for k in (.9, .98, 1.02, 1.1, 1.2, 1.3)})


def plant(nominal, design, rc_ratio):
    """Apply the process shift *after* the pair is set at nominal RC."""
    if design not in DESIGNS or not 0 < rc_ratio < np.inf:
        raise ValueError('unknown model or invalid RC product')
    g = nominal if design == 'direct' else nominal.physical()
    k = 1/rc_ratio
    return replace(g, p=g.p*k**3, q=g.q*k**2, w=g.w*k, r=g.r*k,
                   j=g.j if design == 'held' else g.j*k)


def inverse_nyquist(h):
    """Signed reciprocal NTF at z=-1 from an alternating code sequence."""
    return (1-h.d + h.q*(1/np.cos(h.w/2)-1)/h.w**2
            - h.j*np.tan(h.w/2)/h.w)


def group(h, amp, phases=PHASES):
    """Count phases that ever overload, including starts, even if they finish."""
    stops, overloaded, finished_over, scores = [], 0, 0, []
    for phase in phases:
        t = run(h, N, amp, FREQ, phase=phase)
        overloaded += t.over > 0
        if t.escaped:
            stops.append(len(t.codes))
        else:
            finished_over += t.over > 0
            scores.append(metrics(t.codes[START:], FREQ)['sndr_db'])
    if not np.isfinite(scores).all():
        raise ArithmeticError('nonfinite SNDR')
    return dict(stops=len(stops), stops_by_4096=sum(n <= START for n in stops),
                overloads=overloaded, finished_over=finished_over,
                mean_db=np.mean(scores) if scores else None,
                sd_db=np.std(scores, ddof=1) if len(scores) > 1 else None,
                min_db=min(scores, default=None), max_db=max(scores, default=None))


def sweep():
    nominal = candidate()
    for design in DESIGNS:
        for ratio in RATIOS:
            h = plant(nominal, design, ratio)
            row = dict(design=design, rc_ratio=ratio, k=1/ratio, rho=radius(h, .5),
                       j=h.j, inverse_nyquist=inverse_nyquist(h), n_phases=len(PHASES))
            for name, amp in [('abrupt', DRIVE), ('ramp', RAMP)]:
                row.update({name+'_'+key: val for key, val in group(h, amp).items()})
            yield row


# A separate first-overload check on the exact decimals in formal/ctsdm_bound.
# The input starts at zero. Both DAC edges and sampling stay on their grids.
BOX = tuple(map(Q, ['.30', '.25', '.60', '.60']))
PARTS = 20
CELLS = 8
EXACT_CLOCK = ct.Policy(delta=Q(0), cells=CELLS)


def enclosure(design, k, *, policy=EXACT_CLOCK):
    """Enclose the sample map, error column, flash row and input slew kernel."""
    ct.require(policy.delta == 0, 'this RC check requires exact timing')
    if design not in DESIGNS:
        raise ValueError('unknown model')
    M, h, a, C, s = ct.model(design != 'direct')
    M[1][0] *= k*k*k
    M[1][2] *= k*k
    M[2][0] *= k*k
    s[0] /= k
    s[1] *= k
    # h describes constant DAC drive, a multiplies the change of code.
    a[2] = h[2]*k + (a[2]-h[2])*(1 if design == 'held' else k)
    h[2] *= k
    flow = ct.propagator(M)
    F = flow(ct.I(1))
    H = ct.mv(flow(ct.I(1), True), h)
    B = ct.mv(flow(ct.I('.5'), True), a) + [ct.I(1)]
    open_loop = [row + [H[i]-B[i]] for i, row in enumerate(F)] + [[ct.I(0)]*4]
    A = [[x + B[i]*C[j] for j, x in enumerate(row)] for i, row in enumerate(open_loop)]
    R = []
    for i in range(policy.cells):
        L = flow(ct.I(Q(i, policy.cells), Q(i+1, policy.cells)), True)
        R.append([row[0]-s[j] for j, row in enumerate(L)] + [-s[3]])
    return A, B, C, R


def bound(design, lo, hi, *, policy=EXACT_CLOCK, box=BOX):
    """Prove the state box closes on one interval of reciprocal RC gains."""
    ct.require(len(box) == 4 and all(isinstance(x, Q) and x > 0 for x in box), 'state box')
    A, B, C, R = enclosure(design, ct.I(lo, hi), policy=policy)
    # Center on a single fixed-point matrix. The residual becomes another
    # bounded forcing until any first exit of the centered state from box.
    A0 = [[ct.I.raw((a.lo+a.hi)//2, (a.lo+a.hi)//2) for a in row] for row in A]
    E = [[a-b for a, b in zip(row, mid)] for row, mid in zip(A, A0)]
    residual = ct.mv(E, [ct.I(-x, x) for x in box])
    P = ct.eye(4)
    rows = []
    for _ in range(policy.block):
        rows.append(P + [ct.mm([C], P)[0]])
        P = ct.mm(P, A0)
    contraction = ct.norm(P)
    ct.require(contraction < 1, 'contraction inconclusive')
    bounds = []
    for lags in zip(*rows):
        tail = sum(map(ct.one, lags))*contraction/(1-contraction)

        def gain(v):
            return sum(ct.dot(row, v).mag() for row in lags) + tail*ct.inf(v)

        bounds.append(gain(B)/15 + policy.rate*sum(map(gain, R))/policy.cells + gain(residual))
    state, flash = bounds[:4], policy.peak + bounds[4]
    ct.require(all(x < y for x, y in zip(state, box)), 'state enclosure inconclusive')
    ct.require(flash < Q(16, 15), 'overload check inconclusive')
    return [*state, flash, contraction]


def certificate(*, policy=EXACT_CLOCK, box=BOX, parts_count=PARTS):
    lo, hi = Q(50, 51), Q(50, 49)
    cuts = [lo + (hi-lo)*i/parts_count for i in range(parts_count+1)]
    upper = {}
    for design in DESIGNS:
        parts = [bound(design, x, y, policy=policy, box=box) for x, y in zip(cuts, cuts[1:])]
        keys = ('z1', 'z2', 'z3', 'previous_centered', 'flash', 'contraction')
        upper[design] = {key: ct.upper(max(vals)) for key, vals in zip(keys, zip(*parts))}
    return dict(rc_interval=['0.98', '1.02'], k_partitions=parts_count, time_cells=policy.cells,
                lags=policy.block, peak=str(policy.peak), slew=str(policy.rate),
                centered_state_box=list(map(str, box)), upper=upper)


def plot(rows):
    from figures import blue, finish, orange, panel, sheet, soft, teal

    fig = sheet('What changes when the integrators run fast or slow?',
                'Common RC variation   /   640 MHz clock   /   4.013 MHz at −4 dB relative to DAC peak   /   16 starting phases per condition', 9.5)
    xlab = 'Change in RC product  /  %'
    poles = panel(fig, [.073, .55, .395, .23], 'A    Linearized loop at unity gain',
                  'Largest pole magnitude', xlab)
    scores = panel(fig, [.56, .55, .395, .23], 'B    Ramped input, all 16 runs completed',
                   'SNDR in 20 MHz  /  dB', xlab)
    for ax in (poles, scores):
        ax.axvspan(-2, 2, color='#ffedbd', alpha=.8, lw=0)
        ax.set(xlim=(-42, 42), xticks=range(-40, 41, 10))
    poles.axhline(1, ls=':', color=soft, lw=1)
    poles.set(ylim=(.25, 1.85), yticks=[.5, .75, 1, 1.25, 1.5, 1.75])
    scores.set(ylim=(74, 92), yticks=[75, 80, 85, 90])
    series = [('direct', 'Ideal summer', blue, '-'),
              ('coupled', 'DAC pair, compensation tracks 1/RC', teal, '--'),
              ('held', 'DAC pair, compensation held', orange, 'o')]
    for name, label, color, style in series:
        data = [r for r in rows if r['design'] == name]
        x = 100*(np.array([r['rc_ratio'] for r in data])-1)
        poles.plot(x, [r['rho'] for r in data], style, color=color, label=label,
                   ms=4, mfc='none')
        ok = np.array([r['ramp_stops'] == 0 for r in data])
        y = [r['ramp_mean_db'] for r in data if not r['ramp_stops']]
        scores.plot(x[ok], y, style, color=color, ms=4, mfc='none')
        if name == 'coupled':
            sd = [r['ramp_sd_db'] for r in data if not r['ramp_stops']]
            scores.errorbar(x[ok], y, yerr=sd, color=color, fmt='none', capsize=2, lw=1)
    fig.legend(*poles.get_legend_handles_labels(), loc='center', bbox_to_anchor=(.5, .851),
               ncols=3, fontsize=10.5)
    scores.text(-39, 76, 'Means over phase\nWhiskers show ±1 SD\nfor the tracking pair', color=soft)
    poles.text(5, 1.52, 'Gold band\n±2% RC', color=soft)
    ratios = [.6, .75, 1/1.2, .86, .98, 1., 1.02, 1.4]
    labels = ['−40', '−25', '−16.7', '−14', '−2', '0', '+2', '+40']
    for left, design, title in [(.073, 'direct', 'C    Ideal summer'),
                                (.56, 'coupled', 'D    DAC pair with tracking compensation')]:
        ax = panel(fig, [left, .165, .395, .225], title, 'Phases out of 16', xlab)
        data = {r['rc_ratio']:r for r in rows if r['design'] == design}
        for offset, start in [(-.19, 'abrupt'), (.19, 'ramp')]:
            stops = np.array([data[x][start+'_stops'] for x in ratios])
            over = np.array([data[x][start+'_finished_over'] for x in ratios])
            pos = np.arange(len(ratios))+offset
            ax.bar(pos, 16-stops-over, .34, color=teal, label='Finished within range')
            ax.bar(pos, over, .34, bottom=16-stops-over, color='#ebb042', label='Finished with overload')
            ax.bar(pos, stops, .34, bottom=16-stops, color=orange, label='State limit')
        ax.set(ylim=(0, 16), yticks=range(0, 17, 4), xticks=range(len(labels)),
               xticklabels=labels, xlim=(-.55, len(labels)-.45))
    handles, names = ax.get_legend_handles_labels()
    fig.legend(handles[:3], names[:3], loc='center', bbox_to_anchor=(.68, .071),
               ncols=3, fontsize=10)
    fig.text(.071, .071, 'Left bar   Abrupt start       Right bar   Ramped start', va='center',
             weight='bold')
    finish(fig, 'rc', 'Each run lasts up to 36,864 clocks. Overload means |flash input| > 16/15 at a decision. A state magnitude above 32 stops the run. These are model criteria.')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    Path('figures').mkdir(exist_ok=True)
    rows = list(sweep())
    dump('rc', rows)
    save('rc_bound', certificate())
    plot(rows)
