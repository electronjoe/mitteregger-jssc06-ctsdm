"""Small public tables of synthetic outcomes. Keep individual solver records local."""
import argparse
import csv
import json
from .thresholds import ROOT


def summarize():
    with (ROOT/'transfer.csv').open() as f:
        rows={(int(r['phase']),r['topology'],r['policy']):r for r in csv.DictReader(f)
              if r['level']=='-4' and r['horizon']=='2097152'}
    summary=[]
    for index in range(64):
        out={'phase':index}
        for top in ['direct','pair']:
            off,on=[rows[index,top,p] for p in ('OFF','E015')]
            out.update({top+'_off':off['status'],top+'_off_clocks':off['completed'],
                        top+'_on':on['status'],top+'_on_clocks':min(2097152,int(on['completed'])),
                        top+'_trips':on['trips'],top+'_entry':on['entry_end']})
        summary.append(out)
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
    data['first_transition']=[{key:r[key] for key in ('branch','qerr','cerr_ps','status')}
                              for r in device['cases'][0]['events'][:4]]
    x=device['interaction']['settings'][-1]
    data['interaction']={k:x[k] for k in ('setting','interaction_fC','fraction')}
    (ROOT/'devices_summary.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mos',action='store_true')
    mos() if p.parse_args().mos else summarize()
