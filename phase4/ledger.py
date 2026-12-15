"""Compute the numerical cells of the public ledger. No manifest is consulted.

These are cross-checks of the compact measurements, not replacements for the
runs. The separate certification job recomputes all original phase records.
"""
from collections import Counter
from math import isclose


def need(ok,detail):
    if not ok:
        raise ValueError('evidence mismatch: '+detail)


def facts(read,load):
    # Return denominator and finding. Precision in the text is intentional.
    out={}
    def record(key,n,f):
        out[key]=(str(n),str(f))
    d=load('diagnostics')
    t=load('thresholds')
    x=t['grid'][3]
    need(x['sensor']=='x3' and x['delay']==0,'detector')
    record('detect',f"{len(t['grid'])} sensor and delay choices",
           f"Timely x3 trigger [{x['lower_inclusive']},{x['upper_exclusive']}) on two starts")
    m=d['midpoint']
    record('mid',f"{m['cases']} direct midpoint trials",f"{m['timely']} timely closures followed by crossing 32")
    s=load('shield')
    a,b=s['primary'],s['exploratory']
    record('grid',f"{a['count']} planned and {b['count']} follow-up settings",
           f"{len(a['joint'])} planned and {len(b['joint'])} follow-up passes")
    rows=read('phase_outcomes')
    for model in ('direct','pair'):
        ctrl={int(r['phase']) for r in rows if r[model+'_off']=='guard'}
        cross={int(r['phase']) for r in rows if r[model+'_on']=='guard'}
        split=[r for r in read('shield_transfer') if r['topology']==model and r['policy']=='E015']
        need(cross<=ctrl and len(split)==2,'crossings')
        for r in split:
            selected={2,7} if r['phases']=='original' else set(range(64))-{2,7}
            need(int(r['loud_rescues'])==len(selected&(ctrl-cross))
                 and int(r['loud_controls_stopped'])==len(selected&ctrl)
                 and int(r['loud_stopped'])==len(selected&cross),'transfer '+model)
        record(model,f"{len(ctrl)} controls crossed 32 among {len(rows)} starts",
               f"{len(ctrl-cross)} avoided crossing 32 through 2097152 clocks")
        rec=d['recovery'][model]
        need([sum(int(r['rescue_blocks'+key]) for r in split) for key in ['12','23']]==
             [rec['pairs_by_end'][k] for k in ('2','3')] and
             min(float(r['min_sndr_delta_after_first_db']) for r in split)==rec['after_first_min_db'],
             'block summary')
    long=read('long_guard')
    need({(r['model'],int(r['phase'])) for r in long}==
         {(m,i) for m in ['direct','pair'] for i in range(64)} and len(long)==128 and
         all(int(r['clocks'])==2**27 for r in long),'long sample')
    for row in read('shield_extended'):
        q,=[r for r in long if r['model']=='direct' and row['phase']==r['phase']]
        need(all(q[k]==row[k] for k in ('trips','excursions')),'extension')
    direct=[r for r in long if r['model']=='direct']
    for r in long:
        base=rows[int(r['phase'])]
        first=int(r['first32'])
        expected=int(base[r['model']+'_on_clocks'])
        need((first if 0<=first<=2097152 else 2097152)==expected,'protected crossing time')
    crossing=[r for r in long if int(r['first32'])>=0]
    need(all(r['model']=='pair' and int(r['return32'])>int(r['first32']) for r in crossing),'return')
    record('extended','64 starts per model × 134217728 clocks',
           f"{sum(int(r['trips']) for r in direct)} direct trips with no crossing of 32. {len(crossing)} paired starts crossed and returned")
    entries=Counter(int(r[m+'_entry']) for m in ['direct','pair'] for r in rows)
    need(entries=={24:113,25:8,26:1,51:1,0:5} and
         all(int(r[m+'_trips'])>0 for m in ['direct','pair'] for r in rows),'entry counts')
    record('return',f"{128-entries[0]} of 128 triggered runs reached restoration",
           f"24 clean decisions by clock {max(entries)} in all {128-entries[0]}")
    prefix=load('reentry')
    need(all(v['ten']['success'] for v in [prefix['direct'],prefix['pair']]),'re-entry')
    record('entry','2 nominal models','10 open clean decisions suffice under the restored input limits')
    rec=list(d['recovery'].values())
    record('quality',f"{sum(r['rescues'] for r in rec)} guard rescues",
           f"{sum(r['pairs_by_end']['2'] for r in rec)} passed blocks 1 and 2, {sum(r['pairs_by_end']['3'] for r in rec)} passed 2 and 3. Worst change after block 1 was {min(r['after_first_min_db'] for r in rec):.3f} dB")
    cont=read('continuation')
    def trial(tag,m,rc,level,policy):
        r,=[r for r in cont if (r['study'],r['model'],int(r['rc_percent']),int(r['level_tenths']),r['policy'])==
            (tag,m,rc,level,policy)]
        return r
    z=trial('burst','direct',100,0,'E015')
    record('burst',f"{z['cases']} bursts including both initial words",
           f"{z['above32']} crossed 32 and {z['open_at_end']} ended outside after restoration")
    a=load('induction')
    need(all(r['status']=='inconclusive-outer-guard' for r in a),'induction')
    record('sustain',f"{len(a)} variants of one starting box",'All enclosures touched the guard within a period')
    a=load('gm_holdout')['case']
    b=load('rc_unseen')
    need(a['max_error']<1e-8 and b['max_abs_error']<1.45e-8,'held-out errors')
    record('circuits',f"{a['samples']} words with 6 distinct quantities",
           f"Maximum errors against common equations {a['max_error']:.3g} and {b['max_abs_error']:.3g}")
    a=read('cold_switch')
    need(len(a)==2 and all(not r['first_word_split'] and not r['first_gate_split'] and
         float(r['first_switch'])==int(r['reference_first']) and float(r['state_error'])<1e-5 for r in a),'cold')
    record('switch','64 clocks at 2 solver steps from reset',
           f"First closure at {a[0]['reference_first']}. No gate or word split")
    a,b=d['decision_one']
    record('finite','4 MHz from reset at decision 1',
           f"Held samples {float(a['flash']):.6f} and {float(b['flash']):.6f} selected {a['j']} and {b['j']}")
    a=load('proof')
    for key,r in [('idealbudget',a['nominal_pair'][0]),('pole',a['settling_10ps'])]:
        record(key,f"{r['cells']} integration cells",f"Flash plus clearance ≤ {r['abs_flash_plus_shift_upper']}")
    g=d['gains']
    record('gains',f"{sum(g['counts'].values())} fits",
           f"{g['counts']['empty']} infeasible. Three-step factor {float(g['first_radius'][1]):.2f}")
    mos=load('devices_summary')
    a,b=[mos['by_condition'][k] for k in ('nominal','changed')]
    need(Counter(a)+Counter(b)==mos['final_counts'],'nominal split')
    record('mos',f"{sum(a.values())} nominal and {sum(b.values())} other events",
           f"{a['excess']} and {b['excess']} excess respectively. First centroid error {mos['first_transition'][0]['cerr_ps']:.4f} ps")
    record('interaction','4 matched waveforms for one branch',
           f"Cross difference {mos['interaction']['interaction_fC']:+.6f} fC")
    rc=d['replica']
    record('replica',f"{sum(r['attempts'] for r in rc)} correlated trials",
           f"{sum(r['replica_success']-r['success'] for r in rc)} more replica passes than target passes")
    a=read('residuals')
    need(len(a)==6 and all(int(r['upper_nano_lsb'])==0 for r in a if r['radius_lsb']=='1/4'),'residual')
    record('ladder','2 histories and 3 comparator residual bounds',
           'Necessary segment error at 1/8 LSB ≥ '+ ' and '.join(f"{int(r['lower_nano_lsb'])/1e9:.9f}" for r in a if r['radius_lsb']=='1/8')+' LSB. Zero suffices at 1/4')
    a=d['timing']
    record('jitter',f"{a['records']} records from {len(a['seeds'])} shared seeds",f"Shared-clock median loss {a['shared_median_db']:.3f} dB")
    f=load('folding')
    errors=[abs(r['difference_dB']) for k in ('base','image','joint') for r in f[k]['runs']]
    record('folding',f"{len(errors)} comparisons",f"Maximum absolute error {max(errors):.6f} dB")
    a,b=read('spectra_joint'),read('spectra_ext_joint')
    def score(table,mode,db):
        r,=[r for r in table if (r['mode'],r['fs_dac'],r['plot_fs'],r['path'])==(mode,str(db),'0','wide')]
        return r
    t=score(a,'joint',-4)
    need(all(score(b,'joint',-4)[k]==t[k] for k in ('snr4','snr16')),'spectral overlap')
    record('tones','Wide filter at −4 dB',f"Synthetic SNR {float(t['snr4']):.3f} and {float(t['snr16']):.3f} dB")
    spans={path:{round(float(r['span']),4) for r in b if r['path']==path} for path in ['wide','early']}
    need(all(len(s)==1 for s in spans.values()),'fixed curves')
    record('shape','2 filters across 28 readings','Fixed spans '+ ' and '.join(str(next(iter(s))) for s in spans.values())+' dB')
    for key,table in [('search',a),('grid7',b)]:
        record(key,f"{len(table)} mappings",f"{sum(r['sampled_joint']=='miss' for r in table)} sampled misses. {sum(r['joint']=='incomplete' for r in table)} unrestricted comparisons incomplete")
    record('silicon','0 devices','No device-level confirmation')
    flash=read('flash_outcomes')
    need(len(flash)==128 and all(int(r['first32'])<0 and int(r['quiet_trip'])==0 and
         24<=int(r['entry'])<=27 for r in flash),'flash')
    record('flash','128 louder starts with matched quieter controls',
           f"{sum(int(r['rescue']) for r in flash)} crossings avoided with no quiet trip")
    for r in flash:
        off=int(r['off32'])
        base=rows[int(r['phase'])]
        need(int(base[r['model']+'_off_clocks'])==(2097152 if off<0 else off),'control crossing time')
    sweep=read('guard_sweep')
    for r in sweep:
        if r['H_milli']=='3217':
            part=[v for v in flash if v['model']==r['model']]
            need(len(part)==64 and int(r['peak3_micro'])==max(int(v['peak3_micro']) for v in part)
                 and int(r['rescues'])==sum(int(v['rescue']) for v in part),'thresholds')
    record('threshold',f"{len(sweep)} sensor and level choices",
           f"{sum(r['above32']==r['quiet_trips']=='0' for r in sweep)} choices with no quiet trip or loud crossing of 32")
    record('rc','64 direct starts at each level',
           'Unprotected louder crossings at 98% and 102% RC were '+ ' and '.join(trial('ramp','direct',rc,-4,'E015')['off32'] for rc in [98,102]))
    return out


def validate(claims,read,load):
    expected=facts(read,load)
    need(set(expected)=={c['id'] for c in claims},'coverage')
    for c in claims:
        need(expected[c['id']]==(c['denominator'],c['margin_or_first_failure']),c['id'])
    def near(x,y):
        return isclose(float(x),y,abs_tol=1e-8)
    need(near(load('reentry')['direct']['bounds']['flash']['total'],.847410912),'24 clean')
    need(near(load('folding')['cross_power'],1.0935121266151746e-05),'cross power')
    need(near(load('timing_checks')['omitted_copy_motion_max_error'],.1791334601),'motion control')
    need(near(load('restore')[0]['blocks'][0]['sndr_delta_db'],.3785892),'restoration')
    need(near(load('thresholds')['quiet_phase_upper'][0][1],4.178163),'quiet bound')
    for k,mode,value in [('spectra_joint','quiet',86.310772529),('spectra_ext_joint','joint',79.577710068)]:
        r,=[r for r in read(k) if (r['mode'],r['fs_dac'],r['plot_fs'],r['path'])==(mode,'-6','0','wide')]
        need(near(r['snr4'],value),k+' low end')
