"""Check the sampled E1 invariant and a nearby overload witness. See invariant.md."""
from fractions import Fraction as Q
import json
from math import ceil, floor
from pathlib import Path


BASELINE = Path(__file__).with_name("sampled.json")
HELD_PEAK = Q("0.254480")
U = HELD_PEAK  # historical public name
LIMIT = Q(16, 15)
HALF_STEP = Q(1, 15)
WORDS = tuple(range(-15, 16, 2))  # multiply by 1/15 for physical levels
DEPTH = 24
PAD = Q("1e-8")
DISTURBANCE = Q("1e-10")

# Read the code history backwards. At each position, split words below
# and above the indicated word. Only equality needs further subdivision.
# The final position assigns equality to the lower group.
PIVOTS = (1, -11, -11, -3, 9, 9, 7, -7, -11, -1, 11, 9)

# Dual multipliers in units of 1e-8. One vector per group, lower then
# upper. These are untrusted witnesses, with no solver needed to check them.
DUALS = (
    ((28287560,), (-38627003,)),
    ((-23049435, 65375825), (17948170, -12819434)),
    ((106422444, 368934930, 218278477), (-44802171, 14374473, -12025789)),
    ((106422444, 368934930, 323396759, 246459784),
     (-47091148, 9007749, -411206, -3879415)),
    ((106422444, 368934930, 240570994, 52266922, 46780913),
     (-31700501, 45092582, 39626770, 38977259, -3506296)),
    ((106422444, 368934930, 313764056, 223874999, -41449046, 42686180),
     (106422444, 368934930, 243369578, 58828467, 44602818, -14383358)),
    ((106422444, 368934930, 325346480, 251031090, 8389554, 10168078, 15292463),
     (106422444, 368934930, 274836993, 132606807, -208950289, -211294622, -191716366)),
    ((106422444, 368934930, 329369207, 260462756, 25699153, 4465297, -22945303, 48644363),
     (106422444, 368934930, 324442157, 248910820, 4498299, 10595034, 21883699, -9153412)),
    ((106422444, 368934930, 325782887, 252054289, 78627206, 44958038, 12529591, 54144463,
      21679833),
     (-47091148, 9007749, -660955, -4464975, 2262391, -870051, -743615, 208239, -166831)),
    ((106422444, 368934930, 294334766, 178321185, 144168146, 81203703, 52049358,
      51652548, 29581978, 17142328),
     (-47091148, 9007749, -228349, -3450689, 3334834, 210414, 57672, 493727, 185133, -24190)),
    ((-47091148, 9007749, 587970, -1536752, 3672286, 900386, 420844, 817853,
      378877, 99009, 57198),
     (106422444, 368934930, 305021079, 203376260, 121896831, 68887147, 38620237,
      52499320, 26896769, 11317233, -17102590)),
    ((-47091148, 9007749, -161406, -3293735, 3500788, 377609, 181666,
      537904, 228075, 24450, 28098, 15980),
     (106422444, 368934930, 320681367, 240093290, -11684198, -29908656, -49833191,
      40894550, 3212813, -25350940, -16819404, -17601504)),
)

# Chronological inputs in units of 1e-10. One value is held for one clock.
WITNESS = (
    -1512949169, 2544847684, 2544847684, -2397473694, -2544847684, 2544847684,
    2544847684, 2544847684, -2362505720, -2544847684, 424555320, 2544847684,
    2544847684, 2544771517, -2544847684, -2544847684, -2537214850, 2544847684,
    2544850000,
)


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def model():
    """Read exact decimal A, B=[b,d], C for x=(x1,x2,x3,previous)."""
    linear = json.loads(BASELINE.read_text(encoding="utf-8"), parse_float=Q, parse_int=Q)
    A, B, (C,) = linear["A"], linear["B"], linear["C"]
    b, d = zip(*B, strict=True)
    require(len(A) == len(b) == 4 and all(len(row) == 4 for row in A), "shape")
    require(C == [0, 0, 1, -Q("0.9614542784091373")] and A[-1] == C
            and [b[-1], d[-1]] == [0, 1], "word memory")
    return A, b, d, C


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def one(row):
    return sum(map(abs, row))


def right(row, A):
    return [dot(row, col) for col in zip(*A, strict=True)]


def support(row, system, amplitude):
    """Return supports of Z and the discarded A^DEPTH block along row."""
    A, b, d, _ = system
    total = Q(0)
    for k in range(DEPTH + 1):
        radius = amplitude*abs(dot(row, b)) + HALF_STEP*abs(dot(row, d)) + PAD*one(row)
        if k == DEPTH:
            return total, radius
        total += radius
        row = right(row, A)


def envelope(system, amplitude):
    """Check the terminal block fits inside the reserved box in all directions."""
    bounds, tails = [], []
    for i in range(4):
        row = [int(i == j) for j in range(4)]
        radius, tail = support(row, system, amplitude)
        require(tail + DISTURBANCE <= PAD, "zonotope does not close")
        bounds.append(radius)
        tails.append(tail)
    return tuple(bounds), max(tails)


def bound(system, amplitude, codes, weights, startup=False):
    """Upper-bound Cx after a suffix of allowed code groups, newest first."""
    A, b, d, C = system
    row, value = C, Q(0)
    for group, weight in zip(codes, weights, strict=True):
        mu = Q(weight, 10**8)
        value += (max(mu*j/15 for j in group) + amplitude*abs(dot(row, b))
                  + HALF_STEP*abs(dot(row, d)-mu) + DISTURBANCE*one(row))
        row = [a-mu*c for a, c in zip(right(row, A), C, strict=True)]
    return value if startup else value + support(row, system, amplitude)[0]


def check(amplitude=HELD_PEAK, duals=DUALS):
    """Prove the state and flash bounds from idle, including all short histories."""
    require(isinstance(amplitude, Q) and amplitude >= 0, "rational amplitude required")
    system = model()
    states, tail = envelope(system, amplitude)
    prefix = []
    bounds = []
    require(len(duals) == len(PIVOTS) > 0, "incomplete suffix tree")
    for j, (pivot, pair) in enumerate(zip(PIVOTS, duals, strict=True)):
        require(pivot in WORDS, "invalid split")
        last = j == len(PIVOTS)-1
        groups = (tuple(k for k in WORDS if k < pivot or (last and k == pivot)),
                  tuple(k for k in WORDS if k > pivot))
        for group, weights in zip(groups, pair, strict=True):
            bounds.append(bound(system, amplitude, prefix + [group], weights))
        # A history may end at idle before the next split, with no earlier word.
        bounds.append(bound(system, amplitude, prefix, pair[0][:-1], startup=True))
        prefix.append((pivot,))
    require(max(bounds) < LIMIT, "flash inequality unproved")
    return states, tail, max(bounds)


def witness(inputs=WITNESS):
    """Replay the exact nonlinear recurrence from idle, upper code at ties."""
    A, b, d, C = model()
    x = [Q(0)] * 4
    words = []
    for k in inputs:
        u = Q(k, 10**10)
        require(abs(u) <= Q("0.254485"), "input too large")
        v = dot(C, x)
        require(abs(v) <= LIMIT, "earlier overload")
        word = min(WORDS, key=lambda j: (abs(Q(j, 15)-v), -j))
        words.append(word)
        e = Q(word, 15)-v
        x = [dot(a, x)+bi*u+di*e for a, bi, di in zip(A, b, d, strict=True)]
    v = dot(C, x)
    require(v > LIMIT, "witness failed to overload")
    return tuple(words), v


def transfer():
    """Enclose the direct CT model with two half holds and verify both claims."""
    if __package__:
        from . import ctsdm_bound as ct
    else:
        import ctsdm_bound as ct

    A, b, d, C = model()
    states, _ = envelope((A, b, d, C), HELD_PEAK)
    M, h, k, sense, _ = ct.model(False)
    require(all((x-y).mag() == 0 for x, y in zip(sense, C, strict=True)), "CT sense")
    require(all((x-y).mag() == 0 for x, y in zip(h, k, strict=True)), "CT feedback")
    flow = ct.propagator(M)
    F = flow(ct.I("0.5"))
    L = flow(ct.I("0.5"), integrated=True)
    signal = [row[0] for row in L]
    code = ct.mv(L, h)

    # The fourth row is exact by the word-memory check. Bound discrepancies
    # in the first three row actions over the entire invariant envelope.
    residual = Q(0)
    for i, row in enumerate(ct.mm(F, F)):
        open_row = row + [ct.dot(F[i], code)]
        delta = [(r + code[i]*c - a).mag()
                 for r, c, a in zip(open_row, C, A[i], strict=True)]
        db = (ct.dot(F[i], signal) + signal[i] - b[i]).mag()
        dd = (code[i] - d[i]).mag()
        residual = max(residual, dot(delta, states) + db*HELD_PEAK + dd*HALF_STEP)
    require(residual <= DISTURBANCE, "CT map outside invariant allowance")

    # Independently propagate the CT witness. Check the entire interval
    # lies in each expected code cell before using that decision.
    words, _ = witness()
    x, previous = [ct.I(0)]*3, Q(0)
    for j, raw in zip(words, WITNESS, strict=True):
        v = ct.dot(sense, x + [previous])
        require((j-1)*ct.S <= 15*v.lo and 15*v.hi < (j+1)*ct.S, "CT code cell")
        u, y = Q(raw, 10**10), Q(j, 15)
        for held in (previous, y):
            x = [ct.dot(row, x) + s*u + g*held
                 for row, s, g in zip(F, signal, code, strict=True)]
        previous = y
    peak = Q(ct.dot(sense, x + [previous]).lo, ct.S)
    require(peak > LIMIT, "CT witness inconclusive")
    return residual, peak


def decimal(x, rounding, digits=10):
    """Directed decimal output for nonnegative rationals."""
    scale = 10**digits
    k = rounding(x*scale)
    return f"{k//scale}.{k%scale:0{digits}d}"


if __name__ == "__main__":
    states, tail, flash = check()
    words, peak = witness()
    print(f"Sampled E1, all clocks, |u| <= {decimal(HELD_PEAK, ceil)}")
    print(f"  terminal block radius <= {decimal(tail, ceil)}")
    for i, radius in enumerate(states[:3], 1):
        print(f"  |x{i}| <= {decimal(radius, ceil)}")
    print(f"  |v| <= {decimal(flash, ceil)} < 16/15")
    print(f"Overload witness, |u| <= 0.254485, v[{len(words)}] >= {decimal(peak, floor)} > 16/15")
    print("  earlier words times 15", *words)
    residual, ct_peak = transfer()
    print("Direct CT with exact half-clock edge and held inputs")
    print(f"  map discrepancy per coordinate <= {decimal(residual, ceil, 18)}")
    print(f"  same invariant bound, witness v[{len(words)}] >= {decimal(ct_peak, floor)}")
