"""Recompute the proof record from the checkers. Lean runs separately."""
import argparse
import json
from io import StringIO
from fractions import Fraction as Q
from math import ceil, floor
from pathlib import Path

from . import bounded, ctsdm_bound as ct, equivalence, invariant, replay, smt


def record():
    equivalence.check()
    queries = StringIO()
    smooth = {}
    for pair, design in [(False, 'direct'), (True, 'retuned_pair')]:
        rho, parts = ct.check(pair)
        ct.require(sum(parts) < smt.LIMIT, 'CT induction failed')
        smooth[design] = {
            'contraction_upper': ct.upper(rho),
            'contribution_upper': dict(zip(('input', 'error', 'slew', 'edge'),
                                           map(ct.upper, parts), strict=True)),
            'tail_method_v_upper': ct.upper(sum(parts)),
            'smt_v_upper': {str(delta): ct.upper(smt.check(pair, delta, queries))
                            for delta in (Q(0), smt.OFFSET)}
        }

    replay.check(queries.getvalue())
    state, _, peak = invariant.check()
    words, witness = invariant.witness()
    residual, ct_witness = invariant.transfer()
    safe, bounds, counts, removed, trace = bounded.check()
    intervals = [dict(left=bounded.display(i.lo), right=bounded.display(i.hi),
                      right_closed=i.closed) for i in safe]
    # Ensure both inputs are strictly inside the claimed regions, beyond
    # the uncertainty on any endpoint transferred to continuous time.
    cases = {}
    for value in ('0.44', '0.45'):
        u = Q(value)
        for interval in intervals:
            for end in ('left', 'right'):
                ct.require(abs(u-Q(interval[end])) > Q('1e-12'), 'ambiguous endpoint')
        case = list(bounded.replay(u, removed=False, last=2))
        inside = any(i.lo < u < i.hi for i in safe)
        ct.require(inside == (value == '0.45') == (abs(case[2][0]) <= smt.LIMIT),
                   'DC comparison')
        cases[value] = dict(all_time=inside, v1=f'{float(case[1][0]):.6f}',
                            code1_times_15=case[1][1], v2=f'{float(case[2][0]):.6f}')

    return dict(
        basis='Ideal E1, zero states and idle DAC, normalized endpoint 1, decision 0 at reset',
        overload='abs(v) > 16/15', smooth=dict(
            start=0, peak=str(ct.DEFAULT.peak), rate_per_clock=str(ct.DEFAULT.rate),
            main_edge_error_clocks=str(ct.DEFAULT.delta), threshold_units='normalized DAC peak',
            models=smooth),
        held_direct=dict(
            all_sequences_peak='0.254480', v_upper=invariant.decimal(peak, ceil),
            sampled_state_upper=[invariant.decimal(x, ceil) for x in state[:3]],
            CT_map_discrepancy_upper_units_1e_18=ceil(residual*10**18),
            witness_peak_cap='0.254485', first_overload_index=len(words),
            input_times_10_pow_10=invariant.WITNESS, code_times_15=words,
            v_lower=invariant.decimal(witness, floor),
            CT_v_lower=invariant.decimal(ct_witness, floor)),
        dc=dict(ties='upper', left_closed=True, endpoint_absolute_error_lt='1e-12',
                all_time_intervals=intervals, survivors_by_index_from_1=counts,
                step_gain_upper_from_4=ct.upper(bounds[1]), error_gain_upper=ct.upper(bounds[2]),
                illustrated_sampled_cases=cases, removed_survivors_from_1=removed,
                removed_last_first_overload=len(removed), removed_example_input='0.0985',
                removed_example_v12_rounded=bounded.display(trace[-1][0])))


def plot(data):
    """DC proof and exact sampled-map diagnostic for the narrow positive gap."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    ink, muted, teal, rust = '#112f43', '#466175', '#007568', '#b13f1d'
    pale, light = '#d4eee7', '#fbe6dc'
    fig = plt.figure(figsize=(12, 5.4), facecolor='white')
    fig.text(.065, .919, 'In our model, a larger DC step can avoid overload', color=ink,
             fontsize=21, weight='bold')
    fig.text(.065, .85, 'Direct correction   /   idle start   /   upper code at ties   /   '
             'input in units of DAC peak', color=muted, fontsize=12)
    for pos, lo, hi, ticks, title in [
        ([.066,.625,.869,.105], -.65, .65, [-.6,-.4,-.2,0,.2,.4,.6],
         'All constant inputs in the displayed range'),
        ([.066,.308,.386,.115], .425,.465,[.425,.435,.445,.455,.465],
         'Detail of the positive gap')]:
        ax = fig.add_axes(pos, xlim=(lo,hi), ylim=(0,1))
        ax.set_facecolor(light)
        for span in data['all_time_intervals']:
            ax.axvspan(float(span['left']),float(span['right']),color=pale,lw=0)
        ax.set_xticks(ticks)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_: f'{x:g}'.replace('-', '−')))
        ax.tick_params(axis='x', length=0, pad=6, labelcolor=muted, labelsize=11)
        ax.set_yticks([])
        ax.spines[:].set_visible(False)
        ax.set_title(title,loc='left',fontsize=12,color=ink,weight='bold',pad=9)
        if lo < 0:
            ax.text(0,.5,'No overload at any decision',color=teal,
                    ha='center',va='center',fontsize=12,weight='bold')
            ax.axvspan(.425,.465,facecolor='none',edgecolor=ink,lw=1.4,clip_on=False)
        else:
            for x, color, label in [(.44,rust,'0.44'),(.45,teal,'0.45')]:
                ax.plot(x,.5,'o',color=color,ms=8)
                ax.text(x+.0012,.5,label,fontsize=12,
                        color=color,weight='bold',ha='left',va='center')
    for x,label in zip([.5,.63,.75,.875],['DC input','First code*','Next |v|','Outcome']):
        fig.text(x,.458,label,color=muted,ha='center',fontsize=11,weight='bold')
    for y,(value,case) in zip([.374,.291],data['illustrated_sampled_cases'].items()):
        color = teal if case['all_time'] else rust
        for x,label in zip([.5,.63,.75,.875],[value, f"{case['code1_times_15']}/15",
                         f"{float(case['v2']):.4f}",'Safe for all time' if case['all_time']
                         else 'Overload at n = 2']):
            fig.text(x,y,label,ha='center',color=color,weight='bold',fontsize=11)
    fig.text(.066,.135,'Green marks all-time safety. Orange marks overload by decision 3. '
             'The modeled limit is |v| = 16/15 ≈ 1.0667.',fontsize=11,color=ink)
    fig.text(.066,.062,'*First code after the shared reset decision. At n = 1 the two inputs '
             'straddle the 4/15 threshold. Values shown are rounded.',fontsize=10.5,color=muted)
    fig.savefig('figures/dc-proof.png',dpi=160,metadata={'Software':'Matplotlib'})
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = record()
    target = Path('results/proofs.json')
    encoded = json.dumps(data, indent=2) + '\n'
    if args.check:
        ct.require(target.read_text() == encoded, 'proof record differs, inspect make formal-results')
        print('All numerical proof records match. Use make lean for kernel checks.')
    else:
        target.parent.mkdir(exist_ok=True)
        Path('figures').mkdir(exist_ok=True)
        target.write_text(encoded)
        plot(data['dc'])
        print('Wrote', target, 'and figures/dc-proof.png')
