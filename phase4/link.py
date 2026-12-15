"""Cross the two circuit baselines and restart the proof model at observed states."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from formal.ctsdm_bound import require
from phase4.proof_trace import check_trace
from phase4.thresholds import ROOT


def read(name):
    with (ROOT/name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def common():
    with Path(__file__).with_name('words.csv').open(newline='') as f:
        j = [int(r['j']) for r in csv.DictReader(f)]
    gm = read('gm_holdout.csv')
    rc = read('rc_unseen.csv')
    require(len(j) == len(gm) == len(rc) == 64, 'incomplete holdout')
    gstates, rstates, words = [[0,0,0]], [[0,0,0]], []
    columns = [('x1','pair_x1'), ('x1','direct_x1'), ('x2_direct','direct_x2'),
               ('x3_direct','direct_x3'), ('x2_pair','pair_x2'), ('x3_pair','pair_x3'),
               ('summer','direct_flash')]
    deltas = []
    for i,(code,g,r) in enumerate(zip(j,gm,rc,strict=True),1):
        require(float(g['sample']) == int(r['n']) == i and int(g['j']) == code
                and float(r['word']) == (2*code-15)/15, 'unaligned words')
        gstates.append([g[x] for x in ('x1','x2_pair','x3_pair')])
        rstates.append([r[x] for x in ('pair_x1','pair_x2','pair_x3')])
        words.append(2*code-15)
        deltas.append([float(g[a])-float(r[b]) for a,b in columns])
    err = np.abs(np.array(deltas))
    require(np.isfinite(err).all() and err.max()<1e-5,'circuits disagree')
    signed = {label:dict(max_abs=round(float(err[:,k].max()),14),
                         decision=int(err[:,k].argmax()+1)) for k,(_,label) in enumerate(columns)}
    records = [check_trace(states,words,case_id=name)
               for name,states in [('gm',gstates),('rc',rstates)]]
    require(all(t['status']=='forced_only' for t in records),'unseen projection failure')
    # The same word still drives both circuits. Corrupt a single projected state.
    gstates[8][1] = float(gstates[8][1])+.005
    control = check_trace(gstates,words,case_id='bad_x2')
    require(control['status']=='rejected','state mutation escaped')
    return dict(comparison=signed,forced=records,mutant=control['state']['first_outside'])


def collect():
    data = common()
    data['autonomous'] = {}
    for name in ('ideal_4','finite_4','ideal_zero','ideal_16','gain_4','pole_4'):
        base,fine = ([r for r in read(path) if r['case']==name]
                     for path in ('rc_closed.csv','rc_closed_refine.csv'))
        require(len(base)==len(fine)==257, 'missing observation')
        require(all(int(r['n'])==i==int(t['n']) and r['j']==t['j']
                    for i,(r,t) in enumerate(zip(base,fine,strict=True))), 'refinement split')
        # A sensitivity radius, not a validated ODE solution bound. Round up
        # both node and aperture differences to one common decimal allowance.
        delta = max(abs(float(r[k])-float(t[k])) for r,t in zip(base,fine,strict=True)
                    for k in ('x1','x2','x3','flash'))
        radius = (int(delta*2e7)+1)/1e7
        info = dict(max_observed_change=delta, assumed_radius=radius)
        for label,a in [('recorded',0),('screen',radius)]:
            reading = check_trace([[r[k] for k in ('x1','x2','x3')] for r in fine],
                          [2*int(r['j'])-15 for r in fine[:-1]],case_id=name,
                          flash=[r['flash'] for r in fine[:-1]],autonomous=True,
                          amplitude=0 if name=='ideal_zero' else '0.6309573444801932',
                          frequency_mhz=16 if name=='ideal_16' else 4,x_radius=a,v_radius=a)
            info[label]=reading
        data['autonomous'][name]=info
    cases=data['autonomous']
    require(cases['ideal_4']['recorded']['status']=='finite_pass', 'ideal baseline')
    require(cases['finite_4']['screen']['state']['status']=='outside', 'finite gain control')
    require(cases['ideal_16']['recorded']['status']=='outside_input_domain', 'slew control')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    files=['gm_holdout.csv','rc_unseen.csv','rc_closed.csv','rc_closed_refine.csv']
    if args.check:
        files.append('cross.json')
    missing=[k for k in files if not (ROOT/k).is_file()]
    if missing:
        raise SystemExit('Missing '+', '.join(missing)+'. Run make phase4-reproduce. See docs/phase-iv-data.md.')
    record=collect()
    path=ROOT/'cross.json'
    if args.check:
        require(json.loads(path.read_text())==record,'circuit comparison changed')
    else:
        path.write_text(json.dumps(record,indent=2)+'\n')
    print(record['comparison'])
