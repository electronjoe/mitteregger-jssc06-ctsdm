"""Finite-record sensitivity to start phase, tone offset and input noise.

Use the same raw code prefix at every horizon. No feedback rescue, deleted
unsuccessful trials, fitted coefficients or experimental data files required.
"""
import csv
from itertools import combinations
from pathlib import Path

import numpy as np

from engine import BW, FS, RATE, candidate, run
import meter
from study import DRIVE, START, decimate, dump, radius, save

HORIZONS = (START + 32768, START + 262144, 2**21)
LEVELS = (-4., -3., -2., -1., -.6, -.4, 0.)
OFFSETS = (0, -13000, 13000)
TONE = 3.68e6
NOISE_SEED = 6416


def phases(count):
    return np.linspace(0., 2*np.pi, count, endpoint=False)


def prefix_events(t, horizons=HORIZONS):
    """Clock counts include reset decision 0. Guard follows the state update."""
    # Each decision precedes its associated state update, including the last.
    if not t.escaped and len(t.codes) < max(horizons):
        raise ValueError('insufficient trace')
    over = np.abs(t.trace[:, 3]) > 16/15
    if np.count_nonzero(over) != t.over:
        raise ArithmeticError('overload count disagrees with kernel')
    stop = len(t.codes) if t.escaped else None
    return dict(stop_clock=stop,
                first_over_clock=int(over.argmax()) + 1 if t.over else None,
                **{f'over_{n}': np.count_nonzero(over[:n]) for n in horizons})


def stopped(row, n):
    return row['stop_clock'] is not None and row['stop_clock'] <= n


def summarize_prefixes(rows, horizons=HORIZONS):
    for n in horizons:
        stopped_n = [r for r in rows if stopped(r, n)]
        survivors = [r for r in rows if not stopped(r, n)]
        yield dict(clocks=n, trials=len(rows), escapes=len(stopped_n),
                   escapes_by_4096=sum(stopped(r, min(n, START)) for r in rows),
                   any_over=sum(r[f'over_{n}'] > 0 for r in rows),
                   completed_with_over=sum(r[f'over_{n}'] > 0 for r in survivors),
                   total_over=sum(r[f'over_{n}'] for r in rows),
                   total_decisions=sum(min(n, r['stop_clock'] or n) for r in rows))


def overload():
    g = candidate()
    rows, summary = [], []
    n = max(HORIZONS)
    ramp = np.minimum(1., np.arange(n)/START)
    for level in LEVELS:
        for start, envelope in [('abrupt', 1.), ('ramp', ramp)]:
            amp = 10**(level/20) * envelope
            group = []
            for i, phi in enumerate(phases(64)):
                t = run(g, n, amp, TONE, phase=phi, record=True)
                group.append(dict(input_db=level, start=start, phase_index=i, **prefix_events(t)))
                del t
            rows.extend(group)
            summary.extend(dict(input_db=level, start=start, **r) for r in summarize_prefixes(group))
    dump('ensemble_stops', rows)
    dump('ensemble_overload', summary)
    return rows, summary


def spread(values, key):
    """Empirical quantiles and arithmetic means of dB values, finite grid only."""
    x = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(x)):
        raise ValueError('undefined metric')
    if not len(x):
        return {}
    q = np.percentile(x, (0, 10, 50, 90, 100))
    return {key+'_'+stat: float(val) for stat, val in
            zip(('min', 'p10', 'median', 'p90', 'max', 'mean', 'sd'),
                (*q, x.mean(), x.std(ddof=1) if len(x) > 1 else None)) if val is not None}


def paired_summary(group, reference):
    """Only compare records with the same phase, frequency, port and length."""
    def identifier(row):
        return tuple(row[k] for k in ('mhz', 'offset_hz', 'path', 'n', 'phase_index'))

    base = {identifier(r): r for r in reference}
    ids = {identifier(r) for r in group}
    if len(ids) != len(group) or len(base) != len(reference) or ids != set(base):
        raise ValueError('unmatched or repeated trials')
    ok = [r for r in group if not r['escaped']]
    deltas = [r['sndr_db'] - base[identifier(r)]['sndr_db'] for r in ok
              if not base[identifier(r)]['escaped']]
    return dict(trials=len(group), escapes=len(group)-len(ok),
                **{k: v for field in ('snr_db', 'sndr_db', 'thd_db', 'enob')
                   for k, v in spread([r[field] for r in ok], field.removesuffix('_db')).items()},
                pairs=len(deltas), higher=sum(d > 0 for d in deltas),
                **spread(deltas, 'delta'))


def score(t, path, n, f):
    """Use FIR lookahead only for the decimated paths."""
    stop = n+START if path == 'raw' else 16*n+START+1024
    escaped = int(t.escaped and len(t.codes) <= stop)
    if escaped:
        return dict(escaped=escaped)
    if len(t.codes) < stop:
        raise ValueError('insufficient record')
    if path == 'raw':
        x, rate = t.codes[START:stop], FS
    else:
        x, rate = decimate(t.codes[:stop], n, path), RATE
    m = meter.analyze(x, rate, f, BW)
    return dict(escaped=escaped, sndr_db=m['sndr_db'], snr_db=m['snr_db'],
                thd_db=m['thd_db'], enob=m['enob'])


def rankings():
    g = candidate()
    models = {'direct': (g, .5), 'coupled': (g.physical(), .5),
              'area': (g.physical(False), .5), 'zero': (candidate(delay=0.), 0.)}
    rows, summary = [], []
    for mhz in (4, 16):
        paths = [('wide', 32768), ('early', 32768)]
        if mhz == 4:
            paths += [('raw', 32768), ('raw', 262144)]
        for offset in OFFSETS:
            f = mhz*1e6 + offset
            ref = {}
            for design, (model, delay) in models.items():
                group = {path: [] for path in paths}
                for i, phi in enumerate(phases(32)):
                    t = run(model, START+16*32768+1024, DRIVE, f, phase=phi, delay=delay)
                    for path, n in paths:
                        keys = dict(mhz=mhz, offset_hz=offset, design=design, path=path, n=n)
                        row = dict(**keys, phase_index=i, **score(t, path, n, f))
                        rows.append(row)
                        group[path, n].append(row)
                if design == 'direct':
                    ref = group
                for (path, n), trials in group.items():
                    summary.append(dict(mhz=mhz, offset_hz=offset, design=design, path=path,
                                        n=n, **paired_summary(trials, ref[path, n])))
    dump('ensemble_trials', rows)
    dump('ensemble_summary', summary)
    return rows, summary


def delay_scan():
    """Count escapes even for linearly unstable loops at the short horizon."""
    g = candidate()
    rows = []
    for name, h in [('direct', g), ('coupled', g.physical())]:
        for edge in np.arange(10, 31)/40:
            for offset in OFFSETS:
                f = 4e6 + offset
                values, escapes = [], []
                for i, phi in enumerate(phases(32)):
                    t = run(h, HORIZONS[0], DRIVE, f, phase=phi, delay=edge)
                    if t.escaped:
                        escapes.append(str(i))
                    else:
                        values.append(score(t, 'raw', 32768, f)['sndr_db'])
                rows.append(dict(design=name, edge=edge, offset_hz=offset, trials=32,
                                 rho=radius(h, edge), escapes=len(escapes),
                                 escaped_phases=' '.join(escapes), **spread(values, 'sndr')))
    dump('ensemble_delay', rows)


def short_cycle(y, max_lag=64, min_suffix=4096):
    """Return shortest tested lag and prefix before an exact periodic suffix."""
    if min_suffix <= 2*max_lag or len(y) < min_suffix:
        raise ValueError('need a long suffix for this lag search')
    tail = y[-min_suffix:]
    for lag in range(1, max_lag+1):
        if np.array_equal(tail[:-lag], tail[lag:]):
            mismatches = np.flatnonzero(y[:-lag] != y[lag:])
            return lag, int(mismatches[-1]+1) if len(mismatches) else 0
    return None, None


def noise_input(n, i):
    # Assumed pre-loop, white across raw Nyquist. Expected in-band power is
    # 76 dB below the -4 dB reference sine *before* transfer and filtering.
    sigma = DRIVE/np.sqrt(2) * 10**(-76/20) * np.sqrt(FS/(2*BW))
    rng = np.random.default_rng([NOISE_SEED, i])
    return sigma*rng.standard_normal(n)


def tiny_input(g, amp, phi, i, mode, n):
    """The dither control holds both signal and noise constant within a clock."""
    if mode in ('continuous', 'lower_tie'):
        # Saturating midrise ties-down Q(v) = -Q_up(-v). Reflect the whole
        # linear system, including its initial state (zero here).
        sign = -1 if mode == 'lower_tie' else 1
        t = run(g, n, sign*amp, TONE, phase=phi)
        t.codes *= sign
    elif mode in ('held', 'held_noise'):
        x = amp*np.sin(2*np.pi*TONE/FS*np.arange(n) + phi)
        if mode == 'held_noise':
            x += noise_input(n, i)
        t = run(g, n, x, 0., phase=np.pi/2)
    else:
        raise ValueError('unrecognized drive')
    return t


def low_levels():
    g, n = candidate(), 16384
    clocks = START + 16*n + 1024
    rows, summary, dc = [], [], []
    for x in (0., 1e-5, -1e-5):
        t = run(g, clocks, amp=0., dc=x, freq=TONE)
        if t.escaped:
            raise ArithmeticError('DC control escaped')
        y = t.codes[START:-1024]
        lag, prefix = short_cycle(y)
        dc.append(dict(dc=x, mean=float(y.mean()), lag=lag, prefix=prefix,
                       word_x15=np.rint(15*y[-lag:]).astype(int).tolist() if lag else []))
    save('ensemble_dc', dc)
    for level in (-100, -95, -92, -91, -90, -85, -80, -70, -60, -4):
        for mode in ('continuous', 'lower_tie', 'held', 'held_noise'):
            group = []
            for i, phi in enumerate(phases(16)):
                t = tiny_input(g, 10**(level/20), phi, i, mode, clocks)
                row = dict(input_db=level, mode=mode, phase_index=i, escaped=int(t.escaped))
                if not t.escaped:
                    lag, prefix = short_cycle(t.codes[START:-1024])
                    m = meter.analyze(decimate(t.codes, n), RATE, TONE, BW)
                    row.update(lag=lag, prefix=prefix, carrier_db=m['dbfs'])
                    # Retain the original amplitude check without mistaking
                    # noise under the carrier mask for a positive detection.
                    if abs(m['dbfs']-level) < 3:
                        row.update(snr_db=m['snr_db'], sndr_db=m['sndr_db'])
                group.append(row)
            usable = [r for r in group if 'snr_db' in r]
            rows.extend(group)
            summary.append(dict(input_db=level, mode=mode, trials=len(group),
                                escapes=sum(r['escaped'] for r in group),
                                lag4=sum(r.get('lag') == 4 for r in group),
                                accepted=len(usable),
                                **spread([r['snr_db'] for r in usable], 'snr'),
                                **spread([r['sndr_db'] for r in usable], 'sndr')))
    dump('ensemble_low_trials', rows)
    dump('ensemble_low', summary)
    return summary


def slope_bounds(points):
    """Positive slopes for which one straight line intersects every box."""
    x, y, dx, dy = np.array(points, float).T
    if np.any(x[:-1]+dx[:-1] >= x[1:]-dx[1:]):
        raise ValueError('expect strictly ordered disjoint x intervals')
    # A common intercept exists iff every lower bound is <= every upper.
    lo, hi = 0., np.inf
    for i, j in combinations(range(len(x)), 2):
        lo = max(lo, (y[j]-y[i]-dy[i]-dy[j]) / (x[j]-x[i]+dx[i]+dx[j]))
        hi = min(hi, (y[j]-y[i]+dy[i]+dy[j]) / (x[j]-x[i]-dx[i]-dx[j]))
    return [lo, hi] if lo <= hi else None


def display_bias(n, repeats):
    """Single-record statistics for an explicitly hypothetical white trace."""
    rng = np.random.default_rng([NOISE_SEED, n])
    stats = []
    for _ in range(repeats):
        _, p, _, _ = meter.periodogram(rng.standard_normal(n), RATE, beta=17.)
        p = p[7:-6]  # interior bins only
        logp = 10*np.log10(p/p.mean())
        stats.append([logp.mean(), np.median(logp), logp.max()])
    # F_max(x) = (1 - exp(-x))^M only for independent exponential powers.
    medmax = -np.log(-np.expm1(np.log(.5)/len(p)))
    return dict(n=n, bins=len(p), repeats=repeats,
                iid_median_max_db=10*np.log10(medmax),
                **dict(zip(('log_mean_db', 'log_median_db', 'max_db'),
                           np.median(stats, axis=0))))


def metrology():
    with Path('data/anchors.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['series'] == 'snr']
    peak = max(range(len(rows)), key=lambda i: float(rows[i]['y']))
    points = [[float(r[k]) for k in ('x', 'y', 'x_uncertainty', 'y_uncertainty')]
              for r in rows[:peak+1]]
    x, y, dx, dy = np.array(points).T
    gap = (x[-1]-y[-1]) - (x[0]-y[0])
    err = sum(dx[[0, -1]]+dy[[0, -1]])
    result = dict(
        fig17=dict(points=len(x), fit_slope=np.polyfit(x, y, 1)[0],
                   slopes_intersecting_boxes=slope_bounds(points),
                   input_minus_snr_db=list(x-y), endpoint_change_db=gap,
                   endpoint_bounds_db=[gap-err, gap+err]),
        white_noise=dict(seed=NOISE_SEED,
                         bin_log_mean_db=-10*np.euler_gamma/np.log(10.),
                         bin_log_median_db=10*np.log10(np.log(2.)),
                         kaiser=[display_bias(32768, 32), display_bias(2097152, 8)]))
    save('ensemble_metrology', result)


def phase_figure(rows):
    from figures import blue, finish, orange, panel, purple, sheet, soft, teal

    fig = sheet('A single phase can reverse the ranking',
                '32 evenly spaced starts   /   −4 dB input   /   4,096 settling clocks   /   32,768 samples per spectrum', 6.7)
    a = panel(fig, [.076, .235, .39, .51], 'A    Four loops at 4 MHz',
              'Raw SNDR  /  dB', 'Starting phase  /  degrees')
    b = panel(fig, [.56, .235, .39, .51], 'B    One direct loop near 16 MHz',
              'Wide-filter output SNDR  /  dB', 'Starting phase  /  degrees')
    for name, c, label, marker in [('direct', blue, 'Direct', 'o'), ('coupled', teal, 'Pair', 's'),
                                    ('area', orange, 'Area only', '^'), ('zero', purple, 'Zero delay', 'x')]:
        s = [r for r in rows if r['mhz'] == 4 and r['path'] == 'raw' and r['n'] == 32768
             and not r['offset_hz'] and r['design'] == name]
        a.scatter([r['phase_index']*360/32 for r in s], [r.get('sndr_db') for r in s],
                  s=28, color=c, label=label, marker=marker, alpha=.87)
    for offset, c, label, marker in [(0, blue, '16 MHz', 'o'), (-13000, orange, '−13 kHz', '^'),
                                     (13000, teal, '+13 kHz', 'x')]:
        s = [r for r in rows if r['mhz'] == 16 and r['path'] == 'wide'
             and r['offset_hz'] == offset and r['design'] == 'direct']
        b.scatter([r['phase_index']*360/32 for r in s], [r.get('sndr_db') for r in s],
                  s=30, color=c, label=label, marker=marker, alpha=.87)
    for ax in [a, b]:
        ax.set(xlim=(-10, 360), xticks=np.arange(0, 360, 45))
        ax.margins(y=.17)
        ax.legend(loc='upper center', ncols=4, handletextpad=.3, columnspacing=1.4)
    fig.text(.076, .095, 'At 4 MHz, all four medians lie within 0.3 dB.', color=soft, fontsize=11)
    fig.text(.56, .095, 'Detuning sharply reduces the spread in this example.', color=soft, fontsize=11)
    finish(fig, 'ensemble', 'Raw rate 640 MS/s at left. Decimated rate 40 MS/s at right. The two panels use different record durations and vertical scales.')


def overload_figure(rows, summary):
    from figures import blue, finish, ink, line, orange, panel, sheet, soft, teal

    fig = sheet('The loop can overload long before it hits the state limit',
                '3.68 MHz   /   direct loop without protection   /   64 starting phases   /   abrupt or linear rise over 4,096 clocks', 7.2)
    a = panel(fig, [.09, .22, .38, .525], 'A    Outcome by 2,097,152 clocks',
              'Input level  /  dB', 'Starting phases')
    a.grid(False)
    for j, level in enumerate(LEVELS):
        for start, dy, label in [('abrupt', -.18, 'A'), ('ramp', .18, 'R')]:
            r, = [r for r in summary if r['clocks'] == HORIZONS[-1]
                  and r['input_db'] == level and r['start'] == start]
            a.text(-1, j+dy, label, ha='right', va='center', color=soft, fontsize=9)
            left = 0
            for count, c, title in [(r['escapes'], orange, 'Stopped'),
                                    (r['completed_with_over'], blue, 'Overload only'),
                                    (r['trials']-r['escapes']-r['completed_with_over'], line, 'Neither')]:
                a.barh(j+dy, count, height=.3, left=left, color=c,
                       label=title if not j and start == 'abrupt' else None)
                if count >= 4:
                    a.text(left+count/2, j+dy, str(count), ha='center', va='center',
                           fontsize=8.5, color=ink if c == line else 'white')
                left += count
    a.set(yticks=range(len(LEVELS)), yticklabels=[f'{v:g}' for v in LEVELS],
          xticks=range(0, 65, 16), xlim=(-4, 64), ylim=(len(LEVELS)-.55, -.45))
    a.legend(loc='lower center', bbox_to_anchor=(.5, 1.09), ncols=3)
    a.set_title('A    Outcome by 2,097,152 clocks', loc='left', pad=8)
    b = panel(fig, [.56, .22, .39, .525], 'B    Later stops at −0.4 dB',
              'Cumulative stops  /  64 phases', 'Elapsed clocks, including startup')
    b.set_xscale('log')
    b.set(xlim=(8, 3.5e6), xticks=[10, 100, 1000, 10000, 100000, 1000000],
          xticklabels=['10', '100', '1k', '10k', '100k', '1M'], ylim=(-2, 71),
          yticks=range(0, 65, 8))
    for n in HORIZONS:
        b.axvline(n, color=soft, ls=':', lw=1)
    for start, color, title in [('abrupt', orange, 'A   Abrupt'), ('ramp', teal, 'R   Ramp')]:
        times = sorted(r['stop_clock'] for r in rows if r['start'] == start
                       and r['input_db'] == -.4 and r['stop_clock'] is not None)
        b.step([8, *times, HORIZONS[-1]], [0, *range(1, len(times)+1), len(times)],
               where='post', color=color, label=title)
        for n in HORIZONS:
            count = np.searchsorted(times, n, side='right')
            b.scatter(n, count, s=40, color=color, zorder=4)
            b.annotate(str(count), (n, count), xytext=(-17, 8) if start == 'abrupt' else (3, -13),
                       textcoords='offset points', weight='bold', color=color)
    b.legend(loc='lower center', bbox_to_anchor=(.5, 1.09), ncols=2)
    b.set_title('B    Later stops at −0.4 dB', loc='left', pad=8)
    fig.text(.09, .088, 'A = abrupt   /   R = ramp', color=soft, fontsize=10.5)
    fig.text(.56, .088, 'Dotted lines mark 36,864, 266,240 and 2,097,152 clocks.', color=soft, fontsize=10.5)
    finish(fig, 'ensemble_overload', 'Overload means |flash input| > 16/15. A stop means a state exceeded 32 in magnitude or became nonfinite. A run can overload many times before it stops.')


def main():
    for directory in ('figures', 'results'):
        Path(directory).mkdir(exist_ok=True)
    print('Phase and detuning comparisons', flush=True)
    phase_figure(rankings()[0])
    print('Overload and escape prefixes', flush=True)
    overload_figure(*overload())
    print('Delay, low-level and display sensitivities', flush=True)
    delay_scan()
    low_levels()
    metrology()


if __name__ == '__main__':
    main()
