"""Try a mode-aware periodic polygon enclosure for continued high drive.

A guard crossing by a polygon is NOT a reachable trajectory.
"""
import argparse
from functools import lru_cache
import json

from formal import saturation as sat
from phase4 import switched as sw
from phase4.thresholds import ROOT, require

D, H = sat.D, 4179*(sat.D//1000)
BUDGET = 1_000_000


@lru_cache(None)
def maps(index,closed):
    a = 16 if closed else 0
    F, _ = sw.flow(a,a)
    rows = [tuple(map(sat._scaled,(r[1],r[2],r[0],r[5]+r[0]/2,r[6]))) for r in F[1:3]]
    table = [(sat._scaled(t), *(sat._scaled(row[0]*t+row[3]*u+row[4]*v)
                                 for row in F[1:3])) for t,u,v in sw.inputs(index)]
    return rows,table


def modes(points, lock):
    # -1 is open, 0 can release, positive locks count compulsory closed clocks.
    if lock>0:
        yield lock-1,points
        return
    limit = H if lock<0 else 4*H//5
    if all(abs(y)<limit for _,y in points):
        yield -1,points
        return
    for left,right,out in ((-limit,limit,-1),(None,-limit,3 if lock<0 else 0),
                           (limit,None,3 if lock<0 else 0)):
        region = list(sat._clip(points,left,right))
        if region:
            yield out,region


def attempt(index, memory):
    """As in the quiet proof, try one full return from an open box."""
    start = {2:4168,7:4155}[index]
    info = {}
    t = sw.inspect(sw.Point(),index,'x3',4.179,0,4,16,end=start,terminal=info)
    require(t['stop'] is None and not t['trips'] and info['due'] is None,'startup')
    q = info['point']
    d = D//100
    integral = maps(index,False)[1][start][0]
    base = {(s,p,-1):sat._rectangle(-34*d,3*d,-36*d,36*d)
            for s in range(360+start%2,440,2) for p in range(-7,8,2)
            if -8*d<=sat._state(integral,s,p)<=28*d}
    ratio = sw.D//D
    require(sw.D==ratio*D,'grids')
    radius = start*2*sw.R
    begin = sat._rectangle((q.x-radius)//ratio,-(-(q.x+radius)//ratio),
                           (q.y-7*radius)//ratio,-(-(q.y+7*radius)//ratio))
    sat._contain({(q.total,q.p,-1):begin},base)
    table = {(*k,()):v for k,v in base.items()}
    count = largest = switched = 0
    delay = sat._scaled(sw.I(sw.ct.E1[4]))

    def result(status,n,**kw):
        return dict(phase=index,extra_words=memory,status=status,index=n,
                    start=start,source_polygons=count,peak_live=largest,
                    closed_branches=switched,**kw)

    for n in range(start,start+4000):
        largest = max(largest,len(table))
        if count+len(table)>BUDGET:
            return result('inconclusive-work-cap',n)
        count += len(table)
        k = 4096+(n-4096)%4000
        nxt = {}
        for (s,p,lock,memo),points in table.items():
            if (abs(s)>65*15 or abs(sat._state(maps(index,False)[1][k][0],s,p))+1>=sat.GUARD
                or any(max(abs(x),abs(y))>=sat.GUARD for x,y in points)):
                return result('inconclusive-outer-guard',n)
            branches = 0
            for j,piece in sat.cells(points,delay,p):
                for new,verts in modes(sat.hull(piece),lock):
                    branches += 1
                    switched += int(new>=0)
                    (a,b),tab = maps(index,new>=0)
                    _,u,v=tab[k]
                    ux,uy=sat._offset(a,s,p,j,u),sat._offset(b,s,p,j,v)
                    following = nxt.setdefault((s-j,j,new,(p,*memo)[:memory]),[])
                    for x,y in verts:
                        tx,ty=sat._advance(a,x,y,ux),sat._advance(b,x,y,uy)
                        following.extend(sat._rectangle(tx-sat.ROUND,tx+sat.ROUND,
                                                        ty-sat.ROUND,ty+sat.ROUND))
            require(branches,'missing successor')
        table = {key:sat.hull(ps) for key,ps in nxt.items()}
    for (s,p,lock,_),points in table.items():
        if (s,p,lock) not in base:
            return result('inconclusive-return-key',start+4000)
        try:
            sat._contain({(s,p,lock):points},base)
        except ArithmeticError:
            return result('inconclusive-return-box',start+4000)
    return result('sampled-invariant',start+4000)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    records=[]
    for index in (2,7):
        for depth in (0,1,2):
            result = attempt(index,depth)
            records.append(result)
            print(result,flush=True)
            if result['status']=='sampled-invariant':
                break
    path = ROOT/'induction.json'
    if args.check:
        require(records==json.loads(path.read_text()),'induction mismatched')
    else:
        path.write_text(json.dumps(records,indent=2)+'\n')
