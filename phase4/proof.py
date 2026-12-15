"""Conditional 4 MHz enclosure and its falsifiers. Run as python -m phase4.proof."""
import argparse
from fractions import Fraction as Q
import json
from math import ceil, floor
from pathlib import Path

from formal import contract, ctsdm_bound as ct
from formal.ctsdm_bound import I, require

PEAK, SLEW = Q('.631'), Q('.0248')
STATE, SENSE, SHIFT = Q('.004'), Q('.001'), Q('.004')
LIMIT, T_PS = Q(16, 15), Q('1562.5')
OUTPUT = Path('results/phase4')


def decimal(x, *, upper=True, places=12):
    """Fixed precision decimal, directed even for signed values."""
    unit = 10**places
    n = (ceil if upper else floor)(x*unit)
    return f'{"-" if n < 0 else ""}{abs(n)//unit}.{abs(n)%unit:0{places}d}'


def pole_bound(rows, next_row, tail, base, disturbance):
    """DAC3 obeys tau * b' = y_previous - b, b(0)=0. Time is in clocks."""
    _, h, k, _, _ = ct.model(True)
    j = h[2]-k[2]
    w2 = Q(ct.E1[3])
    require(0 < w2 < 1 and j.lo > 0, 'DAC3 sign and oscillator')
    # Convex mean of (exp(M t) e_3, 0), 0 <= t <= 1.
    H = [I(0), I(-w2, 0), I(1-w2/2, 1), I(0)]
    # Sum by parts. The terminal coefficient multiplies b_0 = 0.
    variation = ct.dot(rows[0], H).mag() + 2*tail
    for a, b in zip(rows, rows[1:]+[next_row], strict=True):
        variation += ct.dot([u-v for u, v in zip(a, b, strict=True)], H).mag()
    records = []
    for ps in (1, 2, 10):
        tau = Q(ps)/T_PS
        state = 2*j.mag()*tau
        # y_0=-1, y_1=+1, b_1=0, b_2=-(1-exp(-1/tau)).
        # At clock 2, integrate b(t)-1 against the x3 impulse response.
        alpha_upper = 1/(1+1/tau+1/(2*tau*tau))
        lower = Q(j.lo, ct.S)*(2-alpha_upper)*tau*(1-alpha_upper)*(1-w2/2)
        require(0 < lower <= state and (state <= STATE if ps == 1 else lower > STATE),
                'DAC3 pole control')
        total = base + j.mag()*tau*variation
        combined = total + STATE*disturbance
        records.append(dict(tau_ps=ps, d_inf_upper=decimal(state),
                            forced_abs_d3_lower=decimal(lower, upper=False),
                            d_contract='all words' if state <= STATE else 'forced violation',
                            flash_clearance_upper=decimal(total),
                            flash_certified=total < LIMIT,
                            with_extra_state_budget_upper=decimal(combined),
                            with_extra_state_budget_certified=combined < LIMIT))
    require(records[1]['flash_certified'], 'structured pole bound inconclusive')
    return dict(variation_upper=decimal(variation), results=records)


def settling(A,B,C,R):
    # Fifth coordinate follows the delayed word for a full clock. Integrate
    # its decaying difference from the ideal copy through the resonator.
    M,h,k,_,_=ct.model(True)
    F=ct.propagator(M)(I(1))
    w2=-M[1][2]
    tau=I(Q(10)/T_PS)
    require(T_PS/10>150,'settling exponent')
    alpha=I(0,Q(1,2**150))  # exp(-156.25) < 2^-150
    s,c=F[2][1],F[2][2]
    scale=(h[2]-k[2])*tau/(1+w2*tau*tau)
    J=[I(0),-w2*(s-tau*(c-alpha))*scale,(c-alpha+w2*tau*s)*scale,I(0)]
    enlarged=[[*a[:3],a[3]-j,j] for a,j in zip(A,J,strict=True)]
    enlarged.append([I(0),I(0),I(0),1-alpha,alpha])
    # At DC the new state equals the previous word. Thus its slew kernel
    # is -1. Only the three integrators receive additive state errors.
    return enlarged,B+[I(0)],C+[I(0)],[v+[I(-1)] for v in R]


def certificate(cells, pole_ps=0):
    policy = ct.Policy(PEAK, SLEW, Q(0), cells, 24)
    A, B, C, R, _ = ct.kernels(True, policy=policy)
    require(len(R) == cells and SHIFT < Q(1, 15), 'partition and cut order')
    if pole_ps:
        require(pole_ps==10,'fixed settling pole')
        A,B,C,R=settling(A,B,C,R)
    P, rows = ct.eye(len(A)), []
    for _ in range(policy.block):
        rows.append(ct.mm([C], P)[0])
        P = ct.mm(P, A)
    rho = ct.norm(P)
    require(rho < 1, 'no tail contraction')
    tail = sum(map(ct.one, rows))*rho/(1-rho)

    def gain(v):
        return sum(ct.dot(row, v).mag() for row in rows) + tail*ct.inf(v)

    g_word = gain(B)
    g_slew = sum(map(gain, R))/cells
    g_state = sum(ct.one(row[:3]) for row in rows) + tail
    parts = dict(input=PEAK, decision=(Q(1, 15)+SENSE+SHIFT)*g_word,
                 slew=SLEW*g_slew, state=STATE*g_state, clearance=SENSE+SHIFT)
    total = sum(parts.values())
    larger = total + (Q('.006')-STATE)*g_state
    require(total < LIMIT and larger > LIMIT, 'bound or sensitivity regression')
    pole = None if pole_ps else pole_bound(rows, ct.mm([C], P)[0], tail, total-parts['state'], g_state)
    return dict(cells=cells, lags=policy.block, contraction_upper=decimal(rho),
                row_tail_upper=decimal(tail), decision_gain_upper=decimal(g_word),
                slew_gain_upper=decimal(g_slew), state_gain_upper=decimal(g_state),
                terms_upper={k: decimal(v) for k, v in parts.items()},
                abs_flash_plus_shift_upper=decimal(total),
                slack_lower=decimal(LIMIT-total, upper=False),
                state_budget_0p006_upper=decimal(larger),
                state_budget_0p006_status='inconclusive', dac3_pole=pole)


def theorem():
    model = contract.model()
    require(PEAK**5 > Q(1, 10) and PEAK*Q(355, 113)/80 < SLEW, '4 MHz tone')
    return dict(model=model, peak=str(PEAK), slew=str(SLEW), state=str(STATE),
                sense=str(SENSE), shift=str(SHIFT), tie='either', reset='idle',
                settling_10ps=certificate(64,10),
                nominal_pair=[certificate(c) for c in (32, 64)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUTPUT, help='output or check directory')
    parser.add_argument('--check', action='store_true', help='compare records without writing')
    parser.add_argument('--theorem', action='store_true', help='only run the standard-library proof')
    args = parser.parse_args()
    records = {'proof.json': theorem()}
    if not args.theorem:
        from .proof_trace import challenges
        from .proof_gains import identify
        records['proof-traces.json'] = challenges()
        records['proof-gains.json'] = identify()
    for name, record in records.items():
        data = json.dumps(record, indent=2, sort_keys=True, allow_nan=False)+'\n'
        path = args.out/name
        if args.check:
            require(path.read_text(encoding='utf8') == data, f'{name} changed')
        else:
            args.out.mkdir(parents=True, exist_ok=True)
            path.write_text(data, encoding='utf8')
        print('checked' if args.check else 'wrote', path)


if __name__ == '__main__':
    main()
