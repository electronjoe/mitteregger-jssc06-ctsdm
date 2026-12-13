"""Peak, within-clock slew and boundary-jump sufficient conditions. See region.md."""
import argparse
import csv
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from io import StringIO
import json
from math import ceil
from pathlib import Path

from . import contract, ctsdm_bound as ct, replay, smt

FREQUENCIES = ('1', '3.68', '4', '4.013', '8', '12', '16', '20')
OFFSETS = Q(0), Q(1, 250), Q(1, 30)
PEAK = Q('0.631')
RAMP = 4096
MODELS = ('E1', 'E1_pair')


def omega(mhz):
    return 2*Q(355, 113)*Q(mhz)/640


def up(x):
    return Q(ceil(x*10**8), 10**8)


def show(x, digits=8):
    k = ceil(x*10**digits)
    return f'{k//10**digits}.{k%10**digits:0{digits}d}'


@dataclass(frozen=True)
class Gains:
    error: Q
    slew: Q
    edge: Q
    jump: Q
    first_five_lower: Q

    def budget(self, eta, peak, rate, jump=Q(0)):
        ct.require(all(isinstance(x, Q) and x >= 0 for x in (eta, peak, rate, jump))
                   and eta < Q(1, 15), 'nonnegative rational bounds and ordered thresholds')
        return (peak + self.error*(Q(1, 15)+eta) + self.slew*rate
                + self.edge + self.jump*jump + eta)

    def tone(self, eta, mhz, staircase):
        # Round peak down first, then recheck the printed slope and jump caps.
        jump = Q(int(staircase), RAMP)
        available = smt.LIMIT-self.budget(eta, Q(0), Q(0))
        threshold = available/(1+self.slew*omega(mhz)+self.jump*jump)
        k = ceil(threshold*10**5)-1
        while k > 0:
            peak = Q(k, 10**5)
            rate, step = up(peak*omega(mhz)), up(peak*jump)
            bound = up(self.budget(eta, peak, rate, step))
            if bound < smt.LIMIT:
                return dict(peak=show(peak, 5), slope=show(rate), jump=show(step),
                            flash_plus_offset=show(bound))
            k -= 1
        raise ArithmeticError('no positive certified peak')


def gains(pair, policy=ct.DEFAULT):
    A, B, C, R, K = ct.kernels(pair, policy=policy)
    s = ct.model(pair)[-1]
    P, rows = ct.eye(4), []
    for _ in range(policy.block):
        rows.append(ct.mm([C], P)[0])
        P = ct.mm(P, A)
    rho = ct.norm(P)
    ct.require(rho < 1 and len(rows) >= 5, 'tail condition')
    tail = sum(map(ct.one, rows))*rho/(1-rho)

    def gain(v):
        return sum(ct.dot(row, v).mag() for row in rows)+tail*ct.inf(v)

    first = [ct.dot(row, B) for row in rows[:5]]
    low = sum(Q(max(0, x.lo, -x.hi), ct.S) for x in first)
    return Gains(gain(B), sum(map(gain, R))/len(R), 2*policy.delta*gain(K), gain(s), low)


def samples(pair, queries):
    tests = (('0.510', '0.02010') if not pair else ('0.498', '0.01956'),
             ('0.498', '0.01956') if not pair else ('0.490', '0.01925'))
    checked = []
    for a, r in tests:
        policy = replace(ct.DEFAULT, peak=Q(a), rate=Q(r))
        ct.require(omega(4)*policy.peak <= policy.rate, 'slope')
        total = smt.check(pair, OFFSETS[2], queries, policy=policy)+OFFSETS[2]
        ct.require(up(total) < smt.LIMIT, 'strip proof')
        checked.append(dict(peak=a, slope=r, flash_plus_offset=show(total)))
    return checked


def record():
    ct.require(Q('0.6309')**5 < Q(1, 10) < PEAK**5, '−4 dB amplitude bracket')
    queries, models = StringIO(), {}
    for i, name in enumerate(MODELS):
        g = gains(bool(i))
        ct.require(g.first_five_lower > Q('4.4092') and
                   Q('0.6309') + g.first_five_lower/10 > smt.LIMIT, 'additive obstruction')
        rates = dict(abrupt_zero=(omega('4.013'), Q(0)),
                     staircase=(omega('4.013'), Q(1, RAMP)),
                     continuous_linear=(omega('4.013')+Q(1, RAMP), Q(0)))
        cases = {}
        for key, (rate, step) in rates.items():
            cap, jump = up(PEAK*rate), up(PEAK*step)
            total = up(g.budget(OFFSETS[1], PEAK, cap, jump))
            ct.require(total < smt.LIMIT, '4.013 MHz coverage')
            cases[key] = dict(slope=show(cap), jump=show(jump),
                              jump_term=show(g.jump*jump), flash_plus_offset=show(total))
        models[name] = dict(error_gain=show(g.error), slew_gain=show(g.slew),
                            edge_term=show(g.edge), jump_gain=show(g.jump),
                            error_first_five_gt='4.4092', starts=cases,
                            smt_4mhz_at_quarter_lsb=samples(bool(i), queries),
                            tones={str(eta): {f: dict(smooth=g.tone(eta, f, False),
                                                      staircase=g.tone(eta, f, True))
                                              for f in FREQUENCIES} for eta in OFFSETS})
    replay.check(queries.getvalue())
    return dict(model_sha256=contract.fingerprint(contract.model()), clock_mhz=640, reset='idle and zero input', ramp_clocks=RAMP,
                edge='main ±2 ps only, nominal RC', peak_upper_at_minus4=show(PEAK),
                theorem='all n, either tie, |v|+η < 16/15, independently moving thresholds',
                models=models)


def coverage():
    """Label every cell of retune_phases.csv, also usable before the sweep exists."""
    out = StringIO()
    rows = csv.writer(out, lineterminator='\n')
    rows.writerow(['design', 'start', 'phase_index', 'region_0.03_LSB'])
    for kind in ['abrupt', 'ramp']:
        for model in (*MODELS, 'retuned_direct', 'retuned_no_direct', 'removed'):
            for i in range(64):
                status = ('different equations' if model not in MODELS else
                          'staircase' if kind == 'ramp' else
                          'smooth' if i in (0, 32) else 'nonzero initial input')
                rows.writerow([model, kind, i, status])
    return out.getvalue()


def plot(data):
    import matplotlib.pyplot as plt
    import numpy as np
    ink, soft = '#152d43', '#445d72'
    colors = ['#275bab', '#05766e', '#af471d']
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), sharey=True)
    fig.subplots_adjust(left=.075, right=.978, bottom=.24, top=.735, wspace=.10)
    fig.text(.055, .913, 'Which smooth inputs are guaranteed to stay in range?',
             color=ink, fontsize=20, weight='bold')
    fig.text(.055, .851, 'Every point below a line is covered for that threshold allowance.  '
             'Above it, this test gives no verdict.', fontsize=12, color=soft)
    for i, ax in enumerate(axes):
        m = data['models'][MODELS[i]]
        ax.set_title(['Direct summer', 'Tracking DAC pair'][i], loc='left',
                     weight='bold', color=ink, fontsize=13)
        x = np.linspace(0, .14)
        for eta, color, label in zip(OFFSETS, colors, ['Ideal', '0.03 LSB', '0.25 LSB']):
            cap = float(smt.LIMIT-eta)-float(m['edge_term'])-float(m['error_gain'])*float(Q(1,15)+eta)
            y = cap-x*float(m['slew_gain'])
            ax.fill_between(x, 0, y, color=color, alpha=.06)
            ax.plot(x, y, lw=2.4, color=color, label=label)
        for f in [4, 16]:
            px = float(PEAK*omega(f))
            ax.scatter(px, float(PEAK), c=ink, s=42, zorder=6, edgecolor='white')
            ax.text(px+.004, .582 if f == 4 else .625, f'{f} MHz', color=ink, fontsize=10, weight='bold')
        ax.set(xlim=(0, .14), ylim=(.15, .8), xlabel='Maximum slew  /  DAC peak per clock')
        ax.tick_params(colors=soft)
        ax.spines[:].set_visible(False)
        ax.grid(alpha=.22)
    axes[0].set_ylabel('Input amplitude  /  DAC peak')
    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=3,
               bbox_to_anchor=(.5, .08), frameon=False, fontsize=11)
    fig.text(.5, .037, 'Dots show −4 dB tones from zero.  Nominal RC  •  Main edge ±2 ps  •  '
             'Fixed sampling and delayed edge  •  No boundary jumps', ha='center', color=soft, size=10)
    fig.savefig('figures/region.png', dpi=160, metadata={'Software': 'Matplotlib'})
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = record()
    for name, text in [('region.json', json.dumps(result, indent=2, ensure_ascii=False)+'\n'),
                       ('region_coverage.csv', coverage())]:
        path = Path('results', name)
        if args.check:
            ct.require(path.read_text() == text, name+' differs')
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text)
    if not args.check:
        Path('figures').mkdir(exist_ok=True)
        plot(result)
