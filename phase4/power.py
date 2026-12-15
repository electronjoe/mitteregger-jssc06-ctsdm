"""Known-power test through the nonlinear kernel and density sensitivity.

The gate observes the injected increment at x1. It does not assume that an
equal power increment must survive quantization, filtering and scoring.
"""
import argparse
import csv
import numpy as np
from . import spectra as s
from .guard import emit
from .thresholds import ROOT, require


def power_test():
    n=64
    count=s.START+16*n+1024
    draws=np.random.default_rng(6402006).standard_normal((count,5))
    for hz in s.TONES:
        w=2*np.pi*hz/s.FS
        for mode in (*s.SOURCES,'joint'):
            trace=[]
            words,state=s.simulate(hz,-4,0,n,mode=mode,draws=draws,trace=trace,capture=(0,4096))
            require(len(trace)==4096 and not state[11],'noise fixture stopped')
            # Independent integration of the sinusoid and two half-word holds.
            t=np.arange(len(trace))
            before=np.array([r[1] for r in trace])
            after=np.array([r[2] for r in trace])
            u=10**(-.2)*(np.cos(w*t)-np.cos(w*(t+1)))/w
            code=(before[:,3]+words[t]/15)/2
            observed=after[:,0]-before[:,0]-u+code
            mask=np.array([mode in (key,'joint') for key in s.SOURCES])
            z=draws[t]*s.DENSITY*np.sqrt(s.FS/2)*mask
            expected=z[:,0]+z[:,1]-z[:,2]-code*z[:,3]+z[:,4]
            db=10*np.log10((observed@observed)/(expected@expected))
            error=max(abs(expected-observed))
            require(abs(db)<.2 and error<1e-11,'production power or signed residual')
            print(hz,mode,'power error dB',f'{db:.4g}','max signed residual',f'{error:.3g}')


def sensitivity(check):
    with (ROOT/'spectra_budget.csv').open() as f:
        budget=list(csv.DictReader(f))
    rows=[]
    for hz in s.TONES:
        b={r['source']:r for r in budget if r['path']=='wide' and int(r['hz'])==hz}
        h=s.response(s.E,.5,hz)[1]
        taps=s.fir('wide')
        gain=taps@np.exp(-2j*np.pi*hz/s.FS*np.arange(len(taps)))
        carrier=10**(-.4)*abs(h*gain)**2/2
        for factor in (0,.5,1,1.5,2):
            power=float(b['joint']['baseline'])
            for source in s.SOURCES:
                scale=factor if source in ('amplifier','dac','reference') else 1
                power+=float(b[source]['predicted_delta'])*scale**2
            rows.append(dict(hz=hz,density_factor=factor,linear_snr_db=f'{10*np.log10(carrier/power):.3f}'))
    emit('density',rows,check)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    power_test()
    sensitivity(args.check)
