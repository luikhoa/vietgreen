"""Run: python3 test_reporting_years.py (stdlib; SQLite preview, no Docker, no network).

BE-1. Year coverage carries two different meanings and the interface conflated them.

`first_year`/`last_year` span every record whatever its measurement type. SABECO's reach 2040
because it published targets, so a card reading "Reporting 2019-2040" asserted a measurement
in 2040 that nobody made. The additive `first_actual_year`/`last_actual_year` bounds and the
`company_measurement_type_years` breakdown exist to say what was actually measured, and to say
what the measured span leaves out -- without inventing a type for anything.

Two traps this file exists to hold shut:

  * **"Actuals versus targets" is a false binary.** `measurement_type` has ten values. 81 rows
    are non-actual and 72 are neither actual nor target. SABECO's record span starts a year
    before its actuals because of a `reported_reduction`, not a target -- so a UI that
    explains the gap by naming only targets leaves that 2019 unexplained.
  * **A year never classifies a record.** COM005 holds targets at 2019 and 2024, inside its
    2017-2025 actual span. A target is a target because `measurement_type` says so, never
    because of where its year falls.

The synthetic half of this file covers what the committed data cannot: three non-consecutive
target years, a company with no actual rows at all, and a row with no year.

**Both engines.** By default this runs against the SQLite preview. Set ``BE1_DATABASE_URL`` to a
disposable Postgres database and the same assertions run there instead -- the deployment's real
engine, and the one where ``MIN(CASE ... END)`` over a column holding NULLs and the placement of
NULL in an ORDER BY could diverge. The fold sorts in Python for exactly that reason, and this
switch is what proves it. Point it only at a throwaway database: the SQL-level test writes two
synthetic companies and deletes them again, but it is still a write.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import db  # noqa: E402
import server  # noqa: E402

# A disposable Postgres, when one is offered. Absent, the SQLite preview is used.
PG_URL = os.getenv('BE1_DATABASE_URL')


def use_warehouse(case):
    """Point db/server at the engine under test and load the committed warehouse into it.

    Returns a cleanup callable. Postgres is addressed as given; SQLite gets a fresh file per
    call so one test cannot see another's writes.
    """
    if PG_URL:
        os.environ['DATABASE_URL'] = PG_URL
        os.environ.pop('SQLITE_PATH', None)
        db.import_data()
        return lambda: None
    temp = tempfile.TemporaryDirectory()
    os.environ.pop('DATABASE_URL', None)
    os.environ['SQLITE_PATH'] = str(Path(temp.name) / f'{case}.db')
    db.import_data()
    return temp.cleanup


# Measured from the committed warehouse on 2026-12-30. These are the figures the task
# specified; they are asserted rather than quoted so an ingest that moves them fails here.
TOTAL = 2751
ACTUAL = 2670
NON_ACTUAL = 81
TARGET = 9
TYPES = 10
RECORD_SPAN = (2017, 2040)
ACTUAL_SPAN = (2017, 2025)


class CommittedData(unittest.TestCase):
    """Against the real warehouse, through the real catalog handler."""

    @classmethod
    def setUpClass(cls):
        cls.cleanup = use_warehouse('committed')
        cls.catalog = server.catalog()
        cls.stats = {r['company_id']: r for r in cls.catalog['company_stats']}
        cls.types = {}
        for row in cls.catalog['company_measurement_type_years']:
            cls.types.setdefault(row['company_id'], {})[row['measurement_type']] = row

    @classmethod
    def tearDownClass(cls):
        cls.cleanup()

    # -- the figures the task named ------------------------------------------------------
    def test_dataset_totals_are_unchanged(self):
        summary = self.catalog['summary']
        self.assertEqual(summary['observations'], TOTAL)
        counts = {r['measurement_type']: r['count'] for r in self.catalog['measurement_types']}
        self.assertEqual(len(counts), TYPES)
        self.assertEqual(counts['actual'], ACTUAL)
        self.assertEqual(sum(counts.values()) - counts['actual'], NON_ACTUAL)
        self.assertEqual(counts['target'], TARGET)

    def test_existing_fields_keep_their_pre_change_values(self):
        """The additive fields must not have moved anything that was already published."""
        summary = self.catalog['summary']
        self.assertEqual((summary['first_year'], summary['last_year']), RECORD_SPAN)
        # company_stats' four original fields, measured before the change.
        before = {
            'COM001': (60, 23, 2019, 2024),
            'COM002': (742, 63, 2018, 2025),
            'COM003': (319, 75, 2021, 2025),
            'COM004': (436, 194, 2019, 2040),
            'COM005': (793, 140, 2017, 2025),
            'COM006': (51, 15, 2021, 2025),
            'COM007': (350, 30, 2019, 2025),
        }
        for company_id, expected in before.items():
            row = self.stats[company_id]
            self.assertEqual(
                (row['observations'], row['metrics'], row['first_year'], row['last_year']),
                expected,
                company_id,
            )

    def test_aggregate_actual_bounds(self):
        summary = self.catalog['summary']
        self.assertEqual((summary['first_actual_year'], summary['last_actual_year']), ACTUAL_SPAN)

    def test_company_actual_bounds(self):
        """Only SABECO's span differs -- and BOTH of its ends move."""
        expected = {
            'COM001': (2019, 2024),
            'COM002': (2018, 2025),
            'COM003': (2021, 2025),
            'COM004': (2020, 2025),
            'COM005': (2017, 2025),
            'COM006': (2021, 2025),
            'COM007': (2019, 2025),
        }
        for company_id, bounds in expected.items():
            row = self.stats[company_id]
            self.assertEqual((row['first_actual_year'], row['last_actual_year']), bounds)
        moved = [
            c
            for c, r in self.stats.items()
            if (r['first_year'], r['last_year']) != (r['first_actual_year'], r['last_actual_year'])
        ]
        self.assertEqual(moved, ['COM004'])
        sabeco = self.stats['COM004']
        self.assertNotEqual(sabeco['first_year'], sabeco['first_actual_year'])
        self.assertNotEqual(sabeco['last_year'], sabeco['last_actual_year'])

    def test_the_bound_invariant_holds_everywhere(self):
        rows = [self.catalog['summary']] + list(self.stats.values())
        for row in rows:
            if row['first_actual_year'] is None:
                self.assertIsNone(row['last_actual_year'])
                continue
            self.assertLessEqual(row['first_year'], row['first_actual_year'])
            self.assertLessEqual(row['first_actual_year'], row['last_actual_year'])
            self.assertLessEqual(row['last_actual_year'], row['last_year'])

    # -- the breakdown -------------------------------------------------------------------
    def test_target_years_stay_discrete(self):
        """A min/max pair cannot be unfolded again. 2030 and 2040 are two years, not eleven."""
        self.assertEqual(self.types['COM004']['target']['years'], [2030, 2040])
        self.assertEqual(self.types['COM004']['target']['observations'], 6)
        self.assertEqual(self.types['COM005']['target']['years'], [2019, 2024])
        self.assertEqual(self.types['COM005']['target']['observations'], 3)

    def test_a_target_inside_the_actual_span_is_still_a_target(self):
        """COM005's targets sit inside 2017-2025. The year does not reclassify them."""
        row = self.types['COM005']['target']
        first = self.stats['COM005']['first_actual_year']
        last = self.stats['COM005']['last_actual_year']
        self.assertTrue(all(first <= y <= last for y in row['years']))
        self.assertEqual(row['measurement_type'], 'target')

    def test_sabecos_earlier_records_are_not_targets(self):
        """The 2019 end of SABECO's record span is a reported_reduction, not a target."""
        at_2019 = [t for t, row in self.types['COM004'].items() if 2019 in row['years']]
        self.assertEqual(at_2019, ['reported_reduction'])
        self.assertNotIn(2019, self.types['COM004']['target']['years'])

    def test_actual_years_may_be_non_consecutive(self):
        """SABECO reports no actual for 2021, so its span hides a gap a min/max cannot show."""
        years = self.types['COM004']['actual']['years']
        self.assertEqual(years, [2020, 2022, 2023, 2024, 2025])
        self.assertNotIn(2021, years)

    def test_years_are_distinct_and_sorted(self):
        for row in self.catalog['company_measurement_type_years']:
            self.assertEqual(row['years'], sorted(set(row['years'])), row)
            self.assertNotIn(None, row['years'])

    def test_a_year_is_listed_once_however_many_observations_it_holds(self):
        """COM004 holds 3 target rows at 2030 and 3 at 2040: 6 observations, 2 years."""
        row = self.types['COM004']['target']
        self.assertEqual(len(row['years']), 2)
        self.assertEqual(row['observations'], 6)
        self.assertGreater(row['observations'], len(row['years']))

    def test_the_breakdown_accounts_for_every_observation(self):
        """No record may fall out of the counts, whatever its type or year."""
        by_company = {}
        for row in self.catalog['company_measurement_type_years']:
            by_company[row['company_id']] = (
                by_company.get(row['company_id'], 0) + (row['observations'])
            )
        for company_id, total in by_company.items():
            self.assertEqual(total, self.stats[company_id]['observations'], company_id)
        self.assertEqual(sum(by_company.values()), TOTAL)
        counts = {r['measurement_type']: r['count'] for r in self.catalog['measurement_types']}
        folded = {}
        for row in self.catalog['company_measurement_type_years']:
            folded[row['measurement_type']] = (
                folded.get(row['measurement_type'], 0) + row['observations']
            )
        self.assertEqual(folded, counts)

    def test_breakdown_bounds_agree_with_its_own_years(self):
        for row in self.catalog['company_measurement_type_years']:
            if row['years']:
                self.assertEqual(row['first_year'], row['years'][0])
                self.assertEqual(row['last_year'], row['years'][-1])
            else:
                self.assertIsNone(row['first_year'])
                self.assertIsNone(row['last_year'])

    def test_output_is_deterministically_ordered(self):
        keys = [
            (r['company_id'], r['measurement_type'])
            for r in self.catalog['company_measurement_type_years']
        ]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(
            server.catalog()['company_measurement_type_years'],
            self.catalog['company_measurement_type_years'],
        )

    def test_year_filter_still_covers_every_record(self):
        """`years` drives the observation filter and must stay unfiltered: a target year is
        still selectable, or its rows become unreachable in the table."""
        years = {r['year']: r['count'] for r in self.catalog['years']}
        self.assertEqual(sum(years.values()), TOTAL)
        self.assertIn(2040, years)
        self.assertIn(2030, years)
        rows = server.metrics({'year': ['2040'], 'limit': ['500']})
        self.assertEqual(rows['total'], years[2040])
        self.assertTrue(all(r['measurement_type'] != 'actual' for r in rows['rows']))


class SyntheticEdges(unittest.TestCase):
    """What the committed data cannot exercise: three target years, no actuals, a null year."""

    @staticmethod
    def drop_synthetic():
        with db.connect() as conn:
            conn.execute("DELETE FROM fact_environment_metric WHERE company_id = 'COM999'")
            conn.execute("DELETE FROM dim_company WHERE company_id = 'COM999'")
            conn.commit()

    def fold(self, rows):
        return {
            (r['company_id'], r['measurement_type']): r
            for r in server.company_measurement_type_years(rows)
        }

    def test_three_non_consecutive_target_years_stay_three_years(self):
        folded = self.fold(
            [
                {'company_id': 'X', 'measurement_type': 'target', 'year': 2040, 'observations': 1},
                {'company_id': 'X', 'measurement_type': 'target', 'year': 2030, 'observations': 2},
                {'company_id': 'X', 'measurement_type': 'target', 'year': 2035, 'observations': 1},
            ]
        )
        row = folded[('X', 'target')]
        self.assertEqual(row['years'], [2030, 2035, 2040])
        self.assertEqual(row['first_year'], 2030)
        self.assertEqual(row['last_year'], 2040)
        self.assertEqual(row['observations'], 4)
        # The years between are NOT in the list: 2031-2034 were never reported.
        self.assertEqual(len(row['years']), 3)

    def test_duplicate_observations_in_one_year_list_that_year_once(self):
        folded = self.fold(
            [
                {'company_id': 'X', 'measurement_type': 'actual', 'year': 2024, 'observations': 7},
            ]
        )
        row = folded[('X', 'actual')]
        self.assertEqual(row['years'], [2024])
        self.assertEqual(row['observations'], 7)

    def test_a_null_year_is_counted_and_reported_not_dropped(self):
        folded = self.fold(
            [
                {'company_id': 'X', 'measurement_type': 'actual', 'year': None, 'observations': 3},
                {'company_id': 'X', 'measurement_type': 'actual', 'year': 2024, 'observations': 1},
            ]
        )
        row = folded[('X', 'actual')]
        self.assertEqual(row['years'], [2024])
        self.assertEqual(row['observations'], 4, 'the undated rows stay in the count')
        self.assertEqual(row['observations_without_year'], 3, 'and are stated, not inferred')

    def test_a_pair_with_only_undated_rows_has_null_bounds(self):
        folded = self.fold(
            [
                {
                    'company_id': 'X',
                    'measurement_type': 'narrative',
                    'year': None,
                    'observations': 2,
                },
            ]
        )
        row = folded[('X', 'narrative')]
        self.assertEqual(row['years'], [])
        self.assertIsNone(row['first_year'])
        self.assertIsNone(row['last_year'])
        self.assertEqual(row['observations'], 2)
        self.assertEqual(row['observations_without_year'], 2)

    def test_a_company_with_no_actual_rows_is_not_given_a_span(self):
        """Null, never zero and never the all-record bounds. It has records; it measured
        nothing, and that is a finding the interface must be able to state."""
        folded = self.fold(
            [
                {'company_id': 'X', 'measurement_type': 'target', 'year': 2030, 'observations': 1},
                {
                    'company_id': 'X',
                    'measurement_type': 'reported_reduction',
                    'year': 2019,
                    'observations': 1,
                },
            ]
        )
        self.assertNotIn(('X', 'actual'), folded)
        self.assertEqual(sorted(t for _, t in folded), ['reported_reduction', 'target'])

    def test_sql_level_null_bounds_for_a_company_without_actuals(self):
        """The CASE expression, not just the fold: a company whose rows are all non-actual
        must come back with NULL bounds while keeping its observation count."""
        self.addCleanup(use_warehouse('edge'))
        # Leave the database as it was found, so a Postgres run is repeatable.
        self.addCleanup(self.drop_synthetic)
        with db.connect() as conn:
            conn.execute(
                "INSERT INTO dim_company (company_id, company_name, industry_id, is_food_company)"
                " VALUES ('COM999', 'Targets Only Co', NULL, 'False')"
            )
            conn.execute(
                'INSERT INTO fact_environment_metric (observation_id, company_id, metric_id,'
                ' year, measurement_type, value_qualifier) VALUES'
                " ('OBS-T1', 'COM999', NULL, 2030, 'target', 'eq'),"
                " ('OBS-T2', 'COM999', NULL, 2035, 'target', 'eq'),"
                " ('OBS-T3', 'COM999', NULL, 2040, 'target', 'eq'),"
                " ('OBS-T4', 'COM999', NULL, NULL, 'narrative', 'eq')"
            )
            conn.commit()
        catalog = server.catalog()
        row = next(r for r in catalog['company_stats'] if r['company_id'] == 'COM999')
        self.assertIsNone(row['first_actual_year'])
        self.assertIsNone(row['last_actual_year'])
        self.assertEqual(row['observations'], 4, 'every record still counts')
        self.assertEqual((row['first_year'], row['last_year']), (2030, 2040))
        types = {
            r['measurement_type']: r
            for r in catalog['company_measurement_type_years']
            if r['company_id'] == 'COM999'
        }
        self.assertEqual(types['target']['years'], [2030, 2035, 2040])
        self.assertEqual(types['narrative']['years'], [])
        self.assertEqual(types['narrative']['observations_without_year'], 1)
        self.assertEqual(catalog['summary']['observations'], TOTAL + 4)
        # The dataset-wide actual bounds must not move because of a company with no actuals.
        self.assertEqual(
            (catalog['summary']['first_actual_year'], catalog['summary']['last_actual_year']),
            ACTUAL_SPAN,
        )


if __name__ == '__main__':
    unittest.main(verbosity=2)
