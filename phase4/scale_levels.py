"""Complete the synthetic sensitivity grid without repeating shared drive levels."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import time

import numpy as np

from . import spectra as sp


def extra():
    return sorted(set(sp.levels())-set(sp.levels(True)))


def batch(ordinal):
    seed, pos = divmod(ordinal,4)
    i = sp.QUADS[pos]
    rng = np.random.default_rng([sp.ROOT_SEED, 1, seed, i])
    draws = rng.standard_normal((sp.START+16*sp.SMALL+1024, 5))
    sites = extra()
    return [sp.record_case('scale_levels', ordinal*len(sites)+j,
                           (sp.SWEEP,k/10,i,sp.SMALL,0,'joint',seed),[],[],draws)
            for j,k in enumerate(sites)]


def run(jobs):
    start=time.monotonic()
    with ProcessPoolExecutor(jobs) as pool:
        for group in range(4):
            rows=[]
            for i,b in enumerate(pool.map(batch,range(group*16,group*16+16))):
                rows.extend(b)
                print('Batch',group*16+i+1,'/64',round(time.monotonic()-start,2),'s',flush=True)
            sp.store('ext_levels_'+str(group),rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs',type=int,choices=range(1,9),default=1)
    run(p.parse_args().jobs)
