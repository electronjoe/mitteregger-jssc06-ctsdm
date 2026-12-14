"""Additional joint-noise drive points in the Phase IV tone experiment."""
import argparse
import csv
import multiprocessing as mp
from time import perf_counter

import numpy as np

from . import spectra as sp


BASELINE = -4
EXTRA = tuple(k for k in sp.SCALES if k != BASELINE)


def cases(job):
    """Vary the sine drive alone. Use the original trial and seed schedule."""
    for drive in EXTRA:
        for f, level, i, n, prev, mode, seed in sp.trials(job):
            if level != BASELINE:
                raise ValueError('unexpected baseline level')
            yield f, drive, i, n, prev, mode, seed


def name(job):
    return {'noisy': 'scale_tones', 'noisy_screen': 'scale_tones_screen'}[job]


def measure(task):
    job, index, case = task
    masks, lines = [], []
    # Keep the parent job label until after measurement. It selects the random
    # stream family and determines which diagnostics record_case produces.
    row = sp.record_case(job, index, case, masks, lines)
    for entry in [row, *masks, *lines]:
        entry['case'] = f'{name(job)}-{index:05d}'
    return row, masks, lines


def write(stem, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    sp.OUT.mkdir(parents=True, exist_ok=True)
    with (sp.OUT / f'{stem}.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v, '.11g') if isinstance(v, (float, np.floating))
                             else v for k, v in row.items()})


def run(job, jobs):
    start = perf_counter()
    work = [(job, j, trial) for j, trial in enumerate(cases(job))]
    # Schedule long records first. Keep output ordering independent of workers.
    work.sort(key=lambda item: -item[2][3])
    results = {}
    print(name(job), len(work), 'records', flush=True)
    with mp.get_context('spawn').Pool(jobs, maxtasksperchild=32) as pool:
        for result in pool.imap_unordered(measure, work):
            results[result[0]['case']] = result
            if len(results) % 32 == 0:
                print(f'{len(results)}/{len(work)} in {perf_counter()-start:.2f} s', flush=True)
    if len(results) != len(work):
        raise RuntimeError('missing or repeated case')
    rows, masks, lines = zip(*(results[k] for k in sorted(results)))
    write(name(job), rows)
    if job == 'noisy':
        write(name(job)+'_masks', [row for group in masks for row in group])
        write(name(job)+'_lines', [row for group in lines for row in group])


def load(stem):
    with (sp.OUT / f'{stem}.csv').open() as stream:
        return list(csv.DictReader(stream))


def checked(job):
    """Read only supplemental records, retaining a row for every attempted start."""
    rows = load(name(job))
    for ix, (r, expected) in enumerate(zip(rows, cases(job), strict=True)):
        observed = (int(r['hz']), float(r['dac_db']), int(r['phase']), int(r['n']),
                    int(r['prior15']), r['mode'], int(r['seed']))
        if observed != expected or r['case'] != f'{name(job)}-{ix:05d}':
            raise ValueError(f'mismatched case at row {ix+1}')
        if r['status'] not in ('complete', 'guard', 'nonfinite'):
            raise ValueError(r['status'])
    return rows


def check_power(r, prefix=''):
    distortion = float(r[prefix+'thd'] or '-inf')
    noise = 10**(-float(r[prefix+'snr'])/10)
    predicted = -10*np.log10(noise+10**(distortion/10))
    if not abs(predicted-float(r[prefix+'sndr'])) < 2e-7:
        raise ValueError(f"power sum mismatch in {r['case']} {prefix}")


def check_lines(r, path, lines):
    """Count distinct harmonic bands once, including Nyquist when present."""
    case, f = r['case'], int(r['hz'])
    fs = int(sp.FS if path == 'raw' else sp.RATE)
    taken, power = {0: 0}, 0.
    for order in range(1, 6):
        row = lines.pop((case, path, f'H{order}'))
        u = order*f % fs
        a = min(u, fs-u)
        if a > sp.BW:
            note = 'outside'
        elif a in taken:
            note = f'folds onto H{taken[a]}'
        else:
            taken[a] = order
            note = 'Nyquist' if a == fs//2 else 'distinct'
        resolved = note in ('distinct', 'Nyquist')
        if (int(row['hz']) != a or row['note'] != note or
                any(bool(row[k]) != resolved for k in ('bin_hz', 'bin_dbc', 'band_dbc'))):
            raise ValueError(f'harmonic allocation in {case} {path}')
        if resolved and order > 1:
            power += 10**(float(row['band_dbc'])/10)
        if order == 1 and float(row['band_dbc']) != 0.:
            raise ValueError(f'carrier reference in {case} {path}')
    thd = r[path+'_thd']
    if bool(thd) != bool(power) or (power and not abs(10*np.log10(power)-float(thd)) < 2e-7):
        raise ValueError(f'harmonic sum in {case} {path}')
    if f == sp.TONES[1]:
        offsets = (1000, 10000, 100000, 200000, 1000000)
        for delta in (*offsets, *(-k for k in offsets), -12000000):
            row = lines.pop((case, path, f'{delta:+d} Hz'))
            role = 'probe' if delta == -12000000 else 'sideband'
            if int(row['hz']) != f+delta or not row['band_dbc'] or row['note'] != role:
                raise ValueError(f'probe in {case} {path}')


def verify():
    """Audit coverage, stopping, Parseval and archived spectral identities."""
    def table(suffix, *fields):
        rows = load('scale_tones_'+suffix)
        data = {tuple(r[k] for k in ('case', 'path', *fields)): r for r in rows}
        if len(data) != len(rows):
            raise ValueError('duplicate '+suffix)
        return data

    masks, lines = table('masks', 'guard', 'order'), table('lines', 'label')
    ports = tuple(p+'_' for p in sp.PATHS)
    for job, expected in [('noisy', 768), ('noisy_screen', 1152)]:
        rows = checked(job)
        if len(rows) != expected:
            raise ValueError(f'unexpected {job} count')
        for r in rows:
            case, clocks = r['case'], int(r['clocks'])
            duration = sp.START+16*int(r['n'])+1024
            if r['status'] != 'complete':
                if not 0 < clocks <= duration or any(v for k, v in r.items() if k.startswith(ports)):
                    raise ValueError(f'invalid stop in {case}')
                continue
            if clocks != duration or not 0 <= float(r['parseval']) <= 2e-11:
                raise ValueError(f'trim or Parseval failure in {case}')
            for path in sp.PATHS:
                check_power(r, path+'_')
                if r[path+'_gain_ok'] not in ('0', '1'):
                    raise ValueError(f'missing gain flag in {case} {path}')
                if job == 'noisy_screen':
                    continue
                for guard in ('6', '8', '12'):
                    center = masks[case, path, guard, '5']
                    for order in ('3', '5', '9'):
                        m = masks.pop((case, path, guard, order))
                        check_power(m)
                        if not abs(float(m['sndr'])-float(center['sndr'])) < 2e-7:
                            raise ValueError(f'order-dependent SNDR in {case}')
                    if guard == '6' and any(center[k] != r[path+'_'+k]
                                             for k in ('snr', 'sndr', 'thd')):
                        raise ValueError(f'primary mask mismatch in {case}')
                if r['seed'] == '0':
                    check_lines(r, path, lines)
        print(name(job), len(rows), 'records checked')
    if masks or lines:
        raise ValueError('unexpected diagnostic entries')


def spot():
    """Rerun short, long, stopped and offset cases. Include baseline controls."""
    for job, indices in [('noisy', (0, 64, 640)), ('noisy_screen', (45, 159))]:
        rows, base = checked(job), load('spectra_'+job)
        extra, original = list(cases(job)), list(sp.trials(job))
        selected = [(0, original[0], base[0])]
        selected.extend((i, extra[i], rows[i]) for i in indices)
        for ix, trial, saved in selected:
            fresh = measure((job, ix, trial))[0]
            for key in ('status', 'clocks', 'period', 'prefix', 'first', 'excursions'):
                x = fresh.get(key)
                if ('' if x is None else str(x)) != saved[key]:
                    raise ValueError(f"{saved['case']} {key} changed")
            for path in sp.PATHS:
                for field in ('carrier', 'snr', 'sndr', 'thd', 'gain_ok'):
                    key = path+'_'+field
                    x = fresh.get(key)
                    if (x is None) != (saved[key] == '') or (
                            x is not None and not abs(x-float(saved[key])) < 1e-5):
                        raise ValueError(f"{saved['case']} {key} changed")
            print(saved['case'], saved['status'], saved['clocks'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=1)
    batches = ('tones', 'screen', 'all', 'verify', 'spot')
    parser.add_argument('batch', nargs='?', choices=batches, default='all')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('provide a positive job count')
    if args.batch == 'verify':
        verify()
    elif args.batch == 'spot':
        spot()
    if args.batch in ('tones', 'all'):
        run('noisy', args.jobs)
    if args.batch in ('screen', 'all'):
        run('noisy_screen', args.jobs)


if __name__ == '__main__':
    main()
