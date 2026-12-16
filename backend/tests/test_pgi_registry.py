"""Run: python3 test_pgi_registry.py (stdlib; no services required).

Two things these guard. First, the ordinary projection faults: a province described two
different ways by two editions, a score that is not a score, an indicator count that drifts
within one edition, ids that depend on a locale's collation.

Second -- and this is the point of the last two classes -- the comparability finding itself.
PGI's indicator set was rebuilt between editions, so `edition_year` is an edition label and
not a time axis, and the published overall index is not the sum of the published components.
Both facts are asserted here rather than only written down, because both are the kind of thing
a later change would quietly undo: someone sums the four 2023 components to "fill in" the
missing overall, or someone plots a province across editions and reports a trend. If VCCI ever
stabilises the instrument, `test_editions_are_not_comparable` fails -- which is correct. The
claim should break loudly when it stops being true.
"""

import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import build_pgi_registry as builder  # noqa: E402


def row(**overrides):
    out = {
        'edition_year': '2024',
        'province_name': 'An Giang',
        'province_name_as_printed': 'An Giang',
        'province_name_en': 'An Giang',
        'region_vi': 'Đồng bằng Sông Cửu Long',
        'region_en': 'Mekong River',
        'component_number': '1',
        'component_label_as_printed': 'CSTP 1. ...',
        'score': '7.493807',
        'indicator_count': '15',
        'source_file': 'pgi_2024.xlsx',
        'source_sheet': 'Tổng hợp',
    }
    out.update({k: str(v) for k, v in overrides.items()})
    return out


def committed(name):
    path = ROOT / 'data' / (name + '.csv')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


class ProvinceProjection(unittest.TestCase):
    def test_rejects_a_province_described_two_ways(self):
        rows = [row(), row(edition_year='2022', region_en='Southeast', indicator_count='7')]
        with self.assertRaisesRegex(ValueError, 'described two ways'):
            builder.build_provinces(rows)

    def test_rejects_the_wrong_number_of_provinces(self):
        with self.assertRaisesRegex(ValueError, 'expected 63 provinces'):
            builder.build_provinces([row()])

    def test_ids_follow_the_unaccented_name_not_a_locale(self):
        # Đà Nẵng sorts before Hà Nội on the unaccented name, whatever the locale would do
        # with Đ. Only the relative order matters here, so the count check is bypassed.
        names = ['Đà Nẵng', 'Hà Nội', 'An Giang']
        order = sorted(names, key=builder.unaccent)
        self.assertEqual(['An Giang', 'Đà Nẵng', 'Hà Nội'], order)

    def test_unaccent_folds_the_vietnamese_d(self):
        self.assertEqual('daklak', builder.unaccent('Đắk Lắk'))
        self.assertEqual('dongthap', builder.unaccent('Đồng Tháp'))


class ComponentProjection(unittest.TestCase):
    def test_rejects_an_unknown_component(self):
        with self.assertRaisesRegex(ValueError, 'expected'):
            builder.build_components([row(component_number='9')])

    def test_names_every_component_including_the_overall(self):
        rows = [row(component_number=n) for n in range(5)]
        out = builder.build_components(rows)
        self.assertEqual(
            ['PGC000', 'PGC001', 'PGC002', 'PGC003', 'PGC004'], [r['pgi_component_id'] for r in out]
        )
        self.assertTrue(all(r['component_name_vi'] and r['component_name_en'] for r in out))


class IndexChecks(unittest.TestCase):
    """check() runs against the real committed fact table, then against broken variants."""

    def setUp(self):
        self.index = committed('fact_province_green_index')
        self.provinces = committed('dim_province')

    def test_the_committed_table_passes_its_own_checks(self):
        builder.check(self.index, self.provinces)

    def test_rejects_a_score_out_of_range(self):
        broken = [dict(r) for r in self.index]
        broken[0]['score'] = '184.0'
        with self.assertRaisesRegex(ValueError, 'score out of range'):
            builder.check(broken, self.provinces)

    def test_rejects_an_indicator_count_that_drifts_within_an_edition(self):
        broken = [dict(r) for r in self.index]
        target = next(
            r for r in broken if r['pgi_component_id'] == 'PGC001' and r['edition_year'] == '2024'
        )
        target['indicator_count'] = '14'
        with self.assertRaisesRegex(ValueError, 'inconsistent indicator_count'):
            builder.check(broken, self.provinces)

    def test_rejects_an_indicator_count_on_the_overall_index(self):
        broken = [dict(r) for r in self.index]
        next(r for r in broken if r['pgi_component_id'] == 'PGC000')['indicator_count'] = '42'
        with self.assertRaisesRegex(ValueError, 'no indicator count of its own'):
            builder.check(broken, self.provinces)

    def test_rejects_a_duplicated_province_component_edition(self):
        broken = [dict(r) for r in self.index]
        broken.append(dict(broken[0], province_green_index_id='PGI9999'))
        with self.assertRaises(ValueError):
            builder.check(broken, self.provinces)


class CommittedTablesMatchTheSource(unittest.TestCase):
    """The reproducibility guard CI also enforces, asserted here so it fails locally first."""

    def setUp(self):
        self.source = builder.read()

    def test_provinces_match(self):
        self.assertEqual(committed('dim_province'), builder.build_provinces(self.source))

    def test_components_match(self):
        self.assertEqual(committed('dim_pgi_component'), builder.build_components(self.source))

    def test_index_matches(self):
        built = builder.build_index(
            self.source,
            builder.build_provinces(self.source),
            builder.build_components(self.source),
        )
        self.assertEqual(committed('fact_province_green_index'), built)

    def test_every_province_is_scored_in_every_edition(self):
        index = committed('fact_province_green_index')
        provinces = {r['province_id'] for r in committed('dim_province')}
        for edition in builder.EDITIONS:
            scored = {r['province_id'] for r in index if r['edition_year'] == edition}
            self.assertEqual(provinces, scored, edition)


class EditionsAreNotComparable(unittest.TestCase):
    """The finding. See the module docstring: these should break loudly, not silently."""

    def setUp(self):
        self.index = committed('fact_province_green_index')

    def counts(self, edition):
        return {
            r['pgi_component_id']: r['indicator_count']
            for r in self.index
            if r['edition_year'] == edition and r['pgi_component_id'] != 'PGC000'
        }

    def test_editions_are_not_comparable(self):
        # Every component's indicator set changed between 2022 and 2023, and two changed
        # again in 2024. If this ever passes, PGI became a time series and the dashboard
        # copy, the builder docstring and the data dictionary all need revisiting.
        self.assertNotEqual(self.counts('2022'), self.counts('2023'))
        self.assertNotEqual(self.counts('2023'), self.counts('2024'))
        changed = [
            c for c in self.counts('2022') if self.counts('2022')[c] != self.counts('2023')[c]
        ]
        self.assertEqual(4, len(changed), 'all four components were rebuilt for 2023')

    def test_2023_publishes_no_overall_index(self):
        editions = {r['edition_year'] for r in self.index if r['pgi_component_id'] == 'PGC000'}
        self.assertEqual({'2022', '2024'}, editions)

    def test_the_overall_is_not_the_sum_of_its_components(self):
        # Why 2023's overall is absent rather than summed. VCCI totals from unrounded inputs,
        # so summing the published components lands near the published overall but not on it.
        worst = 0.0
        for edition in ('2022', '2024'):
            by_province = {}
            for r in self.index:
                if r['edition_year'] == edition:
                    by_province.setdefault(r['province_id'], {})[r['pgi_component_id']] = float(
                        r['score']
                    )
            for cells in by_province.values():
                parts = sum(cells['PGC00%d' % n] for n in (1, 2, 3, 4))
                worst = max(worst, abs(parts - cells['PGC000']))
        self.assertGreater(worst, 0.01, 'if the sum now reconciles, revisit the 2023 decision')
        self.assertLess(worst, 1.0, 'but it should still be close; a big gap means misread columns')


if __name__ == '__main__':
    unittest.main(verbosity=2)
