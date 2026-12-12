"""Cross-model tests performed after the independent baselines were recorded."""
import json
import numpy as np
import sympy as sp

import exact
import ode
from engine import candidate, run, FS, BW
from study import OUT, dump, save, second, metrics


def gains(h):
    return ode.Gains(h.p, h.q, h.r, h.d, h.w)


def support_proof():
    """Check that no residual sine/cosine tail survives the delayed branch."""
    # After the second edge the change is
    # (dr+J)*cos(wt)+dq/w*sin(wt)-J*cos(w(t-h)).
    c, s, w, d, dr, dq, j = sp.symbols('c s w d dr dq j', nonzero=True)
    # c,s stand for cos(wh), sin(wh). The area before the second edge
    # is (dr+J)*s/w + dq*(1-c)/w^2. Conditions are linear.
    constraints = [dr+j-j*c, dq/w-j*s, (dr+j)*s/w+dq*(1-c)/w**2-d]
    mat, rhs = sp.linear_eq_to_matrix(constraints, [dr, dq, j])
    solution = sp.Matrix([d*w*(c-1)/s, d*w*w, d*w/s])
    assert (mat*solution-rhs).applyfunc(sp.cancel) == sp.zeros(3, 1)
    assert sp.cancel(mat.det()-s/w**2) == 0
    return {'tail_basis':['cos(wt)', 'sin(wt)'], 'determinant':str(sp.factor(mat.det())),
            'solution':[str(z) for z in solution]}


def mismatch(v, y, other_v, other_y):
    diffs = np.flatnonzero(y != other_y)
    if not len(diffs):
        return len(y), None
    n = int(diffs[0])
    return n+1, dict(n=n, v1=float(v[n]), v2=float(other_v[n]),
                     code1=float(y[n]), code2=float(other_y[n]),
                     threshold_distance=float(np.min(abs(v[n]-exact.THRESHOLDS))))


def compare():
    # Preserve as-chosen disagreement and aligned solver error separately.
    h = candidate()
    b = second()
    g = gains(h)
    reference = exact.design()
    cases = {'pulse':dict(forced=np.r_[1., np.zeros(255)]),
             'forced':dict(forced=(2*np.random.default_rng(2006).integers(0,16,256)-15)/15),
             'zero':{}, 'dc':dict(dc=.1), 'sine':dict(amp=.5),
             'near':dict(amp=.89), 'start':dict(initial=(.051,-.01,.08), previous=-.2, amp=.5)}
    rows, splits = [], {}
    for case, args in cases.items():
        truth = exact.simulate(reference, omega=2*np.pi/160, **args)
        ode_args = dict(args)
        ode_args['amplitude'] = ode_args.pop('amp', 0.)
        for tag, plant, steps in [('independent',gains(b),32), ('common',g,8),
                                  ('common',g,16), ('common',g,32), ('common',g,64)]:
            x = ode.simulate(plant, 256, steps=steps, **ode_args)
            end, split = mismatch(truth[:,3], truth[:,4], x.v, x.codes)
            if split:
                splits[f'{case}_{tag}_{steps}'] = split
            rows.append(dict(case=case, mode=tag, steps=steps, common_decisions=end-int(bool(split)),
                             max_state=np.max(abs(x.state[:end]-truth[:end,:3])),
                             max_v=np.max(abs(x.v[:end]-truth[:end,3]))))
    dump('alignment', rows)
    save('splits', splits)

    rows = []
    for i, trial in [('common', g), ('independent', gains(b))]:
        n = 32768+4096
        x = ode.simulate(trial, n, amplitude=.5, steps=8)
        y = run(h, n, .5, record=True)
        end, split = mismatch(y.trace[:,3], y.codes, x.v, x.codes)
        for name, codes in [('fast',y.codes),('rk4',x.codes)]:
            z = codes[4096:]
            p = np.bincount(np.rint(7.5*(z+1)).astype(int), minlength=16)/len(z)
            rows.append(dict(parameters=i, solver=name, common_decisions=end-int(bool(split)),
                             **metrics(z), **{f'p{k}':v for k,v in enumerate(p)}))
        splits[i+'_long'] = split
    save('splits', splits)
    dump('distributions', rows)

    # Direct path, area-normalized and coupled realization under forced codes.
    impulse = np.zeros(256)
    impulse[0] = 1
    def trace(plant, words):
        return run(plant, len(words), amp=0., forced=words, record=True).trace[:,3]
    probes = [impulse, np.ones(256), (-1.)**np.arange(256), cases['forced']['forced']]
    table = []
    controls = [('area',h.physical(False)), ('coupled',h.physical()),
                ('half',h.physical(False,.5)), ('wrong_sign',h.physical(False,-1.))]
    for name, plant in controls:
        for probe, words in zip(['pulse','step','alternating','forced'], probes):
            # The states in open loop can be far outside operating range.
            diff = trace(h, words)-trace(plant, words)
            table.append(dict(model=name, probe=probe, peak=max(abs(diff)),
                              sample1=diff[1], sample2=diff[2], tail=max(abs(diff[2:]))))
    dump('returns', table)
    z = -trace(h, impulse)
    dump('pulse', [dict(k=k, desired=z[k], **{name:-trace(plant, impulse)[k]-z[k]
                                          for name,plant in controls}) for k in range(64)])
    save('support', support_proof())


if __name__ == '__main__':
    compare()
