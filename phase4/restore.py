"""Re-enclose the exploratory x3 winner and its phase-matched no-burst controls."""
import argparse
from hashlib import sha256
import json
import numpy as np

import meter
from phase4 import switched as sw
from phase4.switched import D, END, R, I, fixed, require, ROOT

BLOCK = 32768


def half_level(index, clean):
    """Full clocks at peak 1/2 starting at 0 (clean) or END (protected)."""
    F, rows = sw.flow(0, 0)
    phases = sw.sat._phases((F[3][4], F[3][3]), index)
    start = 0 if clean else END
    total = I(0) if clean else sw.inputs(index)[4096+(END-4096)%4000][0]
    table = []
    for k in range(4000):
        si, co = phases[(k+start)%4000]
        table.append((fixed(total), *(fixed(row[0]*total + (row[3]*si+row[4]*co)/2)
                                     for row in F[1:3])))
        total += F[0][3]*si/2 + F[0][4]*co/2
    return rows, table


def words(index, initial, clean):
    """Require an open switch and zero excursions throughout recovery."""
    start = initial.n
    (a,b), table = half_level(index, clean)
    total, p, x, y = initial.total, initial.p, initial.x, initial.y
    out = np.empty(8*BLOCK, np.int8)
    d = sw.integer(sw.ct.E1[4])
    H = sw.integer('4.179')
    maxv = maxy = 0
    for n in range(start, END+8*BLOCK):
        t, u, v = table[(n-start)%4000]
        r = 2*R*n
        x1 = t + (2*total+p)*(D//30)
        require(abs(total) <= 65*15 and
                max(abs(x1)+1,abs(x)+r,abs(y)+7*r) < 32*D, 'uncertain guard')
        z, e = y-d*p//15, 7*r+2
        j = 1 if n == 0 else sw.word(z,e)
        if n >= END:
            maxv = max(maxv, abs(z)+e)
            maxy = max(maxy, abs(y)+7*r)
            out[n-END] = j
        x,y = ((a[0]*x+a[1]*y)//D + (a[2]*total+a[3]*p+a[4]*j)//15 + u,
               (b[0]*x+b[1]*y)//D + (b[2]*total+b[3]*p+b[4]*j)//15 + v)
        total, p = total-j, j
    t = table[(END+8*BLOCK-start)%4000][0]
    r = 2*R*(END+8*BLOCK)
    require(abs(total) <= 65*15 and max(abs(t+(2*total+p)*(D//30))+1, abs(x)+r,
            abs(y)+7*r) < 32*D, 'uncertain terminal guard')
    require(maxv <= sw.LIMIT and (clean or maxy <= H), 'requires switched restoration')
    return out, dict(sha256_int8=sha256(out.tobytes()).hexdigest(),
                     peak_v_upper=sw.ct.upper(sw.Q(maxv,D)), peak_x3_upper=sw.ct.upper(sw.Q(maxy,D)))


def recovery(index):
    term = {}
    result = sw.inspect(sw.Point(),index,'x3',4.179,0,4,16,terminal=term)
    require(result['stop'] is None and term['due'] is None, 'no open survivor')
    direct, result['recovery'] = words(index, term['point'], False)
    control, result['control'] = words(index, sw.Point(), True)
    result['phase'] = index
    result['blocks'] = []
    for i in range(8):
        sl = slice(i*BLOCK,(i+1)*BLOCK)
        t,c = (meter.analyze(x[sl].astype(float)/15,640e6,3.68e6,20e6) for x in (direct,control))
        gain = 10*np.log10(t['signal']/c['signal'])
        diff = t['sndr_db']-c['sndr_db']
        require(abs(gain)<=.25 and diff>=-3 and min(t['snr_db'],c['snr_db'])>0, 'recovery check')
        result['blocks'].append(dict(block=i+1, gain_db=round(float(gain),10),
                                     sndr_delta_db=round(diff,8),sndr_db=round(t['sndr_db'],8)))
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    record = [recovery(i) for i in (2,7)]
    f = ROOT/'restore.json'
    if args.check:
        require(json.loads(f.read_text())==record,'recovery reference')
    else:
        f.write_text(json.dumps(record,indent=2)+'\n')
    for row in record:
        print(row['phase'],row['trips'],row['recovery'],min(x['sndr_delta_db'] for x in row['blocks']))
