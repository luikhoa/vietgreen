#!/usr/bin/env python3
"""Project the flat 30-column observation table onto the star schema in backend/data.

The flat CSV produced by the external merge tool (``vietgreen_environment_pipeline.py``) is
the source of truth for environmental observations. This script derives
``fact_environment_metric`` and its four dimensions from it.

Dimensions are *extended*, never rebuilt: surrogate ids and the curated
``dim_metric.metric_name_vi`` labels encode decisions the flat data does not contain, so they
are read from the committed CSVs and only minted for natural keys that do not appear yet.
Everything else -- the fact table, the derived variant counts, row ordering -- is recomputed,
so running this against an unchanged flat CSV must reproduce the committed seed byte for byte.

Product-side tables are never touched.

    python backend/tools/build_seed.py             # regenerate from the committed source
    python backend/tools/build_seed.py --check      # report, write nothing
    python backend/tools/build_seed.py <flat.csv>   # use a different flat table
"""

import argparse
import collections
import csv
import io
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
SOURCE = Path(__file__).resolve().parent / 'source' / 'environment_metrics_ingest_updated.csv'

# dim_company is the one file written without a BOM; the rest carry one.
NO_BOM = {'dim_company'}

KEY = ('company', 'entity', 'boundary', 'metric_id', 'year', 'unit', 'measurement_type')

FACT_FIELDS = (
    'observation_id',
    'record_id',
    'company_id',
    'metric_id',
    'unit_id',
    'report_id',
    'source_metric_name_vi',
    'entity',
    'boundary',
    'year',
    'value',
    'value_qualifier',
    'measurement_type',
    'is_aggregate',
    'source_page_pdf',
    'source_page_printed',
    'raw_value',
    'source_value',
    'source_unit',
    'extraction_method',
    'review_status',
    'quality_flags',
    'note',
    'source_count',
    'selection_rule',
)

# Labels for metric_ids whose observations disagree on metric_name_vi. The committed seed was
# curated by hand, so a new multi-variant metric needs an explicit decision recorded here
# rather than an arbitrary pick. See docs/SEED_REBUILD.md.
CURATED_NAMES = {
    'annual_electricity_consumption': 'Điện tiêu thụ năm',
    'electricity_intensity_milk': 'Tỷ lệ cường độ năng lượng điện tại trang trại và nhà máy sữa',
}


def read(path, encoding='utf-8-sig'):
    with io.open(path, encoding=encoding, newline='') as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def write(name, fields, rows):
    encoding = 'utf-8' if name in NO_BOM else 'utf-8-sig'
    # All five files are CRLF (csv's default lineterminator); dim_company alone has no BOM.
    with io.open(DATA / (name + '.csv'), 'w', encoding=encoding, newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def next_id(existing, prefix, width):
    used = [int(value[len(prefix) :]) for value in existing if value.startswith(prefix)]
    number = max(used, default=0)
    while True:
        number += 1
        yield f'{prefix}{number:0{width}d}'


def pick_name(metric_id, names):
    """Canonical label for a metric. Unambiguous when there is only one variant."""
    if len(names) == 1:
        return next(iter(names))
    if metric_id in CURATED_NAMES:
        chosen = CURATED_NAMES[metric_id]
        if chosen not in names:
            raise ValueError(f'Curated name for {metric_id} is not an observed variant: {chosen}')
        return chosen
    raise ValueError(
        f'{metric_id} has {len(names)} name variants and no curated label. Decide one and add '
        f'it to CURATED_NAMES: {sorted(names)}'
    )


def build(flat):
    """Return {table_name: (fields, rows)} for the five environment tables."""
    industry_fields, industries = read(DATA / 'dim_industry.csv')
    company_fields, companies = read(DATA / 'dim_company.csv')
    unit_fields, units = read(DATA / 'dim_unit.csv')
    metric_fields, metrics = read(DATA / 'dim_metric.csv')
    report_fields, reports = read(DATA / 'dim_report.csv')

    industry_by_code = {row['industry_code']: row['industry_id'] for row in industries}

    # --- dim_company: keep established ids, append unseen companies ---
    company_id = {row['company_name']: row['company_id'] for row in companies}
    company_row = {row['company_name']: row for row in companies}
    mint_company = next_id(company_id.values(), 'COM', 3)
    for name in sorted({row['company'] for row in flat}):
        if name in company_id:
            continue
        sample = next(row for row in flat if row['company'] == name)
        industry = industry_by_code.get(sample['industry'])
        if not industry:
            raise ValueError(f'Unknown industry {sample["industry"]!r} for company {name!r}')
        new = next(mint_company)
        company_id[name] = new
        company_row[name] = {
            'company_id': new,
            'company_name': name,
            'industry_id': industry,
            'is_food_company': 'TRUE' if sample['is_food_company'].lower() == 'true' else 'FALSE',
            'logo_path': f'/images/logos/{new}.png',
        }
    companies_out = sorted(company_row.values(), key=lambda row: row['company_name'])

    # --- dim_unit: keep established ids, append unseen codes ---
    unit_id = {row['unit_code']: row['unit_id'] for row in units}
    mint_unit = next_id(unit_id.values(), 'UNIT', 3)
    for code in sorted({row['unit'] for row in flat if row['unit']}):
        # Mint only for codes not already established; setdefault would burn an id per row.
        if code not in unit_id:
            unit_id[code] = next(mint_unit)
    units_out = [
        {'unit_id': unit_id[code], 'unit_code': code, 'unit_name': code} for code in sorted(unit_id)
    ]

    # --- dim_report: keep established ids, append unseen source files ---
    report_id = {(row['company_id'], row['source_file']): row['report_id'] for row in reports}
    report_row = {(row['company_id'], row['source_file']): row for row in reports}
    mint_report = next_id(report_id.values(), 'RPT', 3)
    for row in flat:
        key = (company_id[row['company']], row['source_file'])
        if key in report_id:
            continue
        new = next(mint_report)
        report_id[key] = new
        report_row[key] = {
            'report_id': new,
            'company_id': key[0],
            'report_type': row['report_type'],
            'report_year': row['report_year'],
            'source_file': row['source_file'],
        }
    reports_out = sorted(report_row.values(), key=lambda row: int(row['report_id'][3:]))

    # --- dim_metric: ids are natural keys; counts are recomputed from the flat data ---
    grouped = collections.defaultdict(list)
    for row in flat:
        grouped[row['metric_id']].append(row)
    existing_name = {row['metric_id']: row['metric_name_vi'] for row in metrics}
    # metric_name_en is an EDITORIAL translation, not a value any source document
    # attests. It therefore follows the same rule as the curated metric_name_vi: read
    # from the committed seed, never derived, never regenerated. A metric that arrives
    # in a new batch gets an empty cell for a human to fill.
    existing_name_en = {row['metric_id']: row.get('metric_name_en', '') for row in metrics}
    metrics_out = []
    for metric_id in sorted(grouped):
        rows = grouped[metric_id]
        names = {row['metric_name_vi'] for row in rows}
        unit_codes = {row['unit'] for row in rows}
        categories = {row['category'] for row in rows}
        if len(categories) != 1:
            raise ValueError(f'{metric_id} spans several categories: {sorted(categories)}')
        # A label already curated in the committed seed is authoritative and never re-picked.
        name = existing_name.get(metric_id) or pick_name(metric_id, names)
        if name not in names:
            raise ValueError(f'Committed label for {metric_id} is no longer observed: {name!r}')
        single = next(iter(unit_codes)) if len(unit_codes) == 1 else None
        metrics_out.append(
            {
                'metric_id': metric_id,
                'metric_name_vi': name,
                'metric_name_en': existing_name_en.get(metric_id, ''),
                'category': next(iter(categories)),
                'default_unit_id': unit_id[single] if single else '',
                'name_variant_count': str(len(names)),
                'unit_variant_count': str(len(unit_codes)),
                'needs_review': 'true' if len(names) > 1 or len(unit_codes) > 1 else 'false',
            }
        )

    # --- fact_environment_metric: fully derived ---
    category_of = {row['metric_id']: row['category'] for row in metrics_out}
    fact_out = []
    for row in flat:
        cid = company_id[row['company']]
        fact_out.append(
            {
                'observation_id': row['observation_id'],
                'record_id': row['record_id'],
                'company_id': cid,
                'metric_id': row['metric_id'],
                'unit_id': unit_id[row['unit']] if row['unit'] else '',
                'report_id': report_id[(cid, row['source_file'])],
                'source_metric_name_vi': row['metric_name_vi'],
                'entity': row['entity'],
                'boundary': row['boundary'],
                'year': row['year'],
                'value': row['value'],
                'value_qualifier': row['value_qualifier'],
                'measurement_type': row['measurement_type'],
                'is_aggregate': row['is_aggregate'],
                'source_page_pdf': row['source_page_pdf'],
                'source_page_printed': row['source_page_printed'],
                'raw_value': row['raw_value'],
                'source_value': row['source_value'],
                'source_unit': row['source_unit'],
                'extraction_method': row['extraction_method'],
                'review_status': row['review_status'],
                'quality_flags': row['quality_flags'],
                'note': row['note'],
                'source_count': row['source_count'],
                'selection_rule': row['selection_rule'],
            }
        )
    # The flat table's own sort leaves ties, and the merge tool resolves them by iterating a
    # set union, so its tie order is not stable between runs. Impose a total order here instead
    # of inheriting that: measurement_type then observation_id makes the output reproducible.
    fact_out.sort(
        key=lambda row: (
            row['company_id'],
            row['entity'],
            row['boundary'],
            category_of[row['metric_id']],
            row['metric_id'],
            int(row['year']),
            row['measurement_type'],
            row['observation_id'],
        )
    )

    return {
        'dim_company': (company_fields, companies_out),
        'dim_unit': (unit_fields, units_out),
        'dim_metric': (metric_fields, metrics_out),
        'dim_report': (report_fields, reports_out),
        'fact_environment_metric': (list(FACT_FIELDS), fact_out),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'flat',
        type=Path,
        nargs='?',
        default=SOURCE,
        help='flat 30-column observation CSV (default: the committed source)',
    )
    parser.add_argument(
        '--check', action='store_true', help='report row counts without writing files'
    )
    args = parser.parse_args(argv)

    fields, flat = read(args.flat)
    missing = set(KEY + ('observation_id', 'record_id', 'value')) - set(fields or ())
    if missing:
        raise ValueError(f'{args.flat}: missing columns {sorted(missing)}')
    ids = [row['observation_id'] for row in flat]
    if len(set(ids)) != len(ids):
        raise ValueError('flat CSV contains duplicate observation_id')

    tables = build(flat)
    for name, (table_fields, rows) in tables.items():
        if table_fields != list(tables[name][0]):
            raise ValueError('header drift: ' + name)
        print(f'{name:28s} {len(rows):5d} rows')
        if not args.check:
            write(name, table_fields, rows)
    print('wrote to ' + str(DATA) if not args.check else 'check only, nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
