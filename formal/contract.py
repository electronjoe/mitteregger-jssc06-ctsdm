"""Stable mathematical inputs and canonical identifiers for proof records."""
from hashlib import sha256
import json
from pathlib import Path

from . import ctsdm_bound as ct


def fingerprint(item):
    encoded = json.dumps(item, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return sha256(encoded.encode()).hexdigest()


def model():
    """Independent pins from the reviewed snapshot, never fitted during a build."""
    source = Path(__file__).with_name('sampled.json')
    decimal = sha256(','.join(ct.E1).encode()).hexdigest()
    sampled = sha256(source.read_bytes()).hexdigest()
    ct.require(decimal == 'a7b2c014567706793930df975210a8cd42a8c965f00b0519945b60875a225ba4',
               'frozen CT coefficients changed')
    ct.require(sampled == '7eb382b45a45f669570d2bab9de994d175e8d9b8753ffd5edb347d5260ee4d2a',
               'frozen sampled map changed')
    return dict(version=1, clock_hz=640000000, time_unit='period', voltage_unit='DAC peak',
                level_numerators=list(range(-15, 16, 2)), denominator=15,
                decision_zero='x=0, previous words=0, sample before integration',
                generator=dict(zip(('p', 'q', 'r', 'w2', 'd'), ct.E1, strict=True)),
                sampled_sha256=sampled, scale=str(ct.S), taylor_order=ct.N)


def smooth(pair, policy, offset):
    return dict(model=model(), topology='tracking pair' if pair else 'direct',
                threshold_shift=str(offset), ties='either neighbor', input_start='0',
                main_half_clock_radius=str(policy.delta), sample_radius='0', late_radius='0',
                peak=str(policy.peak), slope_per_clock=str(policy.rate),
                time_cells=policy.cells, block=policy.block)
