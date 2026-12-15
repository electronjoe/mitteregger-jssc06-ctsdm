"""Independent modal replay and a separate short-prefix bound for E015.

Run python -m phase4.review_shield at the project root. The trajectory is a
numerical cross-check. Only the short-prefix calculation uses intervals.
"""
from bisect import bisect_right
import csv
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
import json
from math import factorial
from pathlib import Path

from mpmath import mp
import numpy as np

ROOT = Path(__file__).resolve().parents[1]/'results'
DATA = ROOT/'phase4'
BITS, END, BLOCK = 120, 2**21, 32768
G = 1 << BITS


def check(test, msg):
    if not test:
        raise ArithmeticError(msg)


def table(name):
    with (DATA/(name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def params(cast):
    e1 = json.loads((ROOT/'exact_baseline.json').read_text(), parse_float=str)['loop']
    return map(cast, (e1[k] for k in ('c', 'b', 'a', 'w2', 'r')))


def entry(pair, clean):
    """No time-cell quadrature. Borrow only outward scalar arithmetic."""
    from formal.ctsdm_bound import I
    p, q, g, w2, d = params(I)
    check(0 < clean <= 24 and 0 < w2.lo and w2.mag() <= 1 and p.lo > 0
          and q.lo > 0 and d.lo > 0, 'series, input kernel or prefix')
    # C=cos(w/2), S=sin(w/2)/w from alternating sums through degree 21.
    t = -w2/4
    cs = [I(0), I(0)]
    rem = I(-1, 1)/factorial(22)
    for k in range(10, -1, -1):
        cs = [I(1)/factorial(2*k+i)+t*cs[i] for i in (0, 1)]
    c, s = cs[0]+rem, (cs[1]+rem)/2
    j = I(0)
    if pair:
        q, g, j, d = q+d*w2, g+d*c/s, d/s, I(0)

    def half(x, y, z, a, b):
        # With constant DACs and zero input, z'' + w²z = p(x-at)-qa.
        v = q*x+y-g*a+j*b
        z1 = c*z+s*v+(p*x-q*a)*(1-c)/w2-p*a*(I(1)/2-s)/w2
        v1 = -w2*s*z+c*v+(p*x-q*a)*s-p*a*(1-c)/w2
        return x-a/2, v1-q*(x-a/2)+g*a-j*b, z1

    def step(x, y, z, old, error=I(0)):
        new = z-d*old+error
        return (*half(*half(x,y,z,old,old),new,old), new)

    units = [[I(int(i == k)) for k in range(4)] for i in range(4)]
    cols = [step(*u) for u in units]
    B = step(*([I(0)]*4), I(1))
    C = [I(0), I(0), I(1), -d]
    x = w2*(1+d)/p
    dc = [x, g-j-q*x, 1+d, I(1)]
    # Integrated majorants of the CT responses to a unit input step.
    area = [I(1)/2, p/6+q*w2/24, q/6+p/24, I(0)]

    def bound(a):
        return max(v.mag() for v in a)

    def dot(a, b):
        return sum(x*y for x, y in zip(a, b, strict=True))

    def norm(row):
        return sum(v.mag() for v in row)

    rows = []
    for v in [*units, C]:
        seq = [v]
        for _ in range(24):
            seq.append([dot(seq[-1], c) for c in cols])
        rows.append(seq)
    rho = max(norm(h[-1]) for h in rows[:4])
    check(rho < 1, 'contraction')
    limits = []
    for seq in rows:
        h = seq[:-1]
        tail = sum(map(norm,h))*rho/(1-rho)
        initial = max([tail, *map(norm, h[clean:])])*(32+bound(dc)/2)
        words = (sum(dot(r,B).mag() for r in h) + tail*bound(B))/15
        slew = sum(dot(r,dc).mag()+sum((a*b).mag() for a,b in zip(r,area,strict=True))
                   for r in h) + tail*(bound(dc)+bound(area))
        limits.append(dot(h[0],dc).mag()/2 + initial + words + Q('0.0181')*slew)
    return limits


def modal(pair, rate):
    """Columns x1, x2, x3, previous, new, Im(input), Re(input)."""
    p, q, g, w2, d = params(mp.mpf)
    w = mp.sqrt(w2)
    j = mp.mpf(0)
    if pair:
        j = d*w/mp.sin(w/2)
        q, g, d = q+d*w2, g+j*mp.cos(w/2), mp.mpf(0)
    f = 2j*mp.pi*23/4000
    root = mp.sqrt(rate**2-4*w2)
    a, b = (-rate+root)/2, (-rate-root)/2

    def response(r,t):
        # Scalar flow of x2-t*x3. Convolve 1, time and the integral of exp(iωt).
        h = p-t*q

        def J(dt):
            return mp.expm1(r*dt)/r

        def W(dt):
            return (J(dt)-dt)/r

        def V(z):
            return ((mp.exp(z)-mp.exp(r))/(z-r)-J(1))/z

        jump = t*g*J(.5)-h*W(.5)
        return [h*J(1), mp.exp(r), -t*mp.exp(r),
                t*(g-j)*J(1)-h*W(1)-jump, jump,
                h*(V(f)+V(-f))/2, h*(V(f)-V(-f))/(2j)]

    u, v = response(a,b), response(b,a)
    y = [(a*x-b*z)/(a-b) for x,z in zip(u,v,strict=True)]
    z = [(x-z)/(a-b) for x,z in zip(u,v,strict=True)]
    check(max(abs(mp.im(c)) for c in y+z)<mp.mpf('1e-45'), 'nonreal response')
    return d, list(map(mp.re,y)), list(map(mp.re,z))


@lru_cache(None)
def cells(pair, phase, level):
    """Integer clock maps on 15 times the analog coordinates, 120 fractional bits."""
    def fix(z):
        return int(mp.nint(G*z))

    check(level in (-6, -4, 0), 'level in tenths of a dB or zero for clean 0.5')

    f = 2j*mp.pi*23/4000
    osc = mp.expm1(f)/f
    unit = [15*mp.exp(f*k+mp.pi*1j*phase/32) for k in range(4000)]
    peak = mp.power(10,mp.mpf(level)/200)
    stimulus = [u/2 if level==0 else u*peak for u in unit]
    modes = []
    for rate in (0,16):
        d, y, z = modal(pair,rate)

        def drive(h):
            return (fix(mp.im(h*osc)), fix(mp.im(h)*y[5]+mp.re(h)*y[6]),
                    fix(mp.im(h)*z[5]+mp.re(h)*z[6]))

        ramp = [drive(stimulus[n%4000]*n/4096) for n in range(4096)] if level else []
        modes.append((tuple(map(fix,y[:5]+z[:5])),ramp,list(map(drive,stimulus))))
    return fix(d), modes


def replay(pair, phase, level, protect, *, delay=0, end=END+8*BLOCK, samples=()):
    check(delay in (0, 1), 'only integer closure times in this replay')
    d, plant = cells(pair,phase,level)
    _, low = cells(pair,phase,0)
    cuts = [i*G for i in range(-14,15,2)]
    events = bytearray(2*end)
    watched = {}
    x = y = z = prev = 0
    half, limit = G//2, 480*G
    on = None
    for n in range(end+1):
        if max(abs(x),abs(y),abs(z))>limit or n==end:
            break
        flash = z-d*prev
        word = 2*bisect_right(cuts,flash)-15
        flag = 8 if abs(flash)>16*G else 0
        if protect:
            if on is None and abs(z)*1000>15*4179*G:
                on = n+delay
                flag |= 16
            elif on is not None and n-on>=4 and abs(z)*5000<=4*15*4179*G:
                on = None
                flag |= 32
        active = on is not None and on<=n
        if on is not None:
            flag |= 3 if active else 4
        events[2*n], events[2*n+1] = word&255, flag
        if n in samples:
            watched[n] = (x/(15*G), y/(15*G), z/(15*G), flash/(15*G))
        coeff, ramp, main = (plant if n<END else low)[active]
        u,v,w = ramp[n] if n<len(ramp) else main[n%4000]
        a,b,c,e,h,i,j,k,l,m = coeff
        x,y,z = (x+u-(prev+word)*half,
                 ((a*x+b*y+c*z+half)>>BITS)+e*prev+h*word+v,
                 ((i*x+j*y+k*z+half)>>BITS)+l*prev+m*word+w)
        prev = word
    final = (x/(15*G), y/(15*G), z/(15*G))
    return np.frombuffer(events, dtype=np.int8, count=2*n).reshape(-1,2), final, watched


def case_id(pair, phase, level, policy):
    return f's4-{"p" if pair else "d"}{phase:02d}-m{-level}-i0-{policy}'


def quality(events):
    """Mean removal and direct bin sums, with no harmonic bookkeeping."""
    v = events[END:,0].reshape(8,BLOCK)/15.
    w = np.kaiser(BLOCK,17)
    power = abs(np.fft.fft((v-v.mean(axis=1, keepdims=True))*w))**2
    k = np.arange(BLOCK)
    carrier = abs(k-round(BLOCK*23/4000))<=6
    noise = (k>6)&(k<=BLOCK//32)&~carrier
    signal = power[:,carrier].sum(axis=1)
    resolved = 10*np.log10((2*signal/(BLOCK*(w@w)))/.125)
    check(np.max(abs(resolved))<3, 'unresolved tone')
    return signal, 10*np.log10(signal/power[:,noise].sum(axis=1))


def selected(cases):
    archive = {r['phase']:r for r in json.loads((DATA/'restore.json').read_text())}
    onset = {int(r['n']):r for r in table('shield_trace') if r['case_id']=='s4-d02-m4-i0-E015'}
    thresholds = json.loads((DATA/'thresholds.json').read_text())
    worst = 0.
    check(len(onset)==256,'missing sampled trace')
    probes_by_model = [(False,i) for i in (2,7,55)]+[(True,i) for i in (2,7,13,23,42,45,55,62)]
    for pair,phase in probes_by_model:
        select = not pair and phase in (2,7)
        levels = [(-4,'OFF'),(-4,'E015')]
        if select:
            levels = [(-6,'E015'), (0,'CLEAN')]+levels
        for level,policy in levels:
            label = case_id(pair,phase,level,policy)
            samples = set(onset) if label=='s4-d02-m4-i0-E015' else set()
            probes = []
            if select and policy=='OFF':
                probes = [(r['sensor'],w) for r in thresholds['grid']
                          for w in r['witnesses'] if w['phase']==phase]
            if select and level==-6:
                quiet = next(t for t in thresholds['quiet_witnesses'] if t['phase']==phase)
                probes = [(k,quiet[k]) for k in ('x2','x3','flash')]
            samples.update(w['witness'] for _,w in probes)
            if label=='s4-p55-m4-i0-E015':
                samples.update([148513,148514,148591])
            events,final,seen = replay(pair,phase,level,policy=='E015',samples=samples)
            if level==0:
                refpower,refsndr = quality(events)
                check(sha256(events[END:,0].tobytes()).hexdigest()==
                      archive[phase]['control']['sha256_int8'],'clean history')
                continue
            r = cases[label]
            stop = int(r['stop_clock'] or END+8*BLOCK)
            check(len(events)==stop and bool(r['stop_clock'])==(max(map(abs,final))>32),label)
            check(sha256(events[:END]).hexdigest()==r['event_sha256'],label+' decisions')
            post = events[END:]
            if len(post):
                check(sha256(post).hexdigest()==r['post_event_sha256'],label+' restoration')
            for sensor,w in probes:
                val = abs(seen[w['witness']][('x1','x2','x3','flash').index(sensor)])
                check(float(w['lower'])<=val<=float(w.get('upper',32)), 'deadline witness')
            if select and policy=='E015' and level==-4:
                proof = archive[phase]
                check(sha256(post[:,0].tobytes()).hexdigest()==proof['recovery']['sha256_int8']
                      and not np.any(post[:,1]), 'restoration event')
                power,sndr = quality(events)
                gain,delta = 10*np.log10(power/refpower),sndr-refsndr
                expected = np.array([[b['gain_db'],b['sndr_delta_db']] for b in proof['blocks']])
                check(np.max(abs(np.column_stack((gain,delta))-expected))<1e-7,'block comparison')
                print(label,'maximum gain error and worst SNDR change, dB',max(abs(gain)),min(delta))
                if phase==2:
                    for n,r in onset.items():
                        check(tuple(events[n])==(int(r['word']),int(r['flags'])),'trace event')
                        target = [float(r[k]) for k in ('x1','x2','x3','flash')]
                        worst = max(worst,max(abs(np.array(seen[n])-target)))
                    check(worst<1e-9,'trace state')
                    print('checked samples',len(onset),'worst published state difference',worst)
                    broken,_,_ = replay(False,2,-4,True,delay=1,end=29680)
                    diff = broken!=events[:len(broken)]
                    split = [int(np.flatnonzero(d)[0]) for d in diff.T]
                    check(split==[29612,29610], 'missed late trip')
                    print('one-clock delay fault, first different word and flags',split)
            if label=='s4-p55-m4-i0-E015':
                print('pair 55 first trip and final approach',seen,'stop state',final)
            if label=='s4-p42-m4-i0-E015':
                # Three trips after restoration are separate from the 83 during drive.
                flags = post[:,1]
                check(list(np.flatnonzero(flags&16))==[8,14,22] and np.flatnonzero(flags)[-1]==26,
                      'recovery events')
                print('pair 42 post-change trips',np.flatnonzero(flags&16),
                      'last active or excursion',np.flatnonzero(flags)[-1])
            print(label, 'matched',len(events),'clocks',flush=True)


def compare(cases):
    """Compare all shared rows of the two published sweeps."""
    def key(r):
        level = round(float(Q(str(r['H']))),9)  # CSV renders 16/15 to 12 significant digits.
        return r['sensor'],level,float(r['delay']),int(r['dwell']),float(r['tau'])

    names = {key(r):r['policy'] for r in table('shield_policies')
             if r['topology']=='direct' and r['mode']=='finite'}
    count = 0
    for name in ('switched','switched_early','switched_flash'):
        for r in json.loads((DATA/(name+'.json')).read_text()):
            label = case_id(False,r['phase'],-4,names[key(r)])
            a = cases[label]
            check(r['status']==('stop' if a['stop_clock'] else 'finite rescue')
                  and r['stop']==(int(a['stop_clock'] or 0) or None)
                  and r['trip']==int(a['first_trip']) and r['closure_half']==2*float(a['first_action'])
                  and r['closed_halves']==2*float(a['closed_T'])
                  and all(r[k]==int(a[k]) for k in ('excursions','trips','releases')), label)
            count += 1
    long = {r['phase']:r for r in table('shield_extended')}
    transfer = table('transfer')
    check((count,len(transfer))==(150,514),'coverage')
    check(len({(r['phase'], r['level'], r['topology'], r['policy'], r['horizon'])
               for r in transfer})==len(transfer),'duplicate transfer key')
    for r in transfer:
        pair = r['topology']=='pair'
        label = case_id(pair,int(r['phase']),int(r['level']),r['policy'])
        a = cases[label] if int(r['horizon'])==END else long[r['phase']]
        stop = int(a['stop_clock'] or 0)
        check(r['status']==('guard' if stop else 'enclosed')
              and int(r['completed'])==(stop or int(r['horizon'])+int(r['extra']))
              and int(r['first_trip'])==int(a['first_trip'] or -1)
              and int(r['first_over'])==int(a['first_over_index'] or -1)
              and int(r['closed'])==int(a['closed_T'])
              and all(r[k]==a[k] for k in ('trips','excursions')),label)
        if int(r['extra']) and not stop:
            check(24<=int(r['entry_end'])<=int(r['extra']) and r['extra_trips']==a['post_trips']
                  and r['extra_closed']==a['post_closed_T'] and r['extra_over']==a['post_excursions'],
                  label+' entry')
    print(count,'switched and',len(transfer),'transfer rows agree')


@mp.workdps(65)
def run():
    for pair in (False,True):
        bounds = entry(pair,10)
        check(max(bounds[:3])<32 and bounds[2]<Q('4.179') and bounds[-1]<Q(16,15),'entry')
        check(entry(pair,9)[-1]>Q(16,15),'insufficient nine-clock estimate')
        ceilings = [(-(-b*10**6//1))/10**6 for b in (bounds[-1],bounds[2])]
        print('pair',pair,'ten clean decisions, flash and x3 bounds',*ceilings)
    cases = {r['case_id']:r for r in table('shield_cases')}
    compare(cases)
    selected(cases)


if __name__ == '__main__':
    from .records import need
    need('shield')
    run()
