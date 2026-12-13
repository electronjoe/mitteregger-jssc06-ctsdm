"""Exact geometry audit. Run python -m review.saturation_geometry at the project root.

Use the candidate checker to generate its maps, polygons and startup enclosures.
Check every transition again by exact rational strip intersections and destination
half-planes. No call to the candidate's clip, cell selection, hull, offset or
rounding routines in the validation. For the mandatory excursion, pull strips
back to the initial phase instead of advancing polygons.

This is a same-project cross-check. The CT coefficient enclosures, state
coordinates, definition of the stimulus and startup replay are shared.
"""
import argparse
from math import gcd

from formal import saturation as sat

D = 30*10**16
CODES = range(-15, 16, 2)


def check(ok, message):
    if not ok:
        raise ArithmeticError(message)


def normals(poly):
    """Validate a strict convex boundary. Erode each half-plane by 132 grid units."""
    check(len(poly) >= 3 and len(set(poly)) == len(poly), 'degenerate destination')
    rows = []
    for v, w in zip(poly, poly[1:]+poly[:1]):
        x0, y0 = v
        x1, y1 = w
        a, b = y0-y1, x1-x0
        c = a*x0+b*y0
        for pt in poly:
            if pt != v and pt != w:
                check(a*pt[0]+b*pt[1] > c, 'invalid supporting line')
        rows.append((a, b, c+132*(abs(a)+abs(b))))
    return rows


def intersection(poly, low, high):
    """Vertices of a closed horizontal strip intersection, as (x/h, y/h)."""
    for k, (x, y) in enumerate(poly):
        if low <= y <= high:
            yield x, y, 1
        x0, y0 = poly[k-1]
        if y0 > y:
            x0, y0, x, y = x, y, x0, y0
        for t in (low, high):
            if y0 < t < y:
                yield x0*(y-t)+x*(t-y0), t*(y-y0), y-y0


def validate_step(m, n, table, following, peaks, branches, shift=0):
    """All 16 cells, both closed ends. No floor in the affine image.

    Each component's coefficient uncertainty costs at most
    32 + 32 + 65 + 1 + 1 + 1 = 132 units for x2, x3, word sum, previous
    word, current word and drive. A linear functional over the exact clipped
    polygon reaches its minimum at a vertex. Requiring that minimum inside
    the eroded half-plane accounts for this uncertainty everywhere.
    """
    check(sat.D == D and 0 <= shift <= D//30, 'units or comparator shift')
    check(table and following and max(peaks[:3]) < 32*D, 'invalid phase or guard')
    total, du, dv = m.at(n)
    a, b = m.rows
    edges = {key: normals(poly) for key, poly in following.items()}
    tally = checks = 0
    for (s, p), poly in table.items():
        check(abs(s) <= 975 and (p in CODES or p == 0) and poly, 'invalid source')
        check(abs(total+D//30*(2*s+p))+1 <= peaks[0], 'x1 bound')
        for x, y in poly:
            check(abs(x) <= peaks[1] and abs(y) <= peaks[2], 'resonator bounds')
            check(abs(y-m.delay*p//15)+2 <= peaks[3], 'flash bound')
        ymin, ymax = min(y for x, y in poly), max(y for x, y in poly)
        for j in CODES:
            # Infinite outer cells may be cut at the just-verified state guard.
            low = -32*D if j == -15 else m.delay*p//15+(j-1)*(D//15)-2-shift
            high = 32*D if j == 15 else m.delay*p//15+(j+1)*(D//15)+2+shift
            if ymax < low or ymin > high:
                continue
            tally += 1
            target = edges[s-j, j]
            u = D*du+D//15*(a[2]*s+a[3]*p+a[4]*j)
            v = D*dv+D//15*(b[2]*s+b[3]*p+b[4]*j)
            vertices = 0
            for x, y, h in intersection(poly, low, high):
                X = a[0]*x+a[1]*y+u*h
                Y = b[0]*x+b[1]*y+v*h
                H = D*h
                for f, g, k in target:
                    if f*X+g*Y < k*H:
                        raise ArithmeticError(f'outward inclusion fails at {n}, {(s,p,j)}')
                vertices += 1
                checks += len(target)
            check(vertices, 'missing strip vertex')
    check(tally == branches, 'cell count mismatch')
    return checks


def half(poly, a, b, c):
    """Intersect with a*x+b*y >= c. Each triple represents (x/z, y/z)."""
    out = []
    u, v, w = poly[-1]
    old = a*u+b*v-c*w
    for x, y, z in poly:
        here = a*x+b*y-c*z
        if old < 0 < here or here < 0 < old:
            i, j, k = here*u-old*x, here*v-old*y, here*w-old*z
            factor = gcd(i, j, k)*(1 if k > 0 else -1)
            out.append((i//factor, j//factor, k//factor))
        if here >= 0:
            out.append((x, y, z))
        u, v, w, old = x, y, z, here
    return out


def pullback(m, table):
    """Keep all feasible initial points for each excursion-free word history.

    In grid units, the approximate resonator is [e f; g h] X0/D + (X,Y).
    Its weighted error norm in (x2,w*x3) is <= 500*k after k clocks.
    Indeed the exact free map is an isometry, 1/7 <= w <= 1, and the true
    trajectory stays inside 32D by the separately checked full invariant.
    For k <= 700, the approximate point is then inside 33D. Local error
    per coordinate costs <= 2*33+65+1+1+1 for coefficients and drive, plus
    2*32 for flooring the linear map against X0 and 1 for its translation.
    Twice that sum is 398 < 500. Therefore the flash margin below suffices.
    """
    paths = [(s, p, 0, 0, [(x, y, 1) for x, y in poly])
             for (s, p), poly in table.items()]
    a, b = m.rows
    e, f, g, h = D, 0, 0, D
    count = 0
    for n in range(4200, 4900):
        count += len(paths)
        r = 7*500*(n-4200)+2
        _, du, dv = m.at(n)
        nxt = []
        for s, p, X, Y, poly in paths:
            check(abs(s) <= 975 and p in CODES, 'word budget')
            origin = m.delay*p//15-Y
            bottom = min((g*x+h*y)//(D*z) for x, y, z in poly)
            top = max(-((-g*x-h*y)//(D*z)) for x, y, z in poly)
            for j in CODES:
                # For an excursion-free history the two rays end at +/-16/15.
                lo = origin+(j-1)*(D//15)-r
                hi = origin+(j+1)*(D//15)+r
                if lo > top or hi < bottom:
                    continue
                section = half(poly, g, h, D*lo)
                if section:
                    section = half(section, -g, -h, -D*hi)
                if not section:
                    continue
                u = du+(a[0]*X+a[1]*Y+(a[2]*s+a[3]*p+a[4]*j)*(D//15))//D
                v = dv+(b[0]*X+b[1]*Y+(b[2]*s+b[3]*p+b[4]*j)*(D//15))//D
                nxt.append((s-j, j, u, v, section))
        if not nxt:
            return n, count
        paths = nxt
        e, f, g, h = ((a[0]*e+a[1]*g)//D, (a[0]*f+a[1]*h)//D,
                      (b[0]*e+b[1]*g)//D, (b[0]*f+b[1]*h)//D)
    raise ArithmeticError('feasible histories remain')


def contained(table, base):
    check(table and table.keys() <= base.keys(), 'missing index')
    for key, poly in table.items():
        rect = base[key]
        normals(rect)
        xmin, xmax = min(x for x, y in rect), max(x for x, y in rect)
        ymin, ymax = min(y for x, y in rect), max(y for x, y in rect)
        check(set(rect) == {(x,y) for x in (xmin,xmax) for y in (ymin,ymax)}, 'rectangle')
        check(poly and all(xmin < x < xmax and ymin < y < ymax for x,y in poly),
              'failed strict inclusion')


def nominal(pair):
    m = sat.model(pair)
    base = sat._base(m)
    for tie in (-1, 1):
        t = sat.replay(m, 4174, tie)
        check(t['stop_clock'] is None, 'early stop')
        s, p, x, y, r = t['state']
        contained({(s,p): [(x-r,y-7*r), (x+r,y+7*r)]}, base)
    table = base
    checks = cells = 0
    for n in range(4174, 8174):
        check(m.at(n) == m.at(n+4000), 'wrong period')
        if n == 4200:
            window = table
        step = sat.step(m, n, table)
        checks += validate_step(m, n, table, *step)
        cells += step[2]
        table = step[0]
    contained(table, base)
    last, paths = pullback(m, window)
    check(last <= (4646 if pair else 4743), 'excursion window')
    print('nominal', 'pair' if pair else 'direct', cells, 'cells,', checks,
          'half-plane checks, excursion by', last, 'from 4200,', paths, 'histories visited')


def shifted(pair):
    from formal import offsets
    m = sat.model(pair, -40, 0, mhz=4)
    table = {(0, 0): [(0, 0)]}
    checks = cells = 0
    for n in range(320):
        check(m.at(n) == m.at(n+160), 'wrong period')
        if n == 160:
            base = offsets.inflate(table)
            contained(table, base)
            table = base
        step = sat.step(m, n, table, shift=D//30)
        checks += validate_step(m, n, table, *step, shift=D//30)
        check(step[1][3] <= 16*D//15, 'original flash limit')
        cells += step[2]
        table = step[0]
    contained(table, base)
    print('shifted', 'pair' if pair else 'direct', cells, 'cells,', checks,
          'half-plane checks, original flash limit verified')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=['both', 'nominal', 'shifted'], default='both')
    case = parser.parse_args().case
    for pair in (False, True):
        if case != 'shifted':
            nominal(pair)
        if case != 'nominal':
            shifted(pair)
