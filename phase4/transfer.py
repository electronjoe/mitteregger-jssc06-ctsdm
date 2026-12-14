"""Compile and run the fixed-grid enclosure on every tested phase.

The inputs are outward intervals for exact decimal E1 and physical clock units.
"""
import argparse
import csv
import ctypes as cc
from fractions import Fraction as Q
from functools import lru_cache
import os
from pathlib import Path
import subprocess

import numpy as np

from formal import saturation as sat, ctsdm_bound as ct
from phase4.thresholds import ROOT, require

D, LIMB = 30*10**20, 10**11
N = 2**21
ANGLE = sat._pi()/4000
I = ct.I
FIELDS = ['completed','trips','first_trip','closed','excursions','first_over',
          'extra_closed','extra_over','extra_x3_micro','extra_flash_micro',
          'entry_end','first24_closed','first24_over','extra_trips']
CODES = {0:'enclosed',1:'guard',-2:'sum',-3:'guard_overlap',-4:'cut_overlap',
         -5:'switch_overlap',-6:'overlap',-8:'arithmetic',-9:'horizon'}


def fixed(v):
    k = ((v.lo+v.hi)*D+ct.S)//(2*ct.S)
    require((k-1)*ct.S <= v.lo*D <= v.hi*D <= (k+1)*ct.S, 'coefficient width')
    return k


def encode(values):
    require(all(abs(v) <= 512*D for v in values),'limb range')
    return np.array([divmod(v, LIMB) for v in values], dtype=np.int64)


@lru_cache(None)
def phases():
    omega = ANGLE*46
    # For |angle| < 0.001 the degree 12 exponential has tail below
    # 2*0.001^13/13! < 1e-46. The generic trig kernel is too wide here.
    require(ANGLE.mag() < Q(1,1000),'small angle')
    c,s = I(1),I(0)
    for i in range(12,0,-1):
        c,s = 1-ANGLE*s/i, ANGLE*c/i
    pad=I(-Q('1e-46'),Q('1e-46'))
    step = s+pad,c+pad
    a = [(I(0),I(1))]
    while len(a)<8000:
        a += [sat._rotate(z,step) for z in a]
        step = sat._rotate(step,step)
    return [(s,c,c/omega) for s,c in a[:8000]]


@lru_cache(None)
def flow(pair,decay):
    M,h,k,C,_ = ct.model(pair)
    require(-49*M[1][2].hi>=ct.S and -M[1][2].lo<=ct.S and
            M[2][1].lo==M[2][1].hi==ct.S and M[1][1].mag()==M[2][2].mag()==0 and
            (h[0]+1).mag()==(k[0]+1).mag()==0 and (C[2]-1).mag()==0,'generator')
    M[1][1] = I(-decay)
    A=ct.eye(7)
    for second in (False,True):
        F = [[I(0) for _ in range(7)] for _ in range(7)]
        for i in range(3):
            F[i][:3] = M[i]
            # First half holds the previous word in both branches. During
            # the second half only the main DAC has changed.
            F[i][5],F[i][6] = (h[i]-k[i],k[i]) if second else (h[i],I(0))
        F[0][3] = I(1)
        F[3][4],F[4][3] = ANGLE*46,-ANGLE*46
        half = sat._flow([[x/8 for x in r] for r in F])
        half = ct.mm(half,half)
        half = ct.mm(half,half)
        A = ct.mm(half,A)
    coefficients = [fixed(x) for r in A[1:3]
                    for x in (r[1],r[2],r[0],r[5]+r[0]/2,r[6])]
    return A,coefficients,fixed(-C[3])


@lru_cache(None)
def coefficients(pair):
    _,a,d=flow(pair,0)
    _,b,_=flow(pair,16)
    return encode(a+b+[d])


@lru_cache(maxsize=2)
def coordinates(pair):
    factors = [row for rate in (0,16) for row in flow(pair,rate)[0][1:3]]
    return [(c,[r[3]*si+r[4]*co for r in factors])
            for si,co,c in phases()], [r[0] for r in factors]


def stimulus(index,level,pair,end,extra):
    tab,factors=coordinates(pair)
    amplitude=sat._peak(level)
    total=I(0)
    table=[]
    for n in range(8096+extra+1):
        if n==8096:
            # cos(phase)/omega is the negative of a unit sine primitive.
            total += amplitude*(tab[(125*index+46*8096)%8000][0]-tab[(125*index+46*end)%8000][0])
        clock=n if n<8096 else end+n-8096
        i=(125*index+46*clock)%8000
        c,b=tab[i]
        a=amplitude*Q(n,4096) if n<4096 else amplitude if n<8096 else I('.5')
        table.append(fixed(total))
        table.extend(fixed(total*coeff+a*term) for coeff,term in zip(factors,b,strict=True))
        total += a*(c-tab[(i+46)%8000][0])
    return encode(table)


@lru_cache(None)
def library():
    exe = ROOT.parents[1]/'.build'/'transfer.so'
    exe.parent.mkdir(exist_ok=True)
    args=[os.getenv('CC','cc'),'-std=c11','-O3','-Wall','-fPIC','-shared','-o',str(exe),
          str(Path(__file__).with_suffix('.c'))]
    subprocess.run(args,check=True)
    fn=cc.CDLL(str(exe)).certify
    fn.restype = cc.c_int
    fn.argtypes=[cc.c_int]*3+[np.ctypeslib.ndpointer(np.int64, flags='C_CONTIGUOUS')]*3
    return fn


def test(index,level,pair,end=N,recovery=True):
    extra = 512 if recovery else 0
    table=stimulus(index,level,pair,end,extra)
    for enabled in ((1,) if end!=N else (0,1)):
        out=np.zeros(len(FIELDS),dtype=np.int64)
        count=extra if enabled else 0
        ret=library()(end,enabled,count,coefficients(pair),table,out)
        yield dict(phase=index,level=level,topology='pair' if pair else 'direct',
                   policy='E015' if enabled else 'OFF',horizon=end,extra=count,status=CODES[ret],
                   **dict(zip(FIELDS,map(int,out),strict=True)))


def sweep(indices):
    for index in indices:
        for pair in (False,True):
            for level in (-6,-4):
                yield from test(index,level,pair)
        if index in (2,7):
            yield from test(index,-4,False,2**27,False)
        print('Enclosure attempted for phase',index,flush=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase',type=int,choices=range(64))
    p.add_argument('--check',action='store_true')
    p.add_argument('--long',action='store_true',help='include the long stress cases for single-phase runs')
    options=p.parse_args()
    if options.phase is not None and not options.long:
        rows=list(test(options.phase,-4,False))
        if options.check:
            with (ROOT/'phase_outcomes.csv').open() as f:
                expected=next(r for r in csv.DictReader(f) if int(r['phase'])==options.phase)
            off,on=rows
            require(off['completed']==int(expected['direct_off_clocks'])
                    and off['status']==expected['direct_off']
                    and on['status']==expected['direct_on']
                    and on['trips']==int(expected['direct_trips'])
                    and on['entry_end']==int(expected['direct_entry']),'selected transfer case changed')
        for row in rows:
            print(row)
    else:
        rows=list(sweep(range(64) if options.phase is None else (options.phase,)))
        if options.phase is not None:
            print(rows)
        else:
            path=ROOT/'transfer.csv'
            if options.check:
                with path.open() as f:
                    require(list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows],
                            'transfer mismatch')
            else:
                with path.open('w',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
                    w.writeheader()
                    w.writerows(rows)
