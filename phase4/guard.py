"""Recheck finite limits. Integer intervals. Inputs fixed to the nominal E1 ramp.

No claim about behaviour after the last clock. The threshold grid is exploratory.
All thresholds below are integer thousandths, with release at four fifths.
"""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import io
from collections import defaultdict
from . import transfer as tr
from .thresholds import ROOT, require

N, LONG = tr.N, 2**27
MODELS = ('direct','pair')
GRIDS = {
    'direct': {'x3': (3860,3870,3900,4000,4179,4300,4500,4700,4750,4800,4900,5000),
               'flash': (3100,3175,3200,3217,3300,3400,3500,3600,3800,4000)},
    'pair': {'x3': (3170,3180,3200,3217,3250,3300,3350,3400,3500,3600,3800,4000,4100,4179,4250,4300)},
}


def ramp(i, pair, level, n, sensor, h, guard):
    # The table through the first 8096 samples is independent of n.
    drive = tr.stimulus(i,level,pair,n,0)
    return tr.certify(drive,pair,n,sensor,h,guard)


def long_phase(i):
    result=[]
    for pair in (False,True):
        record=ramp(i,pair,-4,LONG,1,4179,64)
        require(record['status']=='enclosed', f'long {i} {pair} {record}')
        result.append(dict(phase=i,model=MODELS[pair],clocks=LONG,
                           **{k:record[k] for k in ('first32','return32','peak3_micro','trips','excursions')}))
    return result


def dispatch(func, jobs):
    tr.library()  # validate C source before starting workers
    with ProcessPoolExecutor(jobs) as pool:
        for i,rows in enumerate(pool.map(func,range(64))):
            print(func.__name__,i,flush=True)
            yield from rows


def emit(name, rows, check):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    path=ROOT/(name+'.csv')
    if check:
        require(path.read_text()==buf.getvalue(),name+' changed')
    else:
        path.write_text(buf.getvalue())


def sweep_phase(i):
    rows=[]
    for pair,model in enumerate(MODELS):
        drive=[tr.stimulus(i,level,pair,N,512) for level in (-6,-4)]
        off=[tr.certify(d,pair,N,0) for d in drive]
        require(off[0]['status']=='enclosed' and off[1]['status'] in ('guard','enclosed'),'controls')
        for name,grid in GRIDS[model].items():
            sensor=1 if name=='x3' else 2
            peak=off[0]['peak3_micro' if sensor==1 else 'peakv_micro']
            for h in grid:
                # For H above a proven quiet maximum the entire OFF path is
                # identical by induction. Otherwise explicitly enclose it.
                q=off[0] if peak<h*1000 else tr.certify(drive[0],pair,N,sensor,h,64)
                r=tr.certify(drive[1],pair,N,sensor,h,64,512 if h==3217 else 0)
                require(q['status']=='enclosed' and r['status'] in ('enclosed','guard'),
                        f'{model} {i} {name} {h}: {q}, {r}')
                stop=off[1]['first32']
                rescue=stop>=0 and 0<=r['first_trip']<stop and r['first32']<0
                rows.append(((model,name,h), dict(phase=i,quiet_peak_micro=peak,
                    quiet_trip=int(q['trips']>0), off32=stop, first32=r['first32'],
                    above64=int(r['status']=='guard'),peak3_micro=r['peak3_micro'],
                    peakv_micro=r['peakv_micro'],trips=r['trips'],rescue=int(rescue),
                    entry=r['entry_end'])))
    return rows


def sweep(jobs,check):
    cases=defaultdict(list)
    for key,r in dispatch(sweep_phase,jobs):
        cases[key].append(r)
    totals,flash=[],[]
    for (model,sensor,h),rows in cases.items():
        require(len(rows)==64,'missing phase')
        quiet=max(r['quiet_peak_micro'] for r in rows)
        incl=sum(r['above64'] for r in rows)
        totals.append(dict(model=model,sensor=sensor,H_milli=h,quiet_peak_micro=quiet,
            gap_micro=h*1000-quiet,quiet_trips=sum(r['quiet_trip'] for r in rows),
            off32=sum(r['off32']>=0 for r in rows),rescues=sum(r['rescue'] for r in rows),
            above32=sum(r['first32']>=0 for r in rows),above64=incl,
            peak3_micro='' if incl else max(r['peak3_micro'] for r in rows),
            peakv_micro='' if incl else max(r['peakv_micro'] for r in rows)))
        if h==3217 and (model=='pair' or sensor=='flash'):
            flash.extend(dict(model=model,**r) for r in rows)
    emit('guard_sweep',totals,check)
    emit('flash_outcomes',flash,check)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('study',choices=['long','sweep'])
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    if args.study=='sweep':
        sweep(args.jobs,args.check)
    if args.study=='long':
        emit('long_guard',list(dispatch(long_phase,args.jobs)),args.check)


if __name__=='__main__':
    main()
