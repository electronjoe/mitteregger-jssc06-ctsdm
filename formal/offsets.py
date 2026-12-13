"""Quarter-LSB proof for a 4 MHz tone and static 16 MHz witnesses. See offsets.md."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

from . import ctsdm_bound as ct, saturation as sat, contract

D = sat.D
SHIFT = D//30
# Magnitude strictly below the design limit. Sign bit i is for cut (2i−14)/15.
STATIC = 3333*(D//100000)
CASES = ((False, 2404, 89), (True, 5586, 31))


def inflate(table):
    """Rectangle for each pair (negative code sum, last word), in scaled integers."""
    padded = {}
    width = D//1000
    for key, points in table.items():
        xs, ys = zip(*points)
        padded[key] = sat._rectangle(min(xs)-width, max(xs)+width,
                                     min(ys)-width, max(ys)+width)
    return padded


def certify(pair):
    m = sat.model(pair, -40, 0, mhz=4)
    ct.require(m.period == 160 and m.ramp == 0 and SHIFT*30 == D, 'probe')
    table = {(0, 0): [(0, 0)]}
    phases, counts = [], []
    for start in (0, m.period):
        cells = branches = 0
        for n in range(start, start+m.period):
            cells += len(table)
            table, bounds, b = sat.step(m, n, table, shift=SHIFT)
            branches += b
            ct.require(bounds[3] < sat.LIMIT, '4 MHz closure inconclusive')
            phases.append(bounds[3])
        counts.append(dict(polygons=cells, branches=branches))
        if start == 0:
            base = inflate(table)
            ct.require(sat._contain(table, base) >= D//1000, 'startup')
            table = base
    slack = sat._contain(table, base)
    top = max(phases)
    return dict(peak_flash_upper=ct.upper(Q(top, D)), first_maximum_bound=phases.index(top),
                stronger_test='inconclusive' if top+SHIFT >= sat.LIMIT else 'certified',
                boundary_rectangles=len(base), return_slack_lower=sat._lower(slack),
                counts=counts, phase_upper=[ct.upper(Q(x, D)) for x in phases],
                base_sha256=contract.fingerprint(sorted(base.items())))


def witness(pair, mask, through, shift=STATIC):
    """Replay every quantizer comparison with a single ordered threshold vector."""
    ct.require(type(mask) is int and 0 <= mask < 2**15 and type(shift) is int
               and 0 <= shift < SHIFT, 'static configuration')
    m = sat.model(pair, -40, 0, mhz=16)
    cuts = [(2*i-14)*(D//15)+(shift if (mask >> i) & 1 else -shift) for i in range(15)]
    ct.require(all(x < y for x, y in zip(cuts, cuts[1:])), 'cut order')
    a, b = m.rows
    x = y = p = s = radius = top = 0
    margin, words, path = D, [], []
    for n in range(through+1):
        total, u, v = m.at(n)
        ct.require(max(abs(sat._state(total, s, p))+1, abs(x)+radius, abs(y)+7*radius)
                   < sat.GUARD, 'guard')
        z, err = y-m.delay*p//15, 7*radius+2
        path.append(ct.upper(Q(abs(z)+err, D)))
        if n == through:
            ct.require(abs(z)-err > sat.LIMIT, 'no strict excursion')
            return dict(mask=mask, first_excursion=n, flash_abs_upper=path,
                        prior_upper=ct.upper(Q(top, D)),
                        decision_margin_lower=sat._lower(margin), words=words,
                        excursion_lower=sat._lower(abs(z)-err),
                        excursion_upper=ct.upper(Q(abs(z)+err, D)))
        top = max(top, abs(z)+err)
        ct.require(top < sat.LIMIT, 'earlier excursion or inconclusive comparison')
        margin = min(margin, min(abs(z-t) for t in cuts)-err)
        ct.require(margin > 0, 'ambiguous comparator')
        j = 2*sum(z > t for t in cuts)-15
        words.append(j)
        x, y = (sat._advance(a, x, y, sat._offset(a, s, p, j, u)),
                sat._advance(b, x, y, sat._offset(b, s, p, j, v)))
        s, p = s-j, j
        radius += 2*sat.ROUND


def record():
    ct.require(STATIC*100000 == 3333*D, 'shift scale')
    results = {}
    for pair, mask, last in CASES:
        results['tracking_pair' if pair else 'direct'] = dict(
            all_time_4MHz=certify(pair), fixed_16MHz=witness(pair, mask, last))
    return dict(reset='idle, phase 0', tone='10^(−1/5) peak sine, nominal RC and timing',
                property='|v| ≤ 16/15', shift_4MHz='±1/30 independently per decision and cut',
                shift_16MHz='0.03333 times fixed sign, mask bit i=1 for positive, i=0 lowest',
                models=results)



def search(pair):
    """Untrusted vectorized search, restricted to 2^15 corners. Check any result."""
    import numpy as np
    from engine import candidate, maps
    w, a = np.pi/20, 10**(-.2)
    plant = candidate()
    if pair:
        plant = plant.physical()
    m = maps(plant, .5, w)
    masks = np.arange(1 << 15)
    signs = ((masks[:, None] >> np.arange(15)) & 1)*2-1
    cuts = (np.arange(15)*2-14)/15 + signs*.03333
    x = np.zeros((len(masks), 3))
    p = np.zeros(len(masks))
    for n in range(100):
        v = x[:, 2]-plant.d*p
        hits = np.flatnonzero(abs(v) > 16/15)
        if hits.size:
            return witness(pair, int(hits[0]), n)
        y = (2*(v[:, None] >= cuts).sum(axis=1)-15)/15
        x = (x@m[:, :3].T+p[:, None]*m[:, 3]+y[:, None]*m[:, 4]
             + a*np.sin(n*w)*m[:, 5]+a*np.cos(n*w)*m[:, 6])
        p = y
    raise ArithmeticError('no candidate in the search horizon')


def plot(data):
    import matplotlib.pyplot as plt
    import numpy as np
    ink, muted, red = '#16344b', '#496478', '#b03729'
    fig = plt.figure(figsize=(12, 6.6))
    fig.text(.05, .925, 'How much do comparator offsets matter?', size=21, weight='bold', color=ink)
    fig.text(.05, .865, 'Same −4 dB input level, zero phase, idle reset and nominal timing.  '
             'Frequency changes the answer.', size=12, color=muted)
    ax = fig.add_axes([.08, .23, .45, .51])
    ax.set_title('4 MHz    /    Every permitted offset history', loc='left', pad=15,
                 weight='bold', fontsize=12, color=ink)
    ax.set(xlim=(0, 159), ylim=(0, 1.16), xticks=[0, 40, 80, 120, 159],
           xlabel='Decision in each 160-clock period', ylabel='Upper bound on |flash input|')
    ax.axhline(16/15, ls='--', color=red, lw=1.5)
    ax.text(80, 1.083, 'Limit   16/15', ha='center', color=red, size=10)
    fig.text(.61, .773, '16 MHz    /    Two fixed offset patterns', weight='bold', size=12, color=ink)
    for i, (row, name, color) in enumerate(zip(data['models'].values(), ('Direct', 'Pair'),
                                              ('#235baf', '#007965'), strict=True)):
        universal, static = row['all_time_4MHz'], row['fixed_16MHz']
        peaks = np.array(universal['phase_upper'], float).reshape(2, -1).max(axis=0)
        ax.plot(peaks, color=color, lw=2 if i == 0 else 1.6, ls='--' if i else '-',
                label=name+'  ≤ '+universal['peak_flash_upper'])
        right = fig.add_axes([.61, .54-.30*i, .32, .19])
        path = np.array(static['flash_abs_upper'], float)
        n = len(path)-1
        right.plot(np.arange(n-12, n+1), path[-13:], marker='o', ms=3.7, lw=1.6, color=color)
        right.axhline(16/15, color=red, lw=1.3, ls='--')
        right.scatter(n, path[-1], s=46, color=red, zorder=4)
        right.set(ylim=(0, 1.22), xlim=(n-12, n+.6), xticks=np.arange(n-12, n+1, 3),
                  yticks=(0, .5, 1))
        right.text(.01, 1.07, f'{name}    /    decision {n}    /    |v| ≥ '+static['excursion_lower'],
                   transform=right.transAxes, color=color, fontsize=10.4, weight='bold')
        if i:
            right.set_xlabel('Decision from reset')
    ax.legend(frameon=False, ncol=2, loc='lower center', fontsize=9.7)
    for axis in fig.axes:
        axis.spines[:].set_visible(False)
        axis.tick_params(colors=muted)
        axis.grid(alpha=.16)
    fig.text(.05, .078, 'Left    Bounds over startup and all later periods. Each threshold can move by ±0.25 LSB at each decision.',
             color=muted, size=10.2)
    fig.text(.05, .036, 'Right    Last 13 decisions through the first excursion. Each threshold is fixed at a shift of +0.249975 or −0.249975 LSB.',
             color=muted, size=10.2)
    Path('figures').mkdir(exist_ok=True)
    fig.savefig('figures/offsets.png', dpi=160, metadata={'Software': 'Matplotlib'})
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--search', action='store_true')
    args = parser.parse_args()
    if args.search:
        for pair, mask, last in CASES:
            found = search(pair)
            print('pair' if pair else 'direct', found['mask'], found['first_excursion'])
            ct.require(found == witness(pair, mask, last), 'candidate differs')
        raise SystemExit
    path = Path('results/offsets.json')
    path.parent.mkdir(exist_ok=True)
    data = record()
    text = json.dumps(data, indent=2, ensure_ascii=False)+'\n'
    if args.check:
        ct.require(path.read_text() == text, 'offset record differs')
    else:
        path.write_text(text)
        plot(data)
