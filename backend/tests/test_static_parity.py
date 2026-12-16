"""Run: python3 test_static_parity.py (needs node on PATH; no services and no network).

The static deployment answers /api/metrics, /api/company-metrics and /api/series in
JavaScript, from pre-rendered data, because those three take arbitrary parameters and cannot
be enumerated at build time. That is a second implementation of logic that already exists as
SQL in server.py, and a second implementation is exactly the kind of thing that works on the
day it is written and quietly diverges later.

So both are run over the same rows, for the same queries, and compared row for row. If the
SQL changes and frontend/static-api.js does not, this fails.

The queries below are not a sample of likely use -- they are the places the two engines could
disagree: integer-vs-string comparison of `year`, NULL handling in the LIKE, the page and
limit clamps, SQL LIKE wildcards appearing in user input, and Vietnamese text.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / 'backend'
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / 'tools'))

QUERIES = [
    {},
    {'page': ['2']},
    {'page': ['0']},  # clamps to 1
    {'limit': ['1']},
    {'limit': ['0']},  # clamps to 1
    {'limit': ['9999']},  # clamps to 500
    {'limit': ['500'], 'page': ['3']},
    {'company_id': ['COM005']},
    {'company_id': ['COM007'], 'limit': ['100']},
    {'company_id': ['COM005'], 'year': ['2020']},  # year is INTEGER, the param is text
    {'year': ['2020']},
    {'year': ['2017']},
    {'metric_id': ['total_electricity']},
    {'unit_id': ['UNIT015']},
    {'entity': ['production']},
    {'boundary': ['SR2020_operational_breakdown']},
    {'measurement_type': ['actual']},
    {'measurement_type': ['target']},
    {'q': ['nước']},  # Vietnamese, diacritics
    {'q': ['NƯỚC']},  # case folding
    {'q': ['electricity']},
    {'q': ['zzzz-no-such-metric']},  # empty result
    {'q': ['%']},  # a SQL LIKE wildcard typed into a search box
    {'q': ['_']},  # the other one
    {'q': ['100%']},
    {'company_id': ['COM005'], 'q': ['nước'], 'limit': ['10'], 'page': ['2']},
    {'company_id': ['COM002'], 'measurement_type': ['actual'], 'year': ['2024']},
    {'company_id': ['nope']},  # matches nothing
]

COMPANY_METRICS_CASES = ['COM001', 'COM002', 'COM005', 'COM007', 'nope', '']

# /api/series is the third reimplemented endpoint. Its ORDER BY is (year, observation_id),
# while observations.json arrives sorted year DESC -- so the JS has to re-sort rather than
# inherit, and a wrong comparator shows up as a reversed chart rather than an error. The
# pairs below include metric ids that several companies share, which is what proves the
# company filter is applied and not just the metric one.
SERIES_CASES = [
    ('COM002', 'total_energy'),
    ('COM002', 'scope_1_ghg'),
    ('COM005', 'scope_1_ghg'),
    ('COM007', 'scope_1_ghg'),
    ('COM001', 'total_water_discharge'),
    ('COM005', 'total_water_discharge'),
    ('COM003', 'scope_1_2_ghg_total'),
    ('COM002', 'no_such_metric'),  # matches nothing
    ('nope', 'total_energy'),  # no such company
    ('', 'total_energy'),  # the server returns [] without querying
    ('COM002', ''),
]

DRIVER = r"""
const fs = require('fs');
const api = require(process.argv[2]);
const rows = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const jobs = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const out = jobs.map((job) => {
  if (job.kind === 'metrics') {
    const params = new URLSearchParams();
    for (const [k, vs] of Object.entries(job.params)) for (const v of vs) params.append(k, v);
    const res = api.filterObservations(rows, params);
    return { total: res.total, page: res.page, limit: res.limit,
             ids: res.rows.map((r) => r.observation_id) };
  }
  if (job.kind === 'series') {
    return { ids: api.seriesRows(rows, job.company, job.metric).map((r) => r.observation_id) };
  }
  return { ids: api.companyMetrics(rows, job.company).map((m) => m.metric_id) };
});
process.stdout.write(JSON.stringify(out));
"""


class StaticParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not subprocess.run(['node', '--version'], capture_output=True).returncode == 0:
            raise unittest.SkipTest('node is not available')
        cls.scratch = tempfile.TemporaryDirectory()
        os.environ.pop('DATABASE_URL', None)
        os.environ['SQLITE_PATH'] = str(Path(cls.scratch.name) / 'parity.db')

        import db
        import server
        import build_static_site

        cls.server = server
        db.import_data()
        cls.rows = db.query(build_static_site.ENRICH_SQL)

        jobs = [{'kind': 'metrics', 'params': q} for q in QUERIES]
        jobs += [{'kind': 'company', 'company': c} for c in COMPANY_METRICS_CASES]
        jobs += [{'kind': 'series', 'company': c, 'metric': m} for c, m in SERIES_CASES]
        scratch = Path(cls.scratch.name)
        (scratch / 'rows.json').write_text(json.dumps(cls.rows, ensure_ascii=False))
        (scratch / 'jobs.json').write_text(json.dumps(jobs, ensure_ascii=False))
        (scratch / 'driver.js').write_text(DRIVER)
        result = subprocess.run(
            [
                'node',
                str(scratch / 'driver.js'),
                str(ROOT / 'frontend' / 'static-api.js'),
                str(scratch / 'rows.json'),
                str(scratch / 'jobs.json'),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise AssertionError('driver failed:\n' + result.stderr)
        cls.js = json.loads(result.stdout)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def test_the_fixtures_actually_exercise_the_data(self):
        """A parity suite over empty results would pass while proving nothing."""
        self.assertGreater(len(self.rows), 2000)
        non_empty = sum(1 for i, _ in enumerate(QUERIES) if self.js[i]['total'])
        self.assertGreater(non_empty, len(QUERIES) * 0.6)

    def test_metrics_queries_agree_row_for_row(self):
        for index, params in enumerate(QUERIES):
            expected = self.server.metrics(params)
            actual = self.js[index]
            with self.subTest(query=params):
                self.assertEqual(expected['total'], actual['total'], 'total')
                self.assertEqual(expected['page'], actual['page'], 'page')
                self.assertEqual(expected['limit'], actual['limit'], 'limit')
                self.assertEqual(
                    [r['observation_id'] for r in expected['rows']], actual['ids'], 'rows'
                )

    def test_series_agrees_row_for_row_and_in_order(self):
        offset = len(QUERIES) + len(COMPANY_METRICS_CASES)
        exercised = 0
        for index, (company, metric) in enumerate(SERIES_CASES):
            expected = self.server.series({'company_id': [company], 'metric_id': [metric]})
            actual = self.js[offset + index]
            exercised += bool(expected)
            with self.subTest(company=company, metric=metric):
                self.assertEqual([r['observation_id'] for r in expected], actual['ids'])
        self.assertGreater(exercised, 4, 'series fixtures must hit real rows, not only empties')

    def test_company_metrics_agree(self):
        import db

        for offset, company in enumerate(COMPANY_METRICS_CASES):
            expected = db.query(
                'SELECT DISTINCT f.metric_id, m.metric_name_vi FROM fact_environment_metric f '
                'JOIN dim_metric m ON m.metric_id=f.metric_id WHERE f.company_id=? '
                'ORDER BY m.metric_name_vi',
                (company,),
            )
            actual = self.js[len(QUERIES) + offset]
            with self.subTest(company=company):
                self.assertEqual([r['metric_id'] for r in expected], actual['ids'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
