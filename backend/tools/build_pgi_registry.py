#!/usr/bin/env python3
"""Project the Provincial Green Index onto dim_province, dim_pgi_component and the index fact.

Source of truth is ``backend/tools/source/pgi_provincial_index.csv``, extracted from VCCI's
three published PGI appendix workbooks (2022, 2023, 2024) by
``staging_pgi/build_pgi_provincial_index_raw.py`` in the data estate. openpyxl is not a runtime
dependency, so the workbooks are read once outside the repo and the flat CSV is committed --
the same split build_seed.py and build_ecolabel_registry.py use.

What the Provincial Green Index measures, and what it does not
---------------------------------------------------------------
PGI (Chỉ số Xanh cấp tỉnh) scores each of Vietnam's 63 provinces on environmental governance,
built from a survey of businesses operating there plus published ministry statistics. It is a
score for the *province*, not for any company in it. Nothing here says anything about a
company's own environmental performance, and the two must not be presented as if one explained
the other.

Why edition_year is an edition label and not a time axis
---------------------------------------------------------
VCCI rebuilt the instrument between editions. Indicator counts per component, read off the
workbooks themselves:

    component                      2022   2023   2024
    1. Minimizing risk                7     15     15
    2. Maintaining standards         10     13     11
    3. Environmental leadership      14     11     10
    4. Incentives and services       10      6      6

Every component changed between 2022 and 2023; components 2 and 3 changed again in 2024. The
scores move to match -- the median overall index runs 14.703 (2022) to 24.949 (2024), which is
the instrument changing, not provinces improving by 70% in two years.

So: comparing provinces *within* one edition is sound, and that is what the dashboard does.
Comparing one province *across* editions is not, and `indicator_count` sits on every fact row
to make that visible at the point of use. This data is deliberately kept out of the trend
insight path for the same reason -- `trend_insights()` fits a direction over a year axis, and
on PGI that direction would be an artefact of VCCI's methodology notes.

The 2023 edition publishes no overall index, only its four components, so component 0 is
absent for 2023 rather than reconstructed: the published overall is not the sum of the
published components (off by up to 0.148 in 2022), so summing would invent a number.

    python backend/tools/build_pgi_registry.py
    python backend/tools/build_pgi_registry.py --check   # report, write nothing
"""

import argparse
import csv
import io
import re
import sys
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
SOURCE = Path(__file__).resolve().parent / 'source' / 'pgi_provincial_index.csv'

PROVINCE = 'dim_province'
COMPONENT = 'dim_pgi_component'
INDEX = 'fact_province_green_index'

PROVINCE_FIELDS = ('province_id', 'province_name', 'province_name_en', 'region_vi', 'region_en')
COMPONENT_FIELDS = (
    'pgi_component_id',
    'component_number',
    'component_name_vi',
    'component_name_en',
)
INDEX_FIELDS = (
    'province_green_index_id',
    'province_id',
    'pgi_component_id',
    'edition_year',
    'score',
    'indicator_count',
    'source_file',
)

PROVINCE_COUNT = 63
EDITIONS = ('2022', '2023', '2024')

# Component names are VCCI's own, taken from the 2024 edition: the Vietnamese from the
# `Tổng hợp` headers, the English from that workbook's parallel English sheet titles. Earlier
# editions word some of them differently -- `component_label_as_printed` in the staging CSV
# keeps each edition's wording, and nothing here overwrites it.
COMPONENTS = {
    0: ('Chỉ số Xanh cấp tỉnh (chưa có trọng số)', 'Provincial Green Index (unweighted)'),
    1: ('Giảm thiểu ô nhiễm môi trường và thiên tai', 'Minimizing Risk'),
    2: ('Đảm bảo tuân thủ', 'Maintaining Standards'),
    3: ('Thúc đẩy thực hành Xanh', 'Environmental Leadership'),
    4: ('Chính sách khuyến khích và dịch vụ hỗ trợ', 'Environmental Incentives'),
}


def unaccent(value):
    # Đ/đ carry no combining mark, so NFD leaves them whole and they need replacing by hand.
    stripped = ''.join(
        c for c in unicodedata.normalize('NFD', value) if not unicodedata.combining(c)
    )
    return re.sub(r'[^a-z]', '', stripped.replace('Đ', 'D').replace('đ', 'd').lower())


def read():
    with SOURCE.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError('empty source: ' + str(SOURCE))
    return rows


def build_provinces(rows):
    """One row per province. Name, English name and region must agree across all editions."""
    seen = {}
    for row in rows:
        name = row['province_name']
        fields = (row['province_name_en'], row['region_vi'], row['region_en'])
        if name in seen and seen[name] != fields:
            raise ValueError(f'{name} described two ways: {seen[name]} vs {fields}')
        seen[name] = fields
    if len(seen) != PROVINCE_COUNT:
        raise ValueError(f'expected {PROVINCE_COUNT} provinces, got {len(seen)}')
    out = []
    # Sorted on the unaccented name so the ids do not depend on a collation setting anywhere.
    for number, name in enumerate(sorted(seen, key=unaccent), start=1):
        name_en, region_vi, region_en = seen[name]
        out.append(
            {
                'province_id': 'PRV%03d' % number,
                'province_name': name,
                'province_name_en': name_en,
                'region_vi': region_vi,
                'region_en': region_en,
            }
        )
    return out


def build_components(rows):
    numbers = sorted({int(row['component_number']) for row in rows})
    if numbers != sorted(COMPONENTS):
        raise ValueError(f'source has components {numbers}, expected {sorted(COMPONENTS)}')
    return [
        {
            'pgi_component_id': 'PGC%03d' % number,
            'component_number': str(number),
            'component_name_vi': COMPONENTS[number][0],
            'component_name_en': COMPONENTS[number][1],
        }
        for number in numbers
    ]


def build_index(rows, provinces, components):
    province_id = {row['province_name']: row['province_id'] for row in provinces}
    component_id = {int(row['component_number']): row['pgi_component_id'] for row in components}
    out = []
    for row in sorted(
        rows,
        key=lambda r: (
            r['edition_year'],
            unaccent(r['province_name']),
            int(r['component_number']),
        ),
    ):
        if row['edition_year'] not in EDITIONS:
            raise ValueError('unexpected edition: ' + row['edition_year'])
        out.append(
            {
                'province_green_index_id': '',
                'province_id': province_id[row['province_name']],
                'pgi_component_id': component_id[int(row['component_number'])],
                'edition_year': row['edition_year'],
                'score': row['score'],
                'indicator_count': row['indicator_count'],
                'source_file': row['source_file'],
            }
        )
    for number, row in enumerate(out, start=1):
        row['province_green_index_id'] = 'PGI%04d' % number
    return out


def check(index, provinces):
    # Exactly one score per province per component per edition, and 2023 publishes no overall.
    expected = {'2022': 5, '2023': 4, '2024': 5}
    for edition, per in expected.items():
        got = len([r for r in index if r['edition_year'] == edition])
        if got != per * PROVINCE_COUNT:
            raise ValueError(f'{edition}: expected {per * PROVINCE_COUNT} rows, got {got}')
    overall = {r['edition_year'] for r in index if r['pgi_component_id'] == 'PGC000'}
    if overall != {'2022', '2024'}:
        raise ValueError(f'overall index present for {sorted(overall)}, expected 2022 and 2024')
    seen = set()
    for row in index:
        key = (row['edition_year'], row['province_id'], row['pgi_component_id'])
        if key in seen:
            raise ValueError(f'duplicate {key}')
        seen.add(key)
    for row in index:
        score = float(row['score'])
        if not 0 <= score <= 100:
            raise ValueError(f'score out of range: {row}')
    # indicator_count is a property of (edition, component); drift means the source is wrong.
    counts = {}
    for row in index:
        if row['pgi_component_id'] == 'PGC000':
            if row['indicator_count']:
                raise ValueError('the overall index has no indicator count of its own')
            continue
        counts.setdefault((row['edition_year'], row['pgi_component_id']), set()).add(
            row['indicator_count']
        )
    for key, values in sorted(counts.items()):
        if len(values) != 1:
            raise ValueError(f'inconsistent indicator_count for {key}: {sorted(values)}')
    if len({r['province_id'] for r in index}) != len(provinces):
        raise ValueError('some province carries no scores')
    return counts


def write(name, fields, rows):
    with io.open(DATA / (name + '.csv'), 'w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true', help='report without writing')
    args = parser.parse_args(argv)

    rows = read()
    provinces = build_provinces(rows)
    components = build_components(rows)
    index = build_index(rows, provinces, components)
    counts = check(index, provinces)

    print(f'{PROVINCE:30s} {len(provinces):4d} provinces')
    regions = {}
    for row in provinces:
        regions[row['region_en']] = regions.get(row['region_en'], 0) + 1
    for region, total in sorted(regions.items()):
        print(f'  {region:34s} {total:3d}')
    print(f'{COMPONENT:30s} {len(components):4d} components')
    print(f'{INDEX:30s} {len(index):4d} scores')
    print('  indicator counts   ' + '   '.join(EDITIONS))
    for component in components:
        if component['component_number'] == '0':
            continue
        cells = '  '.join(
            f'{next(iter(counts[(e, component["pgi_component_id"])])):>5}' for e in EDITIONS
        )
        print(f'    component {component["component_number"]}      {cells}')

    if args.check:
        print('check only, nothing written')
        return 0
    write(PROVINCE, PROVINCE_FIELDS, provinces)
    write(COMPONENT, COMPONENT_FIELDS, components)
    write(INDEX, INDEX_FIELDS, index)
    for name in (PROVINCE, COMPONENT, INDEX):
        print('wrote ' + str(DATA / (name + '.csv')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
