"""Fig. 14 consistency check and a separate equal-RMS timing experiment.

The sparse values in data/clock.csv are from the public review of a04a3a0,
appendix item 8. They describe a simulation. See docs/clock.md for scope.
"""
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.signal import lfilter
from scipy.special import exprel

from engine import FS, candidate, run
from report import one, read, subset
from study import DRIVE, OUT, SEEDS, START, dump, metrics, save

LENGTHS = (32768, 131072)
TONES = (4e6, 4.013e6)
PHASES = np.arange(4)*np.pi*(3-np.sqrt(5)) % (2*np.pi)
POLE = .995
PERIOD_FS = 1e15/FS  # femtoseconds per nominal clock


def readings():
    return np.loadtxt('data/clock.csv', delimiter=',', skiprows=1).T


def power_below(points, offset):
    """Integral of linear SSB power density from the first point to offset (Hz).

    Each segment follows P(f) = P(a)*(f/a)**s. The exprel form includes
    the logarithmic limit at s = -1 and works for an array of cutoffs.
    """
    hz, db = points
    f = np.asarray(offset)
    if not (np.all(np.isfinite(points)) and hz[0] > 0 and np.all(np.diff(hz) > 0)
            and np.all((hz[0] <= f) & (f <= hz[-1]))):
        raise ValueError('require increasing positive anchors and in-range cutoff')
    span = np.log(hz[1:]/hz[:-1])
    scale = hz[:-1]*10**(db[:-1]/10)
    exponent = 1 + np.log(10)*np.diff(db)/(10*span)
    prefix = np.r_[0., np.cumsum(scale*span*exprel(exponent*span))]
    i = np.searchsorted(hz[1:], f, side='left')
    width = np.log(f/hz[i])
    return prefix[i] + scale[i]*width*exprel(exponent[i]*width)


def rms_fs(points, lo, hi):
    if lo >= hi:
        raise ValueError('integration limits must increase')
    band = np.diff(power_below(points, [lo, hi]))[0]
    return np.sqrt(2*band)*PERIOD_FS/(2*np.pi)


def integration(points):
    hz, db = points
    lo, hi = hz[[0, -1]]
    if hi != FS/2:
        raise ValueError('expected a highest offset of one half clock rate')
    anchors = subset(read('data/anchors'), series='pll')
    reported = float(one(read('data/parameters'), id='jitter')['value'])
    shift, = {float(r['y_uncertainty']) for r in anchors}
    residuals = [np.interp(np.log(float(r['x'])*1e3), np.log(hz), db)-float(r['y'])
                 for r in anchors]
    sigma = rms_fs(points, lo, hi)

    # Adjacent edge differences weight high offsets more heavily. Integrate
    # this extra weighting separately from the analytic phase-noise integral.
    def weighted(f):
        density = 10**(np.interp(np.log(f), np.log(hz), db)/10)
        return density * 4*np.sin(np.pi*f/FS)**2

    diff_power = quad(weighted, lo, hi, points=hz[1:-1], epsabs=0., epsrel=1e-11)[0]
    ratio = diff_power/power_below(points, hi)
    return dict(source='reviews/2026-12-13-a04a3a0.md, appendix 8, coarse Fig. 14 simulation',
                points=len(hz), clock_hz=FS, low_hz=lo, high_hz=hi,
                rms_fs=sigma, below_10mhz_fs=rms_fs(points, lo, 10e6),
                above_10mhz_fs=rms_fs(points, 10e6, hi),
                through_100mhz_fs=rms_fs(points, lo, 100e6),
                reported_fs=reported, shift_db=shift,
                shift_low_fs=sigma*10**(-shift/20), shift_high_fs=sigma*10**(shift/20),
                max_anchor_disagreement_db=max(abs(x) for x in residuals),
                lag1_correlation=1-ratio/2, adjacent_difference_fs=sigma*np.sqrt(ratio),
                equal_rms_difference_fs=reported*np.sqrt(ratio),
                equal_rms_white_excess_db=10*np.log10(2/ratio),
                one_pole_corner_hz=FS/np.pi*np.arcsin((1-POLE)/(2*np.sqrt(POLE))),
                records=[dict(n=n, bin_hz=FS/n, synthesis_bin_hz=FS/(n+START),
                              omitted_power_fraction=power_below(points, FS/(2*(n+START)))
                              /power_below(points, hi)) for n in LENGTHS])


def shaping_filter(points, clocks):
    """Real FFT gains for white noise. Match expected power in each bin."""
    if clocks % 2:
        raise ValueError('require an even clock count')
    boundaries = (np.arange(clocks//2)+.5)*(FS/clocks)
    masses = np.diff(power_below(points, np.r_[boundaries, FS/2]))
    # A real Nyquist coefficient has no negative-frequency partner.
    masses[-1] *= 2
    return np.r_[0., np.sqrt(masses/masses.mean())]


def histories(innovation, gain, target_fs):
    """Center and normalize *retained* timing histories, in clock periods."""
    for name, values in [
            ('white', innovation),
            ('pole', lfilter([1.], [1., -POLE], innovation)),
            ('fig14', np.fft.irfft(np.fft.rfft(innovation)*gain))]:
        x = values[START:]
        yield name, (values-x.mean())*(target_fs/PERIOD_FS/x.std())


def timing_stats(x):
    fs = x[START:]*PERIOD_FS
    return dict(rms_fs=np.sqrt(np.mean(fs**2)), lag1=np.corrcoef(fs[:-1], fs[1:])[0, 1],
                difference_fs=np.sqrt(np.mean(np.diff(fs)**2)))


def trials(points, target_fs, lengths=LENGTHS, tones=TONES, phases=PHASES, seeds=SEEDS):
    """Cross fixed phase and seed grids. Run each distinct quiet case once."""
    g = candidate()
    for n in lengths:
        clocks = n+START
        gain = shaping_filter(points, clocks)
        quiet = {}

        def trial(tone, phase, seed, shape, path, edge=None, sample=None):
            t = run(g, clocks, DRIVE, tone, phase=phase, edge=edge, sample=sample)
            sndr = None if t.escaped else metrics(t.codes[START:], tone)['sndr_db']
            if path == 'quiet':
                quiet[tone, phase] = sndr
            base = quiet[tone, phase]
            loss = None if base is None or sndr is None else base-sndr
            return dict(n=n, tone_hz=tone, phase_rad=phase, seed=seed, shape=shape, path=path,
                        clocks=len(t.codes), escaped=int(t.escaped), sndr_db=sndr, loss_db=loss)

        for tone in tones:
            for phase in phases:
                yield trial(tone, phase, None, 'none', 'quiet')
        for seed in seeds:
            # Prefixes match across lengths before filtering and normalization.
            def draw(key):
                return dict(histories(np.random.default_rng(key).normal(size=clocks),
                                      gain, target_fs))

            other = draw([seed, 1])
            for shape, x in draw(seed).items():
                stats = timing_stats(x)
                for path, edge, sample in [('edge', x, None), ('aperture', None, x),
                                           ('shared', x, x), ('independent', x, other[shape])]:
                    cross = None if edge is None or sample is None else np.corrcoef(
                        edge[START:], sample[START:])[0, 1]
                    for tone in tones:
                        for phase in phases:
                            row = trial(tone, phase, seed, shape, path, edge, sample)
                            yield dict(row, **stats, edge_aperture_corr=cross)


def summarize(rows):
    groups = defaultdict(list)
    keys = ('n', 'tone_hz', 'shape', 'path')

    # Match white and filtered runs by stimulus, observation and random stream.
    def pair(r):
        return r['n'], r['tone_hz'], r['path'], r['phase_rad'], r['seed']

    white = {}
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
        if r['shape'] == 'white':
            white[pair(r)] = r['sndr_db']
    for key, group in groups.items():
        row = dict(zip(keys, key), trials=len(group), escapes=sum(r['escaped'] for r in group))
        for metric in ('sndr_db', 'loss_db'):
            v = [r[metric] for r in group if r[metric] is not None]
            if v:
                row['mean_'+metric] = np.mean(v)
                row['sd_'+metric] = np.std(v, ddof=1) if len(v) > 1 else None
                row['min_'+metric], row['max_'+metric] = min(v), max(v)
        if key[-1] != 'quiet':
            for metric in ('lag1', 'difference_fs'):
                row['mean_'+metric] = np.mean([r[metric] for r in group])
        if row['shape'] in ('pole', 'fig14'):
            gains = [r['sndr_db']-white[pair(r)] for r in group
                     if r['sndr_db'] is not None and white.get(pair(r)) is not None]
            row.update(white_pairs=len(gains), better_than_white=sum(v > 0 for v in gains),
                       mean_over_white_db=np.mean(gains) if gains else None,
                       sd_over_white_db=np.std(gains, ddof=1) if len(gains) > 1 else None)
        yield row


def plot(points, info, summary):
    from figures import blue, finish, ink, orange, panel, sheet, soft, teal

    f = sheet('How the clock spectrum changes the timing test',
              'A   Simulated clock, coarse readings from the review'
              '                  B   Ideal direct E1, 4 MHz at −4 dB, 131,072 raw samples', 6.8)
    a = panel(f, [.075, .21, .39, .56], 'A    Integrated from 100 Hz',
              'RMS time error  /  fs', 'Upper offset  /  Hz')
    offsets = np.geomspace(info['low_hz'], info['high_hz'], 1000)
    total = np.sqrt(2*power_below(points, offsets))*PERIOD_FS/(2*np.pi)
    factor = 10**(info['shift_db']/20)
    a.fill_between(offsets, total/factor, total*factor, color=teal, alpha=.15,
                   label=f"±{info['shift_db']:g} dB on all readings")
    a.plot(offsets, total, color=teal, label='Fig. 14 estimate')
    a.axhline(info['reported_fs'], color=ink, ls='--', lw=1.3, label='Reported RMS')
    a.set(xscale='log', xlim=(offsets[0], offsets[-1]*1.12), ylim=(0, 455),
          xticks=[100, 1e3, 1e4, 1e5, 1e6, 1e7, offsets[-1]],
          xticklabels=['100', '1k', '10k', '100k', '1M', '10M', '320M'],
          yticks=np.arange(0, 401, 100))
    a.scatter(offsets[-1], total[-1], color=teal, s=30, zorder=5)
    a.annotate(f"{total[-1]:.0f} fs", (offsets[-1], total[-1]), xytext=(-4, -36),
               textcoords='offset points', ha='right', color=teal, weight='bold')
    a.legend(loc='upper left', bbox_to_anchor=(0., .855))

    b = panel(f, [.56, .21, .395, .56], 'B    Timing normalized to 400 fs RMS',
              'SNDR loss from quiet  /  dB', 'Perturbed clock events')
    paths = ('aperture', 'edge', 'shared', 'independent')
    b.axhline(0, color=soft, ls=':', lw=1)
    for shape, shift, name, color, mark in [
            ('pole', -.21, 'One pole', blue, 's'), ('fig14', 0, 'Fig. 14 shape', teal, 'o'),
            ('white', .21, 'White', orange, '^')]:
        group = {r['path']: r for r in summary if r['n'] == LENGTHS[-1] and
                 r['tone_hz'] == TONES[0] and r['shape'] == shape}
        b.errorbar(np.arange(4)+shift, [group[p]['mean_loss_db'] for p in paths],
                   yerr=[group[p]['sd_loss_db'] for p in paths],
                   fmt=mark, ms=7, color=color, capsize=4, lw=1.5, label=name)
    b.set(xlim=(-.52, 3.52), xticks=np.arange(4), ylim=(-.8, 2.9),
          xticklabels=['Aperture', 'DAC edge', 'Both, shared', 'Both, separate'])
    b.legend(ncols=3, loc='upper center', columnspacing=1.3)
    finish(f, 'clock', 'A   The band shows a common reading shift.     B   Mean ± one sample SD'
           ' across four start phases and four seeds. Positive loss means lower SNDR.')


def main():
    OUT.mkdir(exist_ok=True)
    Path('figures').mkdir(exist_ok=True)
    points = readings()
    info = integration(points)
    rows = list(trials(points, info['reported_fs']))
    summary = list(summarize(rows))
    save('clock', info)
    dump('clock_runs', rows)
    dump('clock_summary', summary)
    plot(points, info, summary)


if __name__ == '__main__':
    main()
