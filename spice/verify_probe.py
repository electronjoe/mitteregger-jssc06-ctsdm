"""Compare ngspice transient runs with a separate switched linear solution."""
import argparse
import csv
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from scipy.linalg import expm

# Exact input strings of the public E1 reference, converted to binary64 here.
P = 0.6131436144012371
Q = 1.6875583496182172
R = 2.3212912842376277
W2 = 0.023131885315053186
D = 0.9614542784091373
T_PS = 1562.5
METHODS = ('area', 'tuned', 'late', 'load')


def output(extra, early, copy, shift=0., cap=1., direct=False, edge_ps=0.):
    """Use x1, x2, x3 coordinates. The deck uses x1, x2 + (Q+extra)*x1, x3."""
    M = np.array([[0., 0., 0.], [P, 0., -W2], [(Q+extra)/cap, 1/cap, 0.]])
    B = np.array([[-1., 0.], [0., 0.], [-(R+early)/cap, copy/cap]])
    h = edge_ps/(2*T_PS)
    starts = np.array([.5, 1.+shift/T_PS])
    # Build exact edge endpoints in normalized time. Each pulse lasts a clock.
    events = [0., 1., 2., 3.]
    for s in starts:
        events.extend([s-h, s+h, s+1-h, s+1+h])
    times = sorted(set(t for t in events if 0. <= t <= 3.))

    def drive(t):
        if not h:
            return ((t >= starts) & (t < starts+1)).astype(float)
        return np.array([np.interp(t, [s-h, s+h, s+1-h, s+1+h], [0.,1.,1.,0.]) for s in starts])

    x = np.zeros(3)
    out = []
    for a, b in zip(times, times[1:]):
        # Transform [a,b] to a unit interval, treating both controls as affine.
        op = np.zeros((6, 6))
        op[:3, :3] = (b-a)*M
        op[:3, 3:5] = (b-a)*B
        if h:
            op[3:5, 5] = drive(b)-drive(a)
        x = (expm(op) @ np.r_[x, drive(a), 1.])[:3]
        if b in (1., 2., 3.):
            out.append(x[2] - (D*drive(b)[0] if direct else 0.))
    return np.array(out)


def reference(edge_ps):
    w = math.sqrt(W2)
    # Equivalent gain parameterization separates ordinary and matched currents.
    copy = D*w/math.sin(w/2)
    ordinary_delta = -D*w*math.tan(w/4)
    g = (D*W2, copy+ordinary_delta, copy)
    target = output(0., 0., 0., direct=True, edge_ps=edge_ps)
    return np.array([output(0., 2*D, 2*D, edge_ps=edge_ps),
                     output(*g, edge_ps=edge_ps),
                     output(*g, shift=2., edge_ps=edge_ps),
                     output(*g, cap=1.01, edge_ps=edge_ps)]) - target


def spice(deck, edge_ps, step_ps):
    transient = '.tran 0.1p {3.1*T} 0 0.1p uic'
    if deck.count(' tr=1f ') != 1 or deck.count(transient) != 1:
        raise ValueError('Expected a single pulse width parameter and transient analysis')
    text = deck.replace(' tr=1f ', f' tr={edge_ps:g}p ')
    text = text.replace(transient, transient.replace('0.1p', f'{step_ps:g}p'))
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, 'test.cir')
        path.write_text(text)
        result = subprocess.run(['ngspice', '-n', '-b', path.name], cwd=folder,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    pairs = re.findall(r'^(area_\d|tuned_\d|late_\d|load_\d)\s*=\s*(\S+)', result.stdout, re.M)
    if result.returncode or len(pairs) != 12 or len(dict(pairs)) != 12 or re.search(r'^error', result.stdout, re.I|re.M):
        raise RuntimeError(result.stdout[:1800])
    m = dict(pairs)
    return np.array([[float(m[f'{name}_{n}']) for n in (1,2,3)] for name in METHODS])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, help='optional new CSV path')
    args = parser.parse_args()
    deck = Path(__file__).with_name('Feedback-Probe.cir').read_text()
    ideal = reference(0.)
    np.testing.assert_allclose(ideal[1], 0., rtol=0, atol=2e-13)
    rows = []
    print('Edge width and maximum timestep in ps. Signed error on sample 2.')
    print(' edge_ps   max_ps          area          tuned           late           load')
    for edge in (.001, .0001, .00001, 20.):
        expect = reference(edge)
        # Independent closed form for the tuned cell with identical centered ramps.
        w = math.sqrt(W2)
        d = edge/T_PS
        u = w*d/4
        z = (D*w/math.sin(w/2))*d/8 * (math.sin(u)/u)**2
        np.testing.assert_allclose(expect[1], [z, -z, 0.], rtol=0, atol=2e-13)
        if not np.isfinite([expect, ideal]).all():
            raise ArithmeticError('Nonfinite reference')
        for step in (.2, .1, .05):
            got = spice(deck, edge, step)
            # Diagnostic simulation tolerances. Includes .meas print rounding.
            tol = 5e-8 if edge < 1 else 5e-7
            if not np.isfinite(got).all() or np.max(abs(got-expect)) > tol:
                raise ArithmeticError((edge, step, got-expect))
            print(f'{edge:8g} {step:8g}', *(f'{x:14.7g}' for x in got[:,1]))
            for i, label in enumerate(METHODS):
                for j in range(3):
                    rows.append((edge, step, label, j+1, got[i,j], expect[i,j],
                                 ideal[i,j], abs(got[i,j]-expect[i,j])))
    if args.csv:
        with args.csv.open('x', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['edge_ps','max_step_ps','case','sample','ngspice','matrix_finite_edge',
                        'matrix_ideal_edge','absolute_solver_difference'])
            w.writerows(rows)
    print(len(rows), 'comparisons passed. Maximum absolute difference', max(r[-1] for r in rows))


if __name__ == '__main__':
    main()
