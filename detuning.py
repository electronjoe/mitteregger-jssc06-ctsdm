"""Post-baseline test for repeating words in deterministic harmonic records."""
import numpy as np
from math import gcd

from study import START, DRIVE, RATE, candidate, decimate, dump, metrics, run


def run_probes():
    rows = []
    for mhz, n, lag in [(4,32768,320),(16,2097152,520)]:
        for phase, offset, size in [(0,0,n),(.13,0,32768),(0,200.,32768),(0,0,32768)]:
            if mhz==4 and len(rows)==3:
                break
            f = mhz*1e6+offset
            k = 16*size
            t = run(candidate(), START+k+1024, DRIVE, f, phase=phase)
            assert not t.escaped
            z = t.codes[START:START+k]
            diff = np.flatnonzero(z[:-lag]!=z[lag:])
            start = int(diff[-1]+1) if len(diff) else 0
            suffix = k-start
            y = decimate(t.codes,size)
            # A single near-commensurate frequency offset can create mask
            # overlaps as harmonics separate. SNDR uses only the signal mask.
            from meter import analyze
            m = analyze(y,RATE,f,RATE/2,harmonics=1)
            outlag = lag//gcd(lag,16)
            last = min(size//2, 4096)
            rows.append(dict(mhz=mhz,n=size,phase_rad=phase,offset_hz=offset,lag=lag,
                             mismatch_count=len(diff),prefix_before_repeating_suffix=start,
                             complete_repeats=suffix//lag,output_lag=outlag,
                             final_output_max_delta=max(abs(y[-last:]-y[-last-outlag:-outlag])),
                             sndr_db=m['sndr_db']))
    dump('periodicity',rows)


if __name__=='__main__':
    run_probes()
