"""Run: python3 test_claim_source_bridge.py (stdlib; no services required).

Covers the ways the claim -> source derivation could go quietly wrong: resolving the prose to
the wrong source, grading a source's independence by accident, and the committed file drifting
from what the script produces.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import build_claim_source_bridge as builder  # noqa: E402


def claim(claim_id='PCLM0001', product_id='P1', status='supported by official product page'):
    return {
        'claim_id': claim_id,
        'product_id': product_id,
        'item_order': '1',
        'claim_text': 'A claim.',
        'claim_scope': 'product',
        'claim_status': status,
    }


def link(product_id='P1', source_id='SRC001', role='PRIMARY'):
    return {
        'product_source_id': 'PSRC0001',
        'product_id': product_id,
        'source_id': source_id,
        'source_role': role,
    }


def source(source_id='SRC001', source_type='Official product page'):
    return {
        'source_id': source_id,
        'source_type': source_type,
        'source_title': 'A page',
        'source_url': 'https://example.com/',
    }


class Resolution(unittest.TestCase):
    def test_prose_resolves_to_the_source_whose_type_it_names(self):
        rows = builder.build(
            [claim()],
            [link(source_id='SRC001'), link(source_id='SRC002', role='SECONDARY')],
            [source('SRC001', 'Official sustainability report'), source('SRC002')],
        )
        self.assertEqual(['SRC002'], [r['source_id'] for r in rows])

    def test_prose_may_point_at_the_secondary_source(self):
        # Two of the twenty committed claims resolve this way, so "just take the PRIMARY" is
        # not an equivalent shortcut. This test exists to stop that simplification.
        rows = builder.build(
            [claim(status='supported by official sustainability report')],
            [link(source_id='SRC001'), link(source_id='SRC002', role='SECONDARY')],
            [source('SRC001'), source('SRC002', 'Official sustainability report')],
        )
        self.assertEqual(
            [('SRC002', 'SELF_DECLARED')], [(r['source_id'], r['support_level']) for r in rows]
        )

    def test_an_unlisted_claim_status_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'STATUS_SOURCE_TYPES'):
            builder.build([claim(status='looks fine to me')], [link()], [source()])

    def test_a_claim_naming_evidence_the_product_lacks_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'does not hold'):
            builder.build(
                [claim(status='supported by official sustainability report')],
                [link()],
                [source()],
            )

    def test_two_candidate_sources_are_ambiguous_rather_than_arbitrary(self):
        with self.assertRaisesRegex(ValueError, 'cannot pick between them'):
            builder.build(
                [claim()],
                [link(source_id='SRC001'), link(source_id='SRC002', role='SECONDARY')],
                [source('SRC001'), source('SRC002', 'Official product portal')],
            )

    def test_a_claim_on_a_product_with_no_sources_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'does not hold'):
            builder.build([claim(product_id='P9')], [link(product_id='P1')], [source()])


class SupportLevel(unittest.TestCase):
    def test_a_company_publication_is_self_declared(self):
        self.assertEqual('SELF_DECLARED', builder.support_level('Official product page'))

    def test_an_outside_publication_is_third_party(self):
        self.assertEqual('THIRD_PARTY', builder.support_level('Independent certification listing'))

    def test_an_unclassifiable_source_type_is_rejected_not_defaulted(self):
        with self.assertRaisesRegex(ValueError, 'Classify it explicitly'):
            builder.support_level('Blog post')


class GeneratedRows(unittest.TestCase):
    def rows(self):
        return builder.build(
            [claim('PCLM0002', 'P2'), claim('PCLM0001', 'P1')],
            [link('P1', 'SRC001'), link('P2', 'SRC002')],
            [source('SRC001'), source('SRC002')],
        )

    def test_output_is_ordered_by_claim_then_source(self):
        self.assertEqual(['PCLM0001', 'PCLM0002'], [r['claim_id'] for r in self.rows()])

    def test_ids_are_sequential_over_that_order(self):
        self.assertEqual(['CLMSRC0001', 'CLMSRC0002'], [r['claim_source_id'] for r in self.rows()])

    def test_every_row_records_why_the_link_exists(self):
        self.assertEqual({builder.MATCH_BASIS}, {r['match_basis'] for r in self.rows()})


class CommittedBridge(unittest.TestCase):
    """The same checks against the real backend/data, where the fixtures cannot lie."""

    @classmethod
    def setUpClass(cls):
        cls.tables = {name: builder.read(name) for name in builder.INPUTS}
        cls.tables[builder.OUTPUT] = builder.read(builder.OUTPUT)

    def test_the_committed_file_is_what_the_script_produces(self):
        fresh = builder.build(*(self.tables[name] for name in builder.INPUTS))
        self.assertEqual(
            [{k: r[k] for k in builder.FIELDS} for r in fresh],
            [{k: r[k] for k in builder.FIELDS} for r in self.tables[builder.OUTPUT]],
        )

    def test_every_claim_has_a_backing_source(self):
        claims = {r['claim_id'] for r in self.tables['fact_product_sustainability_claim']}
        bridged = {r['claim_id'] for r in self.tables[builder.OUTPUT]}
        self.assertEqual(set(), claims - bridged)

    def test_each_backing_source_is_one_of_its_claims_product_sources(self):
        product_of = {
            r['claim_id']: r['product_id'] for r in self.tables['fact_product_sustainability_claim']
        }
        pairs = {(r['product_id'], r['source_id']) for r in self.tables['bridge_product_source']}
        for row in self.tables[builder.OUTPUT]:
            with self.subTest(row['claim_source_id']):
                self.assertIn((product_of[row['claim_id']], row['source_id']), pairs)

    def test_support_level_is_a_known_grade(self):
        self.assertLessEqual(
            {r['support_level'] for r in self.tables[builder.OUTPUT]},
            set(builder.SUPPORT_LEVEL.values()),
        )


if __name__ == '__main__':
    unittest.main(verbosity=2)
