"""Small public tables of synthetic outcomes. Keep individual solver records local."""
import argparse
import csv
import json
from collections import Counter
from statistics import median
from .thresholds import ROOT


def outcomes(records):
    rows={(int(r['phase']),r['topology'],r['policy']):r for r in records
          if int(r['level'])==-4 and int(r['horizon'])==2097152}
    summary=[]
    for index in range(64):
        out={'phase':index}
        for top in ['direct','pair']:
            off,on=[rows[index,top,p] for p in ('OFF','E015')]
            out.update({top+'_off':off['status'],top+'_off_clocks':off['completed'],
                        top+'_on':on['status'],top+'_on_clocks':min(2097152,int(on['completed'])),
                        top+'_trips':on['trips'],top+'_entry':on['entry_end']})
        summary.append(out)
    return summary


def summarize():
    with (ROOT/'transfer.csv').open() as f:
        summary=outcomes(csv.DictReader(f))
    with (ROOT/'phase_outcomes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(summary)


def mos():
    device=json.loads((ROOT/'device_spice.json').read_text())
    data={k:device[k] for k in ('kit','sha256','ids_A','unit_uA','settings','counts','fit_sha256')}
    data['changes']=device['refined']['changes']
    changes=data['changes']['open_to_inside']
    counts=data['counts'].copy()
    counts['open']-=changes
    counts['inside']+=changes
    data['final_counts']=counts
    refined={(c['name'],r['t_ps'],r['branch']):r['status']
             for c in device['refined']['cases'] for r in c['events']}
    groups={'nominal':Counter(),'changed':Counter()}
    for case in device['cases']:
        nominal=case['name'].endswith('-tt-1.2V-27C-100ohm-0.6Vcm-1x-fixed')
        group=groups['nominal' if nominal else 'changed']
        for r in case['events']:
            if r['switched']:
                group[refined.pop((case['name'],r['t_ps'],r['branch']),r['status'])]+=1
    if refined or groups['nominal']+groups['changed']!=counts:
        raise ArithmeticError('fit-condition split')
    data['by_condition']=groups
    data['first_transition']=[{key:r[key] for key in ('branch','qerr','cerr_ps','status')}
                              for r in device['cases'][0]['events'][:4]]
    x=device['interaction']['settings'][-1]
    data['interaction']={k:x[k] for k in ('setting','interaction_fC','fraction')}
    (ROOT/'devices_summary.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')


def diagnostics():
    def read(key):
        with (ROOT/(key+'.csv')).open() as f:
            return list(csv.DictReader(f))
    from .guard import emit
    strips=[]
    for r in read('shield_trace'):
        if r['segment'] in ('e015_trip','restore'):
            strips.append({k:r[k] for k in ['segment','policy','n','x3','flash','word',
                                            'trip','first_closed','vc2_V']})
    emit('switch_samples',strips,False)
    emit('switch_comparison',[{'n':r['n'],'vc2_end':r['vc2_end']} for r in read('rc_switch')
                            if r['case']=='autonomous_0.25'],False)
    recovery={}
    blocks=read('shield_blocks')
    for model in ['direct','pair']:
        rows=[r for r in read('shield_cases') if
              (r['policy'],r['topology'],r['level_db'],r['burst_T'],r['pre'],r['rescue'])==
              ('E015',model,'-0.4','0','0','1')]
        ids={r['case_id'] for r in rows}
        scores=[float(r['delta_sndr_db']) for r in blocks
                if r['case_id'] in ids and int(r['block'])>=2]
        recovery[model]=dict(rescues=len(ids),pairs_by_end=Counter(str(int(r['latency_T'])//32768)
                              for r in rows),relapses=sum(bool(r['relapse']) for r in rows),
                              after_first_min_db=min(scores),after_first_max_db=max(scores))
    table=read('shield_transfer')
    for t in table:
        ids={r['case_id']:int(r['latency_T'])//32768 for r in read('shield_cases') if
             (r['policy'],r['topology'],r['level_db'],r['burst_T'],r['pre'],r['rescue'])==
             (t['policy'],t['topology'],'-0.4','0','0','1') and r['latency_T'] and
             ((int(r['phase']) in (2,7))==(t['phases']=='original'))}
        scores=[float(r['delta_sndr_db']) for r in blocks
                if r['case_id'] in ids and int(r['block'])>=2]
        t.update(rescue_blocks12=list(ids.values()).count(2),
                 rescue_blocks23=list(ids.values()).count(3),min_sndr_delta_after_first_db=min(scores))
    if table!=[{**r,'rescue_blocks12':int(r['rescue_blocks12']),
                'rescue_blocks23':int(r['rescue_blocks23']),
                'min_sndr_delta_after_first_db':float(r['min_sndr_delta_after_first_db'])}
               for r in read('shield_transfer')]:
        raise ArithmeticError('transfer block totals')
    time=read('timing')
    shared=[r for r in time if r['path']=='shared_clock']
    seeds=sorted({r['seed'] for r in shared})
    timing=dict(records=len(time),seeds=seeds,shared_median_db=median(float(r['loss_db']) for r in shared),
                per_seed_db=[median(float(r['loss_db']) for r in shared if r['seed']==s) for s in seeds],
                aperture_improved=sum(float(r['loss_db'])<0 for r in time if r['path']=='aperture'))
    samples=[{k:r[k] for k in ('case','ideal_x3','x3','flash','j')} for r in read('rc_closed')
             if r['case'] in ('ideal_4','finite_4') and r['n']=='1']
    gain=json.loads((ROOT/'proof-gains.json').read_text())
    dev=json.loads((ROOT/'device.json').read_text())
    midpoint=json.loads((ROOT/'switched.json').read_text())
    data=dict(timing=timing,recovery=recovery,decision_one=samples,
              gains=dict(counts=Counter(r['status'] for r in gain['trials']),
                         first_radius=gain['conditioning'][0]['k_radius']),
              replica=[{k:r['rc'][k] for k in ('attempts','success','replica_success')}
                       for r in dev['corners'].values()],
              midpoint=dict(cases=len(midpoint),timely=sum(0<=r['closure_half']<2*r['stop']
                            for r in midpoint if r['status']=='stop')))
    (ROOT/'diagnostics.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mos',action='store_true')
    p.add_argument('--diagnostics',action='store_true')
    a=p.parse_args()
    if a.mos:
        mos()
    elif a.diagnostics:
        diagnostics()
    else:
        summarize()
