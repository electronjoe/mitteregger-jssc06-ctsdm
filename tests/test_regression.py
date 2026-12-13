"""Negative controls for the comparison itself. No generated results needed."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import compare_results as regression


class RegressionTests(unittest.TestCase):
    def test_trial_disposition_and_settings_are_exact(self):
        row = dict(design='removed', edge=.5, level=-4., status='escape',
                   clocks=29., over=19., sndr_db=None)
        for key, value in [('design', 'direct'), ('edge', .5000000001),
                           ('status', 'observed'), ('clocks', 30.), ('over', 18.),
                           ('sndr_db', 0.)]:
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, key):
                regression.compare(row, {**row, key: value}, 'delay.csv row 1')

    def test_repeating_word_is_checked(self):
        row = dict(lag=520., prefix_before_repeating_suffix=11597., complete_repeats=64505.)
        for key in row:
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, key):
                regression.compare(row, {**row, key: row[key]+1}, 'periodicity.csv')

    def test_fft_roundoff_and_small_powers(self):
        row = dict(peak_dbc=-220., sndr_db=88., noise=3e-10, distortion=3e-20)
        regression.compare(row, dict(peak_dbc=-220.0006, sndr_db=88.000000001,
                                     noise=3.000001e-10, distortion=3.000001e-20), 'FFT')
        for key, value in [('peak_dbc', -220.01), ('sndr_db', 88.001),
                           ('noise', 0.), ('distortion', 0.)]:
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, key):
                regression.compare(row, {**row, key: value}, 'FFT')

    def test_unresolved_tone_cannot_become_a_carrier(self):
        row = dict(status='unresolved carrier', dbfs=-689.)
        regression.compare(row, dict(row, dbfs=-300.), 'amplitude.csv')
        with self.assertRaisesRegex(ValueError, 'dbfs'):
            regression.compare(row, dict(row, dbfs=-95.), 'amplitude.csv')

    def test_json_structure_types_and_finite_numbers(self):
        row = {'loop': {'r': .96145}, 'symbolic': [True]}
        regression.compare(row, dict(row, loop={'r': .9614500001}), 'E1')
        for text in ['{"r": 1, "r": 2}', '{"r":']:
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'E1.json'):
                regression.read_json(text, 'E1.json')
        with self.assertRaisesRegex(ValueError, 'ntf_num'):
            regression.compare({'ntf_num': [1.]}, {'ntf_num': [1.000001]}, 'E1')
        for change in [{'loop': {}}, {'symbolic': []}, {'symbolic': [1]},
                       {'loop': {'r': float('nan')}}, {'loop': {'r': 0.}}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                regression.compare(row, dict(row, **change), 'E1')

    def test_malformed_tables(self):
        with patch.dict(regression.TABLES, {'delay.csv': 1}):
            for text in ['x,x\n1,1', 'x,y\n1', 'x\n1,2', 'x\ninf', 'x\nnan',
                         'x\ninvalid', 'x\n', 'x\n1\n2']:
                with self.subTest(table=text), self.assertRaises(ValueError):
                    regression.table(text, 'delay.csv')

    @patch.object(regression, 'TABLES', {'delay.csv': 1})
    @patch.object(regression, 'JSON_FILES', ('exact_baseline.json',))
    def test_directory_cli_returns_nonzero_for_drift_or_missing_data(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()), redirect_stderr(StringIO()) as err:
            before, after = Path(tmp)/'reference', Path(tmp)/'rebuilt'
            args = ['--directory', str(before), '--results', str(after)]
            for folder in (before, after):
                folder.mkdir()
                (folder/'delay.csv').write_text('status,sndr_db\nobserved,88.0\n')
                (folder/'exact_baseline.json').write_text('{"loop": {"r": 0.96145}}')
            (after/'delay.csv').write_text('status,sndr_db\nobserved,88.0000001\n')
            self.assertEqual(regression.main(args), 0)
            (after/'exact_baseline.json').write_text('{"loop": {"r": 0.0}}')
            self.assertEqual(regression.main(args), 1)
            self.assertIn('exact_baseline.json.loop.r', err.getvalue())
            (after/'delay.csv').write_text('status,sndr_db\nobserved,87.0\n')
            self.assertEqual(regression.main(args), 1)
            self.assertIn('delay.csv row 1.sndr_db', err.getvalue())
            err.seek(0)
            err.truncate()
            (after/'delay.csv').unlink()
            self.assertEqual(regression.main(args), 1)
            self.assertIn('delay.csv', err.getvalue())


if __name__ == '__main__':
    unittest.main()
