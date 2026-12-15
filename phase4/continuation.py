"""Continue all original protection cases plus the RC, delay and level sensitivities.

Numerical experiment only. A 'return' here means a subsequent sampled point
inside 32. Even a return on the final sample is counted. See also open_at_end.
"""
import argparse
import csv
import ctypes as c
from functools import lru_cache
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import mpmath as mp
import numpy as np

from . import shield as sh
from .guard import dispatch, emit, MODELS
from .thresholds import ROOT, require

POL=sh.policies()
WIN=['E015','E019','E025','E026','E027','E031','E035','E023']
for value in (4.5,4.7,4.8,5,5.5,6,8):
    POL[f'X{value}']=sh.Policy('x3',0,value,4,1/16)


for value in (2.1,2.2,2.3,2.36,2.4,2.5,2.6,2.8,3,4):
    POL[f'B{value}']=sh.Policy('x2',0,value,4,1/16)


@lru_cache(None)
def kernel():
    with TemporaryDirectory() as temp:
        lib=temp+'/flow.so'
        subprocess.run([os.getenv('CC','cc'),'-O3','-std=c11','-ffp-contract=off',
                        '-shared','-fPIC',str(Path(__file__).with_name('continue.c')),
                        '-lm','-o',lib],check=True)
        f=c.CDLL(lib).observe
    f.argtypes=[c.c_int]*9+[c.c_double]*3+[np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')]*3
    return f


@lru_cache(None)
def maps(pair,rc,mhz,tau,hold):
    # Input vector is (x1,x2,x3,previous numerator,current numerator,sin,cos).
    # Close each half independently and change only the main branch midway.
    with mp.workdps(42):
        k=mp.mpf(100)/rc
        edges=[]
        for closed in (False,True):
            m=sh.generator(pair,mhz,0,held=hold and closed)
            for j in range(3):
                for i in range(7):
                    m[j,i]*=k
            if closed and not hold:
                m[1,1]=-1/tau
            edges.append(mp.expm(m/2))
        first=mp.eye(7)
        first[3,3]=first[4,3]=mp.mpf(1)/15
        first[4,4]=0
        out=[]
        for left in edges:
            mid=left*first
            mid[3,:]=mp.zeros(1,7)
            mid[3,4]=mp.mpf(1)/15
            for right in edges:
                out.extend((right*mid)[1:3,:].tolist())
        return np.ascontiguousarray(out,dtype=float)


@lru_cache(8)
def wave(drive):
    return sh.waveform(drive).astype(float)/sh.SCALE


def observe(drive,pair,name,rc=100):
    p=POL[name]
    extra=sh.BLOCKS*sh.BLOCK if drive.length else 0
    a=np.zeros(9)
    code=kernel()(drive.H,extra,drive.prefix,drive.period,drive.pre,sh.MODES.index(p.mode),
                  sh.SENSORS.index(p.sensor),int(2*p.delay),2*p.dwell,p.H,
                  float(sh.plant(pair)[4]),100/rc,maps(pair,rc,drive.mhz,p.tau,p.mode=='hold'),
                  wave(drive),a)
    require(code==0,'numerical ceiling')
    return a


def phase(i):
    rows=[]
    def trial(group,d,pair,rc,names):
        off=observe(d,pair,'OFF',rc)[0]
        for name in names:
            stop,back,action,peak,worst,above,span,end,sensed=observe(d,pair,name,rc)
            key=(group,MODELS[pair],rc,d.level if not d.length else 0,name)
            rows.append((key,dict(cases=1,off32=int(off>=0),acted=int(action>=0),
                acted_on_survivor=int(action>=0 and off<0),
                rescues=int(0<=action<off and stop<0),above32=int(stop>=0),
                above64=int(above),returned=int(back>=0),open_at_end=int(end),
                longest_outside=int(span),peak_x3=peak,peak_state=worst,peak_sensor=sensed),i,off,stop))
    for pair in (False,True):
        for level in (-6,-4):
            d=sh.Stimulus(i,level)
            for rc in (98,99,100,101,102):
                names=['E015','E027']
                if rc==100:
                    names+=['P029','P015','P003']+[n for n in POL if n.startswith(('X','B'))]
                    if not pair:
                        names+=[n for n in WIN if n not in names]
                trial('ramp',d,pair,rc,names)
            if i in sh.PHASES:
                trial('screen',d,pair,100,[n for n in POL if n.startswith(('E','P','L'))])
                trial('reset',sh.Stimulus(i,level,pre=1),pair,100,['E015','P029'])
        if i==0:
            for pre in (0,1):
                for length in (4,16,64,160):
                    for peak in (1.,1.2):
                        trial('burst',sh.Stimulus(i,length=length,peak=peak,pre=pre),pair,
                              100,['E015','P029']+[n for n in POL if n.startswith('L')])
    return rows


def run(jobs,check):
    with (ROOT/'phase_outcomes.csv').open() as f:
        ref=list(csv.DictReader(f))
    totals={}
    for key,r,i,off,stop in dispatch(phase,jobs):
        group,model,rc,level,name=key
        if key==('ramp',model,100,-4,'E015'):
            for v,s in [(off,'off'),(stop,'on')]:
                k=model+'_'+s
                expected=int(ref[i][k+'_clocks']) if ref[i][k]=='guard' else -1
                require(v==expected,f'{model} phase {i} {s}: {v} vs {expected}')
        if key not in totals:
            totals[key]=r
        else:
            t=totals[key]
            for k,v in r.items():
                t[k]=max(t[k],v) if k.startswith(('peak','longest')) else t[k]+v
    rows=[]
    for (group,model,rc,level,name),r in sorted(totals.items()):
        for k in ('peak_state','peak_x3','peak_sensor'):
            r[k]=f'{r[k]:.5g}'
        p=POL[name]
        rows.append(dict(study=group,model=model,rc_percent=rc,level_tenths=level,policy=name,
                         sensor=p.sensor,H=p.H,delay=p.delay,dwell=p.dwell,tau=p.tau,**r))
    emit('continuation',rows,check)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--jobs',type=int,default=2)
    a.add_argument('--check',action='store_true')
    args=a.parse_args()
    run(args.jobs,args.check)
