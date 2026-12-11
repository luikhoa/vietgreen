"""Run: python3 test_check_source_links.py (stdlib; no services and no network required).

Every test here uses a fake opener. The checker's whole job is to report honestly on third
party websites, so the suite must never actually reach one -- a test that depends on
sabeco.com.vn being up tests the internet, not this code.

The cases that matter are the ones that would quietly produce wrong data: classifying a site
migration as a dead link, classifying a dead link as fine, and letting one unreachable host
abort a whole run.
"""

import io
import sys
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import check_source_links as checker  # noqa: E402


class FakeResponse(io.BytesIO):
    def __init__(self, url, status=200, content_type='text/html', body=b'<html></html>'):
        super().__init__(body)
        self._url = url
        self.status = status
        self.headers = {'Content-Type': content_type}

    def geturl(self):
        return self._url

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def opener_returning(final_url=None, **kwargs):
    def opener(request, timeout):
        return FakeResponse(final_url or request.full_url, **kwargs)

    return opener


def opener_raising(error):
    def opener(request, timeout):
        raise error

    return opener


def source(source_id='SRC001', url='https://example.com/a/page'):
    return {
        'source_id': source_id,
        'source_url': url,
        'source_type': 'Official product page',
        'source_title': 'A page',
    }


class Classify(unittest.TestCase):
    def test_same_address_is_reachable(self):
        self.assertEqual('REACHABLE', checker.classify('https://a.com/x', 'https://a.com/x', 200))

    def test_a_trailing_slash_is_not_a_move(self):
        self.assertEqual('REACHABLE', checker.classify('https://a.com/x', 'https://a.com/x/', 200))

    def test_percent_escaping_is_not_a_move(self):
        self.assertEqual(
            'REACHABLE',
            checker.classify('https://a.com/c%C3%B4ng', 'https://a.com/công', 200),
        )

    def test_www_prefix_is_not_a_move(self):
        self.assertEqual(
            'REACHABLE', checker.classify('https://a.com/x', 'https://www.a.com/x', 200)
        )

    def test_a_different_host_with_the_same_path_is_a_migration(self):
        self.assertEqual(
            'MOVED_HOST', checker.classify('https://new.a.com/x', 'https://a.com/x', 200)
        )

    def test_a_different_path_means_the_cited_page_is_gone(self):
        # The distinction that matters: the server answered, but not with what was cited.
        self.assertEqual(
            'MOVED_PATH', checker.classify('https://a.com/report.pdf', 'https://a.com/', 200)
        )

    def test_404_and_410_are_not_found(self):
        for status in (404, 410):
            with self.subTest(status=status):
                self.assertEqual(
                    'NOT_FOUND', checker.classify('https://a.com/x', 'https://a.com/x', status)
                )

    def test_5xx_is_a_server_error_not_a_missing_page(self):
        self.assertEqual(
            'SERVER_ERROR', checker.classify('https://a.com/x', 'https://a.com/x', 503)
        )

    def test_other_4xx_is_unreachable(self):
        self.assertEqual('UNREACHABLE', checker.classify('https://a.com/x', 'https://a.com/x', 403))


class CheckUrl(unittest.TestCase):
    def test_a_good_page_reports_status_and_content_type(self):
        outcome, status, final, content_type, detail = checker.check_url(
            'https://a.com/x', opener_returning(content_type='text/html; charset=utf-8')
        )
        self.assertEqual(
            ('REACHABLE', '200', 'text/html', ''), (outcome, status, content_type, detail)
        )

    def test_an_http_error_keeps_its_status_instead_of_being_swallowed(self):
        error = urllib.error.HTTPError('https://a.com/x', 404, 'Not Found', {}, None)
        outcome, status, _, _, detail = checker.check_url('https://a.com/x', opener_raising(error))
        self.assertEqual(('NOT_FOUND', '404'), (outcome, status))
        self.assertIn('404', detail)

    def test_an_unreachable_host_is_recorded_not_raised(self):
        error = urllib.error.URLError(TimeoutError('timed out'))
        outcome, status, _, _, detail = checker.check_url('https://a.com/x', opener_raising(error))
        self.assertEqual(('UNREACHABLE', ''), (outcome, status))
        self.assertIn('timed out', detail)

    def test_an_unexpected_exception_is_also_recorded_not_raised(self):
        outcome, _, _, _, detail = checker.check_url(
            'https://a.com/x', opener_raising(ValueError('broken redirect'))
        )
        self.assertEqual('UNREACHABLE', outcome)
        self.assertIn('broken redirect', detail)

    def test_a_non_http_scheme_is_refused_without_calling_the_opener(self):
        def explode(request, timeout):
            raise AssertionError('must not open a non-HTTP URL')

        outcome, _, _, _, detail = checker.check_url('file:///etc/passwd', explode)
        self.assertEqual('UNREACHABLE', outcome)
        self.assertIn('HTTP(S)', detail)

    def test_an_empty_body_is_noted(self):
        _, _, _, _, detail = checker.check_url('https://a.com/x', opener_returning(body=b''))
        self.assertIn('empty', detail.lower())


class CheckAll(unittest.TestCase):
    def rows(self, sources, opener):
        return checker.check_all(
            sources,
            opener=opener,
            sleep=lambda s: None,
            now=datetime(2026, 12, 11, 9, 30, tzinfo=timezone.utc),
        )

    def test_one_dead_source_does_not_stop_the_others(self):
        def opener(request, timeout):
            if 'dead' in request.full_url:
                raise urllib.error.URLError(TimeoutError('timed out'))
            return FakeResponse(request.full_url)

        rows = self.rows(
            [source('SRC001', 'https://a.com/dead'), source('SRC002', 'https://a.com/alive')],
            opener,
        )
        self.assertEqual(['UNREACHABLE', 'REACHABLE'], [r['outcome'] for r in rows])

    def test_every_row_carries_the_same_run_timestamp(self):
        rows = self.rows([source('SRC001'), source('SRC002')], opener_returning())
        self.assertEqual({'2026-12-11T09:30:00+00:00'}, {r['checked_at'] for r in rows})

    def test_final_url_is_only_recorded_when_the_address_moved(self):
        rows = self.rows([source('SRC001', 'https://a.com/x')], opener_returning())
        self.assertEqual('', rows[0]['final_url'])
        rows = self.rows([source('SRC001', 'https://a.com/x')], opener_returning('https://a.com/y'))
        self.assertEqual(
            ('MOVED_PATH', 'https://a.com/y'), (rows[0]['outcome'], rows[0]['final_url'])
        )

    def test_reachable_is_true_for_a_page_that_answered_from_a_new_address(self):
        rows = self.rows(
            [source('SRC001', 'https://new.a.com/x')], opener_returning('https://a.com/x')
        )
        self.assertEqual(('MOVED_HOST', 'true'), (rows[0]['outcome'], rows[0]['reachable']))

    def test_ids_are_sequential(self):
        rows = self.rows([source('SRC001'), source('SRC002'), source('SRC003')], opener_returning())
        self.assertEqual(['SCHK0001', 'SCHK0002', 'SCHK0003'], [r['source_check_id'] for r in rows])

    def test_repeat_visits_to_one_host_are_spaced_out(self):
        waits = []
        checker.check_all(
            [source('SRC001', 'https://a.com/1'), source('SRC002', 'https://a.com/2')],
            opener=opener_returning(),
            sleep=waits.append,
        )
        self.assertEqual(1, len(waits))
        self.assertGreater(waits[0], 0)

    def test_different_hosts_are_not_delayed(self):
        waits = []
        checker.check_all(
            [source('SRC001', 'https://a.com/1'), source('SRC002', 'https://b.com/1')],
            opener=opener_returning(),
            sleep=waits.append,
        )
        self.assertEqual([], waits)


class CommittedSnapshot(unittest.TestCase):
    """The committed file is a point-in-time record, so only its shape can be asserted."""

    @classmethod
    def setUpClass(cls):
        import csv

        with io.open(
            checker.DATA / 'fact_source_check.csv', encoding='utf-8-sig', newline=''
        ) as stream:
            cls.checks = list(csv.DictReader(stream))
        with io.open(checker.DATA / 'dim_source.csv', encoding='utf-8-sig', newline='') as stream:
            cls.sources = list(csv.DictReader(stream))

    def test_there_is_exactly_one_check_per_source(self):
        self.assertEqual(
            {s['source_id'] for s in self.sources}, {c['source_id'] for c in self.checks}
        )
        self.assertEqual(len(self.sources), len(self.checks))

    def test_every_outcome_is_one_the_classifier_can_produce(self):
        allowed = {
            'REACHABLE',
            'MOVED_HOST',
            'MOVED_PATH',
            'NOT_FOUND',
            'SERVER_ERROR',
            'UNREACHABLE',
        }
        self.assertLessEqual({c['outcome'] for c in self.checks}, allowed)

    def test_final_url_is_present_exactly_for_the_moved_rows(self):
        for check in self.checks:
            with self.subTest(check['source_id']):
                self.assertEqual(check['outcome'] in checker.MOVED, bool(check['final_url']))

    def test_reachable_agrees_with_outcome(self):
        for check in self.checks:
            with self.subTest(check['source_id']):
                expected = check['outcome'] in checker.MOVED | {'REACHABLE'}
                self.assertEqual(expected, check['reachable'] == 'true')


if __name__ == '__main__':
    unittest.main(verbosity=2)
