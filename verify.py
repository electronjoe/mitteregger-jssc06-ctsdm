"""Check a full public build and record its computational source identity."""
from collections import Counter
from hashlib import sha256
import json
from importlib.metadata import version
import os
from pathlib import Path
import platform
import re
import subprocess

from PIL import Image
import numpy as np
from report import read, one, subset, values, save, OUT


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_links():
    links = 0
    for md in [Path('README.md'), *Path('docs').glob('*.md'), *Path('review').glob('*.md'),
               *Path('formal').glob('*.md')]:
        for target in re.findall(r'\]\(([^()\s]+)\)',md.read_text()):
            if target.startswith(('https://','#')):
                continue
            assert (md.parent/target.split('#')[0]).exists(), (md, target)
            links += 1
    return links


def checks():
    claims = read('data/claims')
    assert len({r['id'] for r in claims})==len(claims)==66
    for i in range(1,20):
        assert one(claims,id=f'F{i:02d}')
    assert len(read('data/parameters'))==58
    assert len(read('data/anchors'))==45
    assert all(all(r.values()) for r in claims)
    rows = read('comparison')
    assert len(rows)==51 and all(np.isfinite(values(rows,'calculated')))
    assert abs(float(one(rows,target='Modulator FoM')['calculated'])-122.0703125)<1e-6
    assert max(values(subset(read('alignment'),mode='common',steps=64),'max_v'))<1e-8
    assert max(values(subset(read('returns'),model='coupled'),'peak'))<1e-9
    assert min(values(subset(read('family')),'on_4_sndr'))>78
    assert max(values(read('family'),'off_4_clocks'))<128
    d = read('delay')
    assert len(d)==987
    view = subset(d,n=32768)
    assert len(view)==957
    assert len({(r['design'],r['level'],r['edge']) for r in view})==len(view)
    assert all((r['status']=='escape')==(not r['sndr_db']) for r in d)
    for mhz,n in [(4,32768),(16,2097152)]:
        for path in ['wide','early']:
            row = one(read('records'),tone_mhz=mhz,path=path)
            assert int(row['n'])==n and float(row['fs'])==40e6
            assert 2.37<float(row['enbw_bins'])<2.38
            assert len(subset(read('bins'),tone_mhz=mhz,path=path))==800
    assert all(bool(r['published']) == bool(r['difference']) for r in rows)
    assert all((r['status']=='model extension') == (not r['published']) for r in rows)
    assert not any(r['target'] in ('Span to peak','Low crossing','Level at peak') for r in rows)
    for r in read('amplitude_probes'):
        assert sum(int(r[k]) for k in ('resolved','unresolved','stops')) == int(r['phases'])
    assert len(read('amplitude_probes'))==27
    stars = json.loads((OUT/'reading_checks.json').read_text())
    assert stars['design']['max_coefficient_difference'] < 1e-12
    independent = json.loads((OUT/'ensemble_metrology.json').read_text())['fig17']
    np.testing.assert_allclose(independent['slopes_intersecting_boxes'],
                               stars['figure17']['slope_range'], atol=1e-13, rtol=0)
    assert len(read('retune_phases')) == 640
    for r in read('retune_summary'):
        assert int(r['escapes']) + int(r['completed']) == 64
    k = one(read('retune_linear'), design='E1')
    gain = json.loads((OUT/'gain.json').read_text())
    for field, side in [('k_lo','lower'), ('k_hi','upper')]:
        assert abs(float(k[field])-gain[side+'_approx']) < 1e-9
    assert len(read('rc')) == 105
    bounds = json.loads((OUT/'rc_bound.json').read_text())
    for design in ['direct','held','coupled']:
        assert float(bounds['upper'][design]['flash']) < 16/15
    assert len(read('clock_runs')) == 784
    assert 337 < float(one(rows,target='PLL jitter from simulated density')['calculated']) < 338
    for start in ('abrupt','ramp'):
        seq = subset(read('ensemble_overload'),input_db='-0.4',start=start)
        seq = sorted(seq, key=lambda r:int(r['clocks']))
        assert len(seq)==3 and all(int(r['trials'])==64 for r in seq)
        assert int(seq[0]['escapes']) < int(seq[-1]['escapes'])
    for name in ['architecture','circuit','delay','transfer','jitter','spectra','measurements','dc-proof',
                 'retune','clock','rc','ensemble','ensemble_overload','region','dc-sensitivity','offsets']:
        with Image.open('figures/'+name+'.png') as im:
            assert im.width>1200 and im.height>800
            assert not set(im.info)-{'Software','dpi'}
            im.verify()
    html=Path('figures/explore.html').read_text()
    assert 'https:' not in html and '__GRID__' not in html
    grid=json.loads(html.split('const data=')[1].split(';')[0])
    assert len(grid)==len(view)
    for row,r in zip(grid,view):
        assert row[:3]==[r['design'],float(r['edge']),int(r['level'])]
        assert row[3]==(round(float(r['sndr_db']),2) if r['sndr_db'] else None)
        assert row[5]==int(r['clocks'])
    # The proofs freeze one decimal realization. Re-solving on another BLAS
    # may perturb final digits, so verify proximity without changing the proof.
    sample = json.loads(Path('formal/sampled.json').read_text())
    baseline = json.loads(Path('results/exact_baseline.json').read_text())
    for key in 'ABC':
        np.testing.assert_allclose(sample[key], baseline['linear'][key], atol=1e-11, rtol=0)
    from formal import records, ctsdm_bound as ct
    np.testing.assert_allclose(list(map(float, ct.E1)),
                               [baseline['loop'][k] for k in ('c','b','a','w2','r')],
                               atol=1e-11, rtol=0)
    records.run(check=True)
    records.validate_coverage()
    proof = json.loads(Path('results/proofs.json').read_text())
    assert proof['dc']['removed_last_first_overload'] == 12
    assert proof['held_direct']['first_overload_index'] == 19
    return Counter(r['status'] for r in rows)


def manifest():
    # Hash the exact sources used. Avoid circular dependencies on the commit
    # that will contain this file. Never record a pathname outside the tree.
    patterns=['*.py','*.m','extensions/*.py','kernel.c','Makefile','requirements.txt','data/*.csv',
              'docs/protocol.md','tests/*.py','review/*.py','tools/*.py','tools/*.cjs',
              '.github/workflows/smoke.yml','formal/*.py','formal/*.json','formal/lean/*.lean']
    inputs=sorted(p for glob in patterns for p in Path('.').glob(glob))
    hashes={str(p):fingerprint(p) for p in inputs}
    outfiles=sorted(p for root in ('figures','results') for p in Path(root).iterdir()
                    if p.suffix in {'.png','.html','.csv','.json'} and p.name!='manifest.json')
    return dict(protocol='v1, 2026-12-13 Australia/Sydney',
        base_revision='e9dc0215684798165fccc441c7739d312975db74',
        computational_source_sha256=sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest(),
        input_sha256=hashes, output_sha256={str(p):fingerprint(p) for p in outfiles},
        commands=['python -m pip install -r requirements.txt','make test','make reproduce'],
        stages=['make test','make core','make sweeps','make records','make extensions','make plots','make phase3','make check'],
        python=platform.python_version(), system=platform.system(), architecture=platform.machine(),
        compiler=subprocess.check_output([os.getenv('CC','cc'),'--version'],text=True).splitlines()[0],
        packages={p:version(p) for p in ['numpy','scipy','mpmath','sympy','matplotlib','pillow',
                  'contourpy','cycler','fonttools','kiwisolver','pyparsing','packaging','python-dateutil',
                  'z3-solver', 'cvc5', 'tzdata']},
        threads=1, seeds=dict(ensemble=6416,retune=2006,forced=2006,jitter=[2006,2643,640,2026],
                              circuit=[2006,2643,640],adaptive_check=66),
        units='T=1, DAC peak=1. Frequencies in Hz in engine, MHz for exact.design.',
        provenance='Worker configuration and chronology are coordinator reports. Digests identify file contents only.',
        review_response=dict(
            base_revision='37024609b1cd0085dff101cd4875cc5f971678f2',
            roles=['retune','ensemble','rcsweep','jitter','regression','octave','response_review'],
            model='gpt-6.3-astra', reasoning_effort='xhigh', fork_turns='none',
            octave_checked='9.4.0', optional=['make smoke', 'make compare', 'make octave', 'node tools/check_explorer.cjs']),
        phase_iii=dict(
            base_revision='587e57330fd7e91bef64588068c6fff82b63b034',
            authors=['lproof', 'dcnew', 'heldnew', 'timing', 'saturation', 'freshkernel'],
            reviewers=['review_saturation', 'review_joint', 'review_discrete', 'review_lean'],
            coordinator=['contract', 'region', 'offsets', 'integration', 'release'],
            model='gpt-6.3-astra', reasoning_effort='xhigh', fork_turns='none',
            commands=['make phase3', 'make phase3-check', 'make audit']),
        formal_extension=dict(
            base_revision='a04a3a05f8fcafab073c8864bedcb94dfe8000d8',
            roles=['reachable','bounded','deductive','smt','review_bounds','proof_review'],
            model='gpt-6.3-astra', reasoning_effort='xhigh', fork_turns='none',
            commands=['make formal', 'make lean-setup', 'make lean'],
            separate_lean_check=dict(lean='4.19.0', mathlib='c44e0c8ee63ca166450922a373c7409c5d26b00b')),
        agent_settings=dict(model='gpt-6.3-astra',reasoning_effort='xhigh',fork_turns='none',
                            roles=['source','exact','ode','meter','circuit','review']))


if __name__=='__main__':
    print('Comparison categories',dict(checks()))
    save('manifest',manifest())
    print('Verified',verify_links(),'local document links.')
