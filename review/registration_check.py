"""Independent registration review by trig identities and symmetric FIR sums."""
import csv
import json
from pathlib import Path

import numpy as np


def check(row, n, base):
    d = base['target']['D']
    w = np.sqrt(base['loop']['w2'])
    q, p = base['loop']['b'], base['loop']['c']
    center, width = float(row['center_mhz']), float(row['dx_mhz'])
    freq = np.linspace(center-width, center+width, n)
    omega = 2*np.pi*freq/640
    det = np.abs(np.exp(3j*omega)+d[1]*np.exp(2j*omega)+d[2]*np.exp(1j*omega)+d[3])
    level = np.abs(8*np.sin(omega/2)*np.sin((omega-w)/2)*np.sin((omega+w)/2))/det
    if row['path'] != 'design':
        half, fc, b = (1024, 20, 9) if row['path']=='wide' else (512, 19, 8)
        k = np.arange(half+1)
        taps = np.sinc(2*fc/640*k)*np.i0(b*np.sqrt(1-(k/half)**2))
        taps[1:] *= 2
        taps /= np.sum(taps)
        h = np.abs(np.cos(np.outer(omega, k)) @ taps)
        level = (h*np.hypot(p,q*omega)*np.sinc(omega/(2*np.pi)) *
                 np.sinc((omega-w)/(2*np.pi))*np.sinc((omega+w)/(2*np.pi))/det)
    db = 20*np.log10(level)
    low, high = float(row['as_drawn_db'])+np.array([-1,1])*float(row['dy_db'])
    ok = (db<=high) & ((db>=low) | (row['relation']=='upper_bound'))
    if n==513:
        assert sum(ok)==int(row['grid_hits']) and sum(ok[::2])==int(row['coarse_hits'])
        ref = [float(row[k]) for k in ['model_center_db','grid_min_db','grid_max_db']]
        return abs(np.array([db[n//2],db.min(),db.max()])-ref)
    print(row['id'], row['path'], db.min(), db.max(), sum(ok))
    assert bool(sum(ok)) == bool(int(row['grid_hits']))


if __name__=='__main__':
    with Path('results/registration.csv').open() as f:
        rows = list(csv.DictReader(f))
    base = json.loads(Path('results/exact_baseline.json').read_text())
    errors = np.max([check(r,513,base) for r in rows],axis=0)
    print(len(rows), 'rows, max absolute dB differences at center, min, max', errors)
    assert max(errors) < 1e-3
    for r in rows:
        if r['id'] in ('signal4','signal5','alias4'):
            check(r,8193,base)
