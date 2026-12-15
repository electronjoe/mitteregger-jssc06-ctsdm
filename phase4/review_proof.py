"""Independent Phase IV checks. Run from the repository root, no writes."""
import json
from fractions import Fraction
from math import factorial
from pathlib import Path

from mpmath import iv
import numpy as np
from scipy.integrate import quad_vec
from scipy.optimize import linprog

from formal.ctsdm_bound import E1


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def sample(pair, ps):
    """Oscillator solution, half-step feedback and optional extra DAC3 state."""
    I = iv.mpf
    p, q, r, w2, d = map(I, E1)
    require(0 < w2 < 1 and p > 0 and q > 0, 'oscillator')

    def trig(t):
        """cos(wt), sin(wt)/w by alternating series with |wt| <= 1."""
        require(0 <= t <= 1, 'time')
        a, b, z = I(1), I(1), w2*t*t
        for m in range(34, 0, -2):
            a, b = 1-z*a/(m*(m-1)), 1-z*b/(m*(m+1))
        pad = I([0, 1])/factorial(36)
        return a+pad, (b+pad)*t

    half = I(1)/2
    ch, sh = trig(half)
    main, copy = r, I(0)
    if pair:
        copy = d/sh
        main += copy*ch
        q += d*w2
        d = I(0)

    def input_at(t):  # integral of column 1 of the free transition
        c, s = trig(t)
        h = (1-c)/w2
        return iv.matrix([t, p*h-q*(t-s), q*h+p*(t-s)/w2])

    def last_at(t):
        c, s = trig(t)
        return iv.matrix([0, c-1, s])

    c, s = trig(1)
    require(ch > 0 and p > q*w2*sh/ch, 'monotonicity')
    free = iv.matrix([[1, 0, 0], [p*s-q*(1-c), c, -w2*s],
                      [q*s+p*(1-c)/w2, s, c]])
    size = 5 if ps else 4
    A, B, C = iv.matrix(size), iv.matrix(size, 1), iv.matrix(1, size)
    A[:3, :3] = free
    C[0, 2], C[0, 3], B[3] = 1, -d, 1
    B[:3, 0] = -input_at(half)-last_at(half)*main
    A[:3, 3] = -input_at(1)+last_at(1)*(copy-main)-B[:3, 0]
    A += B*C
    x = w2*(1+d)/p
    dc = iv.matrix([x, main-copy-q*x, 1+d, 1]+([1] if ps else []))
    if ps:
        tau = ps/I('1562.5')
        require(pair and 1/tau > 150, 'settling model')
        alpha = I([0, I(2)**(-150)])  # exp(-1/tau)
        scale = copy*tau/(1+w2*tau*tau)
        J = iv.matrix([0, -w2*(s-tau*(c-alpha)), c-alpha+w2*tau*s])*scale
        A[:3, 3] = A[:3, 3]-J
        A[:3, 4] = J
        A[4, 3], A[4, 4] = 1-alpha, alpha
        flip = J[2]*(2-alpha)
        require(0 < flip < I('.004') if ps == 1 else flip > I('.004'), 'rail flip')
        # Numerical cross-check of both signs by direct impulse integration.
        w, t = np.sqrt(float(E1[3])), ps/1562.5
        z, err = quad_vec(lambda u: np.exp(-u+1j*w*(1-u*t)), 0, 1/t, epsrel=1e-13)
        check = float(copy.mid)*t*np.array([-w*z.imag, z.real])
        require(err < 1e-11 and max(abs(x-float(y.mid))
                                  for x, y in zip(check, J[1:], strict=True)) < 1e-13,
                'pole quadrature')
        print(f'{ps} ps forced flip |d3| {float(flip.mid):.10f}')

    def forcing(t):
        out = iv.matrix(size, 1)
        out[:3, 0] = input_at(t)
        return out

    balance = (A-iv.eye(size))*dc+forcing(1)
    require(all(0 in a for a in balance) and 1 in (C*dc)[0], 'dc balance')
    return A, B, C, dc, forcing, (p, q, w2, main)


def compare(pair, ps=0, *, cells=64):
    I = iv.mpf
    A, B, C, dc, forcing, params = sample(pair, ps)
    unit = iv.eye(A.rows)
    endpoints = [forcing(I(i)/cells)-dc for i in range(cells+1)]
    R = iv.matrix([[I([left[j].a, right[j].b]) for left, right in
                    zip(endpoints, endpoints[1:])] for j in range(A.rows)])
    # Nonnegative matrix majorant at lag 32. Row-specific tail after one block.
    powers = [unit]
    for _ in range(32):
        powers.append(powers[-1]*A)

    def one(a):
        return sum(abs(x).b for x in a).b

    H = powers[-1].apply(lambda x: abs(x).b)
    rho = max(one(H[i, :]) for i in range(A.rows))
    require(rho < I('1e-8'), 'block contraction')

    def bounds(row):
        W = iv.matrix([(row*a).tolist()[0] for a in powers[:-1]])
        T = W.apply(lambda x: abs(x).b)*H
        tail = one(T)/(1-rho)
        word = one(W*B)+tail*max(abs(x).b for x in B)
        state = one(W[:, :3])+tail
        slew = one(W*R)/cells+tail*max(abs(x).b for x in R)
        # One homogeneous term at n >= 24, not a sum of all of them.
        initial = max([tail.b]+[one(W[i, :]) for i in range(24, 32)])
        return word, state, slew, initial

    g, d, s, _ = bounds(C)
    if pair:
        total = I('.636')+(I(1)/15+I('.005'))*g+I('.0248')*s+I('.004')*d
        caps = {0: '1.057030', 1: '1.057135', 2: '1.057262', 10: '1.059140'}
        cap = I(caps[ps] if cells == 64 else '1.058351')
        require(total < cap < I(16)/15, 'conditional guarantee')
        if ps==10 and cells==64:
            import json
            from pathlib import Path
            primary=json.loads(Path('results/phase4/proof.json').read_text())['settling_10ps']
            require(abs(float(total.b)-float(primary['abs_flash_plus_shift_upper']))<1e-5,
                    'separate 10 ps calculation')
        if ps == 0:
            require(total+I('.002')*d > I(16)/15, '0.006 budget control')
        print(f'pair {ps} ps, {cells} cells, rho {float(rho):.3g}, '
              f'gains {float(g.b):.9f} {float(d.b):.9f} {float(s.b):.9f}, '
              f'clearance expression {float(total.b):.12f}')
    if ps or cells != 64:
        return
    init = 32+max(abs(a).b for a in dc)/2
    sample_bounds = []
    for row in [C, unit[0, :], unit[1, :], unit[2, :]]:
        g, _, s, h = bounds(row)
        sample_bounds.append((abs((row*dc)[0])/2+g/15+I('.0181')*s+init*h).b)
    flash, x1, x2, x3 = sample_bounds
    require(flash < I('.846992' if pair else '.846406')
            and max(x1, x2, x3) < I('1.415'), 're-entry')
    p, q, w2, main = params
    z1 = x1+I('.75')
    z3 = (x3+(I('1.5')*q+p*z1)/8+main/2)/(1-w2/8)
    z2 = x2+(p*z1+w2*z3)/2
    require(max(z1.b, z2.b, z3.b) < I('3.372019' if pair else '2.973869'), 'intersample')
    # x=(0,2,0), idle word and zero input yield a legal +1/15 then an excursion.
    next_v = (C*(A[:, 1]*2+B*(I(1)/15)))[0]
    require(next_v > I(16)/15, 'one clean sample')
    print('re-entry', 'pair' if pair else 'direct',
          ' '.join(f'{float(a.b):.9f}' for a in (*sample_bounds, z1, z2, z3, next_v)))


def maximize(c, A, b):
    """Floating point support function with primal and dual residual checks."""
    r = linprog(-c, A, b, bounds=(None, None), method='highs-ds',
                options={'primal_feasibility_tolerance': 1e-9, 'dual_feasibility_tolerance': 1e-9})
    require(r.success, 'LP failed')
    y = -r.ineqlin.marginals
    require(max(np.max(A@r.x-b), -np.min(y), np.max(np.abs(A.T@y-c)),
                abs(b@y+r.fun)) < 1e-7, 'LP residual')
    return -r.fun


def gains():
    """Phasor response, minimax fits, independently optimized holdouts."""
    w2, d = map(float, E1[3:])
    w = np.sqrt(w2)
    tuned = d*np.array([w2, w/np.tan(w/2), w/np.sin(w/2)])
    actual = tuned*[1.001, .9995, 1.00075]
    i = np.arange(1, 41)

    def step(delay=0, pole=0):
        t, tau = np.maximum(i-1-delay/1562.5, 0), pole/1562.5
        z, z3 = np.exp(1j*w*(i-.5)), np.exp(1j*w*t)
        if pole:
            z3 = (z3-np.exp(-t/tau))/(1+1j*w*tau)
        return np.column_stack(((z.real-1)/w2, -z.imag/w, z3.imag/w))

    ideal, late = step(), step(2, 1)
    pulse = np.diff(ideal, axis=0, prepend=np.zeros((1, 3)))
    radii = {}
    for n in range(3, 33):
        A = np.vstack((ideal[:n], -ideal[:n]))
        radii[n] = maximize(np.eye(3)[0], A, np.ones(2*n))/w2
        m, M = np.cos((n-1)*w/2), (1 if n%2 else np.cos(w/2))
        exact = (M+m)/(M-m) if n < 22 else 1
        require(abs(radii[n]-exact) < 1e-8, 'step conditioning')
    print('k radii for 3, 8, 21, 22, 32',
          ' '.join(f'{radii[n]:.9f}' for n in (3, 8, 21, 22, 32)))

    noise = np.tile([.9, -.9, .9, -.4, .7, 0, -.8, .6], 5)
    cases = {}
    for name, H in [('ideal', ideal), ('pulse', pulse)]:
        for eps in ([1e-5, 1e-4] if name == 'ideal' else [1e-5]):
            cases[name+'_center', eps] = (H, H, np.zeros(40))
            cases[name+'_noise', eps] = (H, H, noise)
    for name, H in [('ignored', ideal), ('delay_only', step(2)),
                    ('delay_and_pole', late), ('same_centroid', step(3))]:
        cases['late_'+name, 1e-5] = (H, late, noise)
    cases['corrupted_4', 1e-5] = (ideal, ideal, 100*(i == 4))

    results = {}
    for (name, eps), (H, true, err) in cases.items():
        # z = (candidate - planted)/epsilon, with the common D canceled.
        r = ((true-H)@actual)/eps
        for n in ((8, 32) if name == 'corrupted_4' else (3, 8, 32)):
            key = name, eps, n
            A = np.vstack((H[:n], -H[:n]))
            b = np.r_[r[:n]+err[:n], -r[:n]-err[:n]]
            minimax = -maximize(np.array([0., 0., 0., -1.]), np.c_[A, -np.ones(2*n)], b)
            require(abs(minimax-1) > 1e-6, 'ambiguous LP')
            if minimax > 1:
                results[key] = None
                continue

            def error(rows, offsets):
                return max(maximize(sign*h, A, 1+b)+sign*t
                           for h, t in zip(rows, offsets, strict=True) for sign in (-1, 1))

            fitted = error(eps*np.diag(1/actual), np.zeros(3))
            design = error(eps*np.diag(1/tuned), actual/tuned-1)
            forecast = [eps*error(H[k:k+8], -r[k:k+8]) for k in (n, 32)]
            results[key] = (fitted, design, *forecast)
    require(sum(v is None for v in results.values()) == 6 and
            results['ideal_center', 1e-4, 3][0] > .01 > results['ideal_center', 1e-4, 8][0]
            and results['pulse_center', 1e-5, 32][2] > 1e-5
            and results['late_same_centroid', 1e-5, 32][0] < 2e-6, 'controls')
    print('joint gain LPs', len(results), 'of which 6 infeasible')
    path = Path('results/phase4/proof-gains.json')
    if path.exists():
        errors = []
        for row in json.loads(path.read_text())['trials']:
            test = results.pop((row['fixture'], float(Fraction(row['epsilon'])), row['n']))
            require((test is None) == (row['status'] == 'empty'), 'LP feasibility')
            if test is not None:
                nxt = row['next_eight']
                ref = [row['recovery_max'], row['detuning_max'], nxt['error'],
                       (row['decisions_33_to_40'] or nxt)['error']]
                errors.extend(abs(x-float(t)) for x, bounds in zip(test, ref, strict=True)
                              for t in bounds)
        require(not results and max(errors) < 1e-9, 'gain archive mismatch')
        print(f'largest difference vs archive endpoints {max(errors):.3g}')
    else:
        print('gain archive comparison skipped (no file)')


if __name__ == '__main__':
    iv.dps = 50
    compare(False)
    compare(True, cells=32)
    for ps in (0, 1, 2, 10):
        compare(True, ps)
    gains()
