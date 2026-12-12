"""Fast simulation in units of T. Matrices built directly from the CT generator."""
import ctypes as ct
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from scipy.linalg import expm

FS = 640e6
BW = FS/32
RATE = FS/16
ROOT = Path(__file__).resolve().parent
POINTER = ct.POINTER(ct.c_double)


@dataclass(frozen=True)
class Plant:
    p: float  # x2' = p*x1 - w^2*x3
    q: float  # x3' = q*x1+x2 - r*a - j*(a-b)
    r: float  # x1' = u - a
    d: float  # v = x3 - d*previous
    w: float
    j: float = 0.

    @property
    def A(self):
        return np.array([[0., 0., 0.], [self.p, 0., -self.w**2], [self.q, 1., 0.]])

    def physical(self, retune=True, scale=1.):
        """Main DAC edge T/2 and second edge T. Match step for n >= 1."""
        w, d = self.w, self.d
        if not retune:
            return replace(self, d=0., j=2*d*scale)
        return replace(self, q=self.q+d*w*w, r=self.r-d*w*np.tan(w/4),
                       d=0., j=scale*d*w/np.sin(w/2))


def candidate(gain=4., notch=20*np.sqrt(.6), delay=.5):
    from exact import design
    h = design(f0=notch, gain=gain, delay=delay)
    return Plant(h.c, h.b, h.a, h.r, np.sqrt(h.w2))


def maps(g, delay, angular):
    """Use two distinct constant sources for a and b plus a rotating input pair."""
    if not 0 <= delay <= 1:
        raise ValueError('edge must be inside a clock')
    m = np.zeros((8, 8))
    m[:3, :3] = g.A
    m[:3, 3] = [-1, 0, -g.r-g.j]  # main NRZ
    m[:3, 4] = [0, 0, g.j]         # delayed NRZ
    m[0, 5] = m[0, 7] = 1.
    m[5, 6], m[6, 5] = angular, -angular
    left, right = expm(m*delay), expm(m*(1-delay))
    out = (right @ left)[:3]
    out[:, 3] += out[:, 4]-right[:3, 3]
    out[:, 4] = right[:3, 3]
    return out


def response(g, delay, f, fs=FS):
    """Linear NTF and continuous sine STF for unity quantizer gain.

    Keep the actual input angular frequency even for an alias.
    """
    a = 2*np.pi*f/fs
    m = maps(g, delay, a)
    z = np.exp(1j*a)
    # Solve feedback and states together. The open resolvent is singular
    # at DC and the two resonant zeros even when the closed loop is regular.
    system = np.zeros((4,4), dtype=complex)
    system[:3,:3] = z*np.eye(3)-m[:,:3]
    system[:3,3] = -m[:,4]-m[:,3]/z
    system[3,2:] = [-1, 1+g.d/z]
    rhs = np.zeros((4,2), dtype=complex)
    rhs[3,0] = 1
    rhs[:3,1] = m[:,5]+1j*m[:,6]
    return tuple(np.linalg.solve(system,rhs)[3])


@dataclass
class Run:
    codes: np.ndarray
    peak: np.ndarray
    escaped: bool
    over: int
    resets: int
    final: np.ndarray
    trace: np.ndarray | None


def run(g, n, amp=.5, freq=4e6, *, phase=0., dc=0., delay=.5,
        edge=None, sample=None, forced=None, initial=(0., 0., 0.),
        previous=0., rescue=0., hold=False, record=False):
    """amp may be an envelope held per clock. Jitter arrays are in periods."""
    def vector(x):
        if x is None:
            return None
        a = np.require(np.broadcast_to(x, (n,)), float, ['C', 'A'])
        if not np.isfinite(a).all():
            raise ValueError('non-finite input')
        return a

    if n < 1 or len(initial) != 3:
        raise ValueError('positive length and three initial states required')
    amp, edge, sample, forced = map(vector, (amp, edge, sample, forced))
    if amp is None:
        raise ValueError('input amplitude required')
    if edge is not None or sample is not None:
        if (g.j or delay != .5 or g.w <= 0 or
                any(np.max(np.abs(x)) > .005 for x in (edge, sample) if x is not None)):
            raise ValueError('jitter study uses direct path, nominal half delay, |error| <= .005 T')
    angular = 2*np.pi*freq/FS
    m = maps(g, delay, angular)
    if hold:
        if sample is not None or edge is not None:
            raise ValueError('C2 hold and jitter experiments are separate')
        m = np.vstack((m, maps(replace(g, p=0., w=0.), delay, angular)))
    m = np.ascontiguousarray(m)
    spec = np.array([g.d, angular, phase, dc, g.w, g.p, g.q, g.r, delay, rescue,
                     *initial, previous, hold], dtype=float)
    y, summary = np.empty(n), np.zeros(9)
    trace = np.empty((n, 4)) if record else None
    fn = ct.CDLL(str(ROOT/'.build/kernel.so')).simulate
    fn.argtypes, fn.restype = [ct.c_long]+[POINTER]*9, None
    fn(n, *(x.ctypes.data_as(POINTER) if x is not None else None
            for x in (m, spec, amp, edge, sample, forced, y, summary, trace)))
    stop = int(summary[3])
    escaped = bool((forced is None and np.max(summary[:3]) > 32) or not np.all(np.isfinite(summary)))
    return Run(y[:stop], summary[:3], escaped, int(summary[4]), int(summary[5]),
               summary[6:], trace[:stop] if record else None)
