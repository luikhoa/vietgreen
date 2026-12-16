"""HTTP contract checks; BASE_URL selects the isolated instance to test."""

import csv
import io
import json
import os
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

BASE = os.getenv('BASE_URL', 'http://localhost:8000')

# The pipeline profile is optional. pipeline_document_evidence is created by
# backend/pipeline/run.py, so a core `docker compose up` (web + db only) correctly
# serves an empty pipeline_documents list -- server.pipeline_documents() checks for
# the table and degrades to []. An empty list is indistinguishable over HTTP from
# "the pipeline ran but published nothing", so the caller declares which stack is
# under test rather than the test guessing.
PIPELINE_EXPECTED = os.getenv('VIETGREEN_PIPELINE') == '1'


def get(path):
    with urlopen(BASE + path, timeout=10) as response:
        return response.status, response.read()


class HttpTests(unittest.TestCase):
    def test_health_and_catalog(self):
        status, raw = get('/api/health')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)['database'], 'postgresql')
        _, raw = get('/api/catalog')
        catalog = json.loads(raw)
        self.assertEqual(catalog['summary']['observations'], 2467)

    @unittest.skipUnless(
        PIPELINE_EXPECTED, 'core stack only; set VIETGREEN_PIPELINE=1 after a pipeline run'
    )
    def test_pipeline_evidence_published(self):
        _, raw = get('/api/catalog')
        documents = json.loads(raw)['pipeline_documents']
        self.assertTrue(any(d['source_id'] == 'SRC001' for d in documents))

    def test_pagination_and_year_filter(self):
        rows = []
        for page in (1, 2):
            _, raw = get('/api/metrics?company_id=COM005&year=2024&limit=5&page=' + str(page))
            payload = json.loads(raw)
            self.assertEqual(len(payload['rows']), 5)
            self.assertTrue(
                all(r['company_id'] == 'COM005' and r['year'] == 2024 for r in payload['rows'])
            )
            rows.append({r['observation_id'] for r in payload['rows']})
        self.assertFalse(rows[0] & rows[1])

    def test_export_and_error_responses(self):
        _, raw = get('/api/export?table=dim_company')
        self.assertEqual(len(list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))), 7)
        for path, code in [
            ('/api/metrics?page=bad', 400),
            ('/api/export?table=does_not_exist', 400),
            ('/api/not-a-route', 404),
        ]:
            with self.subTest(path=path), self.assertRaises(HTTPError) as error:
                get(path)
            self.assertEqual(error.exception.code, code)

    def test_static_assets_served(self):
        """The UI must actually be served, not just the JSON API.

        server.py resolves STATIC relative to its own file, so a container layout
        that does not keep frontend/ a sibling of the backend directory 404s every
        static request while /api/* keeps answering 200 -- a failure mode no other
        test here would notice.
        """
        for path, needle in [
            ('/', b'<'),
            ('/app.js', b'function'),
            ('/style.css', b'{'),
            ('/images/logos/COM001.png', b'PNG'),
        ]:
            with self.subTest(path=path):
                status, body = get(path)
                self.assertEqual(status, 200)
                self.assertIn(needle, body)


if __name__ == '__main__':
    unittest.main(verbosity=2)
