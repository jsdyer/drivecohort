"""Check static model identities, source populations, refreshes and the directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
import csv
import json
import shutil
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from directory_pages import BASE, publish
from model_profiles import pooled, production, WINDOW


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.stage = Path(temp.name)
        shutil.copytree(ROOT / 'web/data', self.stage / 'data')
        self.dataset = self.stage / 'data/cohorts.json'
        self.quarters = json.loads(self.dataset.read_text())['quarters']

    def test_sitemap_and_linked_histories(self):
        publish(self.stage)
        files = self.stage / 'models'
        directory = (files / 'index.html').read_text()
        expected = [BASE, BASE + 'models/']
        # Manually reconciled production records for the common six-quarter comparison.
        reviewed = {
            'ST16000NM001G': (282, 18_641_911, '0.55%'),
            'MG08ACA16TEY': (388, 2_718_147, '5.21%'),
            'MG08ACA16TE': (116, 3_310_632, '1.28%'),
            'WUH721816ALE6L4': (317, 14_506_527, '0.80%'),
        }
        for model, (failures, days, rate) in reviewed.items():
            folder = files / model.lower()
            expected.append(BASE + 'models/' + model.lower() + '/')
            self.assertIn(f'href="./{model.lower()}/"', directory)
            html = (folder / 'index.html').read_text()
            self.assertIn(f'<link rel="canonical" href="{expected[-1]}">', html)
            self.assertIn(f'<h1>{model} failure rate</h1>', html)
            self.assertIn(f'{model} <small>(here)</small></th><td>{rate}</td><td>{failures:,}</td><td>{days:,}</td>', html)
            self.assertEqual(html.count('/assets/tool-metrics.js'), 1)
            self.assertIn('href="../../platter.svg"', html)
            self.assertIn('href="./quarters.csv"', html)
            self.assertNotIn('noindex', html)
            with (folder / 'quarters.csv').open(newline='') as f:
                rows = list(csv.DictReader(f))
            source = [(q, r) for q in self.quarters for r in q['rows'] if r['model'] == model]
            self.assertEqual([r['quarter'] for r in rows], [q['id'] for q, _ in source])
            for row, (quarter, actual) in zip(rows, source):
                self.assertEqual(row['model'], model)
                self.assertEqual(int(row['failures']), actual['failures'])
                self.assertEqual(int(row['drive_days']), actual['days'])
                self.assertEqual(float(row['annualized_failure_rate_percent']), actual['afr'])
                self.assertEqual(row['backblaze_table'], quarter['source'])
                self.assertIn(f'../../?model={model}&amp;quarter={quarter["id"]}#fleet', html)
            f, d, afr = pooled([r for _, r in source])
            self.assertIn(f'{f:,} ÷ {d:,} × 365 × 100 = <strong>{afr:.2f}%</strong>', html)
        locs = ElementTree.parse(self.stage/'sitemap.xml').findall('./*/{*}loc')
        self.assertCountEqual([loc.text for loc in locs], expected)
        spike = (files / 'mg08aca16tey/index.html').read_text()
        self.assertIn('215 of 388', spike)
        self.assertIn('five quarters together came to 2.80%', spike)
        self.assertIn('href="../mg08aca16tey/"', (files / 'mg08aca16te/index.html').read_text())

    def test_refresh_appends_separate_period_and_keeps_fixed_comparison(self):
        data = json.loads(self.dataset.read_text())
        data['quarters'] = [q for q in self.quarters if q['id'] in WINDOW]
        data['quarters'].append(dict(
            id='2026-Q3', start='2026-07-01', end='2026-09-30',
            source='https://www.backblaze.com/blog/test',
            rows=[dict(model='ST16000NM001G', maker='Seagate', tb=16, drives=1000,
                       days=90000, failures=0, afr=0)]))
        data['status'].update(end='2026-09-30', retrieved='2026-10-01')
        self.dataset.write_text(json.dumps(data))
        publish(self.stage)
        seagate = (self.stage / 'models/st16000nm001g/index.html').read_text()
        self.assertIn('18,731,911 drive-days', seagate)
        self.assertIn('<td>18,641,911</td>', seagate)
        self.assertIn('quarter=2026-Q3#fleet', seagate)
        self.assertIn('0.00%', seagate)
        te = (self.stage / 'models/mg08aca16te/index.html').read_text()
        self.assertIn('Q3 2026 · No published row', te)
        self.assertNotIn('quarter=2026-Q3', te)

    def test_rejects_missing_or_misidentified_record(self):
        row = next(r for r in self.quarters[0]['rows'] if r['model'] == 'MG08ACA16TEY')
        for key, value in [('model', 'MG08ACA16TE'), ('tb', 18), ('maker', 'WDC'), ('days', 0), ('afr', 9.0)]:
            old = row[key]
            row[key] = value
            with self.assertRaises(ValueError):
                production(self.quarters)
            row[key] = old
        self.quarters[0]['rows'].remove(row)
        with self.assertRaisesRegex(ValueError, 'historical drive coverage'):
            production(self.quarters)
