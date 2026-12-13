"""Positive quantizer gain interval for the frozen E1 decimal matrix.

Use rational arithmetic to certify the signs in a fourth-order Routh test.
This is a *linear* statement, separate from the nonlinear overload proofs.
"""
from pathlib import Path
import json
import sympy as sp


def coefficients():
    sample = json.loads(Path(__file__).with_name('sampled.json').read_text(),
                        parse_float=sp.Rational)
    a, b, c = (sp.Matrix(sample[key]) for key in 'ABC')
    k, s = sp.symbols('K s')
    # A already includes unity feedback. B[:,1] injects quantizer error.
    # Substitute error = (K - 1) times the pre-quantizer input.
    m = a + (k - 1)*b[:, 1]*c
    # z = (1+s)/(1-s) maps the open left half-plane into the disk.
    q = ((1+s)*sp.eye(4) - (1-s)*m).det(method='berkowitz')
    coeff = sp.Poly(q, s).all_coeffs()
    a4, a3, a2, a1, a0 = coeff
    minor = a3*a2*a1 - a4*a1**2 - a3**2*a0
    return [sp.Poly(v, k, domain=sp.QQ) for v in [*coeff, minor]]


def certificate():
    a4, a3, a2, a1, a0, minor = coefficients()
    # q(1) = 16 fixes the sign convention. Hurwitz implies that every
    # coefficient is positive. a0 and a4 therefore bound all possible K.
    assert sum(p.as_expr() for p in [a4, a3, a2, a1, a0]).expand() == 16
    assert [p.degree() for p in [a4, a3, a2, a1, a0]] == [1]*5
    assert a0.LC() > 0 and a0.TC() == 0 and a4.LC() < 0
    upper = -a4.TC()/a4.LC()
    assert abs(upper-sp.Rational(4, 3)) < sp.Rational('1e-12')
    # Positivity at both endpoints suffices for these three affine functions.
    for p in [a3, a2, a1]:
        assert p.eval(0) > 0 and p.eval(upper) > 0
    # With all a_i positive, the last nontrivial Hurwitz minor being
    # positive also implies a3*a2 > a4*a1. One sign change in descending
    # powers gives exactly one positive root by Descartes' rule.
    assert [sp.sign(v) for v in minor.all_coeffs()] == [1, 1, -1, -1]
    lo, hi = sp.S.Zero, sp.S.One
    for _ in range(48):
        mid = (lo + hi)/2
        if minor.eval(mid) > 0:
            hi = mid
        else:
            lo = mid
    assert 0 < lo < hi < upper and minor.eval(lo) < 0 < minor.eval(hi)
    return dict(model='formal/sampled.json, E1 constant linear gain K',
                lower_root_bracket=list(map(str, [lo, hi])), upper_exact=str(upper),
                lower_approx=float((lo+hi)/2), upper_approx=float(upper),
                endpoints_included=False,
                minor_descending=list(map(str, minor.all_coeffs())))


if __name__ == '__main__':
    print(json.dumps(certificate(), indent=2))
