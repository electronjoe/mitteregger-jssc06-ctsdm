"""Numerical cross-check. Run python -m review.saturation_replay at the project root.

Read E1 directly from exact_baseline.json. Build a seven-coordinate half-clock
flow at 80 decimal digits. Propagate all three states on a separate fine grid
and select levels by binary search. Compare to the archive and the checker.
The interval checker is used only for comparisons. This replay supplies no
rigorous enclosure or all-time claim.
"""
from bisect import bisect_right
import csv
import json
from pathlib import Path

from mpmath import mp

DATA = Path(__file__).resolve().parents[1]/'results'
GRID = 30*10**50


def check(ok, message):
    if not ok:
        raise ArithmeticError(message)


def independent(pair, db, phase, probe=None):
    data = json.loads((DATA/'exact_baseline.json').read_text(), parse_float=mp.mpf)
    a, b, c, w2, d = (data['loop'][k] for k in ('a', 'b', 'c', 'w2', 'r'))
    w, j = mp.sqrt(w2), mp.mpf(0)
    if pair:
        b += d*w2
        a -= d*w*mp.tan(w/4)
        j = d*w/mp.sin(w/2)
        d = mp.mpf(0)
    freq = mp.mpf(probe or '3.68')*mp.pi*2/data['settings']['clock_MHz']
    peak = mp.power(10, mp.mpf(db)/20)

    # x1, x2, x3, main DAC, delayed DAC, sine, cosine.
    M = mp.matrix(7, 7)
    M[0, 3], M[0, 5] = -1, 1
    M[1, 0], M[1, 2] = c, -w2
    M[2, 0], M[2, 1], M[2, 3], M[2, 4] = b, 1, -a-j, j
    M[5, 6], M[6, 5] = freq, -freq
    half = mp.expm(M/2)
    previous = mp.eye(7)
    previous[3, 3], previous[3, 4] = 0, 1
    clear = mp.eye(7)
    clear[3, 3] = 0
    # Overwrite only the main DAC halfway through the clock.
    flow = half*(clear*half*previous+mp.diag([0, 0, 0, 1, 0, 0, 0]))
    F = [[flow[i, k] for k in range(7)] for i in range(3)]
    drive = []
    for n in range(640//probe if probe else 4096+4000):
        theta = freq*n+mp.pi*phase/32
        sine, cosine = mp.sin(theta), mp.cos(theta)
        gain = peak if probe else peak*min(n, 4096)/4096
        drive.append(tuple(gain*(sine*f[5]+cosine*f[6]) for f in F))
    return d, F, drive


def trajectory(model, nmax, tie):
    d, F, drive = model

    def fix(value):
        return int(mp.nint(value*GRID))

    a, b, c = [[fix(x) for x in f[:5]] for f in F]
    holds = {(p, j): tuple((f[3]*j+f[4]*p)//15 for f in (a, b, c))
             for p in [0, *range(-15, 16, 2)] for j in range(-15, 16, 2)}
    drive = [tuple(fix(x) for x in row) for row in drive]
    offsets = {p: fix(d*p/15) for p in range(-15, 16)}
    thresholds = [GRID//15*t for t in range(-14, 15, 2)]
    limit = GRID//15*16
    x = y = z = p = count = 0
    first = None
    margin = GRID
    prefixes = []
    for n in range(nmax):
        v = z-offsets[p]
        k = bisect_right(thresholds, v)
        word = 2*k-15 if n else tie
        if n:
            margin = min(margin, abs(abs(v)-limit),
                         abs(v-thresholds[k-1]) if k else GRID,
                         abs(v-thresholds[k]) if k < 15 else GRID)
        if abs(v) > limit:
            if first is None:
                first = n
            count += 1
        i, j, l = holds[p, word]
        u, r, s = drive[n if n < 4096 else 4096+(n-4096)%4000]
        x, y, z, p = ((a[0]*x+a[1]*y+a[2]*z)//GRID+i+u,
                      (b[0]*x+b[1]*y+b[2]*z)//GRID+j+r,
                      (c[0]*x+c[1]*y+c[2]*z)//GRID+l+s, word)
        if n+1 in (36864, 266240):
            prefixes.append(count)
        if max(abs(x), abs(y), abs(z)) > 32*GRID:
            break
    peak = mp.mpf(max(abs(x), abs(y), abs(z)))/GRID
    return n+1, first, count, peak, margin/GRID, prefixes


def compare_map(model, m, scale):
    d, F, drive = model
    total = mp.mpf(0)
    error = abs(m.delay-d*scale)
    for f, row in zip(F[1:], m.rows, strict=True):
        expected = f[1], f[2], f[0], f[4]+f[0]/2, f[3]
        error = max(error, *(abs(r-v*scale) for r, v in zip(row, expected, strict=True)))
    for n, du in enumerate(drive):
        expected = total, F[1][0]*total+du[1], F[2][0]*total+du[2]
        error = max(error, *(abs(x-y*scale) for x, y in zip(m.at(n), expected, strict=True)))
        total += du[0]
    check(error < 1, 'coefficient or drive mismatch')
    print('maximum difference in checker grid units', mp.nstr(error, 10))


def static_probe(model, mask, row):
    """80-digit mpmath trajectory under a single fixed 15-cut pattern."""
    d, F, drive = model
    shift = mp.mpf('0.03333')
    cuts = [mp.mpf(2*i-14)/15+(shift if mask & (1 << i) else -shift)
            for i in range(15)]
    check(shift < mp.mpf(1)/30 and all(a < b for a, b in zip(cuts, cuts[1:])),
          'threshold order or magnitude')
    previous = peak = mp.mpf(0)
    state = [mp.mpf(0)]*3
    margin, words = mp.mpf(1), []
    for n in range(160):
        v = state[2]-d*previous
        check(max(map(abs, state)) < 32, 'state guard')
        if abs(v) > mp.mpf(16)/15:
            check(row['mask'] == mask and row['first_excursion'] == n
                  and row['words'] == words, 'static history')
            check(mp.mpf(row['excursion_lower']) <= abs(v) <= mp.mpf(row['excursion_upper']),
                  'static excursion magnitude')
            check(peak <= mp.mpf(row['prior_upper'])
                  and margin >= mp.mpf(row['decision_margin_lower']) > 0, 'static margins')
            print('16 MHz mask', mask, 'first index', n, 'sense', mp.nstr(v, 14),
                  'previous max', mp.nstr(peak, 10), 'cut margin', mp.nstr(margin, 10))
            return
        peak = max(peak, abs(v))
        margin = min(margin, min(abs(v-t) for t in cuts))
        word = 2*bisect_right(cuts, v)-15
        words.append(word)
        current = mp.mpf(word)/15
        inputs = [*state, current, previous]
        state = [mp.fdot(f[:5], inputs)+u for f, u in zip(F, drive[n%40], strict=True)]
        previous = current
    raise ArithmeticError('no static excursion')


@mp.workdps(80)
def probes():
    from formal import saturation as sat
    archive = json.loads((DATA/'offsets.json').read_text())['models']
    for pair, mask in ((False, 2404), (True, 5586)):
        for freq in (4, 16):
            model = independent(pair, '-4', 0, freq)
            compare_map(model, sat.model(pair, -40, 0, mhz=freq), sat.D)
            if freq == 16:
                row = archive['tracking_pair' if pair else 'direct']['fixed_16MHz']
                static_probe(model, mask, row)


@mp.workdps(80)
def run():
    record = json.loads((DATA/'saturation.json').read_text())
    with (DATA/'ensemble_stops.csv').open(newline='') as f:
        archive = {(r['input_db'], int(r['phase_index'])): r
                   for r in csv.DictReader(f) if r['start'] == 'ramp'}
    for pair, level, phase in [(False, -6, 0), (True, -6, 0), (False, -4, 2), (False, -4, 7)]:
        db = '-0.6' if level == -6 else '-0.4'
        name = 'retuned_pair' if pair else 'direct'
        model = independent(pair, db, phase)
        for tie in ((1, -1) if level == -6 else (1,)):
            result = trajectory(model, 4174 if level == -6 else 2**21, tie)
            n, first, count, peak, margin, prefixes = result
            check(margin > 0, 'post-reset threshold contact')
            print(name, db, phase, tie, 'clocks', n, 'first index', first, 'count', count,
                  'final max state', mp.nstr(peak, 12), 'minimum threshold distance', margin)
            if not pair:
                # Sign reversal maps phase 0, lower reset to phase 32, upper reset.
                archived = archive[db, phase if tie == 1 else 32]
                check(first+1 == int(archived['first_over_clock']), 'first event vs archive')
            if level == -6:
                row = record['bounded']['models'][name]['phase_0_startup_by_reset_tie']
                ref = row['upper' if tie == 1 else 'lower']
                check(n == 4174 and peak < 32, 'startup stop')
            else:
                ref = record['controls']['direct_by_phase'][str(phase)]
                check(n == int(archived['stop_clock']) == ref['first_stop_clock'], 'stop clock')
                events = [int(archived[f'over_{h}']) for h in (36864, 266240, 2097152)]
                check(prefixes+[count] == events, 'archive prefix mismatch')
                check(mp.mpf(ref['at_stop_abs_state_max_lower']) <= peak
                      <= mp.mpf(ref['at_stop_abs_state_max_upper']), 'stop magnitude')
            check((first, count) == (ref['first_excursion_index'], ref['excursions']),
                  'excursions vs proof record')

        from formal import saturation as sat
        compare_map(model, sat.model(pair, level, phase), sat.D)


if __name__ == '__main__':
    run()
    probes()
