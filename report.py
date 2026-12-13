"""Numerical ledger. Where a numeric source exists, difference is prediction less source."""
import csv
import json
from pathlib import Path
import numpy as np

from engine import candidate, response
from formal.gain import certificate
from study import OUT, db, dump, second, save


def read(name):
    path = Path(name+'.csv')
    if not path.exists():
        path = OUT / path
    with path.open() as f:
        return list(csv.DictReader(f))


def values(rows, key):
    return np.array([float(r[key]) if r[key] else np.nan for r in rows])


def subset(rows, **keys):
    return [r for r in rows if all(r[k]==str(v) for k,v in keys.items())]


def one(rows, **keys):
    r, = subset(rows, **keys)
    return r


def amplitude_metrics(rows):
    level, snr = (values(rows, key) for key in ('input_db','snr_db'))
    good = (level>=-85) & (level<=-3.2)
    slope, intercept = np.polyfit(level[good], snr[good], 1)
    return dict(slope=slope, line_intercept=intercept,
                condition='zero phase, abrupt start, 3.68 MHz, fit only from -85 to -3.2 dB')


def power():
    rows = {r['id']:float(r['value']) for r in read('data/claims')
            if r['id'] in ('P_MOD', 'P_DEC', 'P_PLL', 'P_IO', 'P_TOTAL')}
    def allocation(names):
        accounted = sum(rows[k] for k in names)
        residual = rows['P_TOTAL'] - accounted
        uncertainty = .5*(1+len(names))  # total plus each rounded row
        return accounted, residual, [residual-uncertainty, residual+uncertainty]
    total, gap, bounds = allocation(['P_MOD', 'P_DEC', 'P_PLL', 'P_IO'])
    rail, rail_gap, rail_bounds = allocation(['P_MOD', 'P_DEC', 'P_PLL'])
    mod, adc = rows['P_MOD'], rows['P_TOTAL']
    def fom(mw, bits):
        return mw*1e12/40e6/2**bits
    def bits(ratio):
        return (ratio-10*np.log10(1.5))/(20*np.log10(2.))
    sndr = -10*np.log10(10**(-7.6)+10**(-7.8))
    return dict(sum_mw=total, gap_mw=gap, rounding_gap_mw=bounds,
                excluding_io_mw=rail, gap_excluding_io_mw=rail_gap,
                rounding_excluding_io_mw=rail_bounds, reported_mw=adc,
                implied_sndr_db=sndr, sndr_rounding_db=[sndr-.5, sndr+.5],
                implied_enob=bits(sndr), enob_from_74=bits(74), mod_fj=fom(mod,12),
                adc_fj=fom(adc,12), implied_mod_fj=fom(mod,bits(sndr)),
                # Use SNDR's own nearest-dB interval, not an extra whole-bit uncertainty.
                mod_fj_sndr_rounding=[fom(mod-.5,bits(74.5)),fom(mod+.5,bits(73.5))])


def build():
    a = json.loads((OUT/'anchors.json').read_text())
    p = power()
    amp = subset(read('amplitude'), clamp='0')
    ar = amplitude_metrics(amp)
    rec = subset(read('ensemble_summary'), design='direct', path='wide', n=32768, offset_hz=0)
    probes = subset(read('amplitude_probes'), offset_hz=0)
    points = read('data/anchors')
    table = []
    def add(name, loc, unit, paper, value, tolerance, status, basis, command):
        table.append(dict(target=name, locator=loc, unit=unit, published=paper,
                          calculated=value, difference=value-paper if paper is not None else None,
                          tolerance_or_limit=tolerance, status=status, basis=basis, rerun=command))
    for x in subset(points, series='ntf'):
        f, y, dy = map(float,(x['x'],x['y'],x['y_uncertainty']))
        value = db(response(candidate(), .5, f*1e6)[0])
        add(f'NTF {f:g} MHz','2642 Fig. 2','dB',y,value,
            f'±{dy:g} dB vertical, ±{x["x_uncertainty"]} MHz',
            'clipped limit' if x['relation']=='upper_bound' else 'design check',
            'Magnitude constraint. Near notch compare location, published value is an upper bound.',
            'make plots')
    for f, k, loc, name, ref in [(4,'snr_db','2647 Fig. 15','SNR',76),
                                  (4,'thd_db','2647 Fig. 15','THD',-78),
                                  (16,'snr_db','2647 Fig. 16','SNR',76),
                                  (4,'sndr_db','2647 Table I','SNDR',74),
                                  (4,'enob','2647 Table I','ENOB',12)]:
        row = one(rec, mhz=f)
        key = k.removesuffix('_db')
        p10, center, p90 = (float(row[key+'_'+t]) for t in ('p10', 'median', 'p90'))
        add(f'{f} MHz {name}',loc,'bit' if k=='enob' else 'dB',ref,center,
            f'±0.5 reporting. Model P10–P90 [{p10:.1f}, {p90:.1f}]','illustration',
            f'E1 −4 dB wide FIR. Median of {row["trials"]} phases, {row["escapes"]} stopped. '
            '32768 outputs even at 16 MHz. Table tone unspecified. Uncorrected ENOB.',
            'make extensions plots')
    add('SNDR from ratios','2647 Table I','dB',74,p['implied_sndr_db'],'±1 combined rounding',
        'consistent','Disjoint powers at same operating point','make plots')
    add('ENOB from SNDR','2647 Table I','bit',12,p['enob_from_74'],'±0.584 combined rounding',
        'consistent','Full-scale convention from 74 dB','make plots')
    for high in [4,5]:
        v,lo,hi = a[f'fig15_H2_H{high}_db']
        add(f'THD line tops H2–H{high}','2647 Fig. 15','dB',-78,v,f'[{lo:.2f}, {hi:.2f}] calculated',
            'compatible','Relative plot peaks. Endpoint phase matters.','make core plots')
    add('DR to marked peak','2647 Fig. 17','dB',80,a['fig17']['span_to_peak_db'][0],
        '77.70 to 81.67 read span','compatible','First SNR crossing to peak. Upper zero unseen.','make core plots')
    add('Ascending slope','2647 Fig. 17','dB/dB',a['fig17']['ascending_slope'],ar['slope'],
        'Different grids. See reading_checks.json.','illustration',
        'Zero phase, 3.68 MHz, no protection. The low-level idle pattern cannot estimate DR.',
        'make sweeps extensions plots')
    clock = json.loads((OUT/'clock.json').read_text())
    add('PLL jitter from simulated density','2641 abstract and 2647 Fig. 14','fs RMS',
        clock['reported_fs'],clock['rms_fs'],
        f'{clock["shift_low_fs"]:.0f} to {clock["shift_high_fs"]:.0f} for ±1.5 dB common shift',
        'conditional consistency','17 review readings, two sidebands, 100 Hz–320 MHz. '
        'Actual integration limits unknown.','make extensions plots')
    gain = certificate()
    save('gain',gain)
    for side in ('lower','upper'):
        add(f'E1 {side} quantizer gain crossing','2644 III.A.1','gain',None,gain[side+'_approx'],
            'Qualitative source claim only','model extension',
            'Linearization, half-clock, nominal RC, open interval. See gain.json.',
            'make extensions plots')
    for ratio in (0.6, 1.4):
        row = one(read('rc'), design='coupled', rc_ratio=ratio)
        add(f'Pair pole radius at RC ratio {ratio}','2645 III.A.2','radius',None,float(row['rho']),
            'Source specifies RC range only','model extension',
            f'Common RC, tracking pair. Ramp stops {row["ramp_stops"]}/{row["n_phases"]}. '
            'No calibration loop modeled.','make extensions plots')
    add('FFT spacing','2648 §IV','Hz',20,a['N2097152']['spacing_hz'],'approx. resolution',
        'compatible','Inferred rate 40 MS/s','make core plots')
    add('SSB shift','2648 §IV','dB',-19,a['nominal']['clock_to_tone_db'],'±0.5 reporting',
        'consistent','Clock density to 16 MHz sideband, 20 Hz','make core plots')
    add('Clock residual','2648 §IV','dB',5,a['spacing']['residual_200k_integrated_carrier_db'],
        '±5 dB readings plus unknown floor','unresolved',
        '200 kHz illustration, common ordinate assumed. Offset of reported residual unspecified.','make core plots')
    alias = subset(read('alias'),design='E1')
    add('620 MHz blocker','2644 §III.A.1','dB',-78,float(one(alias,input_mhz=620)['raw_db']),
        '±0.5 reporting only','illustration','Linear raw gain. Source simulation, full-scale blocker.','make sweeps plots')
    for x in points:
        if x['series'] not in ('signal','alias','snr'):
            continue
        f = float(x['x'])
        if x['series']=='snr':
            r = one(probes, anchor=x['id'])
            v = float(r['median_db'])
            name,loc = 'SNR at '+x['x']+' dB','2647 Fig. 17'
            basis = (f'3.68 MHz. Median of {r["resolved"]}/{r["phases"]} abrupt starts in code units. '
                     f'{r["stops"]} stops, {r["unresolved"]} unresolved. SD {float(r["sd_db"]):.1f} dB.')
        else:
            inp = f if x['series']=='signal' else 40-f
            r = min(alias,key=lambda r:abs(float(r['input_mhz'])-inp))
            assert abs(float(r['input_mhz'])-inp)<1e-6
            v = float(r['wide_db'])
            name,loc = x['series']+' at '+x['x']+' MHz','2648 Fig. 18'
            basis = f'Input {inp:g} MHz. Wide FIR tone response. Early FIR {float(r["early_db"]):.2f} dB.'
        add(name,loc,'dB',float(x['y']),v,'±'+x['y_uncertainty']+' dB, x ±'+x['x_uncertainty']+' '+x['x_unit'],
            'illustration',basis,'make sweeps extensions plots')
    add('Listed power','2647 Table I + §IV','mW',p['reported_mw'],p['sum_mw'],'±2.5 rounding, common boundary',
        'unallocated','Four printed rows. Supply and unlisted blocks unresolved.','make plots')
    add('Listed power excluding I/O','2641 abstract and 2647 Table I','mW',
        p['reported_mw'],p['excluding_io_mw'],'±2 rounding, separate I/O rail','unallocated',
        'Alternative reading if the total covers only the 1.2 V rail.','make plots')
    add('Modulator FoM','2648 §V','fJ/step',122,p['mod_fj'],'±0.5 at displayed inputs',
        'consistent','20 mW, 12 bits, 2 BW = 40 MS/s','make plots')
    add('ADC boundary sensitivity','2648 §V','fJ/step',122,p['adc_fj'],'different boundary',
        'counterfactual','Use 58 mW instead. No whole-chip FoM claimed.','make plots')
    dump('comparison',table)
    family = read('family')
    jit = read('jitter')
    jitter = []
    for mode in sorted({r['model'] for r in jit}):
        for n in (32768, 131072):
            v = values(subset(jit,model=mode,n=n),'sndr_db')
            jitter.append(dict(model=mode,n=n,mean_db=v.mean(),std_db=v.std(ddof=1),
                               low_db=v.min(),high_db=v.max()))
    dump('jitter_summary',jitter)
    save('summary',dict(arithmetic=p,amplitude=ar,
                        family={k:[min(values(family,k)),max(values(family,k))]
                                for k in ['d','on_4_sndr','off_4_clocks','stf_620']},
                        rows=len(table)))
    model_parameters()
    for r in table:
        assert np.isfinite(r['calculated'])


def model_parameters():
    rows = []
    def add(name, value, units, source, locator, origin, conditions, uncertainty):
        rows.append(dict(parameter=name,value=value,units=units,source=source,locator=locator,
                         provenance=origin,conditions=conditions,uncertainty=uncertainty))
    for name, g, origin in [('E1',candidate(),'derived'),('ODE',second(),'fitted'),
                            ('coupled',candidate().physical(),'derived'),('zero',candidate(delay=0.),'derived')]:
        for k, v in vars(g).items():
            add(k,v,'rad/T' if k=='w' else 'normalized',name,
                'docs/independent.md' if name=='ODE' else 'docs/derivation.md and docs/circuit.md',
                origin,'T=1, outer DAC code=1, unity flash gain. See engine.Plant.',
                'Conditional on topology and NTF. See family.csv.')
    for k,v,u,c in [('code endpoints','-1 and 1','code','16 uniform midrise levels'),
                    ('history',0,'code','all states zero, idle word before start'),
                    ('full scale mapping',-4,'dB','1.6 Vpp assigned to 0.631 code peak for spectra'),
                    ('escape',32,'state','max absolute endpoint of three states'),
                    ('settle',4096,'T','discard before FFT'),('floor',-83,'dB','fit to Fig. 17 crossing'),
                    ('wide','2049, 20, 9','taps,MHz,beta','Kaiser FIR, unity DC'),
                    ('early','1025, 19, 8','taps,MHz,beta','Kaiser FIR, unity DC'),
                    ('slow jitter',.995,'pole','AR(1) edge offsets, realized RMS 400 fs'),
                    ('guard',6,'bins per side','Kaiser 17, nominal analytic masks'),
                    ('overload',16/15,'code','one half-step beyond outer code')]:
        add(k,v,u,'experiment','study.py and docs/methods.md','fitted' if k=='floor' else 'assumed',
            c,'scenario only')
    dump('model_parameters',rows)


if __name__=='__main__':
    build()
