"""Run: python3 test_ecolabel_registry.py (stdlib; no services required).

The register is small and hand-checkable, so these tests guard the two things that would
quietly go wrong: a silently mis-parsed or unrecognised ministry field, and the committed
table drifting from the flat source it is projected from.

The last class asserts the coverage finding itself. If a food or beverage product is ever
certified, or one of the studied companies appears in the register, that test fails -- which
is the point. The claim "no claim in this dataset could be backed by the national ecolabel"
is only honest for as long as it is true, and it should break loudly when it stops being.
"""

import csv
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import build_ecolabel_registry as builder  # noqa: E402


def entry(code='VN-ECO-2024-001', **overrides):
    row = {
        'certificate_code': code,
        'product_name_as_printed': 'Bao bì nhựa thân thiện môi trường X',
        'holder_name': 'Công ty TNHH X',
        'certified_material': 'Túi dày > 50 µm Nhựa PE (20% tái chế)',
        'decision_number': '1254/QĐ-BTNMT',
        'decision_date': '2024-05-08',
        'issuing_body': 'BTNMT',
        'valid_until': '2027-05-08',
        'holder_address': 'Somewhere',
        'source_file': 'register.pdf',
    }
    row.update(overrides)
    return row


class Build(unittest.TestCase):
    def test_the_printed_product_name_is_carried_over(self):
        rows = builder.build([entry(product_name_as_printed='Bao bì nhựa ABC')])
        self.assertEqual('Bao bì nhựa ABC', rows[0]['product_name'])

    def test_ids_are_assigned_in_certificate_code_order(self):
        rows = builder.build([entry('VN-ECO-2025-001'), entry('VN-ECO-2024-003')])
        self.assertEqual(
            [('ECO001', 'VN-ECO-2024-003'), ('ECO002', 'VN-ECO-2025-001')],
            [(r['ecolabel_certificate_id'], r['certificate_code']) for r in rows],
        )

    def test_both_ministry_names_are_accepted(self):
        for body in ('BTNMT', 'BNNMT'):
            with self.subTest(body=body):
                self.assertEqual(body, builder.build([entry(issuing_body=body)])[0]['issuing_body'])

    def test_an_unrecognised_issuing_body_is_rejected_not_passed_through(self):
        with self.assertRaisesRegex(ValueError, 'ISSUING_BODIES'):
            builder.build([entry(issuing_body='BXYZ')])

    def test_a_certificate_expiring_before_it_was_issued_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'not after'):
            builder.build([entry(decision_date='2024-05-08', valid_until='2023-01-01')])

    def test_duplicate_certificate_codes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate certificate_code'):
            builder.build([entry('VN-ECO-2024-001'), entry('VN-ECO-2024-001')])


class CommittedRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = builder.read()
        with io.open(
            builder.DATA / (builder.OUTPUT + '.csv'), encoding='utf-8-sig', newline=''
        ) as stream:
            cls.committed = list(csv.DictReader(stream))

    def test_the_committed_table_is_what_the_builder_produces(self):
        fresh = builder.build(self.register)
        self.assertEqual(
            [{k: r[k] for k in builder.FIELDS} for r in fresh],
            [{k: r[k] for k in builder.FIELDS} for r in self.committed],
        )

    def test_certificate_numbers_are_contiguous_within_each_year(self):
        by_year = {}
        for row in self.committed:
            _, _, year, number = row['certificate_code'].split('-')
            by_year.setdefault(year, []).append(int(number))
        for year, numbers in by_year.items():
            with self.subTest(year=year):
                self.assertEqual(list(range(1, len(numbers) + 1)), sorted(numbers))

    def test_every_certificate_is_still_valid_today_or_says_when_it_expires(self):
        for row in self.committed:
            with self.subTest(row['certificate_code']):
                self.assertGreater(row['valid_until'], row['decision_date'])


class CoverageFinding(unittest.TestCase):
    """These encode a claim about the world. They should fail when it stops being true."""

    STUDIED = ('Vinamilk', 'SABECO', 'HABECO', 'Minh Phú', 'Vĩnh Hoàn', 'Masan', 'TH True Milk')
    FOOD_WORDS = ('sữa', 'bia', 'thực phẩm', 'nước giải khát', 'cà phê', 'tôm', 'thủy sản')

    @classmethod
    def setUpClass(cls):
        with io.open(
            builder.DATA / (builder.OUTPUT + '.csv'), encoding='utf-8-sig', newline=''
        ) as stream:
            cls.committed = list(csv.DictReader(stream))

    def test_every_certificate_is_plastic_packaging(self):
        for row in self.committed:
            with self.subTest(row['certificate_code']):
                self.assertTrue(row['product_name'].startswith('Bao bì nhựa'), row['product_name'])

    def test_no_certificate_covers_a_food_or_beverage_product(self):
        for row in self.committed:
            text = (row['product_name'] + ' ' + row['certified_material']).lower()
            for word in self.FOOD_WORDS:
                with self.subTest(code=row['certificate_code'], word=word):
                    self.assertNotIn(word, text)

    def test_none_of_the_studied_companies_holds_an_ecolabel(self):
        holders = ' '.join(r['holder_name'] for r in self.committed)
        for company in self.STUDIED:
            with self.subTest(company=company):
                self.assertNotIn(company, holders)


if __name__ == '__main__':
    unittest.main(verbosity=2)
