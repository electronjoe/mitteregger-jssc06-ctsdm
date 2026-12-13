"""Run the adaptive ODE companion against the sparse-fit Python reference."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ode


PROBES = """
octver = version();
u = [1 zeros(1, 63)];
loose = independent_ode('ideal', u, 0, 0, 0, 1e-8);
for mode = {'ideal', 'rz_refit', 'rz', 'half_area', 'none'}
    pulse.(mode{1}) = independent_ode(mode{1}, u, 0, 0, 0, 1e-11);
end
sine = independent_ode();
save('-mat', 'traces.mat', 'octver', 'loose', 'pulse', 'sine');
"""


def run_octave():
    exe = shutil.which("octave-cli")
    if not exe:
        sys.exit("GNU Octave is required. Install octave-cli and put it on PATH.")
    with TemporaryDirectory() as tmp:
        subprocess.run([exe, "--quiet", "--no-gui", "--no-init-file", "--no-site-file",
                        "--no-history", "--path", str(ROOT), "--eval", PROBES],
                       cwd=tmp, check=True)
        return loadmat(Path(tmp) / "traces.mat", simplify_cells=True)


def check(label, actual, expected, limit):
    if actual.shape != expected.shape:
        sys.exit(f"{label} shape {actual.shape} differs from {expected.shape}")
    error = np.max(np.abs(actual - expected))
    if not np.isfinite(error) or error > limit:
        sys.exit(f"{label} max absolute error {error:.4g} exceeds {limit:g}")
    print(f"{label} max absolute error {error:.4g}")


def trace(label, actual, reference):
    check(label + " codes", actual["codes"], reference.codes, 0)
    check(label + " state", actual["state"], reference.state, 1e-7)
    check(label + " v", actual["v"], reference.v, 1e-7)


def main():
    fit = json.loads((ROOT / "results/ode_baseline.json").read_text())["fit"]
    ideal = ode.Gains(**fit["ideal"])
    target = ode.return_impulse(fit["ntf_num"], fit["ntf_den"], 64)
    out = run_octave()
    print(f"GNU Octave {out['octver']}")
    pulse = out["pulse"]
    direct = pulse["ideal"]["v"]
    check("Solver refinement", out["loose"]["v"], direct, 1e-7)
    check("Mapped feedback", pulse["rz_refit"]["v"], direct, 1e-8)
    for mode in ("ideal", "rz_refit", "rz", "half_area", "none"):
        if mode in ("ideal", "rz_refit"):
            check(mode + " return vs polynomial", -pulse[mode]["v"], target, 1e-8)
        # Octave maps the gains analytically. Python fitted the pair separately.
        gains = ode.Gains(**fit["rz_refit"]) if mode == "rz_refit" else ideal
        kind = "rz" if mode == "rz_refit" else mode
        ref = ode.simulate(gains, 64, forced=np.r_[1., np.zeros(63)], kind=kind, steps=32)
        trace(mode + " pulse vs RK4", pulse[mode], ref)
    trace("256-clock sine vs RK4", out["sine"], ode.simulate(ideal, 256, amplitude=.5, steps=32))


if __name__ == "__main__":
    main()
