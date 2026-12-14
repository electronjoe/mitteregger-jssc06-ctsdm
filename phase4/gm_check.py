"""Archive checks without SPICE or third-party libraries. See docs/phase-iv-gm.md."""
import argparse
import csv
import hashlib
import math
from collections import defaultdict
from pathlib import Path

from formal.ctsdm_bound import E1

P, Q, O, W2, D = map(float, E1)
W = math.sqrt(W2)
G3 = D*W/math.sin(W/2)
EARLY = O + G3*math.cos(W/2)
T = 1562.5  # ps
OUT = Path('results/phase4')
WIDE = ('wide', 'delay', 'advance', 'pole', 'long')


def require(test, msg):
    if not test:
        raise ArithmeticError(msg)


def read(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))


def ramp(name):
    if name in WIDE:
        return 20.
    return {'one_ps': 1., 'short': .0001}.get(name, .001)


def centered_ps(width):
    """Box average C and sine moment S of one half-ramp, time in clocks."""
    d = width/T
    z = W*d/2
    C = d/8*(math.sin(z/2)/(z/2))**2
    # First four terms of (z-sin(z))/(d W²). Here |z| < 0.001.
    S = d/4*z*(1/6-z*z/120+z**4/5040-z**6/362880)
    shape = -2*((P/W2-EARLY)*math.sin(W/2)+(Q+D*W2)*math.cos(W/2)/W)
    return G3*C, G3*C+shape*S, -G3*(C*math.cos(W)+S*math.sin(W))


def check_samples():
    groups = defaultdict(list)
    rows = read(OUT/'gm_samples.csv') + read(OUT/'gm_holdout.csv')
    for row in rows:
        groups[row['case']].append(row)
    require(len(groups) == 296 and len(rows) == 932, 'incomplete case set')
    for a in range(16):
        for b in range(16):
            item, = groups[f't{a:02}_{b:02}']
            require((int(item['previous_j']), int(item['j'])) == (a, b), 'transition')
    words = read('phase4/words.csv')
    require(len(words) == 64 and [r['j'] for r in groups['holdout']] == [q['j'] for q in words],
            'unseen sequence')
    volt, defect = [], []
    for label, data in groups.items():
        base = label.removesuffix('_fine')
        half = base.startswith('shunt') or base == 'combined'
        delta = 0.
        prev = data[0]['previous_j']
        x = .25 if label == 'preload' else 0.
        analog = float(label == 'analog')
        z, k0, k1 = centered_ps(ramp(base))
        for n, row in enumerate(data, 1):
            t = float(row['sample'])
            v = {k: float(y) for k, y in row.items() if k not in ('case', 'previous_j') and y}
            require(t == n/(2 if half else 1) and all(map(math.isfinite, v.values())), label)
            require(row['previous_j'] == prev and 0 <= v['j'] <= 15, label)
            initial = 0. if prev == 'idle' else (2*int(prev)-15)/15
            final = (2*v['j']-15)/15
            a = final if t.is_integer() else .5*(initial+final)
            require(abs(v['summer']-v['x3_direct']+D*a) < 1e-5, 'summer '+label)
            require(abs(v['x3_pair']-v['summer']-v['pair_minus_direct']) < 1e-12, label)
            require(0 <= v['max_error'] < 1e-5 and
                    max(abs(v['x3_pair']-v['matrix_pair']), abs(v['summer']-v['matrix_direct']))
                    <= v['max_error']+1e-12, label)
            if not t.is_integer():
                continue
            prev = row['j']
            x += analog - .5*(initial+final)
            require(abs(x+v['aperture_ps']/T*(analog-final)-v['x1']) < 1e-5, 'x1 '+label)
            if base in ('cold_zero', 'area', 'reverse', 'omit', 'combined', 'shunt2', 'shunt16',
                        'advance', 'delay', 'pole', 'early_sample', 'late_sample'):
                continue
            change = final-initial
            expected = change*z+analog*D*(1-math.cos(W*t))
            require(abs(v['matrix_pair']-v['matrix_direct']-expected) < 1e-10, label)
            volt.append(abs(v['pair_minus_direct']-expected))
            if not half:
                defect.append(abs(v['d3']-(change*k0+delta*k1)))
            delta = change
    require(max(volt+defect) < 1e-5, 'centered ramp')
    for name, sample, expected in (('omit', 1, 1.15952746), ('reverse', 2, -3.83470235),
                                   ('area', 1, .00092656), ('cold_zero', 1, .06372660)):
        require(abs(float(groups[name][sample-1]['pair_minus_direct'])-expected) < 1e-5, name)
    require(float(groups['combined'][1]['x2_pair'])-float(groups['shunt16'][1]['x2_pair']) > .7,
            'wrong shunt undetected')
    require(float(groups['wide'][1]['d3']) < -.009 and float(groups['wide'][2]['d3']) > .012
            and float(groups['pole'][2]['d3']) > .098, 'state witnesses')
    for name in ('early_sample', 'late_sample'):
        require(abs(float(groups[name][0]['b'])) > .001, 'aperture witness')
    print(f'{len(rows)} samples, {len(volt)} signed identities, {len(defect)} d3 checks, '
          f'max errors {max(volt):.6g} and {max(defect):.6g}')


def check_pulses():
    errors, shifts, keys = [], [], set()
    for row in read(OUT/'gm_pulses.csv'):
        name, k, n = row['case'], int(row['dac']), int(row['n'])
        keys.add((name, k, n))
        base = name.removesuffix('_fine')
        d, a = ramp(base), T/4
        s = {'delay': 2., 'advance': -2.}.get(base, 0.) if k == 3 else 0.
        weight = (-1., -EARLY, G3)[k-1]
        words = (0., 1., -1., 1.)
        old, new = weight*words[n], weight*words[n+1]
        start = old
        total = 2*a*old+(new-old)*(a-s)
        moment = (new-old)*((a*a-s*s)/2-d*d/24)
        tail = 0.
        if base == 'pole' and k == 3:
            tau = 40.
            factor = math.sinh(d/(2*tau))/(d/(2*tau))

            def settled(t):
                return sum(weight*(words[m+1]-words[m])*(1-factor*math.exp(-((n-m)*T+t)/tau))
                           for m in range(n+1) if (n-m)*T+t > 0)

            start, stop, end = map(settled, (-a, a, 3*a))
            total -= tau*(stop-start)
            moment += tau*(total-a*(start+stop))
            tail = tau*(stop-end)
        q = total-2*a*start
        for key, value in [('total_fC', total), ('incremental_fC', q), ('tail_fC', tail)]:
            errors.append(abs(float(row[key])-value))
        shifts.append(abs(float(row['centroid_ps'])-moment/q))
        require(abs(float(row['relative_to_ideal'])-(q/((new-old)*2*a)-.5)) < 1e-8, name)
        require(abs(float(row['centroid_minus_ideal_ps'])-(moment/q-a/2)) < 1e-4, name)
    need = {(name+suffix, k, n) for name in ['pulse', 'wide', 'advance', 'delay', 'pole']
            for suffix in ['', '_fine'] for k in [1, 2, 3] for n in range(3)}
    require(keys == need and len(shifts) == 90, 'incomplete pulse table')
    require(all(e < 1e-5 for e in errors) and all(e < 1e-4 for e in shifts), 'pulse integral')
    print(f'90 windows, max errors {max(errors):.6g} fC and {max(shifts):.6g} ps')


def original():
    """Restore exactly the pre-holdout reader. Nothing else in gm.py changed."""
    source = Path('phase4/gm.py').read_text()
    first = source.index('    dt = np.diff(data[:,')
    last = source.index('\n\ndef simulate(c):', first)
    old = """    series = dict(zip(names, data.T, strict=True))
    if len(series) != len(names) or not np.isfinite(data).all() or np.any(np.diff(series['time']) <= 0):
        raise ValueError('Invalid transient data')
    return series
"""
    frozen = source[:first]+old+source[last:]
    require(hashlib.sha256(frozen.encode()).hexdigest() ==
            'dd2e8d882eac0fab60b99d46cfb0e9d993073dc2c7983fdedc02845d22c5f5fd', 'freeze hash')
    return frozen


def reader_test():
    """Replay the equal-time groups, then reject a materially changed duplicate."""
    import subprocess
    import tempfile

    import numpy as np

    from phase4.gm import deck, holdout, raw

    Path('.build').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir='.build') as folder:
        c = holdout()
        Path(folder, 'test.cir').write_text(deck(c))
        subprocess.run(['ngspice', '-n', '-b', '-r', 'test.raw', 'test.cir'],
                       cwd=folder, check=True, capture_output=True, timeout=120)
        path = Path(folder, 'test.raw')
        kept = raw(path)
        with path.open('rb') as f:
            while (line := f.readline()) != b'Binary:\n':
                require(bool(line), 'missing raw header')
            offset = f.tell()
            data = np.fromfile(f, dtype='=f8').reshape(-1, 7)
        dup = np.flatnonzero(np.diff(data[:, 0]) == 0)
        affected = sorted(set(dup) | set(dup+1))
        archive = OUT/'gm_rejected.csv'
        if not archive.exists():
            with archive.open('w',newline='') as fh:
                writer = csv.writer(fh,lineterminator='\n')
                writer.writerow('row_0_based seconds x1 x2_direct x3_direct x2_pair x3_pair summer'.split())
                for i in affected:
                    writer.writerow([i,*map(float,data[i])])
        rows = read(archive)
        require(affected == [int(r['row_0_based']) for r in rows], 'different duplicate set')
        for i, row in zip(affected, rows):
            require(list(data[i]) == list(map(float, list(row.values())[1:])), 'original rows')
        first = np.delete(data, dup+1, axis=0)
        need = np.asarray(c.times())*1e-18
        for vector, column in zip(kept.values(), first.T, strict=True):
            require(np.array_equal(np.interp(need, first[:, 0], column),
                                   np.interp(need, kept['time'], vector)), 'first/last difference')
        # Alter only a copy in the temporary directory.
        data[dup[0], 2] += .005
        with path.open('r+b') as f:
            f.seek(offset)
            data.tofile(f)
        try:
            raw(path)
        except ValueError as exc:
            require('Ambiguous equal-time' in str(exc), 'wrong exception')
        else:
            raise ArithmeticError('accepted inconsistent equal-time readings')
    print('Original equal-time rows reproduced, first/last agree, perturbed group rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--frozen', action='store_true', help='print pre-holdout gm.py')
    mode.add_argument('--reader', action='store_true', help='repeat ngspice 44.2 duplicate test')
    args = parser.parse_args()
    if args.frozen:
        print(original(), end='')
    elif args.reader:
        reader_test()
    else:
        check_samples()
        check_pulses()
