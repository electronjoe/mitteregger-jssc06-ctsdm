"""A finite prefix suffices to establish indefinite clean operation after release.

No protection command in flight. Apply only after the final change of amplitude.
"""
import argparse
from fractions import Fraction as Q
import json
from math import ceil

from formal import ctsdm_bound as ct
from formal import saturation as sat
from phase4.thresholds import ROOT, require

N = 24
CELLS = 32
RATE = Q('0.0181')
PEAK = Q(1,2)


def upper(x):
    return str(ceil(x*10**9)/10**9)


def theorem(pair, rate=RATE, clean=N):
    require(1<=clean<=N,"prefix")
    A,B,C,R,_ = ct.kernels(pair, delta=0, cells=CELLS)
    s = ct.model(pair)[4]
    init = 32 + PEAK*ct.inf(s)
    targets = dict(flash=C, **{f'x{i+1}':ct.eye(4)[i] for i in range(3)})
    rows = {k:[] for k in targets}
    power = ct.eye(4)
    for _ in range(N):
        for k,t in targets.items():
            rows[k].append(ct.mm([t],power)[0])
        power = ct.mm(power,A)
    rho = ct.norm(power)
    require(rho < 1, 'no contraction')
    ledger, totals = {}, {}
    for label, vectors in rows.items():
        # Every n>=N belongs to a positive block multiple plus a valid remainder.
        # The full row-norm tail also bounds any individual homogeneous term.
        tail = sum(map(ct.one,vectors))*rho/(1-rho)

        def gain(v):
            return sum(ct.dot(h,v).mag() for h in vectors)+tail*ct.inf(v)

        # At n=clean,...,23 use the actual finite homogeneous rows.
        # For larger n the same tail as in the original proof dominates.
        parts = dict(dc=ct.dot(targets[label],s).mag()*PEAK,
                     quantization=gain(B)/15, slew=rate*sum(map(gain,R))/CELLS,
                     initial=max([tail]+[ct.one(v) for v in vectors[clean:]])*init)
        totals[label] = sum(parts.values())
        ledger[label] = {k:upper(v) for k,v in dict(**parts,total=totals[label]).items()}
    passed = (totals['flash']<Q(16,15) and totals['x3'] < Q('4.179')
              and max(totals.values()) < 32)
    between = None
    if passed:
        between = sat.intersample(pair,[ceil(sat.D*totals[k]) for k in ('x1','x2','x3')])
    return dict(rho=upper(rho),initial_norm=upper(init), bounds=ledger,
                between=between, success=passed)


def run():
    require(sat._pi().hi*Q(23,4000) <= ct.S*RATE, 'restored sine too fast')
    result = {}
    for pair,k in enumerate(('direct','pair')):
        result[k] = theorem(bool(pair))
        result[k]['ten']=theorem(bool(pair),clean=10)
        require(result[k]['ten']['success'],'ten decisions')
        require(result[k]['success'], 'insufficient safety margin')
        require(not theorem(bool(pair), Q('.20'))['success'], 'negative control')
    # A single clean sample inside the guard is insufficient. Zero input and
    # idle previous word, x1=x2=31 and x3=0. Upper tie emits +1/15.
    M,_,k,_,_ = ct.model(False)
    F = ct.propagator(M)
    x3 = ct.mv(F(ct.I(1)),[ct.I(31),ct.I(31),ct.I(0)])[2]
    x3 += ct.mv(F(ct.I('.5'),True),k)[2]/15
    require(x3.lo > 32*ct.S,'one decision should fail')
    result['single_sample_counterexample_x3_above'] = 32
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    obj = run()
    path = ROOT/'reentry.json'
    if args.check:
        require(json.loads(path.read_text()) == obj, 'changed re-entry record')
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(obj,indent=2)+'\n')
    for key in ('direct','pair'):
        print(key, obj[key]['bounds']['flash'], obj[key]['between'])
