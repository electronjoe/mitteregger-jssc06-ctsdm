"""Exact polynomial certificates for the two-DAC sample map. See equivalence.md."""


class Poly(dict):
    """Sparse integer polynomial. A sorted tuple of names denotes a monomial."""

    def __add__(self, other):
        out = Poly(self)
        for term, value in poly(other).items():
            out[term] = out.get(term, 0) + value
            if not out[term]:
                del out[term]
        return out

    __radd__ = __add__

    def __mul__(self, other):
        out = Poly()
        for a, x in self.items():
            for b, y in poly(other).items():
                out += Poly({tuple(sorted(a + b)): x * y})
        return out

    __rmul__ = __mul__

    def __neg__(self):
        return -1 * self

    def __sub__(self, other):
        return self + (-other)

    def __rsub__(self, other):
        return other + (-self)


def poly(value):
    if isinstance(value, Poly):
        return value
    if type(value) is int:
        return Poly({(): value}) if value else Poly()
    raise TypeError(value)


def symbols(names):
    return (Poly({(name,): 1}) for name in names.split())


def identity(name, lhs, rhs):
    remainder = poly(lhs) - rhs
    if remainder:
        raise ArithmeticError(f"{name} has nonzero coefficients {remainder}")


def clock(c, s, k, g, j, state, change, left=(0, 0), right=(0, 0)):
    """Two forced half rotations. Each DAC transition changes coordinates."""
    def half(z, u, forcing):
        return c*z + s*u + forcing[0], c*u - s*z + forcing[1]

    z, u = half(*state, left)
    z, u = half(z + k*change, u - g*change, right)
    return z, u + j*change


def step_errors(c, s, k, g, j, D):
    """Output error difference for a unit step in the forced code history."""
    state = (0, 0)
    for change in (1, 0, 0):
        state = clock(c, s, k, g, j, state, change)
        yield state[0] + D - k


def check():
    w, D, k, g, j, c, s = symbols("w D k g j c s")
    A, B, O, x, r, a, b, p, q = symbols("A B O x r a b p q")
    y, v, Y, V = symbols("y v Y V")

    # Subtract the two models in docs/circuit.md with a common first state.
    dy, dv = v - O*a, A*x + B*(r-a) - w*w*y
    dY = V - (O+w*g)*a + w*j*b
    dV = A*x + (B+k*w*w)*(r-a) - w*w*Y

    def coordinates(qa, qb):
        return Y-y + k*qa, V-v - w*g*qa + w*j*qb  # z and w*u

    identity("z derivative", dY-dy, coordinates(a, b)[1])
    identity("w*u derivative", dV-dv, w*w*(k*r - coordinates(a, b)[0]))
    z0, wu0 = coordinates(p, p)
    zm, wum = coordinates(q, p)
    ze, wue = coordinates(q, q)
    identity("output", Y-(y-D*p), z0 + (D-k)*p)
    identity("DAC2 z", zm-z0, k*(q-p))
    identity("DAC2 w*u", wum-wu0, -w*g*(q-p))
    identity("DAC3 z", ze-zm, 0)
    identity("DAC3 w*u", wue-wum, w*j*(q-p))

    # Free input moments on both halves and arbitrary incoming error.
    z, u, m, n, M, N = symbols("z u m n M N")
    C, S = c*c - s*s, 2*s*c
    Jz, Ju = k*c - g*s, j - k*s - g*c
    Z, U = clock(c, s, k, g, j, (z, u), q-p, (m, n), (M, N))
    identity("clock z", Z, C*z + S*u + c*m + s*n + M + Jz*(q-p))
    identity("clock u", U, C*u - S*z + c*n - s*m + N + Ju*(q-p))

    # Check explicit multiples of L in the free polynomial ring. L vanishes
    # on the unit circle. E, G, H vanish at the claimed gain settings.
    L = c*c + s*s - 1
    E, G, H = k-D, s*g-D*c, s*j-D
    identity("gain z", Jz, c*E - G)
    identity("gain u", s*Ju, H - s*s*E - c*G - D*L)
    energy = z*z + u*u
    z1, u1 = clock(c, s, k, g, j, (z, u), 0)
    identity("preload energy", z1*z1 + u1*u1 - energy, L*(L+2)*energy)
    unit = (k*(1-c), k*s)
    z1, u1 = clock(c, s, k, g, j, (0, 0), 0, unit, unit)
    identity("input step z", z1, k*(1-C))
    identity("input step u", u1, k*S)

    # Converse using only three observations, without assuming tail support.
    r1, r2, r3 = step_errors(c, s, k, g, j, D)
    identity("first", r1, Jz - E)
    identity("second", r2, C*Jz + S*Ju - E)
    identity("third", r3 - 2*C*r2 + r1, -4*s*s*E + L*(2*E - (L+2)*Jz))


if __name__ == "__main__":
    check()
    print("Two-DAC sample map and three-sample converse verified over integer polynomials.")
