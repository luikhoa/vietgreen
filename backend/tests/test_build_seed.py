"""Run: python3 test_build_seed.py (stdlib; no services required).

Covers the parts of the flat -> star projection that would fail silently: foreign-key
resolution, the derived dim_metric columns, and the refusal to invent a curated label.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import build_seed  # noqa: E402

FLAT_FIELDS = (
    'observation_id,record_id,company,industry,is_food_company,entity,boundary,metric_id,'
    'metric_name_vi,category,year,value,unit,value_qualifier,measurement_type,is_aggregate,'
    'report_type,report_year,source_file,source_page_pdf,source_page_printed,raw_value,'
    'source_value,source_unit,extraction_method,review_status,quality_flags,note,source_count,'
    'selection_rule'
).split(',')


def row(**overrides):
    base = dict.fromkeys(FLAT_FIELDS, '')
    base.update(
        observation_id='a' * 24,
        record_id='b' * 24,
        company='Vinamilk',
        industry='food_dairy',
        is_food_company='True',
        entity='factories',
        boundary='factories',
        metric_id='total_energy',
        metric_name_vi='Tổng năng lượng tiêu thụ',
        category='energy',
        year='2024',
        value='1.5',
        unit='GJ',
        measurement_type='actual',
        is_aggregate='False',
        report_type='SR',
        report_year='2024',
        source_file='vinamilk_sr_2024.pdf',
        source_page_pdf='10',
        source_count='1',
    )
    base.update(overrides)
    return base


class ForeignKeys(unittest.TestCase):
    def test_known_company_unit_and_report_resolve_to_committed_ids(self):
        tables = build_seed.build([row()])
        fact = tables['fact_environment_metric'][1][0]
        units = {r['unit_code']: r['unit_id'] for r in tables['dim_unit'][1]}
        companies = {r['company_name']: r['company_id'] for r in tables['dim_company'][1]}
        self.assertEqual(fact['company_id'], companies['Vinamilk'])
        self.assertEqual(fact['unit_id'], units['GJ'])
        self.assertTrue(fact['report_id'].startswith('RPT'))

    def test_report_id_is_scoped_to_its_company(self):
        rows = [row(), row(observation_id='c' * 24, company='SABECO', industry='food_beverage')]
        tables = build_seed.build(rows)
        reports = {r['report_id']: r for r in tables['dim_report'][1]}
        for fact in tables['fact_environment_metric'][1]:
            self.assertEqual(reports[fact['report_id']]['company_id'], fact['company_id'])

    def test_unseen_company_is_appended_with_a_fresh_id(self):
        tables = build_seed.build([row(company='TH True Milk', industry='food_dairy')])
        names = {r['company_name'] for r in tables['dim_company'][1]}
        self.assertIn('TH True Milk', names)
        ids = [r['company_id'] for r in tables['dim_company'][1]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_unknown_industry_is_rejected(self):
        with self.assertRaises(ValueError):
            build_seed.build([row(company='Nobody Ltd', industry='not_an_industry')])

    def test_source_metric_name_keeps_the_as_reported_label(self):
        # The dim carries one curated label; the fact keeps each row's own wording.
        rows = [
            row(metric_name_vi='Tổng năng lượng tiêu thụ'),
            row(observation_id='d' * 24, metric_name_vi='Tổng năng lượng tiêu thụ (*)'),
        ]
        tables = build_seed.build(rows)
        facts = {r['observation_id']: r for r in tables['fact_environment_metric'][1]}
        self.assertEqual(facts['d' * 24]['source_metric_name_vi'], 'Tổng năng lượng tiêu thụ (*)')
        self.assertEqual(facts['a' * 24]['source_metric_name_vi'], 'Tổng năng lượng tiêu thụ')

    def test_a_committed_label_vanishing_from_the_data_is_an_error(self):
        # Guards against a renamed metric silently losing its curated label.
        with self.assertRaises(ValueError) as caught:
            build_seed.build([row(metric_name_vi='Tổng năng lượng tiêu thụ (*)')])
        self.assertIn('no longer observed', str(caught.exception))


class MintedIds(unittest.TestCase):
    def test_new_unit_ids_continue_sequentially_from_the_current_max(self):
        # Regression: minting inside setdefault() burned an id for every row, so new units
        # came out as UNIT045, UNIT048, UNIT058 ... instead of a contiguous run.
        _, units = build_seed.read(build_seed.DATA / 'dim_unit.csv')
        top = max(int(u['unit_id'][4:]) for u in units)
        rows = [
            row(metric_id='new_a', metric_name_vi='A', unit='zzz_unit_one'),
            row(
                observation_id='d' * 24, metric_id='new_b', metric_name_vi='B', unit='zzz_unit_two'
            ),
        ]
        tables = build_seed.build(rows)
        minted = sorted(
            u['unit_id'] for u in tables['dim_unit'][1] if u['unit_code'].startswith('zzz_unit_')
        )
        self.assertEqual(minted, [f'UNIT{top + 1:03d}', f'UNIT{top + 2:03d}'])

    def test_established_unit_ids_are_never_reassigned(self):
        _, before = build_seed.read(build_seed.DATA / 'dim_unit.csv')
        tables = build_seed.build([row(unit='GJ')])
        after = {u['unit_code']: u['unit_id'] for u in tables['dim_unit'][1]}
        for unit in before:
            self.assertEqual(after[unit['unit_code']], unit['unit_id'])


class DerivedMetricColumns(unittest.TestCase):
    def metric(self, rows, metric_id):
        tables = build_seed.build(rows)
        return next(r for r in tables['dim_metric'][1] if r['metric_id'] == metric_id)

    def test_single_variant_metric_gets_a_default_unit(self):
        got = self.metric([row(metric_id='new_metric', metric_name_vi='Chỉ số mới')], 'new_metric')
        self.assertEqual(got['name_variant_count'], '1')
        self.assertEqual(got['unit_variant_count'], '1')
        self.assertEqual(got['needs_review'], 'false')
        self.assertTrue(got['default_unit_id'].startswith('UNIT'))

    def test_two_units_blank_the_default_and_flag_review(self):
        rows = [
            row(metric_id='new_metric', metric_name_vi='Chỉ số mới', unit='GJ'),
            row(
                observation_id='d' * 24,
                metric_id='new_metric',
                metric_name_vi='Chỉ số mới',
                unit='kWh',
            ),
        ]
        got = self.metric(rows, 'new_metric')
        self.assertEqual(got['unit_variant_count'], '2')
        self.assertEqual(got['default_unit_id'], '')
        self.assertEqual(got['needs_review'], 'true')

    def test_conflicting_categories_are_rejected(self):
        rows = [
            row(metric_id='new_metric', metric_name_vi='Chỉ số mới', category='energy'),
            row(
                observation_id='d' * 24,
                metric_id='new_metric',
                metric_name_vi='Chỉ số mới',
                category='water',
            ),
        ]
        with self.assertRaises(ValueError):
            build_seed.build(rows)


class CuratedLabels(unittest.TestCase):
    def test_a_new_ambiguous_metric_must_be_decided_not_guessed(self):
        rows = [
            row(metric_id='undecided_metric', metric_name_vi='Tên A'),
            row(observation_id='d' * 24, metric_id='undecided_metric', metric_name_vi='Tên B'),
        ]
        with self.assertRaises(ValueError) as caught:
            build_seed.build(rows)
        self.assertIn('CURATED_NAMES', str(caught.exception))

    def test_committed_label_wins_over_the_most_common_variant(self):
        # total_energy is curated in the seed; the majority variant must not displace it.
        rows = [
            row(metric_name_vi='Tổng năng lượng tiêu thụ (*)'),
            row(observation_id='d' * 24, metric_name_vi='Tổng năng lượng tiêu thụ (*)'),
            row(observation_id='e' * 24, metric_name_vi='Tổng năng lượng tiêu thụ'),
        ]
        tables = build_seed.build(rows)
        got = next(r for r in tables['dim_metric'][1] if r['metric_id'] == 'total_energy')
        self.assertEqual(got['metric_name_vi'], 'Tổng năng lượng tiêu thụ')

    def test_a_curated_name_must_still_be_an_observed_variant(self):
        with self.assertRaises(ValueError):
            build_seed.pick_name('annual_electricity_consumption', {'Tên không có thật', 'Tên B'})


if __name__ == '__main__':
    unittest.main(verbosity=2)
