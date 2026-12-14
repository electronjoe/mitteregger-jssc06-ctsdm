"""Calibration of a switched noise-transfer fixture, with known folded power."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

N = 160
T = 1/640e6
OUT = Path(__file__).resolve().parents[1]/'results'/'phase4'


def fixture():
    # One coherent period. Two independent, fixed phase families. Each image
    # at 640-f MHz folds to f MHz. Unit peak total in each band before mixing.
    phases = np.random.default_rng(6402121).uniform(0, 2*np.pi, (2,5))
    return [(float(f),.2,float(a)) for g in range(2)
            for f,a in zip((np.arange(4,21,4) if not g else 640-np.arange(4,21,4)),
                           phases[g])]


def predicted(terms, switching=True):
    signal = np.zeros(N)
    for f,amplitude,phase in terms:
        k = 2j*np.pi*f/640
        integral = (-np.expm1(k/2)**2 if switching else np.expm1(k))/k
        signal += amplitude*(np.exp(k*np.arange(N)+1j*phase)*integral).imag
    return signal


def transient(terms, steps):
    # A 1 mS controlled source charges a 1.5625 pF capacitor. The observation
    # is the difference across one clock. No alias-filter fit or E1 assumption.
    terms_str = '+'.join(f'{a}*sin(2*pi*{f}e6*time+{phi:.17g})' for f,a,phi in terms)
    deck = f"""Signed charge folding test
.param T=1562.5p e=1f
Vsw sw 0 pulse(1 -1 {{T/2-e/2}} {{e}} {{e}} {{T/2-e}} {{T}})
Bdrive 0 x I=1m*v(sw)*({terms_str})
Cload x 0 1.5625p ic=0
.options method=trap reltol=1e-9 abstol=1e-15 vntol=1e-12
.tran {T/steps:.16g} {(N+.1)*T:.16g} 0 {T/steps:.16g} uic
.control
set numdgt=15
set wr_singlescale
run
wrdata charge.dat v(x)
quit
.endc
.end
"""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder/'fold.cir').write_text(deck)
        r = subprocess.run(['ngspice','-n','-b','fold.cir'],cwd=folder,timeout=90,
                           capture_output=True,text=True)
        if r.returncode or 'error' in (r.stdout+r.stderr).lower() or not (folder/'charge.dat').exists():
            raise RuntimeError('ngspice did not complete the folding fixture')
        t,x = np.loadtxt(folder/'charge.dat').T
    if not (np.isfinite(x).all() and (np.diff(t)>=0).all() and t[-1]>=N*T):
        raise ValueError('invalid transient')
    return np.diff(np.interp(T*np.arange(N+1), np.r_[0,t], np.r_[0,x]))


def power(x):
    return float(np.mean(x**2))


def run():
    tones = fixture()
    data, refs = {}, []
    for name,vals in [('base',tones[:5]),('image',tones[5:]),('joint',tones)]:
        ref = predicted(vals)
        refs.append(ref)
        passes = []
        for steps in (64,128,256):
            x = transient(vals,steps)
            err = 10*np.log10(power(x)/power(ref))
            if not abs(err)<.2:
                raise ArithmeticError('power check failed')
            passes.append(dict(max_step_T=1/steps,observed=power(x),difference_dB=float(err),
                               max_abs_difference=float(max(abs(x-ref)))))
        data[name] = dict(predicted=power(ref),runs=passes)
    wrong = 10*np.log10(power(predicted(tones[5:],False))/power(refs[1]))
    if not abs(wrong)>1:
        raise ArithmeticError('unswitched control was missed')
    data['cross_power'] = float(2*np.mean(refs[0]*refs[1]))
    data['image_omitted_switch_db'] = float(wrong)
    np.testing.assert_allclose(power(refs[2]),power(refs[0])+power(refs[1])+data['cross_power'],
                               rtol=1e-12)
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    path = OUT/'folding.json'
    data = run()
    if args.check:
        ref = json.loads(path.read_text())
        for key in ('base','image','joint'):
            for a,b in zip(data[key]['runs'],ref[key]['runs'],strict=True):
                np.testing.assert_allclose(a['difference_dB'],b['difference_dB'],atol=.002,rtol=0)
    else:
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_text(json.dumps(data,indent=2)+'\n')
    print('Worst power discrepancy (dB)',max(abs(x['difference_dB'])
          for k in ('base','image','joint') for x in data[k]['runs']))
