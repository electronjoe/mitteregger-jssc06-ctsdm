"""Clocked protection in the E1 CT model. Run python -m phase4.shield --help."""
import argparse
from ctypes import CDLL, c_int, c_void_p
import csv
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
from math import isfinite
import os
from pathlib import Path
import resource
import sys
import subprocess
from tempfile import TemporaryDirectory
import time

import mpmath as mp
import numpy as np

from formal.ctsdm_bound import E1
import meter

HERE = Path(__file__).resolve().parent
OUT = HERE.parent/'results'/'phase4'
SCALE = 30 << 50
HORIZON = 2**21
BLOCK, BLOCKS = 32768, 8
RAMP, BURST = 4096, 4832
PHASES = (2, 7)
FLASH = (.95, 16/15, 1.2)
SENSORS = ('x2', 'x3', 'flash')
MODES = ('off', 'endpoint', 'hold', 'finite')
STATS = ('stop_clock first_trip act2 trips releases closed2 pending_T excursions '
         'first_over_index peak_x1 peak_x2 peak_x3 peak_flash mid_x1 mid_x2 mid_x3 '
         'min_cut cut_index min_sense sense_index end_closed end_pending').split()
TRACE = ('x1 x2 x3 flash sensor x2_start x1_mid x2_mid x3_mid x1_end '
         'x2_end x3_end x2_next sine cosine n previous word flags due2 on2').split()


def require(cond, msg):
    if not cond:
        raise ArithmeticError(msg)


@dataclass(frozen=True)
class Policy:
    sensor: str
    delay: float
    H: float
    dwell: int
    tau: float
    mode: str = 'finite'

    def __post_init__(self):
        require(self.sensor in SENSORS and self.mode in MODES, 'sensor or switch')
        require(self.delay in (0, .5, 1) and self.dwell in (1, 4) and self.tau in (1/16, .5),
                'delay, dwell or time constant')
        require(0 <= self.H < 32 and (self.H > 0 or self.mode == 'off'), 'threshold')
        require(self.mode in ('off', 'finite') or
                (self.sensor == 'flash' and self.delay == 0 and self.dwell == 1), 'legacy law')


OFF = Policy('flash', 0, 0, 1, 1/16, 'off')
LEGACY = tuple(Policy('flash', 0, h, 1, 1/16, mode)
               for mode in ('endpoint', 'hold') for h in FLASH)


def grid(midpoints):
    for sensor in SENSORS:
        for delay in (0, .5, 1):
            key = (sensor, delay)
            levels = ([midpoints[key]] if key in midpoints else [])
            if sensor == 'flash':
                levels.extend(FLASH)
            for h in levels:
                for dwell in (1, 4):
                    for tau in (1/16, .5):
                        yield Policy(sensor, delay, h, dwell, tau)


def certified():
    data = json.loads((OUT/'thresholds.json').read_text())
    return {(r['sensor'], r['delay']): r['H'] for r in data['grid']}


def _q(x):
    return int(mp.nint(SCALE*x))


def _threshold(h):
    return SCALE*16//15 if h == 16/15 else _q(mp.mpf(str(h)))


def plant(pair):
    p, q, r, w2, d = map(mp.mpf, E1)
    j = mp.mpf(0)
    if pair:
        w = mp.sqrt(w2)
        q, r, j, d = q+d*w2, r-d*w*mp.tan(w/4), d*w/mp.sin(w/2), mp.mpf(0)
    return p, q, r, w2, d, j


def generator(pair, mhz, rate, held=False):
    p, q, r, w2, d, j = plant(pair)
    omega = 2*mp.pi*mp.mpf(str(mhz))/640
    # A held clock has x2(0+)=0 and x2'=0.
    m = mp.matrix(7)
    m[0, 3], m[0, 5] = -1, 1
    if not held:
        m[1, 0], m[1, 1], m[1, 2] = p, -rate, -w2
    m[2, 0], m[2, 1], m[2, 3], m[2, 4] = q, 1, -r-j, j
    m[5, 6], m[6, 5] = omega, -omega
    return m


@lru_cache(None)
def maps(pair, mhz, mode, tau):
    with mp.workdps(50):
        rows = []
        for closed in (False, True):
            rate = 1/tau if closed and mode == 'finite' else 0
            half = mp.expm(generator(pair, mhz, rate, closed and mode == 'hold')/2)
            rows.extend([[_q(half[i, j]) for j in range(7)] for i in (0, 1, 2, 5, 6)])
        return np.array(rows, np.int64), _q(plant(pair)[4])


@lru_cache(None)
def phases():
    # Exact 1/8000 turn lattice for the 64 phases, 3.68 and 4 MHz.
    with mp.workdps(50):
        return [mp.cos(k*mp.pi/4000) for k in range(8000)]


@lru_cache(None)
def lookup(mhz, peak):
    # Scale the primitive directly, before rounding the samples.
    with mp.workdps(50):
        omega = 2*mp.pi*mp.mpf(str(mhz))/640
        a = mp.mpf(str(peak)) if peak > 0 else mp.power(10, mp.mpf(peak)/200)
        return np.array([(_q(a*c/omega), _q(a*c)) for c in phases()], np.int64)


@dataclass(frozen=True)
class Stimulus:
    phase: int = 2
    level: int = -4  # tenths of a dB
    length: int = 0  # nonzero selects the 4 MHz burst
    peak: float = 1.
    pre: int = 0     # numerator of the prehistory word, denominator 15
    clean: bool = False

    def __post_init__(self):
        require(self.phase in range(64) and self.level in (-6, -4) and self.pre in (0, 1)
                and self.length in (0, 4, 16, 64, 160) and self.peak in (1, 1.2),
                'stimulus')

    @property
    def H(self):
        return BURST+self.length if self.length else HORIZON

    @property
    def mhz(self):
        return 4 if self.length else 3.68

    @property
    def period(self):
        return 160 if self.length else 4000

    @property
    def prefix(self):
        return BURST if self.length else RAMP


@lru_cache(16)
def waveform(drive):
    """Columns integral from reset, peak*sin, peak*cos at integer clocks.

    For the staircase telescope the weighted cosine differences. The cumulative
    integer sum spans only the ramp. A full period then has zero integral.
    """
    h, stem, period = drive.H, drive.prefix, drive.period
    n = np.r_[np.arange(stem+period), h+np.arange(period)]
    k = (125*drive.phase + (50 if drive.length else 46)*n) % 8000
    tab = lookup(drive.mhz, .5)
    out = np.empty((len(n), 3), np.int64)
    out[:, 0] = tab[k[0], 0]-tab[k, 0]
    out[:, 1], out[:, 2] = tab[(k-2000) % 8000, 1], tab[k, 1]
    if drive.clean:
        return out
    main = lookup(drive.mhz, drive.peak if drive.length else drive.level)
    stop = stem+period
    change = slice(stem, stop)
    out[change, 1], out[change, 2] = main[(k[change]-2000) % 8000, 1], main[k[change], 1]
    if drive.length:
        c = out[stem, 0]+main[k[stem], 0]
    else:
        total = 0
        for i in range(stem):
            for col, value in enumerate((total, main[(k[i]-2000) % 8000, 1],
                                          main[k[i], 1])):
                mul = 1 if col == 0 else i
                out[i, col] = (mul*int(value)+stem//2)//stem
            total += i*int(main[k[i], 0]-main[k[i+1], 0])
        c = (total+stem//2)//stem+main[k[stem], 0]
    out[change, 0] = c-main[k[change], 0]
    out[stop:, 0] += (c-main[k[stop], 0])-out[stop, 0]
    require(abs(out[:, 0]).max() < 100*SCALE, 'integral budget')
    return out


@lru_cache(None)
def library():
    with TemporaryDirectory(dir=HERE) as d:
        lib = Path(d)/'shield.so'
        subprocess.run([os.environ.get('CC', 'cc'), '-Wall', '-Wextra', '-O3', '-std=c11',
                        '-shared', '-fPIC', '-ffp-contract=off', str(HERE/'shield.c'),
                        str(HERE.parent/'kernel.c'), '-o', str(lib), '-lm'], check=True)
        obj = CDLL(str(lib))
        obj.shield.argtypes, obj.shield.restype = [c_void_p]*7, c_int
        return obj


@dataclass
class Record:
    summary: dict
    events: np.ndarray
    trace: np.recarray


def simulate(drive, pair=False, policy=OFF, *, after=0, trace=(0, 0), force=None, through=None):
    """Run to the guard or drive.H+after. 'force' supplies word/15 and two modes."""
    h = drive.H
    if through is not None:
        require(not drive.length and force is None and not after and
                0 < through <= 2**27, 'sustained horizon')
        h = through
    require(0 <= after <= BLOCKS*BLOCK and 0 <= trace[0] <= trace[1] <= h+after, 'length')
    m, d = maps(pair, drive.mhz, policy.mode, policy.tau)
    with mp.workdps(50):
        high = _threshold(policy.H)
    if force is not None:
        require(len(force) and len(force) <= min(drive.prefix, 4096) and
                np.shape(force) == (len(force), 3) and after == 0 and
                np.isin(force[:, 0], np.arange(-15, 16, 2)).all() and
                np.isin(force[:, 1:], [0, 1]).all(), 'forced history')
        h = len(force)
        force = np.ascontiguousarray(force, np.int8)
    spec = np.array([h, after, drive.prefix, drive.period, MODES.index(policy.mode),
                     SENSORS.index(policy.sensor), int(2*policy.delay), 2*policy.dwell,
                     high, (4*high+2)//5, d, drive.pre, *trace,
                     SCALE, len(STATS), len(TRACE)], np.int64)
    row = np.empty(len(STATS), np.int64)
    events = np.empty((h+after, 2), np.int8) if through is None else None
    data = np.empty((trace[1]-trace[0], len(TRACE)))
    args = (spec, m, waveform(drive), force, row, events, data)
    end = library().shield(*(v.ctypes.data if v is not None else None for v in args))
    require(0 <= end <= h+after, 'shield ABI')
    stats = dict(zip(STATS, map(int, row), strict=True))
    for key in STATS:
        if stats[key] in (-1, 2**63-1):
            stats[key] = None
        elif key.startswith(('peak_', 'mid_', 'min_')):
            stats[key] /= SCALE
    for field, source in [('first_action', 'act2'), ('closed_T', 'closed2')]:
        val = stats.pop(source)
        stats[field] = None if val is None else val/2
    stats['retriggers'] = max(stats['trips']-1, 0)
    stats['completed'] = int(stats['stop_clock'] is None or stats['stop_clock'] > h)
    if through is None:
        stats['event_sha256'] = hashlib.sha256(events[:min(h, end)]).hexdigest()
    else:
        events = np.empty((0, 2), np.int8)
    data = data[:max(0, end-trace[0])]
    records = data.view([(key, 'f8') for key in TRACE]).reshape(-1).view(np.recarray)
    return Record(stats, events[:end], records)


def policies():
    # Primary run and a separately labelled, post-comparison sensitivity.
    mid = certified()
    low = {(r['sensor'], r['delay']): r['lower_inclusive']
           for r in json.loads((OUT/'thresholds.json').read_text())['grid']}
    main = list(grid(mid))
    extra = [p for p in grid(low) if p.H == low.get((p.sensor, p.delay))]
    return {'OFF': OFF, **{f'L{n}': p for n, p in enumerate(LEGACY, 1)},
            **{f'P{n:03d}': p for n, p in enumerate(main, 1)},
            **{f'E{n:03d}': p for n, p in enumerate(extra, 1)}}


def case_id(drive, pair, name):
    kind = 'p' if pair else 'd'
    test = (f'b{drive.length}-{round(10*drive.peak)}' if drive.length
            else f'm{-drive.level}')
    return f's4-{kind}{drive.phase:02d}-{test}-i{drive.pre}-{name}'


def descriptor(drive, pair, name):
    return dict(case_id=case_id(drive, pair, name), policy=name,
                topology='pair' if pair else 'direct', phase=drive.phase, pre=drive.pre,
                level_db=(20*np.log10(.5) if drive.clean else
                          None if drive.length else drive.level/10), burst_T=drive.length,
                burst_peak=drive.peak if drive.length else None, restore=drive.H)


def tone(y, mhz):
    m = meter.analyze(y/15., 640e6, mhz*1e6, 20e6)
    # The same ±3 dB resolution screen as the prior low-level sweep.
    resolved = isfinite(m['sndr_db']) and abs(m['dbfs']-20*np.log10(.5)) < 3
    return m['signal'], m['sndr_db'], int(resolved)


def block_metrics(record, drive):
    out = []
    for k in range(BLOCKS):
        n = drive.H+k*BLOCK
        block = record.events[n:n+BLOCK]
        if len(block) < BLOCK:
            break
        y, flags = block.T
        signal, sndr, resolved = tone(y, drive.mhz)
        out.append(dict(block=k+1, start=n, signal=signal, sndr_db=sndr, resolved=resolved,
                        closed_or_reset=int(np.count_nonzero(flags & 67)),
                        pending=int(np.count_nonzero(flags & 4)),
                        excursions=int(np.count_nonzero(flags & 8))))
    return out


def qualify(b, c):
    if c is None or not (b['resolved'] and c['resolved']):
        return None, None, 0
    gain = 10*np.log10(b['signal']/c['signal'])
    change = b['sndr_db']-c['sndr_db']
    ok = (not (b['closed_or_reset'] or b['pending'] or b['excursions'])
          and abs(gain) <= .25 and change >= -3)
    return gain, change, int(ok)


def score(metrics, clean, summary):
    winning = None
    for k, b in enumerate(metrics):
        c = clean[k] if k < len(clean) else None
        gain, sndr, ok = qualify(b, c)
        b.update(clean_signal=c['signal'] if c else None,
                 clean_sndr_db=c['sndr_db'] if c else None,
                 clean_resolved=c['resolved'] if c else 0, delta_gain_db=gain,
                 delta_sndr_db=sndr, passed=ok)
        if k and ok and metrics[k-1]['passed'] and winning is None:
            winning = k+1  # count completed blocks through the second pass
    relapse = next((b['block'] for b in metrics[winning:] if not b['passed']), None) if winning else None
    stopped = summary['stop_clock'] is not None
    if not summary['completed']:
        status = 'guard before restoration'
    elif stopped:
        status = 'guard after restoration'
    elif winning:
        status = 'relapse' if relapse else 'recovered'
    elif any(not (b['resolved'] and b['clean_resolved']) for b in metrics):
        status = 'unresolved'
    else:
        status = 'incomplete'
    return dict(recovery=status, latency_T=winning*BLOCK if winning else None,
                relapse=relapse, recovered=int(winning is not None and not stopped),
                blocks=len(metrics), passes=sum(b['passed'] for b in metrics))


def dump(name, rows):
    rows = list(rows)
    require(bool(rows), 'empty '+name)
    with (OUT/f'shield_{name}.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v, '.17g' if name in ('contacts', 'splits') else '.12g')
                             if isinstance(v, (float, np.floating))
                             else v for k, v in row.items()})


class Study:
    def __init__(self):
        self.policy = policies()
        self.cases, self.clean, self.blocks = {}, {}, []
        self.screen = []

    def reference(self, drive, pair):
        key = (drive.phase, drive.length, drive.pre, pair)
        if key not in self.clean:
            ref = Stimulus(drive.phase, length=drive.length, pre=drive.pre, clean=True)
            r = simulate(ref, pair, after=BLOCKS*BLOCK)
            self.clean[key] = r.summary, block_metrics(r, ref)
        return self.clean[key]

    def trial(self, drive, pair, name):
        row = descriptor(drive, pair, name)
        key = row['case_id']
        if key in self.cases:
            return self.cases[key]
        control = self.trial(drive, pair, 'OFF') if name != 'OFF' else None
        p = self.policy[name]
        run = simulate(drive, pair, p, after=BLOCKS*BLOCK)
        row.update(run.summary)
        base = row if control is None else control
        stop = base['stop_clock']
        early = stop is not None and stop <= drive.H
        lead = stop-row['first_action'] if early and row['first_action'] is not None else None
        # A post-restoration guard has its own status even if the horizon was reached.
        row.update(control_stop=stop, lead_T=lead,
                   rescue=int(lead is not None and lead > 0 and row['completed']),
                   spared=int(row['completed'] and not row['trips']))
        if control is not None and row['spared']:
            require(row['event_sha256'] == base['event_sha256'], f'changed when spared {key}')
        if row['completed']:
            c, clean = self.reference(drive, pair)
            row['clean_stop'] = c['stop_clock']
            b = block_metrics(run, drive)
        else:
            row['clean_stop'], clean, b = None, [], []
        row.update(score(b, clean, row))
        # Include the incomplete tail up to a possible post-restore stop.
        post = run.events[drive.H:]
        flags = post[:, 1]
        trip = np.flatnonzero(flags & 16)
        row.update(post_clocks=len(post), post_trips=len(trip),
                   post_first_trip=drive.H+int(trip[0]) if len(trip) else None,
                   post_closed_T=.5*(np.count_nonzero(flags & 1)+np.count_nonzero(flags & 2)),
                   post_excursions=int(np.count_nonzero(flags & 8)),
                   post_event_sha256=hashlib.sha256(post).hexdigest() if len(post) else None)
        self.blocks.extend(dict(case_id=key, **x) for x in b)
        self.cases[key] = row
        return row

    def two_phase(self, pair, name):
        p = self.policy[name]
        quiet = [self.trial(Stimulus(i, -6), pair, name) for i in PHASES]
        loud = [self.trial(Stimulus(i, -4), pair, name) for i in PHASES]
        failures = []
        for i, q, r in zip(PHASES, quiet, loud, strict=True):
            if not q['spared']:
                failures.append(f'q{i}-'+('trigger' if q['trips'] else 'stop'))
            if not r['rescue']:
                failures.append(f'l{i}-'+('guard' if not r['completed'] else 'no rescue'))
            elif not r['recovered']:
                failures.append(f'l{i}-'+r['recovery'])
        group = ('disabled' if name == 'OFF' else 'legacy' if name.startswith('L') else
                 'exploratory low' if name.startswith('E') else
                 'flash probe' if p.H in FLASH else 'midpoint')
        r = dict(policy=name, topology='pair' if pair else 'direct', group=group,
                 sensor=p.sensor if p.mode != 'off' else None, delay=p.delay,
                 H=p.H if p.H else None, dwell=p.dwell if p.mode == 'finite' else None,
                 tau=p.tau if p.mode == 'finite' else None, mode=p.mode,
                 spared=sum(x['spared'] for x in quiet), rescues=sum(x['rescue'] for x in loud),
                 recovered=sum(x['recovered'] for x in loud), joint=int(not failures),
                 failures=' '.join(failures))
        self.screen.append(r)
        return r

    def select(self, prefix, fallback):
        tested = [r for r in self.screen if r['topology'] == 'direct'
                  and r['policy'].startswith(prefix)]
        first = next((r['policy'] for r in tested if r['rescues'] == 2), None)
        winner = next((r['policy'] for r in tested if r['joint']), None)
        challenge = winner or ((first or tested[0]['policy']) if fallback else None)
        return dict(count=len(tested), both_rescued=sum(r['rescues'] == 2 for r in tested),
                    both_spared=sum(r['spared'] == 2 for r in tested),
                    joint=[r['policy'] for r in tested if r['joint']],
                    first_rescue=first, selected=winner, challenge=challenge)

    def transfer(self, names):
        summary = []
        for pair in (False, True):
            for i in range(64):
                for level in (-6, -4):
                    for name in ('OFF', *names):
                        self.trial(Stimulus(i, level), pair, name)
            for name in names:
                for phases, tag in [([i for i in range(64) if i not in PHASES], 'transfer'),
                                    (list(PHASES), 'original')]:
                    get = lambda level: [self.trial(Stimulus(i, level), pair, name) for i in phases]
                    q, l = get(-6), get(-4)
                    ids={r['case_id']:r['latency_T'] for r in l if r['rescue'] and r['latency_T']}
                    delta=[b['delta_sndr_db'] for b in self.blocks
                           if b['case_id'] in ids and b['block']>=2]
                    summary.append(dict(
                        topology='pair' if pair else 'direct', policy=name, phases=tag,
                        count=len(phases), quiet_controls_stopped=sum(
                            r['control_stop'] is not None and r['control_stop'] <= HORIZON for r in q),
                        quiet_spared=sum(r['spared'] for r in q),
                        quiet_tripped=sum(bool(r['trips']) for r in q),
                        quiet_stopped=sum(1-r['completed'] for r in q),
                        loud_controls_stopped=sum(
                            r['control_stop'] is not None and r['control_stop'] <= HORIZON for r in l),
                        loud_stopped=sum(1-r['completed'] for r in l),
                        loud_rescues=sum(r['rescue'] for r in l),
                        loud_recovered=sum(r['recovered'] for r in l),
                        loud_rescue_recovered=sum(r['rescue']*r['recovered'] for r in l),
                        joint=sum(a['spared']*b['rescue']*b['recovered']
                                  for a, b in zip(q, l, strict=True)),
                        rescue_blocks12=list(ids.values()).count(2*BLOCK),
                        rescue_blocks23=list(ids.values()).count(3*BLOCK),
                        min_sndr_delta_after_first_db=min(delta,default=None)))
        return summary

    def bursts_and_reset(self, names):
        for pair in (False, True):
            for i in PHASES:
                for level in (-6, -4):
                    for name in ('OFF', *names):
                        self.trial(Stimulus(i, level, pre=1), pair, name)
            for pre in (0, 1):
                for length in (4, 16, 64, 160):
                    for peak in (1., 1.2):
                        for name in self.policy:
                            if name == 'OFF' or name.startswith('L') or name in names:
                                self.trial(Stimulus(0, length=length, peak=peak, pre=pre), pair, name)


def elapsed(start):
    return f'{time.perf_counter()-start:.1f} s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//(1024 if sys.platform=="darwin" else 1)} KiB'


def study():
    t = time.perf_counter()
    s = Study()
    # Matched controls first. The screen order is independent of the transfer grid.
    for pair in (False, True):
        print(f'{len(s.policy)} x 4 matched records, pair={pair}', flush=True)
        for name in s.policy:
            s.two_phase(pair, name)
        print(elapsed(t), flush=True)
    primary, extra = s.select('P', True), s.select('E', False)
    names = [r['challenge'] for r in (primary, extra) if r['challenge']]
    print(primary, extra, flush=True)
    dump('policies', s.screen)
    print(f'62 x 2 levels x 2 topologies x {len(names)+1} transfer records', flush=True)
    transfer = s.transfer(names)
    dump('transfer', transfer)
    print(elapsed(t), flush=True)
    print(f'32 x {7+len(names)} burst challenges and {8*(len(names)+1)} additional resets', flush=True)
    s.bursts_and_reset(names)
    dump('cases', s.cases.values())
    dump('blocks', s.blocks)
    print(elapsed(t), flush=True)
    return dict(primary=primary, exploratory=extra, cases=len(s.cases),
                clean_controls=len(s.clean), blocks=len(s.blocks),
                clocks=sum(min(r['restore']+BLOCKS*BLOCK,
                               r['stop_clock'] or r['restore']+BLOCKS*BLOCK)
                           for r in s.cases.values()))


def trace_rows(r, drive, pair, name, policy, segment):
    for a in r.trace:
        row = dict(segment=segment, **descriptor(drive, pair, name))
        row.update({k: (int(a[k]) if i >= 15 else float(a[k])) for i, k in enumerate(TRACE)})
        f = row['flags']
        row.update(first_closed=f & 1, second_closed=(f >> 1) & 1,
                   pending=(f >> 2) & 1, excursion=(f >> 3) & 1, trip=(f >> 4) & 1,
                   release=(f >> 5) & 1, reset=(f >> 6) & 1, H=policy.H or None,
                   vc2_V=.1*row['x2'])
        yield row


def windows(meta):
    options = policies()
    primary, extra = (meta[k]['challenge'] for k in ('primary', 'exploratory'))
    names = ['OFF', primary]
    if extra:
        names.append(extra)
    drive = Stimulus()
    segments = [(n.lower()+'_trip',
                 simulate(drive, False, options[n]).summary['first_trip']) for n in names[1:]]
    segments += [('restore', HORIZON), ('midpoint', 1258773)]
    for segment, center in segments:
        if center is None:
            continue
        candidates = names+(['CLEAN'] if segment == 'restore' else [])
        if segment == 'midpoint':
            candidates = ['OFF', 'P001']+([extra] if extra else [])
        for name in candidates:
            d = Stimulus(clean=True) if name == 'CLEAN' else drive
            p = OFF if name == 'CLEAN' else options[name]
            r = simulate(d, False, p, after=BLOCKS*BLOCK,
                         trace=(max(0, center-16), center+48))
            yield from trace_rows(r, d, False, name, p, segment)


def read_trace(case, start, end):
    with (OUT/'shield_cases.csv').open() as f:
        line = next((r for r in csv.DictReader(f) if r['case_id'] == case), None)
    require(line is not None, 'use case_id from shield_cases.csv')
    d = Stimulus(int(line['phase']), round(float(line['level_db'] or '-0.4')*10),
                 int(line['burst_T']), float(line['burst_peak'] or 1), int(line['pre']))
    pair, name = line['topology'] == 'pair', line['policy']
    p = policies()[name]
    r = simulate(d, pair, p, after=BLOCKS*BLOCK, trace=(start, end))
    require(r.summary['event_sha256'] == line['event_sha256'], 'decision or event split')
    return list(trace_rows(r, d, pair, name, p, 'requested'))


def legacy_kernel(drive, policy, length):
    """Call the frozen binary64 loop directly to retain its first word split."""
    from ctypes import c_long
    import engine
    from dataclasses import replace
    require(policy.mode != 'finite', 'legacy implementation')
    p = engine.candidate()
    n = length
    ang = 2*np.pi*(drive.mhz*1e6)/engine.FS
    if drive.length:
        amp = np.full(n, .5)
        amp[BURST:drive.H] = drive.peak
    else:
        amp = 10.**(drive.level/200)*np.minimum(1., np.arange(n)/RAMP)
    m = engine.maps(p, .5, ang)
    hold = policy.mode == 'hold'
    if hold:
        m = np.vstack((m, engine.maps(replace(p, p=0., w=0.), .5, ang)))
    m = np.ascontiguousarray(m)
    spec = np.array([p.d, ang, 2*np.pi*drive.phase/64, 0., p.w, p.p, p.q, p.r, .5,
                     policy.H, 0., 0., 0., drive.pre/15, hold])
    y, stats, tr = np.empty(n), np.zeros(9), np.empty((n, 4))
    f = library().simulate
    f.argtypes, f.restype = [c_long]+[c_void_p]*9, None
    f(n, m.ctypes.data, spec.ctypes.data, amp.ctypes.data, None, None, None,
      y.ctypes.data, stats.ctypes.data, tr.ctypes.data)
    return np.rint(y[:int(stats[3])]*15).astype(np.int8), stats, tr


def legacy_comparison():
    """Compare old and new at equal horizons without overwriting old records."""
    with (OUT.parent/'ensemble_stops.csv').open() as f:
        old = {(round(float(r['input_db'])*10), int(r['phase_index'])): r
               for r in csv.DictReader(f) if r['start']=='ramp'}
    with (OUT.parent/'recovery.csv').open() as f:
        bursts = {(int(r['burst_T']), float(r['burst_peak']), round(float(r['clamp']), 6),
                   int(r['hold'])): r for r in csv.DictReader(f)}
    rows, disagreements = [], []
    with (OUT/'shield_archive.csv').open() as f:
        others = {int(r['case_id'].split('-')[1][1:]) for r in csv.DictReader(f)
                  if r['archived_over'] != r['fixed_over'] or r['archived_stop'] != r['fixed_stop']}
    for d in ([Stimulus(i, l) for i in sorted(set(PHASES)|others) for l in (-6, -4)] +
              [Stimulus(0, length=t, peak=a) for t in (4, 16, 64, 160) for a in (1., 1.2)]):
        for name, p in policies().items():
            if name != 'OFF' and (not d.length or p.mode == 'finite'):
                continue
            length = 40960 if d.length else HORIZON
            words, summary, legacy = legacy_kernel(d, p, length)
            archive = (bursts[d.length, d.peak, round(p.H, 6), int(p.mode == 'hold')]
                       if d.length else old[d.level, d.phase])
            archive_count = int(archive['clocks'] if d.length else archive['stop_clock'] or length)
            archive_over = int(archive['over'] if d.length else archive['over_2097152'])
            r = simulate(d, policy=p, after=length-d.H)
            n = min(len(words), len(r.events))
            split = np.flatnonzero(words[:n] != r.events[:n, 0])
            over = np.flatnonzero((np.abs(legacy[:n,3]) > 16/15) !=
                                  ((r.events[:n, 1] & 8) != 0))
            counts = int(np.count_nonzero(r.events[:, 1] & 8))
            row = dict(case_id=case_id(d, False, name), length=length,
                       archived_clocks=archive_count, archived_over=archive_over,
                       float_clocks=len(words), float_over=int(summary[4]),
                       fixed_clocks=len(r.events), fixed_over=counts,
                       first_word_split=int(split[0]) if len(split) else None,
                       first_excursion_split=int(over[0]) if len(over) else None)
            rows.append(row)
            for field in ('first_word_split', 'first_excursion_split'):
                i = row[field]
                if i is None:
                    continue
                a, b = max(0, i-2), min(n, i+3)
                z = simulate(d, policy=p, after=length-d.H, trace=(a, b))
                for t in z.trace:
                    m = int(t['n'])
                    disagreements.append(dict(case_id=row['case_id'], event=field, n=m,
                                               first=int(m==i), float_word=int(words[m]),
                                               fixed_word=int(t['word']),
                                               float_flash=legacy[m, 3], fixed_flash=t['flash'],
                                               float_x1=legacy[m, 0], fixed_x1=t['x1'],
                                               float_x2=legacy[m, 1], fixed_x2=t['x2'],
                                               float_x3=legacy[m, 2], fixed_x3=t['x3']))
            del words, legacy, r
    dump('legacy', rows)
    if disagreements:
        dump('splits', disagreements)
    return dict(rows=len(rows), word_splits=sum(r['first_word_split'] is not None for r in rows),
                excursion_splits=sum(r['first_excursion_split'] is not None for r in rows),
                archive_differences=sum((r['archived_clocks'],r['archived_over']) !=
                                        (r['float_clocks'], r['float_over']) for r in rows))


def archived_outcomes():
    with (OUT.parent/'ensemble_stops.csv').open() as f:
        old = {(round(float(r['input_db'])*10), int(r['phase_index'])): r
               for r in csv.DictReader(f) if r['start']=='ramp'}
    diff = []
    with (OUT/'shield_cases.csv').open() as f:
        for r in csv.DictReader(f):
            if (r['policy'], r['topology'], r['pre'], r['burst_T']) != ('OFF','direct','0','0'):
                continue
            a = old[round(float(r['level_db'])*10), int(r['phase'])]
            end = int(r['stop_clock']) if r['stop_clock'] and not int(r['completed']) else None
            orig = int(a['stop_clock']) if a['stop_clock'] else None
            diff.append(dict(case_id=r['case_id'], archived_stop=orig, fixed_stop=end,
                             archived_over=int(a['over_2097152']), fixed_over=int(r['excursions'])))
    require(len(diff) == 128, 'missing direct controls')
    dump('archive', diff)
    return dict(rows=len(diff), stop_changed=sum(x['archived_stop'] != x['fixed_stop'] for x in diff),
                count_changed=sum(x['archived_over'] != x['fixed_over'] for x in diff))


def extension(choice='E015'):
    """Additional sustained drive, no restore or retuning, no long event arrays."""
    if choice is None:
        return []
    p = policies()[choice]
    rows = []
    for i in PHASES:
        r = simulate(Stimulus(i), False, p, through=2**27).summary
        print(f'{choice} extended phase {i}', r, flush=True)
        rows.append(dict(policy=choice, phase=i, through=2**27, **r))
    dump('extended', rows)
    return rows


@lru_cache(None)
def dense_maps(pair, mhz, tau):
    from scipy.linalg import expm
    depth = 19
    with mp.workdps(50):
        rates = (0., 1/tau)
        half = mp.pi*mp.mpf(str(mhz))/640
        coeff = np.array([*plant(pair), rates[1], mp.cos(half), mp.sin(half)], float)
        gen = [np.array(generator(pair, mhz, r).tolist(), float) for r in rates]
        flows = np.array([[expm(g/2**(2+i)) for i in range(depth)] for g in gen])
    return coeff, flows


def dense(trace, pair, mhz, tau, tests):
    coef, flows = dense_maps(pair, mhz, tau)
    peaks = np.zeros(5)
    rows = np.array([[SENSORS.index(s)+1, h, 0., 0., 0.] for s, h in tests], float)
    fn = library().shield_dense
    fn.argtypes = [c_int]+[c_void_p]*4+[c_int, c_void_p, c_int]
    fn.restype = c_int
    require(trace.flags.c_contiguous and trace.itemsize == 21*8 and
            fn(len(trace), trace.ctypes.data, coef.ctypes.data, flows.ctypes.data,
               peaks.ctypes.data, len(rows), rows.ctypes.data, flows.shape[1]) == 0,
            'continuous diagnostics ABI')
    return peaks, rows


def contacts(meta):
    """On the disconnected branch every detector has the same pre-trip prefix."""
    obs = []
    ext = []
    options = policies()
    choices = [meta[k]['challenge'] for k in ('primary', 'exploratory')]
    tests = sorted(set((p.sensor, p.H) for p in options.values() if p.mode == 'finite'))
    for pair in (False, True):
        for i in PHASES:
            for level in (-6, -4):
                drive = Stimulus(i, level)
                for name in ['OFF']+list(filter(None, choices)):
                    p = options[name]
                    subset = tests if name == 'OFF' else []
                    r = simulate(drive, pair, p, trace=(0, drive.H))
                    key = case_id(drive, pair, name)
                    peaks, results = dense(r.trace, pair, drive.mhz, p.tau, subset)
                    ext.append(dict(case_id=key, clocks=len(r.trace), x1=peaks[0],
                                    x2=peaks[1], x3=peaks[2], flash=peaks[3],
                                    peak_depth_hits=int(peaks[4])))
                    for (sensor, h), (_, _, code, lo, hi) in zip(subset, results, strict=True):
                        indices = np.flatnonzero(np.abs(r.trace[sensor]) > h)
                        trip = int(indices[0]) if len(indices) else None
                        flag = int(code)
                        obs.append(dict(case_id=key, sensor=sensor, H=h, sampled_trip=trip,
                                        contact=('none', 'flow', 'jump', 'unresolved')[flag],
                                        left=lo if flag else None, right=hi if flag else None,
                                        lead_lower_T=trip-hi if flag in (1,2) and trip else None))
                    del r
    dump('contacts', obs)
    dump('peaks', ext)
    return dict(cases=len(ext), contacts=len(obs),
                unresolved=sum(x['contact']=='unresolved' for x in obs),
                peak_depth_hits=sum(x['peak_depth_hits'] for x in ext))


def integrate_charge(trace, pair, tau, rtol, wrong=False):
    """A second solver. Integrate physical capacitor charge in 0.1 pC units.

    The clock and topology are shared. Build currents explicitly in the three
    capacitor coordinates. The fast maps and their derivatives are not used.
    """
    from scipy.integrate import solve_ivp
    from math import cos, pi, sin, sqrt
    p, q, ordinary, w2, D = map(float, E1)
    w = sqrt(w2)
    G2, G3 = 0., 0.
    if pair:
        q += D*w2
        G2 = D*w*cos(w/2)/sin(w/2)
        G3 = D*w/sin(w/2)
    omega = 2*pi*3.68/640
    T, C, scale = 1/640e6, 1e-12, .1
    current, resistance = C*scale/T, tau*T/C
    cap = np.array([trace[0][k] for k in ('x1','x2','x3')])
    worst = 0.
    for x in trace:
        b = x['previous']/15
        for h, names in enumerate([('x1_mid','x2_mid','x3_mid'), ('x1_end','x2_end','x3_end')]):
            a = b if h == 0 else x['word']/15
            closed = (int(x['flags']) >> h) & 1
            def balance(t, v):
                u = x['sine']*cos(omega*t) + x['cosine']*sin(omega*t)
                i1 = current*(u-a)
                vc2 = scale*(v[1]+(q*v[0] if wrong else 0.))
                i2 = current*(p*v[0]-w2*v[2])-closed*vc2/resistance
                i3 = current*(q*v[0]+v[1]-ordinary*a-G2*a+G3*b)
                return np.array([i1,i2,i3])*(T/(C*scale))
            sol = solve_ivp(balance, (h/2, (h+1)/2), cap,
                            method='DOP853', rtol=rtol, atol=.01*rtol)
            require(sol.success, 'charge integration')
            cap = sol.y[:, -1]
            worst = max(worst, float(np.max(abs(cap-[x[k] for k in names]))))
    return worst


def forced_checks():
    # A balanced, deterministic sequence limits drift while providing both
    # switch/DAC coincidences and reopenings. Exercise all four half-clock modes.
    codes = [v for j in (15,-13,1,5,-3,9,-7,11) for v in (j,-j,-j,j)]
    schedule = np.array([[j, i//2%2, i%2] for i, j in enumerate(codes)])
    results = []
    for pair in (False, True):
        for tau in (1/16, .5):
            p = Policy('x2', .5, 2., 1, tau)
            r = simulate(Stimulus(13, pre=1), pair, p, trace=(0,len(codes)), force=schedule)
            require(len(r.trace)==len(codes) and not r.summary['stop_clock'], 'forced stop')
            for k, col in enumerate(('x1', 'x2', 'x3')):
                require(np.max(abs(r.trace[col][1:]-r.trace[col+'_end'][:-1])) < 1e-12,
                        'state jump at switch')
            loose = integrate_charge(r.trace, pair, tau, 2e-9)
            tight = integrate_charge(r.trace, pair, tau, 2e-12)
            wrong = integrate_charge(r.trace, pair, tau, 2e-12, True)
            require(tight < 1e-9 and loose < 1e-6 and wrong > .01,
                    'forced agreement or deliberately wrong discharge')
            results.append(dict(pair=pair, tau=tau, clocks=len(codes),
                                loose=loose, tight=tight, wrong_coordinate=wrong))
    return results


def held_limit():
    """One forced clock with known initial charge. Compare the reduced equations."""
    from scipy.linalg import expm
    from math import pi, sin, cos
    x, y, z, a, b = .12, -.7, .2, 11/15, -9/15
    omega = 2*pi*3.68/640
    results = []
    for pair in (False, True):
        q, r, j = [float(plant(pair)[i]) for i in (1, 2, 5)]
        # At u=0.5 sin(omega*t), integral(x1) includes a triangular
        # weight 1-t on the DAC words. x2 is zero throughout the ideal hold.
        end = x+.5*(1-cos(omega))/omega-(a+b)/2
        area = x+.5*(1-sin(omega)/omega)/omega-(3*b+a)/8
        target = np.array([end, 0., z+q*area-(r+j)*(a+b)/2+j*b])
        errs = []
        for tau in (.5, 1/16, 1/256, 1/4096, 0.):
            g = np.array(generator(pair, 3.68, 1/tau if tau else 0., not tau).tolist(),float)
            f = expm(g/2)
            state = f @ [x, y if tau else 0., z, b, b, 0., .5]
            state[3] = a
            state = f @ state
            errs.append(float(max(abs(state[:3]-target))))
        require(all(i>j for i,j in zip(errs,errs[1:])) and errs[-1] < 1e-12, 'held reduction')
        results.append(dict(pair=pair, max_errors=errs))
    return results


def timing_check(trace, p):
    """Reconstruct clock intervals independently in real clock units."""
    close, reopen = None, None
    for x in trace:
        t, a = int(x['n']), abs(x['sensor'])
        if close is None or reopen is not None:
            if a > p.H:
                close, reopen = t+p.delay, None
                trip = True
            else:
                trip = False
        else:
            trip = False
            if t >= close+p.dwell and a <= .8*p.H:
                reopen = t
        active = close is not None and reopen is None
        expected = [active and close<=t, active and close<=t+.5,
                    active and close>t, abs(x['flash'])>16/15, trip, reopen==t]
        if any(bit != (int(x['flags']) >> i)&1 for i,bit in enumerate(expected)):
            return False
    return True


def smoke():
    report = dict(forced=forced_checks(), held_limit=held_limit())
    # Exercise same-edge close and release, pending and non-integer dwell end.
    for d in (0, .5, 1):
        for dwell in (1, 4):
            p = Policy('flash', d, .95, dwell, 1/16)
            t = simulate(Stimulus(0, length=16), policy=p, trace=(0, BURST+16)).trace
            require(np.any(t['flags'].astype(int)&16) and timing_check(t, p), 'wrong timing')
            broken = t.copy()
            i = np.flatnonzero(t['flags'].astype(int)&16)[0]
            broken['flags'][i] = int(t['flags'][i]) ^ 1
            require(not timing_check(broken, p), 'missed wrong closure')
    for i, first, stop, count in [(2,3603,1258781,112579), (7,3936,1136503,101880)]:
        v = simulate(Stimulus(i)).summary
        require((v['first_over_index'],v['stop_clock'],v['excursions']) ==
                (first,stop,count), 'mandatory matched control')
    # A clean-looking tone with a stuck switch, a pending trip or an excursion fails.
    b = dict(signal=.125, sndr_db=85., resolved=1, closed_or_reset=0, pending=0, excursions=0)
    require(qualify(b,b)[2] and not any(qualify(dict(b, **{k:1}), b)[2]
            for k in ('closed_or_reset','pending','excursions')), 'activity gate')
    require(not qualify(dict(b,signal=.138),b)[2] and
            not qualify(dict(b,sndr_db=81.),b)[2] and not qualify(dict(b,resolved=0),b)[2],
            'gain, resolution or SNDR gate')
    # Out-of-grid equality and release checks on the reference event oracle.
    fix = np.zeros(5, dtype=[(key, 'f8') for key in TRACE])
    fix['n'] = np.arange(5)
    fix['sensor'] = [1., 1.1, .8, 1.1, .81]
    fix['flags'] = [0, 19, 32, 19, 3]
    require(timing_check(fix, Policy('x2',0,1.,1,1/16)), 'equality or release convention')
    # Frozen regression probes. These do not choose a policy.
    e = Policy('x3',0,4.179,4,1/16)
    for i, n, trips in [(2,29610,72), (7,48991,129)]:
        q = simulate(Stimulus(i,-6), policy=e).summary
        d = Stimulus(i)
        loud = simulate(d, policy=e, after=BLOCKS*BLOCK)
        clean = simulate(Stimulus(i,clean=True), after=BLOCKS*BLOCK)
        result = score(block_metrics(loud,d), block_metrics(clean,d), loud.summary)
        require(q['completed'] and q['trips']==0 and loud.summary['first_trip']==n
                and loud.summary['trips']==trips and result['passes']==8, 'E015 regression')
    return report


def details(meta):
    dump('trace', windows(meta))
    meta.update(archived=archived_outcomes(), legacy=legacy_comparison(),
                continuous=contacts(meta))
    extension(meta['exploratory']['selected'])
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    args = ap.add_mutually_exclusive_group()
    args.add_argument('--smoke', action='store_true', help='no input results needed')
    args.add_argument('--extended', action='store_true', help='sustain E015 through 2^27')
    args.add_argument('--trace', nargs=3, metavar=('CASE_ID','START','END'),
                      help='write [START, END) CSV to stdout')
    opt = ap.parse_args()
    if opt.trace:
        import sys
        rows = read_trace(opt.trace[0], int(opt.trace[1]), int(opt.trace[2]))
        require(rows, 'no clocks in requested interval')
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        return
    start = time.perf_counter()
    if opt.extended:
        extension()
        return
    checks = smoke()
    if opt.smoke:
        print(json.dumps(checks, indent=2))
    else:
        result = details(study())
        result.update(checks=checks)
        from .records import save_summary
        save_summary(OUT/'shield.json',json.dumps(result, indent=2, allow_nan=False)+'\n')
    print('Shield checks complete', elapsed(start))


if __name__ == '__main__':
    main()
