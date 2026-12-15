"""Verify the published Phase IV archive. Never refresh a reference during a test."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import random
from pathlib import Path
import subprocess

PUBLIC=set('long_guard.csv flash_outcomes.csv guard_sweep.csv continuation.csv cold_switch.csv density.csv residuals.csv diagnostics.json switch_samples.csv switch_comparison.csv claims.csv manifest.json phase_outcomes.csv devices_summary.json thresholds.json shield.json shield_extended.csv shield_transfer.csv induction.json restore.json reentry.json proof.json gm_holdout.json rc_forced.json rc_unseen.json rc_switch.json folding.json timing_checks.json spectra_budget.csv spectra_joint.csv spectra_ext_joint.csv'.split())
BASE=Path(__file__).resolve().parents[1]
DATA=BASE/'results'/'phase4'
MANIFEST=DATA/'manifest.json'
REV='983f421a18b3c4f3c448a1240fffd95ee35c3599'


def require(test, message):
    if not test:
        raise ValueError(message)


def read(name):
    with (DATA/(name+'.csv')).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def hashes(paths):
    return {str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(set(paths))}


def inventory(inputs):
    if inputs:
        prior=json.loads((BASE/'results'/'manifest.json').read_text())['input_sha256']
        paths=[BASE/p for p in prior]
        paths.extend(BASE/p for p in (
            'GNUmakefile','.github/workflows/phase4.yml','docs/phase-iv.md',
            'docs/phase-iv-experiments.md','docs/phase-iv-protocol.md','prompts/phase-iv.md',
            'results/phase4/claims.csv'))
        for pattern in ('phase4/*.py','phase4/*.c','phase4/*.csv','spice/*.py','spice/*.cir','spice/*.csv'):
            paths.extend(BASE.glob(pattern))
        data=hashes(paths)
        require(all(data[k]==v for k,v in prior.items()),'legacy implementation changed')
        return data
    return hashes([DATA/p for p in PUBLIC-{'claims.csv','manifest.json'}]
                  +list(BASE.glob('figures/phase4/*.png')))


def details():
    return hashes([p for p in DATA.iterdir() if p.is_file() and p.suffix in ('.csv','.json')
                   and p.name not in PUBLIC])


def audit(full=False):
    rng=random.Random(1280673)
    order=list(range(8))
    rng.shuffle(order)
    sequence=[]
    for j in order:
        first=j if rng.getrandbits(1) else 15-j
        sequence.extend(first if i.bit_count()%2==0 else 15-first for i in range(8))
    with (BASE/'phase4'/'words.csv').open() as f:
        require(sequence==[int(r['j']) for r in csv.DictReader(f)],'holdout generator')
    claims=read('claims')
    from .ledger import validate
    validate(claims,read,lambda name:json.loads((DATA/(name+'.json')).read_text()))
    require(len({r['id'] for r in claims})==len(claims),'claim IDs')
    for r in claims:
        artifact=DATA/r['artifact_relative_to_ledger']
        require(all(r.values()) and artifact.is_file(), r['id'])
        reviewer=r['review_module_suffix']
        require(reviewer=='coordinator' or (BASE/f'phase4/review_{reviewer}.py').is_file(),reviewer)
    starts=read('phase_outcomes')
    require([int(r['phase']) for r in starts]==list(range(64)),'phase index')
    for top,expected,failed in [('direct',63,[]),('pair',61,[13,23,45,55,62])]:
        require(sum(r[top+'_off']=='guard' for r in starts)==expected,'guard controls')
        require([int(r['phase']) for r in starts if r[top+'_on']=='guard']==failed,'guard outcomes')
    require(json.loads((DATA/'devices_summary.json').read_text())['final_counts']==
            {'inside':35,'excess':95,'open':2},'device classifications')
    extended=read('spectra_ext_joint')
    require(len(extended)==28 and all(r['joint']=='incomplete' for r in extended),'extended grid')
    require(len(read('spectra_joint'))==32,'original grid')
    print('Checked ledger, phase outcomes, device classifications and search coverage.')
    if not full:
        return
    t=read('transfer')
    require(len(t)==514 and all(r['status'] in ('guard','enclosed') for r in t),'replay')
    completed=[r for r in t if r['status']=='enclosed' and int(r['extra'])]
    require(Counter(int(r['entry_end']) for r in completed)=={24:235,25:14,26:1,51:1},'entry')
    for model,count,failed in [('direct',63,[]),('pair',61,[13,23,45,55,62])]:
        for level in ('-6','-4'):
            trial={p:{int(r['phase']):r for r in t if r['horizon']=='2097152' and
                   (r['topology'],r['level'],r['policy'])==(model,level,p)} for p in ['OFF','E015']}
            require(all(set(a)==set(range(64)) for a in trial.values()),'coverage')
            stops={p:{i for i,r in a.items() if r['status']=='guard'} for p,a in trial.items()}
            if level=='-6':
                require(not any(stops.values()) and not any(int(r['trips']) for r in trial['E015'].values()),
                        'quiet disturbance')
            else:
                require(len(stops['OFF'])==count and stops['E015']==set(failed)
                        and stops['E015']<=stops['OFF'],'transfer')
                for i in stops['OFF']-stops['E015']:
                    require(0<int(trial['E015'][i]['first_trip'])<int(trial['OFF'][i]['completed']),
                            'late rescue')
    policies=read('shield_policies')
    for prefix,num,hits in [('P',72,0),('E',36,7)]:
        rows=[r for r in policies if r['topology']=='direct' and r['policy'].startswith(prefix)]
        require(len(rows)==num and sum(int(r['joint']) for r in rows)==hits,'grid')
    require(len(read('shield_blocks'))==11648 and len(read('shield_cases'))==1976,'switch coverage')
    require(len(read('spectra_joint'))==32 and all(r['joint']=='incomplete' for r in read('spectra_joint')),
            'joint status')
    print('Rechecked the detailed guard, rescue, recovery and coverage totals.')


def make():
    import platform
    from importlib.metadata import version
    versions={p:version(p) for p in ['numpy','scipy','matplotlib','mpmath','pillow','sympy']}
    return dict(protocol='Phase IV, 2026-12-14',base=REV,
                platform=[platform.system(),platform.machine(),platform.python_version(),
                          subprocess.check_output(['cc','--version'],text=True).splitlines()[0]],
                packages=versions,spice='ngspice 44.2',pdk='devices_summary.json contains model hashes and kit revision',
                commands=['make phase4-check','make phase4-reproduce','make phase4-device PDK_ROOT=<outside-checkout>'],
                provenance='Tool and worker descriptions are author reports, not runtime attestations.',
                workers=['protection','controlled current','active RC','device and trim','bounds and gains','spectra','additional tones'],
                reviewers=['shield','circuit','device','proof','edges','spectra','expanded grid'],
                seeds=dict(timing=[6402120,*range(6402200,6402204)],folding=6402121,holdout=1280673,
                           calibration_family=1302006,metrology_family=6402006),
                inputs=inventory(True),outputs=inventory(False),local_regeneration=details())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--full',action='store_true',help='verify locally generated records, except optional MOS')
    mode.add_argument('--mos',action='store_true',help='verify locally generated MOS archive')
    mode.add_argument('--inputs',action='store_true')
    mode.add_argument('--write',action='store_true',help='maintainer only, after reviewing a new release')
    mode.add_argument('--refresh-public',action='store_true',help='maintainer: preserve historical local fingerprints')
    parser.add_argument('--strict',action='store_true',help='also require historical local bytes with --full or --mos')
    args=parser.parse_args()
    if args.write:
        audit(True)
        MANIFEST.write_text(json.dumps(make(),indent=2,sort_keys=True)+'\n')
    expected=json.loads(MANIFEST.read_text())
    if args.refresh_public:
        audit()
        expected.update(inputs=inventory(True),outputs=inventory(False),
                        provenance='Agent settings, roles and software versions describe the original run as reported. No runtime attestation. Local digests are historical comparison points from 8b2dc61.')
        MANIFEST.write_text(json.dumps(expected,indent=2,sort_keys=True)+'\n')
    require(expected['base']==REV,'base')
    for label in (['inputs'] if args.inputs else ['inputs','outputs']):
        actual=inventory(label=='inputs')
        ref=expected[label]
        delta=[key for key in sorted(set(actual)|set(ref)) if ref.get(key)!=actual.get(key)]
        require(not delta, 'byte differences (inspect numerical significance separately): '+str(delta))
        print('SHA-256',label,len(actual))
    if args.full or args.mos:
        wanted={k:v for k,v in expected['local_regeneration'].items()
                if k.endswith('/device_spice.json')==args.mos}
        require(len(wanted)==(1 if args.mos else 59),'local record coverage')
        missing=[k for k in wanted if not (BASE/k).is_file()]
        if missing:
            task='phase4-device PDK_ROOT=<kit>' if args.mos else 'phase4-reproduce'
            raise SystemExit('Missing local files. See docs/phase-iv-data.md and make '+task+': '+', '.join(missing))
        different=[k for k,v in wanted.items() if hashes([BASE/k])[k]!=v]
        print('Historical SHA-256 comparison, matches',len(wanted)-len(different),'of',len(wanted))
        if different:
            print('Byte differences (numerical checks separate):',*different)
            require(not args.strict,'strict local replay differs')
        if args.mos:
            from .device_spice import audit as devices
            devices(json.loads((DATA/'device_spice.json').read_text()))
    if not args.inputs:
        audit(args.full)


if __name__=='__main__':
    main()
