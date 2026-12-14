"""Forced E1 transconductors. Run from the repository root with python -m phase4.gm."""
import argparse
import csv
from dataclasses import dataclass, replace
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from scipy.linalg import expm

from formal.ctsdm_bound import E1

P, Q, O, W2, D = map(float, E1)
W = math.sqrt(W2)
T = 1_562_500_000  # attoseconds, integer to avoid cancellation on narrow ramps
PS = 1_000_000
LIMIT = 1e-5
OUT = Path('results/phase4')
OBS = ('x1', 'x2_direct', 'x3_direct', 'x2_pair', 'x3_pair', 'summer', 'pair_minus_direct')
SHUNT = (1, 4, 6, 8, 9, 12, 14, 18)  # successive close/open times in half-clocks
SWITCH_WORDS = (15, 0, 13, 1, 5, 12, 2, 14, 7, 8)


def level(j):
    if j is None:
        return 0.0  # unavailable reset level
    if type(j) is not int or not 0 <= j <= 15:
        raise ValueError('Expected an integer population from 0 to 15')
    return (2*j-15)/15


@dataclass(frozen=True)
class Test:
    label: str
    words: tuple = (15, 15, 15)
    prev: int | None = None
    initial: tuple = (0., 0., 0.)  # reference x1,x2,x3
    match: bool = True
    analog: float = 0.
    fault: str = ''
    ramp_fs: float = 1.
    step_ps: float = .2
    method: str = 'trap'
    aperture_ps: int = 0
    skew_ps: int = 0
    pole_ps: int = 0
    shunt: int = 0      # T/tau, zero means disconnected
    halves: bool = False
    pulse: bool = False
    splits: int = 10

    def samples(self):
        start = T//2 if self.halves else T
        return list(range(start, len(self.words)*T+1, start))

    def times(self):
        return [s+self.aperture_ps*PS for s in self.samples()]


def pwl(node, old, words, first, width, splits):
    """Circuit stimulus constructed as a PWL voltage with exact endpoint levels."""
    points = [f'V{node} {node} 0 PWL(0 {old:.17g}']
    for n, j in enumerate(words):
        new = level(j)
        if new != old:
            lo = first+n*T-width//2
            if width % splits:
                raise ValueError('PWL knots must be whole attoseconds')
            for i in range(splits+1):
                y = ((splits-i)*old+i*new)/splits
                points.append(f'+ {lo+width*i//splits}e-18 {y:.17g}')
        old = new
    return '\n'.join(points)+')' if len(points) > 1 else f'V{node} {node} 0 {old:.17g}'


def deck(c):
    """Physical x2 capacitors. Zero-volt ammeters read currents *into* each node."""
    h = level(c.prev)
    x, d2, d3 = c.initial
    if c.fault not in ('', 'area', 'reverse', 'omit', 'combined'):
        raise ValueError(c.fault)
    width = round(c.ramp_fs*1000)
    a = pwl('a', h, c.words, T//2, width, c.splits)
    b = pwl('raw', h, c.words, T+c.skew_ps*PS, width, c.splits)
    if c.pole_ps:
        b += f'\nRlag raw b 1k\nClag b 0 {c.pole_ps}f ic={h:.17g}'
    else:
        b += '\nEbuf b 0 raw 0 1'
    gains = ('db=0 early={2*d} copy={2*d}' if c.fault == 'area'
             else 'db={d*w2} early={d*w*cos(w/2)/sin(w/2)} copy={d*w/sin(w/2)}')
    ordinary = '0' if c.fault == 'omit' else 'ord'
    sign = '-' if c.fault == 'reverse' else ''
    pc2 = 'ic={sd+(early-copy)*old-db*sx}' if c.match else 'ic={sd}'
    pc3 = 'ic={sy-d*old}' if c.match else 'ic={sy}'
    switch = ''
    if c.shunt:
        sweep = '\n'.join(f'+ {k*T//2-500}e-18 {i%2} {k*T//2+500}e-18 {1-i%2}'
                          for i, k in enumerate(SHUNT))
        switch = f"""Vgate gate 0 PWL(0 0
{sweep})
.model bypass sw(ron={{1/({c.shunt}*gm)}} roff=1e15 vt=0.5 vh=0)
"""
        if c.fault == 'combined':
            switch += """Edest ed 0 x 0 {-q}
Epest ep 0 x 0 {-(q+db)}
Sd d2 ed gate 0 bypass off
Sp p2 ep gate 0 bypass off"""
        else:
            switch += """Sd d2 0 gate 0 bypass off
Sp p2 0 gate 0 bypass off"""
    extra = ' i(vi1) i(vi2) i(vi3)' if c.pulse else ''
    return f"""E1 forced current probe {c.label}
.param gm=1m cap=1.5625p p=0.6131436144012371 q=1.6875583496182172
.param ord=2.3212912842376277 w2=0.023131885315053186 d=0.9614542784091373
.param w={{sqrt(w2)}} {gains}
.param sx={x:.17g} sd={d2:.17g} sy={d3:.17g} old={h:.17g}
Vu u 0 {c.analog:.17g}
{a}
{b}
Cx x 0 {{cap}} ic={{sx}}
Gu 0 x u 0 {{gm}}
G1 n1 0 a 0 {{gm}}
Vi1 n1 x 0
* External summer
Cd2 d2 0 {{cap}} ic={{sd}}
Gdx 0 d2 x 0 {{gm*p}}
Gdr d2 0 d3 0 {{gm*w2}}
Cd3 d3 0 {{cap}} ic={{sy}}
Gdd 0 d3 d2 0 {{gm}}
Gdf 0 d3 x 0 {{gm*q}}
Gda d3 0 a 0 {{gm*ord}}
Esum summer d3 a 0 {{-d}}
* Paired path
Cp2 p2 0 {{cap}} {pc2}
Gpx 0 p2 x 0 {{gm*p}}
Gpr p2 0 p3 0 {{gm*w2}}
Cp3 p3 0 {{cap}} {pc3}
Gpp 0 p3 p2 0 {{gm}}
Gpf 0 p3 x 0 {{gm*(q+db)}}
G2 n2 0 a 0 {{gm*({ordinary}+early)}}
Vi2 n2 p3 0
G3 0 n3 b 0 {{{sign}gm*copy}}
Vi3 n3 p3 0
{switch}
.save v(x) v(d2) v(d3) v(p2) v(p3) v(summer){extra}
.options method={c.method} maxord=2 reltol=1e-10 abstol=1e-15 vntol=1e-12 chgtol=1e-21
.tran {c.step_ps:g}p {len(c.words)*T+T//16}e-18 0 {c.step_ps:g}p uic
.end
"""


def raw(path):
    """Read only the requested real-valued binary vectors. No .meas rounding."""
    with path.open('rb') as f:
        head = []
        while (line := f.readline()) != b'Binary:\n':
            if not line or len(head) > 100:
                raise ValueError('Expected a binary ngspice transient')
            head.append(line.decode().strip())
        start = f.tell()
    names = [line.split()[1] for line in head[head.index('Variables:')+1:]]
    count = int(next(x.split(':')[1] for x in head if x.startswith('No. Points:')))
    data = np.memmap(path, dtype='=f8', mode='r', offset=start, shape=(count, len(names)))
    dt = np.diff(data[:, names.index('time')])
    if len(set(names)) != len(names) or not np.isfinite(data).all() or np.any(dt < 0):
        raise ValueError('Invalid transient data')
    # At a PWL knot ngspice can emit successive steps at the same binary64
    # time. Preserve the last row only if the full span is negligible in SI.
    dup = np.flatnonzero(dt == 0)
    if len(dup):
        for group in np.split(dup, np.flatnonzero(np.diff(dup) > 1)+1):
            if np.ptp(data[group[0]:group[-1]+2], axis=0).max() > 1e-12:
                raise ValueError('Ambiguous equal-time samples')
        data = np.delete(data, dup, axis=0)
    return dict(zip(names, data.T, strict=True))


def simulate(c):
    with tempfile.TemporaryDirectory(dir='.build') as folder:
        net = Path(folder, 'gm.cir')
        net.write_text(deck(c))
        run = subprocess.run(['ngspice', '-n', '-b', '-r', 'transient.raw', net.name],
                             cwd=folder, text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=120)
        if run.returncode or re.search('error|aborted|timestep too small', run.stdout, re.I):
            raise RuntimeError(f'{c.label}: {run.stdout[:1800]}')
        wave = raw(Path(folder, 'transient.raw'))
        times = wave['time']
        need = np.array(c.times())*1e-18
        if times[0] > min(need) or times[-1] < max(need):
            raise RuntimeError(f'{c.label}: incomplete transient')
        values = [np.interp(need, times, wave[f'v({name})'])
                  for name in ('x', 'd2', 'd3', 'p2', 'p3', 'summer')]
        obs = np.column_stack(values + [values[4]-values[5]])
        return obs, pulse_table(c, wave) if c.pulse else []


def gains(fault):
    """Alternative split of the total early current using the ordinary adjustment."""
    if fault == 'area':
        return Q, O+2*D, 2*D
    j = D*W/math.sin(W/2)
    r = (0. if fault == 'omit' else O) - D*W*math.tan(W/4)
    return Q+D*W2, r+j, -j if fault == 'reverse' else j


@lru_cache(maxsize=256)
def transition(ticks, damping, fault, pole_ps):
    # Matrix state x, v, y, V, Y, delayed pole, a, b, u, delta_a, delta_b.
    # Reference coordinates v,V include feedforward. Final two entries are
    # changes over the interval, avoiding division by a sub-femtosecond time.
    q, early, copy = gains(fault)
    op = np.zeros((11, 11))
    op[0, 6], op[0, 8] = -1., 1.
    for i, k, gain in ((1, Q, O), (3, q, early)):
        op[i, 0] = P + (0 if fault == 'combined' else damping*k)
        op[i, i], op[i, i+1] = -damping, -W2
        op[i, 6], op[i, 8] = -k, k
        op[i+1, i], op[i+1, 6] = 1., -gain
    if pole_ps:
        rate = T/(PS*pole_ps)
        op[5, 5], op[5, 7], op[4, 5] = -rate, rate, copy
    else:
        op[4, 7] = copy
    op *= ticks/T
    op[6, 9], op[7, 10] = 1., 1.
    return expm(op)[:6]


def reference(c, ideal=False):
    """Events in integer attoseconds, exact linear flow up to binary64 error."""
    h = level(c.prev)
    x, d2, d3 = c.initial
    q, _, _ = gains(c.fault)
    v = d2+Q*x
    vp = v-D*W*math.tan(W/4)*h if c.match else d2+q*x
    state = np.array([x, v, d3, vp, d3-D*h if c.match else d3, h])
    width = 0 if ideal else round(c.ramp_fs*1000)
    levels = [h]+[level(j) for j in c.words]
    stops = set(c.times())
    events = {0, *stops}
    shifts = [T//2, T+(0 if ideal else c.skew_ps*PS)]
    for start in shifts:
        for n in range(len(c.words)):
            mid = n*T+start
            events.update((mid-width//2, mid+width//2))
    gates = [k*T//2 for k in SHUNT] if c.shunt else []
    events.update(gates)
    knots = sorted(t for t in events if 0 <= t <= max(stops))

    def drive(t, start):
        k, offset = divmod(t-start+width//2, T)
        if k < 0:
            return h
        if k >= len(c.words):
            return levels[-1]
        if offset < width:
            return levels[k] + offset/width*(levels[k+1]-levels[k])
        return levels[k+1]

    out = []
    for lo, hi in zip(knots, knots[1:]):
        damping = c.shunt * (sum(t <= lo for t in gates) % 2)
        F = transition(hi-lo, damping, c.fault, 0 if ideal else c.pole_ps)
        a, b = [drive(lo, start) for start in shifts]
        aa, bb = [drive(hi, start) for start in shifts] if width else (a, b)
        state = F @ np.r_[state, a, b, c.analog, aa-a, bb-b]
        if hi in stops:
            x, v, y, vp, yp, _ = state
            direct = y-D*drive(hi, shifts[0])
            out.append([x, v-Q*x, y, vp-q*x, yp, direct, yp-direct])
    return np.array(out)


def pulse_table(c, wave):
    """Integrate the piecewise-linear interpolation on the adaptive time mesh."""
    def window(t, i, center, lo, hi):
        if lo < t[0] or hi > t[-1]:
            raise ValueError('incomplete charge window')
        region = slice(np.searchsorted(t, lo, side='right'), np.searchsorted(t, hi))
        u = np.r_[lo, t[region], hi]-center
        v = np.r_[np.interp(lo, t, i), i[region], np.interp(hi, t, i)]
        return u, v

    ticks_ps = wave['time']*1e12
    clk = T/PS
    _, early, copy = gains('')
    rows = []
    for name, weight, edge in [('vi1', -1., .5), ('vi2', -early, .5), ('vi3', copy, 1.)]:
        i = wave[f'i({name})']*1e3  # mA times ps gives fC
        for n, j in enumerate(c.words):
            new = weight*level(j)
            old = weight*level(c.words[n-1] if n else c.prev)
            if old == new:
                continue
            t0 = (n+edge)*clk
            t, z = window(ticks_ps, i, t0, t0-.25*clk, t0+.25*clk)
            h, tail = window(ticks_ps, i, t0, t0+.25*clk, t0+.75*clk)
            di = z-z[0]
            if abs(z[0]-old) > .001 or abs(tail[-1]-new) > .001:
                raise ArithmeticError('unresolved drive levels')
            q = np.trapezoid(di, t)
            if abs(q) < .001:
                raise ArithmeticError('unresolved incremental charge')
            # Exact first moment of affine current between successive samples.
            m = np.trapezoid(t*di, t)-np.sum(np.diff(t)**2*np.diff(di))/6
            qhalf = (new-old)*clk/2
            rows.append(dict(case=c.label, n=n, dac=int(name[-1]), j=j,
                             pre_mA=z[0], settled_mA=new, total_fC=np.trapezoid(z, t),
                             incremental_fC=q, centroid_ps=m/q, tail_fC=np.trapezoid(tail-new, h),
                             signed_half_clock_fC=qhalf, relative_to_ideal=(q-qhalf/2)/qhalf,
                             centroid_minus_ideal_ps=m/q-clk/8))
    return rows


def suite():
    for a in range(16):
        for b in range(16):
            yield Test(f't{a:02}_{b:02}', (b,), prev=a)
    for n in (1, 2, 4, 8, 10, 20):
        yield Test(f'rails_{n}', (15, 0)*32, splits=n)
    yield Test('preload', (2, 15, 10), prev=8, initial=(.25, -.5, .125))
    yield Test('cold_match', prev=8)
    yield Test('cold_zero', prev=8, match=False)
    yield Test('step')
    yield Test('analog', analog=1.)
    for f in ('reverse', 'omit', 'area'):
        yield Test(f, fault=f)
    for label, args in [('short', dict(ramp_fs=.1)), ('one_ps', dict(ramp_fs=1000)),
                        ('long', dict(ramp_fs=20000)), ('fine', dict(step_ps=.1)),
                        ('coarse', dict(step_ps=.4)), ('gear', dict(method='gear')),
                        ('early_sample', dict(aperture_ps=-2)), ('late_sample', dict(aperture_ps=2))]:
        yield Test(label, **args)
    for ratio in (0, 16, 2):
        base = Test(f'shunt{ratio}', SWITCH_WORDS, shunt=ratio, halves=True)
        yield base
        yield replace(base, label=base.label+'_fine', step_ps=.1)
    yield Test('combined', SWITCH_WORDS, shunt=16, halves=True, fault='combined')
    for name, ramp, shift, pole in [('pulse', 1, 0, 0), ('wide', 20000, 0, 0),
                                    ('advance', 20000, -2, 0), ('delay', 20000, 2, 0),
                                    ('pole', 20000, 0, 40)]:
        base = Test(name, (15, 0, 15, 15), pulse=True, ramp_fs=ramp, skew_ps=shift, pole_ps=pole)
        yield base
        yield replace(base, label=name+'_fine', step_ps=.1)


def holdout():
    path = Path(__file__).with_name('words.csv')
    with path.open(newline='') as f:
        rows = list(csv.reader(f))
    if rows[0] != ['j'] or len(rows) != 65 or any(len(row) != 1 for row in rows):
        raise ValueError('Expected one j column and 64 words')
    return Test('holdout', tuple(int(row[0]) for row in rows[1:]))


def discrepancies(c, obs, on_grid):
    """Restart only the ideal E1 flow at each measured state. No quantization."""
    x, sx, sy = c.initial
    h = level(c.prev)
    start = np.array([x, sx, sy])
    if c.match:
        start += [0., -D*W*math.tan(W/4)*h-D*W2*x, -D*h]
    # [x1,x2,x3,input,early,copy] with the last three drives constant.
    op = np.zeros((6, 6))
    q, early, copy = gains('')
    op[0, 3:5] = [1., -1.]
    op[1, :3] = [P, 0., -W2]
    op[2] = [q, 1., 0., 0., -early, copy]
    F = expm(.5*op)[:3]
    out = []
    for j, measured, observed in zip(c.words, on_grid, obs, strict=True):
        mid = F @ np.r_[start, c.analog, h, h]
        pred = F @ np.r_[mid, c.analog, level(j), h]
        start = measured[[0, 3, 4]]
        out.append([*(start-pred), observed[4]-measured[4]])
        h = level(j)
    return np.array(out)


def first_excess(x, bound):
    bad = np.flatnonzero(abs(x) > bound)
    return int(bad[0])+1 if len(bad) else None


def compare(c, obs, on_grid):
    ref = reference(c)
    err = np.abs(obs-ref)
    if not np.isfinite(err).all():
        raise ArithmeticError('nonfinite error')
    i, k = np.unravel_index(err.argmax(), err.shape)
    diff = obs[:, -1]
    times = np.array(c.samples())/T
    result = dict(case=c.label, samples=len(err), max_error=err[i, k], clock=times[i],
                  field=OBS[k], first_difference=diff[0], max_abs_difference=max(abs(diff)))
    failures = []
    if err.max() >= LIMIT:
        m = next(i for i, row in enumerate(err) if row.max() >= LIMIT)
        failures.append(dict(issue='finite solution', clock=times[m], actual=obs[m].tolist(),
                             expected=ref[m].tolist()))
    defects = [[None]*4]*len(obs)
    if not c.halves and not c.fault:
        defects = discrepancies(c, obs, on_grid)
        result.update(max_d=abs(defects[:, :3]).max(), max_b=abs(defects[:, 3]).max(),
                      first_step_d_over_004=first_excess(abs(defects[:, :3]).max(axis=1), .004),
                      first_sample_b_over_001=first_excess(defects[:, 3], .001))
        if c.ramp_fs <= 1 and not c.aperture_ps and not c.skew_ps and not c.pole_ps and c.match:
            ideal = D*(1-np.cos(W*times))*c.analog
            if np.max(abs(diff-ideal)) >= LIMIT or np.max(abs(reference(c, ideal=True)[:, -1]-ideal)) >= 1e-9:
                failures.append(dict(issue='ideal limit'))
    if c.fault or not c.match:
        residual = (np.abs(obs-reference(replace(c, fault=''))).max(axis=1)
                    if c.fault == 'combined' else abs(diff))
        first = first_excess(residual, LIMIT)
        if first is None:
            failures.append(dict(issue='missed fault'))
        else:
            result.update(first_rejection_clock=times[first-1], first_rejection_abs=residual[first-1],
                          max_rejection_abs=max(residual))
    rows = []
    for t, real, expected, e, d in zip(times, obs, ref, err, defects, strict=True):
        n = math.ceil(t)-1
        h = c.words[n-1] if n else c.prev
        before = sum(k < 2*t for k in SHUNT) % 2 if c.shunt else 0
        after = sum(k <= 2*t for k in SHUNT) % 2 if c.shunt else 0
        rows.append(dict(case=c.label, sample=t, aperture_ps=c.aperture_ps,
                         previous_j='idle' if h is None else h, j=c.words[n],
                         closed_before=before, closed_after=after,
                         **dict(zip(OBS, real)), matrix_pair=expected[4], matrix_direct=expected[5],
                         max_error=max(e), d1=d[0], d2=d[1], d3=d[2], b=d[3]))
    return result, rows, failures


def save_csv(path, data):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def run(cases, save):
    Path('.build').mkdir(exist_ok=True)
    observations, summary, bad = {}, [], {}
    records, pulses, unseen = [], [], []
    for c in cases:
        obs, table = simulate(c)
        observations[c.label] = obs
        grid = observations['step'] if c.aperture_ps else obs
        m, rows, failures = compare(c, obs, grid)
        if c.label.endswith('_fine'):
            base = c.label.removesuffix('_fine')
            m['max_step_change'] = abs(obs-observations[base]).max()
            if table:
                original = [p for p in pulses if p['case'] == base]
                for key in ('relative_to_ideal', 'centroid_minus_ideal_ps'):
                    m['max_change_'+key] = max(abs(a[key]-b[key]) for a, b in zip(table, original, strict=True))
        if failures:
            bad[c.label] = failures
        summary.append(m)
        (unseen if c.label == 'holdout' else records).extend(rows)
        pulses.extend(table)
    worst = max(summary, key=lambda r: r['max_error'])
    print(len(cases), 'transients,', len(records)+len(unseen), 'samples, worst', worst)
    if save:
        OUT.mkdir(exist_ok=True, parents=True)
        if records:
            save_csv(OUT/'gm_samples.csv', records)
            save_csv(OUT/'gm_pulses.csv', pulses)
            info = dict(gate=LIMIT, runs=len(summary)-int(bool(unseen)), samples=len(records),
                        transitions=max(summary[:256], key=lambda r: r['max_error']),
                        cases=[r for r in summary[256:] if r['case'] != 'holdout'],
                        failures={k: v for k, v in bad.items() if k != 'holdout'})
            (OUT/'gm.json').write_text(json.dumps(info, indent=2, allow_nan=False)+'\n')
        if unseen:
            save_csv(OUT/'gm_holdout.csv', unseen)
            info = dict(gate=LIMIT, case=summary[-1], failures=bad.get('holdout', []))
            (OUT/'gm_holdout.json').write_text(json.dumps(info, indent=2, allow_nan=False)+'\n')
    if bad:
        raise ArithmeticError(bad)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--baseline', action='store_true', help='omit holdout')
    mode.add_argument('--holdout', action='store_true', help='only run holdout')
    mode.add_argument('--quick', action='store_true', help='small no-write SPICE check')
    mode.add_argument('--deck', metavar='CASE', help='print an executable deck')
    args = parser.parse_args()
    cases = list(suite())
    if args.deck:
        item = holdout() if args.deck == 'holdout' else next(c for c in cases if c.label == args.deck)
        print(deck(item), end='')
    elif args.quick:
        keep = ('step', 'analog', 'reverse', 'omit', 'area', 'shunt16', 'combined', 'pole')
        run([c for c in cases if c.label in keep], False)
    elif args.holdout:
        run([holdout()], True)
    else:
        run(cases if args.baseline else cases+[holdout()], True)


if __name__ == '__main__':
    main()
