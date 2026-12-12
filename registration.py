"""Sensitivity of graphical comparisons to frequency-axis registration."""
import numpy as np
from scipy.signal import freqz
from exact import target
from engine import FS, candidate, response
from study import fir, db, dump
from report import read


def analytical(f_mhz):
    """Independent frequency domain path. Input points must be strictly positive."""
    h = candidate()
    s = 2j*np.pi*np.asarray(f_mhz)*1e6/FS
    z = np.exp(s)
    n, d = target()
    # Compute the resonator-zero pair divided by s^2+w^2 in a
    # removable-singularity form using exprel(t) = (exp(t)-1)/t.
    def exprel(t):
        return np.divide(np.expm1(t), t, out=np.ones_like(t), where=t!=0)
    correction = exprel(s)*exprel(s-1j*h.w)*exprel(s+1j*h.w)
    den = np.polyval(d,z)
    ntf = np.polyval(n,z)/den
    signal = (h.p+h.q*s)*correction/den
    return ntf,signal


def build():
    rows = []
    for r in read('data/anchors'):
        series = r['series']
        if series not in ('ntf','alias','signal'):
            continue
        x,dx,y,dy = (float(r[k]) for k in ('x','x_uncertainty','y','y_uncertainty'))
        center = 40-x if series=='alias' else x
        freq = np.linspace(center-dx,center+dx,513)
        ntf, stf = analytical(freq)
        # Check the closed-loop transfer independently at each center.
        ref = response(candidate(),.5,center*1e6)
        np.testing.assert_allclose([ntf[256],stf[256]],ref,rtol=1e-10,atol=2e-13)
        for name in (['design'] if series=='ntf' else ['wide','early']):
            level = db(ntf if series=='ntf' else stf*freqz(fir(name),worN=freq*1e6,fs=FS)[1])
            # These are values on a grid, not interval enclosures. A filter
            # zero between grid points can make the true minimum much lower.
            ok = level<=y+dy
            if r['relation']!='upper_bound':
                ok &= level>=y-dy
            rows.append(dict(id=r['id'],path=name,center_mhz=center,dx_mhz=dx,
                             as_drawn_db=y,dy_db=dy,relation=r['relation'],n=len(freq),
                             model_center_db=level[256],grid_min_db=min(level),
                             grid_max_db=max(level),grid_hits=int(sum(ok)),
                             coarse_hits=int(sum(ok[::2]))))
    dump('registration',rows)


if __name__=='__main__':
    build()
