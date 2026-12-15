"""Aperture, copy and main-edge timing in the autonomous E1 pair."""
import argparse
import csv
import ctypes as cc
from functools import lru_cache
import json
import os
from pathlib import Path
import subprocess

import numpy as np
from scipy.linalg import expm

from engine import FS, Plant, maps
from formal.ctsdm_bound import E1
from study import START, DRIVE, metrics

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results'/'phase4'
P,Q,R,W2,D = map(float,E1)
G = Plant(P,Q,R,D,np.sqrt(W2)).physical()
POINTER = cc.POINTER(cc.c_double)
RMS = 400e-15 * FS
KEYS = ('quiet','main','copy','aperture','same_dacs','shared_clock','same_word',
        'independent','opposite_copies')


@lru_cache(None)
def lib():
    target = ROOT/'.build'/'edges.so'
    target.parent.mkdir(exist_ok=True)
    subprocess.run([os.getenv('CC','cc'), '-std=c11', '-O3', '-ffp-contract=off',
                    '-shared', '-fPIC', str(ROOT/'phase4'/'edges.c'), '-lm', '-o', str(target)],
                   check=True)
    f = cc.CDLL(str(target)).edges
    f.argtypes = [cc.c_long]+[POINTER]*7
    f.restype = cc.c_long
    return f


def evaluate(timing, omega, phase, forced=None, observe=False):
    n = len(timing)
    timing = np.ascontiguousarray(timing, float)
    if (timing.shape != (n,3) or not n or np.any(timing[0,1:]) or
            not np.all(np.isfinite(timing)) or np.max(abs(timing)) > .01):
        raise ValueError('N by 3 clock displacements in ±0.01, idle reset at t=0')
    if forced is not None:
        forced = np.ascontiguousarray(forced,float)
        if forced.shape != (n,) or not np.isfinite(forced).all():
            raise ValueError('forced words')
    spec = np.array([G.p,G.q,G.r,G.w,G.j,omega,DRIVE,phase])
    M = np.ascontiguousarray(maps(G,.5,omega))
    codes = np.empty(n)
    trace = np.empty((n,4)) if observe else None
    peak = np.zeros(3)
    def ptr(x):
        return x.ctypes.data_as(POINTER) if x is not None else None
    length = lib()(n, *map(ptr, [M,spec,timing,forced,codes,trace,peak]))
    if length < 0:
        raise ArithmeticError('nonfinite state')
    return codes[:length], trace, peak


def oracle(timing, omega, phase, forced=None):
    """Propagate in chronological event order with two explicit held word states."""
    M = np.zeros((7,7))
    M[:3,:3] = G.A
    M[:3,3] = [-1.,0.,-G.r-G.j]
    M[:3,4] = [0.,0.,G.j]
    M[0,5] = 1.
    M[5,6], M[6,5] = omega, -omega
    x = np.r_[np.zeros(5), DRIVE*np.sin(phase), DRIVE*np.cos(phase)]
    t = 0.
    v, y = [], []
    for n,(a,b,e) in enumerate(timing):
        for at,kind in sorted([(n+b,0), (n+e,1), (n+.5+a,2)]):
            if at < t:
                raise ValueError('event ordering')
            x = expm(M*(at-t)) @ x
            t = at
            if kind == 0:
                x[4] = x[3]
            elif kind == 1:
                v.append(x[2])
                j = np.clip(np.floor(7.5*x[2])+8,0,15)
                y.append((2*j-15)/15 if forced is None else forced[n])
            else:
                x[3] = y[-1]
    return np.array(y), np.array(v)


def challenge():
    z = np.random.default_rng(6402120)
    err = altered = 0.
    counts = [0,0,0]
    for i in range(8):
        om = 2*np.pi*(4e6 if i%2 else 16e6)/FS
        shifts = z.uniform(-.0099,.0099,(256,3))
        shifts[::5,2] = shifts[::5,1]
        shifts[0,1:] = 0.
        for k,test in enumerate((np.less,np.equal,np.greater)):
            counts[k] += int(np.sum(test(shifts[:,2], shifts[:,1])))
        forced = (2*z.integers(0,16,256)-15)/15 if i >= 4 else None
        y, v = oracle(shifts,om,.14,forced)
        a, trace, _ = evaluate(shifts,om,.14,forced,True)
        np.testing.assert_array_equal(a,y)
        err = max(err,float(np.max(abs(trace[:,3]-v))))
        if i >= 4:
            wrong = shifts.copy()
            wrong[:,1] = 0.
            altered = max(altered, float(np.max(abs(evaluate(wrong,om,.14,forced,True)[1][:,3]-v))))
    if err > 1e-8 or altered < .001 or min(counts) == 0:
        raise ArithmeticError('timing control failed')
    return dict(clocks=sum(counts), aperture_before_at_after=counts, max_abs_error=err,
                omitted_copy_motion_max_error=altered)


def experiment(n=32768):
    for seed in range(6402200,6402204):
        draws = np.random.default_rng(seed).standard_normal((3,n+START))
        draws -= draws[:,START:].mean(axis=1)[:,None]
        draws *= RMS/draws[:,START:].std(axis=1)[:,None]
        a,b,e = draws
        zero = np.zeros_like(a)
        lag = np.roll(a,1)
        for f in (4e6,4.013e6,16e6,16.013e6):
            for i in range(4):
                for label, v in zip(KEYS, [(zero,zero,zero),(a,zero,zero),(zero,a,zero),
                        (zero,zero,a),(a,a,zero),(a,a,a),(a,lag,a),(a,b,e),(a,-a,zero)],strict=True):
                    timing = np.stack(v,axis=-1)
                    timing[0,1:] = 0.
                    codes,_,peak = evaluate(timing, 2*np.pi*f/FS,i*np.pi/2)
                    stopped = bool(max(peak)>32)
                    y = None if stopped else metrics(codes[START:], f)['sndr_db']
                    if label == 'quiet':
                        base = y
                    yield dict(seed=seed,frequency_hz=int(f),phase_quarters=i,path=label,
                               stop=int(stopped),clocks=len(codes),virtual_peak=f'{max(peak):.10f}',
                               sndr_db='' if y is None else f'{y:.8f}',
                               loss_db='' if y is None or base is None else f'{base-y:.8f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick', action='store_true')
    args = parser.parse_args()
    checks = challenge()
    print(checks)
    if not args.quick:
        OUT.mkdir(parents=True,exist_ok=True)
        rows = list(experiment())
        from .records import save_summary
        save_summary(OUT/'timing_checks.json',json.dumps(checks,indent=2)+'\n')
        with open(OUT/'timing.csv','w',newline='') as f:
            w = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
        for k in KEYS:
            values = [float(r['loss_db']) for r in rows if r['path']==k and r['loss_db']!='']
            print(k,len(values),np.median(values) if values else 'none')
