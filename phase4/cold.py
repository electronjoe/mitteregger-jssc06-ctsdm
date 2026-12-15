"""Autonomous active-RC E015 switch from reset, abrupt 3.68 MHz sine.

The expected path is computed separately, never imposed on the circuit.
"""
import argparse
import numpy as np
from scipy.linalg import expm
from . import shield as sh
from .rc_switch import exercise, Solver
from .guard import emit
from .thresholds import require


def reference(phase=16,count=64):
    maps=[expm(np.array(sh.generator(False,3.68,r).tolist(),float)/2) for r in (0,16)]
    rows=[]
    x=np.zeros(3)
    prev=0
    d=float(sh.plant(False)[4])
    on=None
    for n in range(count):
        theta=2*np.pi*(phase/64+3.68*n/640)
        a,b=10**(-.4/20)*np.array([np.sin(theta),np.cos(theta)])
        v=x[2]-prev*d/15
        word=int(np.clip(2*np.floor(7.5*v)+1,-15,15))
        if on is None and abs(x[2])>4.179:
            on=n
        elif on is not None and n-on>=4 and abs(x[2])<=.8*4.179:
            on=None
        closed=int(on is not None)
        m=maps[closed]
        mid=m@np.r_[x,prev/15,prev/15,a,b]
        mid[3]=word/15
        end=m@mid
        row=dict(n=n,word=word,previous=prev,sine=a,cosine=b,flash=v,sensor=x[2],
                 first_closed=closed,second_closed=closed,H=4.179)
        for tag,z in [('',x),('_mid',mid),('_end',end)]:
            row.update({f'x{i+1}'+tag:u for i,u in enumerate(z[:3])})
        rows.append(row)
        x,prev=end[:3],word
    return rows


def run(check):
    ref=reference()
    out=[]
    for step in (.5,.25):
        _,r=exercise(ref,True,Solver(step_ps=step))
        require(r['switches'],'no trip')
        out.append(dict(step_ps=step,clocks=len(ref),reference_first=next(
            v['n'] for v in ref if v['first_closed']),first_switch=r['switches'][0],
            closed_clocks=r['closed_clocks'],first_word_split=r['first_word_split'],
            first_gate_split=r['first_switch_split'],state_error=f"{r['max_state_error']:.3g}"))
    emit('cold_switch',out,check)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    run(parser.parse_args().check)
