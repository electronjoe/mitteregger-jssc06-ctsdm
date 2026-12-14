"""Require single-fault decks to fail the baseline experiment."""
from pathlib import Path

import numpy as np

from verify_probe import METHODS, reference, spice

# Keep each change local. Each case still has to simulate successfully.
FAULTS = [
    ('copy polarity', 'Gyb 0 y b', 'Gyb y 0 b'),
    ('direct polarity', 'a 0 {-D0}', 'a 0 {D0}'),
    ('first integrator polarity', 'Gx x 0 a', 'Gx 0 x a'),
    ('resonator polarity', 'Gvy v 0 y', 'Gvy 0 v y'),
    ('missing load', 'load=1.01', 'load=1'),
    ('missing skew', 'skew=2p', 'skew=0p'),
    ('missing feedforward correction', 'DB={D0*W2}', 'DB=0'),
]


def main():
    deck = Path(__file__).with_name('Feedback-Probe.cir').read_text()
    target = reference(0.001)
    budget = 5e-8
    for name, old, new in [('baseline', 'skew=2p', 'skew=2p'), *FAULTS]:
        if deck.count(old) != 1:
            raise ValueError(f'Ambiguous substitution for {name}')
        error = abs(spice(deck.replace(old, new), 0.001, 0.1) - target)
        if not np.isfinite(error).all() or (error.max() > budget) != (old != new):
            raise ArithmeticError((name, error))
        i, j = np.unravel_index(error.argmax(), error.shape)
        print(f'{name:32s} max error {error[i, j]:.5g} at {METHODS[i]} sample {j+1}')


if __name__ == '__main__':
    main()
