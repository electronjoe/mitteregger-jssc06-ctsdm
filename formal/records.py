"""Bind the exact inputs and assumptions to each Phase III proof record."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path

from . import contract, ctsdm_bound as ct, independent, region

OUTPUT = Path('results')
NOTES = {
    'independent': 'direct and pair, peak 0.64, slope 0.026, starts at zero, nominal RC, '
                   'main ±2 ps only, shifts 0 or 0.004, either tie, all decisions',
    'region': 'direct and pair, nominal RC, main ±2 ps only, either tie, '
              'zero start, all decisions, peak, slew, jump and shift in each row',
    'held': 'direct and tracking pair, arbitrary real held inputs, either tie for safety and upper ties for witnesses, '
            'ideal timing and thresholds, nominal RC, all decisions or finite witness',
    'dc_ranges': 'six fixed plants, constant input, ideal timing and thresholds, '
                 'upper ties, all decisions. The floating grid is excluded from this digest',
    'joint': 'smooth input from zero, fixed common RC, either tie, all decisions. '
             'See event policies, allowances, partition and verdict in each row',
    'saturation': '3.68 MHz phased staircase, nominal timing, ideal thresholds and RC, '
                  'both ties for boundedness, upper reset tie for finite guard controls',
    'offsets': '4 and 16 MHz abrupt zero-phase sines, nominal RC, exact timing, '
               'either tie at 4 MHz, no ties in the 16 MHz witnesses'
}


def validate_coverage():
    def indexed(source):
        rows = list(csv.DictReader(StringIO(source)))
        result = {(r['design'], r['start'], r['phase_index']): r for r in rows}
        ct.require(len(result) == len(rows) == 640, 'missing or duplicate start')
        return result
    intended = indexed(region.coverage())
    observed = indexed((OUTPUT/'retune_phases.csv').read_text())
    ct.require(intended.keys() == observed.keys(), 'different experimental grid')
    selected = [k for k, r in intended.items() if r['region_0.03_LSB'] in ('smooth', 'staircase')]
    ct.require(len(selected) == 132 and all(observed[k]['over'] == observed[k]['escaped'] == '0'
                                           for k in selected), 'inspect empirical split')


def index():
    model = contract.model()
    entries = {}
    for name, note in NOTES.items():
        data = json.loads((OUTPUT/(name+'.json')).read_text())
        if name == 'dc_ranges':
            data = data['proof']
        if name == 'joint':
            ct.require(len(data['rows']) == 69 and
                       sum(r['status'] == 'certified' for r in data['rows']) == 51 and
                       all(r['status'] in ('certified', 'inconclusive') for r in data['rows']),
                       'joint verdict count')
        if name == 'independent':
            ct.require(data == independent.report(), 'independent certificate differs')
        entries[name] = dict(assumptions=note, file=name+'.json',
                             contract_and_record_sha256=contract.fingerprint([model, note, data]))
    ct.require((OUTPUT/'region_coverage.csv').read_text() == region.coverage(), 'coverage')
    return dict(contract=model, entries=entries)


def run(check):
    text = json.dumps(index(), indent=2, ensure_ascii=False)+'\n'
    path = OUTPUT/'certificates.json'
    if check:
        ct.require(path.read_text() == text, 'certificate index differs')
    else:
        path.write_text(text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    run(parser.parse_args().check)
