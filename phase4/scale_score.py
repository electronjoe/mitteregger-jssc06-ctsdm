"""Apply the frozen scoring rules to all seven synthetic drive assumptions."""
import csv
from itertools import product
from . import spectra as sp, spectra_score as score, scale_levels, scale_tones


def checked_extra(job):
    if job=='noisy_levels':
        rows=[r for k in range(4) for r in score.load('ext_levels_'+str(k))]
        prefix='scale_levels'
        trials=((sp.SWEEP,k/10,i,sp.SMALL,0,'joint',seed)
                for seed,i,k in product(range(16),sp.QUADS,scale_levels.extra()))
    else:
        prefix=scale_tones.name(job)
        with (sp.OUT/(prefix+'.csv')).open() as f:
            rows=list(csv.DictReader(f))
        trials=scale_tones.cases(job)
    for j,(row,trial) in enumerate(zip(rows,trials,strict=True)):
        observed=(int(row['hz']),float(row['dac_db']),int(row['phase']),int(row['n']),
                  int(row['prior15']),row['mode'],int(row['seed']))
        if (row['case']!=f'{prefix}-{j:05d}' or trial!=observed
                or row['status'] not in ('complete','guard','nonfinite')):
            raise ValueError(('corrupt extended trial',j))
    return rows


def score_all():
    null=score.null_maxima()
    boot={}
    groups=[]
    for job in ('noisy_screen','noisy','noisy_levels'):
        # Sets of drive values are disjoint, ordering within each remains seed then phase.
        rows=score.checked(job)+checked_extra(job)
        groups.extend(score.grouped(job,null,boot,rows))
        del rows
    boxes,joint=score.joint(groups,boot,extend=True)
    if (len(boxes),len(joint))!=(252,28):
        raise ValueError('missing extended scores')
    for name,data in [('groups',groups),('boxes',boxes),('joint',joint)]:
        sp.store('ext_'+name,data)
    for name in ('boxes','joint'):
        old=[r for r in score.load(name) if r['mode']=='joint']
        new=[r for r in score.load('ext_'+name) if r['fs_dac']=='-4']
        if old!=new:
            raise ValueError('primary scores changed: '+name)
    for r in joint:
        print(*(r[k] for k in ('fs_dac','plot_fs','path','tone_stops','rising_inside',
                               'tone_metrics','sampled_joint','joint')))


if __name__=='__main__':
    score_all()
