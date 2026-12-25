from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from refresh import parse_report


def source(rate_label='AFR', age_label='Avg. Age (in Months)', days='32,898,129', afr='1.30'):
    # Small synthetic one-row table using the observed Q3 headings and totals.
    rows = [
        ['MFG', 'Model', 'Size (TB)', 'Drive Count', age_label, 'Drive Days', 'Failures', rate_label],
        ['Example', 'Demo', '16', '369,682', '32.5', '32,898,129', '1,170', afr],
        ['', '', 'Totals', '369,682', '', days, '1,170', '1.30'],
    ]
    return ('<h2>Q3 2026 hard drive failure rates</h2><table id="quarter">' +
            ''.join('<tr>'+''.join('<td>'+value+'</td>' for value in row)+'</tr>' for row in rows) +
            '</table>')


class QuarterlyTests(unittest.TestCase):
    def test_reviewed_age_and_afr_header_changes_only(self):
        for table in [source(), source('AFR (%)','Avg. Age (Months)').replace('Failures','Drive Failures')]:
            rows, anchor = parse_report(table, '2026-Q3')
            self.assertEqual(anchor,'quarter')
            self.assertEqual(rows[0]['ageMonths'],32.5)
            self.assertEqual(rows[0]['afr'],1.30)
        for table in [source('AFR per day'),source(age_label='Age (days)'),source(days='32,898,130'),
                      source().replace('369,682','369,681',1),
                      source(afr='0.013'),source(afr='nan'),source().replace('32.5','-1')]:
            with self.assertRaises(ValueError):
                parse_report(table,'2026-Q3')

    def test_q3_totals_and_historical_age_coverage(self):
        quarters=json.loads((ROOT/'web/data/cohorts.json').read_text())['quarters']
        rows=next(q['rows'] for q in quarters if q['id']=='2026-Q3')
        self.assertEqual((31,1170,32898129,369682),
                         (len(rows),*(sum(r[k] for r in rows) for k in ['failures','days','drives'])))
        for quarter in quarters:
            for row in quarter['rows']:
                self.assertGreaterEqual(row['ageMonths'],0)
