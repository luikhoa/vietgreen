#!/usr/bin/env python3
"""Project the Vietnam Ecolabel register onto ``dim_ecolabel_certificate``.

Source of truth is ``backend/tools/source/nstvn_ecolabel_register.csv``, extracted from the
ministry's own register (`Danh_muc_Nhan_sinh_thai_2024_2025.pdf`) by
`staging_ecolabel/build_nstvn_register_raw.py` in the data estate. pdfplumber is not a runtime
dependency, so the PDF is parsed once outside the repo and the flat CSV is committed -- the
same split build_seed.py uses.

Why this table exists, and why it joins to nothing
---------------------------------------------------
Nhãn sinh thái Việt Nam is the only third-party environmental certification in this project's
reach: every other source is a company publishing about itself. Holding the register makes
``bridge_claim_source.support_level = THIRD_PARTY`` a state the data could actually reach
rather than a branch that exists only in code.

It is deliberately standalone -- no foreign key to dim_company or dim_product, because there
is no overlap to model. All 13 certificates are plastic packaging held by packaging and
plastics manufacturers, and none of the 7 companies studied here appears in it. That absence
is the finding, not a gap in the extraction: as of the ministry's July 2025 register, the
national ecolabel does not cover food and beverage at all, so none of the 20 green claims in
this dataset could be backed by it even in principle.

``dim_certification`` is left untouched. It means "schemes the products in this study hold",
and adding an unheld scheme to it would change that meaning and the counts drawn from it.

    python backend/tools/build_ecolabel_registry.py
    python backend/tools/build_ecolabel_registry.py --check   # report, write nothing
"""

import argparse
import csv
import io
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
SOURCE = Path(__file__).resolve().parent / 'source' / 'nstvn_ecolabel_register.csv'
OUTPUT = 'dim_ecolabel_certificate'

FIELDS = (
    'ecolabel_certificate_id',
    'certificate_code',
    'product_name',
    'holder_name',
    'certified_material',
    'decision_number',
    'decision_date',
    'issuing_body',
    'valid_until',
    'holder_address',
    'source_file',
)

# Column names carried straight through from the flat register.
PASSTHROUGH = (
    'certificate_code',
    'holder_name',
    'certified_material',
    'decision_number',
    'decision_date',
    'issuing_body',
    'valid_until',
    'holder_address',
    'source_file',
)

ISSUING_BODIES = {
    # The ministry was renamed mid-register in 2025; both names are kept as printed.
    'BTNMT': 'Bộ Tài nguyên và Môi trường',
    'BNNMT': 'Bộ Nông nghiệp và Môi trường',
}


def read():
    with io.open(SOURCE, encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def build(register):
    rows = []
    for row in sorted(register, key=lambda r: r['certificate_code']):
        if row['issuing_body'] not in ISSUING_BODIES:
            raise ValueError(
                f'{row["certificate_code"]}: unknown issuing body {row["issuing_body"]!r}. '
                f'Add it to ISSUING_BODIES rather than letting it through unrecognised.'
            )
        if row['valid_until'] <= row['decision_date']:
            raise ValueError(
                f'{row["certificate_code"]}: valid_until {row["valid_until"]} is not after '
                f'decision_date {row["decision_date"]}'
            )
        out = {key: row[key] for key in PASSTHROUGH}
        out['product_name'] = row['product_name_as_printed']
        rows.append(out)

    codes = [r['certificate_code'] for r in rows]
    if len(set(codes)) != len(codes):
        raise ValueError('duplicate certificate_code in the register')
    for number, row in enumerate(rows, start=1):
        row['ecolabel_certificate_id'] = 'ECO%03d' % number
    return rows


def write(rows):
    with io.open(DATA / (OUTPUT + '.csv'), 'w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(FIELDS))
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true', help='report without writing')
    args = parser.parse_args(argv)

    rows = build(read())
    print(f'{OUTPUT:30s} {len(rows):3d} certificates')
    years = sorted({r['decision_date'][:4] for r in rows})
    for year in years:
        print(f'  {year}  {sum(1 for r in rows if r["decision_date"].startswith(year)):3d}')
    print(f'  holders   {len({r["holder_name"] for r in rows}):3d}')
    if args.check:
        print('check only, nothing written')
        return 0
    write(rows)
    print('wrote ' + str(DATA / (OUTPUT + '.csv')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
