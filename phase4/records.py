"""Local prerequisites for numerical reviews. A skip never counts as a pass."""
from pathlib import Path
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]/'results'/'phase4'
LOCAL=[Path(k).name for k in json.loads((ROOT/'manifest.json').read_text())['local_regeneration']]
NEED={
    'circuit':'gm_holdout.csv gm_pulses.csv gm_samples.csv rc_charge.csv rc_closed.csv rc_forced.csv rc_settling.csv rc_switch.csv rc_unseen.csv shield_trace.csv timing.csv'.split(),
    'device':['device.json','device_spice.json'],
    'edges':['timing.csv'],
    'proof':[],
    'shield':'shield_trace.csv shield_policies.csv switched.json switched_early.json switched_flash.json transfer.csv shield_cases.csv'.split(),
    'spectra':[k for k in LOCAL if k.startswith('spectra_') and not k.startswith('spectra_ext_')],
    'grid':[k for k in LOCAL if k.startswith(('scale_tones','spectra_ext_','spectra_noisy','spectra_null'))],
}


def save_summary(path,data):
    # Preserve published reference bytes after harmless libm/BLAS round-off.
    # On a substantive difference fail with both values, never bless an update.
    from math import isclose
    if not path.exists():
        path.write_text(data)
        return
    def compare(a,b,key):
        if isinstance(a,dict) and isinstance(b,dict) and a.keys()==b.keys():
            for k in a:
                compare(a[k],b[k],key+'/'+k)
        elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
            for i,(x,y) in enumerate(zip(a,b,strict=True)):
                compare(x,y,key+'/'+str(i))
        elif isinstance(a,float) and isinstance(b,float) and isclose(a,b,rel_tol=1e-8,abs_tol=1e-11):
            return
        elif type(a)!=type(b) or a!=b:
            raise ValueError(f'{key} changed from {a!r} to {b!r}')
    compare(json.loads(path.read_text()),json.loads(data),path.name)


def missing(group,root=ROOT):
    files=[p for p in NEED[group] if not (root/p).is_file()]
    target={'device':'make phase4-device PDK_ROOT=<kit>','edges':'python -m phase4.timing'}.get(
        group,'make phase4-reproduce')
    if files:
        return f'{group} needs local results/phase4 files {", ".join(files)}. Generate with {target}. See docs/phase-iv-data.md.'


def need(group):
    msg=missing(group)
    if msg:
        raise SystemExit(msg)


if __name__=='__main__':
    for group in NEED:
        msg=missing(group)
        if msg:
            print('SKIP',msg,flush=True)
        else:
            subprocess.run([sys.executable,'-m',f'phase4.review_{group}'],check=True)
