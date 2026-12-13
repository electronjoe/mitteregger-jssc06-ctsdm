"""Matched half-clock designs, local linear margins and phase-paired trials.

Run with --optimize to repeat the constrained searches and compare against
the frozen gains. The nonlinear experiment always uses those fixed gains.
"""
import argparse
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
from numpy.polynomial import Chebyshev
from scipy.optimize import brentq, minimize, root

from engine import BW, FS, Plant, candidate, maps, response, run
from study import DRIVE, OUT, START, db, dump, metrics, radius

CAP = 4.
SEARCH_CAP = CAP - 1e-7  # room for solver tolerances and rounding
MAX_RADIUS = .98
TONE = 4.013e6
SAMPLES = 32768
PHASES = 64
FROZEN = {
    'retuned_direct': (1.3601150105, 1.7098272358, 2.5571178745, .9437324988),
    'retuned_no_direct': (.2302083189, .2713901066, 1.1674756114),
}


def models():
    h = candidate()
    return {'E1': h, 'E1_pair': h.physical(),
            'retuned_direct': Plant(*FROZEN['retuned_direct'], h.w),
            'retuned_no_direct': Plant(*FROZEN['retuned_no_direct'], 0., h.w),
            'removed': replace(h, d=0.)}


def polynomials(h):
    """NTF = N/D at K=1. Retain the memory state even if z cancels."""
    n = np.r_[np.convolve([1, -1], [1, -2*np.cos(h.w), 1]), 0.]
    m = maps(h, .5, 0.)
    # Positive open-loop pulse at k=1,...,4. H=(D-N)/N is strictly proper.
    x = m[:, 4]
    pulse = [h.d - x[2]]
    x = m[:, :3] @ x + m[:, 3]
    for _ in range(3):
        pulse.append(-x[2])
        x = m[:, :3] @ x
    return n, n + np.r_[0., np.convolve(n, pulse)[:4]]


def power(poly):
    """|P(exp(i t))|^2 as a Chebyshev polynomial in cos(t)."""
    c = np.correlate(poly, poly, 'full')[len(poly)-1:]
    c[1:] *= 2
    return Chebyshev(c)


def extrema(n, d):
    """All real stationary candidates and both endpoints, in Hz and amplitude."""
    a, b = power(n), power(d)
    roots = (a.deriv()*b - a*b.deriv()).roots()
    x = roots.real[(abs(roots.imag) < 1e-7) & (abs(roots.real) < 1)]
    theta = np.arccos(np.r_[1., np.sort(x)[::-1], -1.])
    z = np.exp(1j*theta)
    return theta*FS/(2*np.pi), abs(np.polyval(n, z) / np.polyval(d, z))


def matrix(hz):
    return np.vander(np.exp(2j*np.pi*hz/FS), 5)


def quadrature(n, order=96):
    nodes, weights = np.polynomial.legendre.leggauss(order)
    m = matrix((nodes+1)*BW/2)
    return m, (weights/2)*abs(m @ n)**2


def band_db(n, d, order=96):
    m, weights = quadrature(n, order)
    return 10*np.log10(np.sum(weights / abs(m @ d)**2))


def starts(n, basis):
    """First 12 feasible initial points, independent of nonlinear outcomes."""
    h = candidate()
    scale = np.array([h.p, h.q, h.r, h.d][:len(basis)])
    rng = np.random.default_rng(2006)
    count = 0
    for _ in range(20000):
        v = scale*rng.uniform(.05, 1.1, len(scale))
        d = n + v @ basis
        if max(abs(np.roots(d))) < MAX_RADIUS and max(extrema(n, d)[1]) < SEARCH_CAP:
            yield v
            count += 1
            if count == 12:
                return
    raise ArithmeticError('too few feasible starting points')


def local_search(n, basis, initial):
    """Constrain the grid, then add any violating continuous extrema."""
    m, weights = quadrature(n)

    def objective(v):
        y = m @ (n + v @ basis)
        z = weights / abs(y)**2
        grad = -2*(z @ ((m @ basis.T) / y[:, None]).real)/z.sum()
        return np.log(z.sum()), grad

    def margin(v):
        return MAX_RADIUS - max(abs(np.roots(n + v @ basis)))

    grid = np.linspace(0, FS/2, 161)
    v = initial
    for _ in range(20):
        g = matrix(grid)
        floor = abs(g @ n)**2/SEARCH_CAP**2

        def limit(v):
            return abs(g @ (n + v @ basis))**2 - floor

        def jac(v):
            y = g @ (n + v @ basis)
            return 2*(y.conj()[:, None]*(g @ basis.T)).real

        fit = minimize(objective, v, method='SLSQP', jac=True,
                       bounds=[(0., 8.)]*len(v),
                       constraints=[dict(type='ineq', fun=limit, jac=jac),
                                    dict(type='ineq', fun=margin)],
                       options=dict(ftol=1e-12, maxiter=250))
        v = fit.x
        if not fit.success or margin(v) < -1e-8:
            return None
        hz, levels = extrema(n, n + v @ basis)
        add = hz[levels > SEARCH_CAP + 2e-8]
        if not len(add):
            break
        grid = np.r_[grid, add]
    else:
        return None

    # The two observed active interior peaks can be refined by stationarity.
    # At each peak the frequency derivative vanishes. Differentiate with
    # respect to the gains at fixed frequency, then solve for multipliers.
    if np.count_nonzero(abs(levels-SEARCH_CAP) < 1e-5) == 2:
        def residual(t):
            u, multipliers = t[:-2], t[-2:]
            d = n + u @ basis
            hz, gain = extrema(n, d)
            g = matrix(np.sort(hz[np.argsort(gain)[-2:]]))
            constraints = 2*np.log(SEARCH_CAP*abs((g @ d)/(g @ n)))
            grad = 2*((g @ basis.T)/(g @ d)[:, None]).real
            return np.r_[constraints, objective(u)[1] - multipliers @ grad]

        ans = root(residual, np.r_[v, .5, .5], tol=1e-11)
        if np.max(abs(ans.fun)) < 1e-7 and np.all(ans.x[-2:] >= 0):
            v = ans.x[:-2]
    if (np.all((v >= 0) & (v <= 8)) and margin(v) >= 0
            and max(extrema(n, n + v @ basis)[1]) <= CAP):
        return v
    return None


def optimize(name):
    h = candidate()
    fixed = FROZEN[name]
    n, _ = polynomials(h)
    # The CT return is affine in p,q,r,d for fixed w and delay.
    basis = np.array([polynomials(Plant(*v, h.w))[1]-n
                      for v in np.eye(4)[:len(fixed)]])
    fits = [local_search(n, basis, v) for v in starts(n, basis)]
    feasible = [v for v in fits if v is not None]
    if not feasible:
        raise ArithmeticError(f'{name}: no feasible solver result')
    best = min(feasible, key=lambda v: band_db(n, n + v @ basis))
    score = band_db(n, n + best @ basis)
    print(name, 'accepted', len(feasible), 'of', len(fits), 'band dB', score, 'gains', *best)
    if abs(score - band_db(*polynomials(models()[name]))) > 1e-5:
        raise ArithmeticError('search differs from frozen objective by > 0.00001 dB')
    return best


def crossing(fn, nominal, end):
    """First sampled exit from the connected interval around nominal."""
    left = nominal
    for right in np.linspace(nominal, end, 201)[1:]:
        if fn(right) >= 0:
            return brentq(fn, *sorted([left, right])), True
        left = right
    return end, False


def linear(name, h):
    rho = radius(h, .5)
    row = dict(design=name, **asdict(h), rho=rho)
    if rho >= 1:
        return row  # no stable nominal response or interval around nominal
    n, d = polynomials(h)
    hz, levels = extrema(n, d)
    peak = max(levels)
    active = hz[levels >= peak-1e-6]/1e6
    if peak > CAP + 1e-10 or rho > MAX_RADIUS:
        raise ArithmeticError(f'{name}: peak or pole cap exceeded')
    if name in FROZEN and peak < CAP-1e-6:
        raise ArithmeticError(f'{name}: peak cap unexpectedly slack')

    def k_test(k):
        return radius(h, .5, k)-1

    def edge_test(delay):
        return radius(h, delay)-1

    lo, upper = crossing(k_test, 1., .05), crossing(k_test, 1., 2.)
    if not (lo[1] and upper[1]):
        raise ArithmeticError('gain crossing not bracketed')
    early, is_crossing = crossing(edge_test, .5, 0.)
    late, has_late = crossing(edge_test, .5, 1.)
    if not has_late:
        raise ArithmeticError('late crossing not bracketed')
    return dict(**row, band_db=band_db(n, d), peak=peak, peak_db=db(peak),
                peak1_mhz=active[0], peak2_mhz=active[1] if len(active)>1 else None,
                stf_db=db(response(h, .5, TONE)[1]), stf_edge_db=db(response(h, .5, BW)[1]),
                k_lo=lo[0], k_hi=upper[0], k_lo_db=db(lo[0]), k_hi_db=db(upper[0]),
                delay_lo_T=early, delay_lo_crossing=int(is_crossing), delay_hi_T=late)


def trials(name, h, start, phases=PHASES):
    n = START + SAMPLES
    amp = DRIVE * (np.minimum(1., np.arange(n)/START) if start == 'ramp' else 1.)
    for i, phi in enumerate(np.linspace(0, 2*np.pi, phases, endpoint=False)):
        t = run(h, n, amp, TONE, phase=phi)
        row = dict(design=name, start=start, phase_index=i, escaped=int(t.escaped),
                   clocks=len(t.codes), over=t.over)
        if not t.escaped:
            m = metrics(t.codes[START:], TONE)
            row.update(sndr_db=m['sndr_db'], output_db=m['dbfs'])
        yield row


def stats(key, values):
    if not values:
        return {}
    return {key+'_mean': np.mean(values), key+'_sd': np.std(values, ddof=1) if len(values)>1 else None,
            key+'_min': min(values), key+'_max': max(values)}


def summarize(group, reference):
    """SNDR differences use only matching phases completing both runs."""
    def ids(rows):
        return [(r['start'], r['phase_index']) for r in rows]

    if ids(group) != ids(reference) or len(set(ids(group))) != len(group):
        raise ValueError('must align start and phase, once each')
    ok = [r for r in group if not r['escaped']]
    delta = [r['sndr_db']-s['sndr_db'] for r, s in zip(group, reference)
             if not (r['escaped'] or s['escaped'])]
    return dict(design=group[0]['design'], start=group[0]['start'], trials=len(group),
                completed=len(ok), escapes=len(group)-len(ok),
                escapes_by_4096=sum(r['escaped'] and r['clocks'] <= START for r in group),
                total_decisions=sum(r['clocks'] for r in group),
                any_over=sum(r['over']>0 for r in group), total_over=sum(r['over'] for r in group),
                completed_with_over=sum(r['over']>0 for r in ok),
                over_on_completions=sum(r['over'] for r in ok),
                **stats('sndr_db', [r['sndr_db'] for r in ok]),
                paired=len(delta), **stats('vs_no_direct_db', delta))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--optimize', action='store_true', help='rerun local searches before replay')
    if parser.parse_args().optimize:
        for name in FROZEN:
            optimize(name)
    OUT.mkdir(exist_ok=True)
    designs = models()
    dump('retune_linear', [linear(name, h) for name, h in designs.items()])
    records, summary = [], []
    for start in ('abrupt', 'ramp'):
        data = {name: list(trials(name, h, start)) for name, h in designs.items()}
        for rows in data.values():
            records.extend(rows)
            summary.append(summarize(rows, data['retuned_no_direct']))
    dump('retune_phases', records)
    dump('retune_summary', summary)
    plot(designs, records, summary)


def plot(designs, records, summary):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    ink, soft, line = '#142d45', '#476079', '#d7e1e9'
    labels = [('retuned_direct', 'Retuned direct', '#007e73'),
              ('E1', 'E1 direct', '#225db0'),
              ('retuned_no_direct', 'Retuned, no direct path', '#bd4823')]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': ink,
                         'axes.labelcolor': soft, 'axes.edgecolor': line, 'axes.titleweight': 'bold',
                         'axes.titlepad': 12, 'axes.titlesize': 13, 'axes.spines.top': False,
                         'axes.spines.right': False, 'xtick.color': soft, 'ytick.color': soft,
                         'xtick.major.size': 0, 'ytick.major.size': 0, 'axes.axisbelow': True,
                         'grid.color': line, 'grid.linewidth': .7, 'legend.frameon': False})
    fig = plt.figure(figsize=(14, 9))
    fig.text(.055, .948, 'Equal peak NTF gain, different startup behavior', size=22, weight='bold')
    fig.text(.055, .901, 'Half-clock feedback delay   /   640 MHz clock   /   16 levels   /   '
             '4.013 MHz test tone at −4 dB   /   ideal behavioral model', size=11.8, color=soft)
    left = fig.add_axes([.078, .522, .392, .258])
    right = fig.add_axes([.565, .522, .395, .258])
    for ax, (lo, hi), title in [
            (left, (0, 20), 'A    Noise shaping in the signal band'),
            (right, (20, 320), 'B    Both retuned loops peak twice')]:
        freq = np.linspace(lo, hi, 6001)
        z = np.exp(2j*np.pi*freq*1e6/FS)
        for name, label, color in labels:
            n, d = polynomials(designs[name])
            ax.plot(freq, db(np.polyval(n, z)/np.polyval(d, z)), lw=2, color=color, label=label)
        ax.set_title(title, loc='left')
        ax.set(xlim=(lo, hi), xlabel='Frequency  /  MHz', ylabel='NTF magnitude  /  dB')
        ax.grid(axis='y')
    left.set(ylim=(-85, -30), xticks=np.arange(0, 21, 4))
    right.set(ylim=(-56, 20), xticks=np.arange(20, 321, 50))
    right.axhline(db(CAP), color=soft, ls=':', lw=1.)
    right.text(26, 14.4, 'Peak limit   12.04 dB', color=soft, size=9)
    fig.legend(*left.get_legend_handles_labels(), loc='center', bbox_to_anchor=(.51, .853),
               ncols=3, handlelength=3.5, columnspacing=4., fontsize=11)

    observed = fig.add_axes([.158, .14, .335, .188])
    outcomes = fig.add_axes([.565, .14, .355, .188])
    fig.text(.055, .389, 'C    SNDR on completed records', size=13, weight='bold')
    fig.text(.565, .389, 'D    Abrupt starts by phase', size=13, weight='bold')
    total = {(r['design'], r['start']): r for r in summary}
    colors = ['#ccece6', '#6e9ad2', '#ad421e']
    for y, (name, label, color) in enumerate(labels):
        for start, dy in [('abrupt', -.16), ('ramp', .16)]:
            r = total[name, start]
            observed.plot([r['sndr_db_min'], r['sndr_db_max']], [y+dy]*2, color=color, lw=2)
            observed.plot(r['sndr_db_mean'], y+dy, 'o', ms=6, mec=color, mew=1.5,
                          mfc='white' if start == 'abrupt' else color)
        abrupt = [r for r in records if r['design']==name and r['start']=='abrupt']
        cells = [colors[2 if r['escaped'] else int(r['over']>0)] for r in abrupt]
        outcomes.bar(np.arange(PHASES)/PHASES, .70, bottom=y-.35, width=1/PHASES, align='edge',
                     color=cells, edgecolor='white', linewidth=.4)
        outcomes.text(1.015, y, f"{total[name, 'abrupt']['escapes']} / {PHASES}", va='center',
                      weight='bold', size=10, color=ink)
    observed.set(yticks=range(3), yticklabels=[r[1] for r in labels], ylim=(2.5, -.5),
                 xlim=(75, 98), xlabel='SNDR in 20 MHz  /  dB')
    observed.grid(axis='x')
    observed.legend(handles=[Line2D([], [], color=ink, marker='o', mfc=fc, label=label)
                             for fc, label in [('white', 'Abrupt'), (ink, 'Ramp')]],
                    loc='lower left', bbox_to_anchor=(-.02, 1.), ncols=2)
    outcomes.set(xlim=(0, 1), ylim=(2.5, -.5), yticks=[], xticks=[0, .25, .5, .75, 1],
                 xlabel='Start phase  /  cycles')
    outcomes.legend(handles=[Patch(facecolor=c, label=s) for c, s in
                             zip(colors, ['Within range', 'Completed with overrange', 'Escaped'])],
                    loc='lower left', bbox_to_anchor=(-.025, 1.), ncols=3, fontsize=9)
    outcomes.text(1.015, -.6, 'Escapes', color=soft, size=9)
    fig.text(.055, .052, 'C shows means and ranges across completed starts. All three designs '
             'completed all 64 ramped starts. D uses the same row order.', size=10, color=soft)
    fig.text(.055, .026, 'Overrange means |v| > 16/15. Each run allows 4,096 startup clocks '
             'and 32,768 measured clocks. Fixed removal escaped on all starts.', size=10, color=soft)
    Path('figures').mkdir(exist_ok=True)
    fig.savefig('figures/retune.png', dpi=165, facecolor='white', metadata={'Software': 'Matplotlib'})
    plt.close(fig)


if __name__ == '__main__':
    main()
