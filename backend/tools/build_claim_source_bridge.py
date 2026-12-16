#!/usr/bin/env python3
"""Derive ``bridge_claim_source`` -- the missing join from a claim to the source that backs it.

``fact_product_sustainability_claim.claim_status`` is free prose ("supported by official
product page"). ``bridge_product_source`` links a *product* to its sources. Nothing linked a
*claim* to a *source*, so the dataset could show that a product had evidence without being
able to say which evidence supported which claim -- the exact gap this project exists to
close.

The prose does carry the answer: each status names a kind of document, and that kind matches
the ``source_type`` of exactly one source already attached to the claim's product. This
script resolves that match and writes it down as a table.

Two things worth knowing about the result:

* Resolving via the prose is not the same as "take the product's PRIMARY source". For 2 of
  the 20 claims the prose points at the SECONDARY one, so the shortcut would be 10% wrong.
* ``support_level`` records whether the backing source is the company's own publication or an
  independent one. Today every claim resolves to SELF_DECLARED.

Inputs and output all live in backend/data; the inputs are never rewritten. Running this
against unchanged inputs must reproduce the committed file byte for byte.

    python backend/tools/build_claim_source_bridge.py           # regenerate
    python backend/tools/build_claim_source_bridge.py --check    # report, write nothing
"""

import argparse
import csv
import io
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
OUTPUT = 'bridge_claim_source'
INPUTS = ('fact_product_sustainability_claim', 'bridge_product_source', 'dim_source')

FIELDS = ('claim_source_id', 'claim_id', 'source_id', 'support_level', 'match_basis')

# Each claim_status prose names a kind of document. Spell out which dim_source.source_type
# values that prose is allowed to name, rather than fuzzy-matching words: there are four
# variants in the data and an unlisted one must fail loudly, not resolve to something close.
STATUS_SOURCE_TYPES = {
    'supported by official product page': {
        'Official product page',
        'Official product portal',
    },
    'supported by official Minh Phu article': {'Official company article'},
    'supported by official business-areas page': {'Official business-areas page'},
    'supported by official sustainability report': {'Official sustainability report'},
}

# Who published the backing document. 'Official ...' is the subject company's own word about
# itself; 'Independent ...' is someone else's. An unseen prefix raises rather than defaulting,
# so a new source_type cannot be silently graded as verified.
SUPPORT_LEVEL = {'Official': 'SELF_DECLARED', 'Independent': 'THIRD_PARTY'}

MATCH_BASIS = 'CLAIM_STATUS_NAMES_SOURCE_TYPE'


def read(name):
    with io.open(DATA / (name + '.csv'), encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def support_level(source_type):
    level = SUPPORT_LEVEL.get(source_type.split(' ', 1)[0])
    if level is None:
        raise ValueError(
            f'Cannot grade source_type {source_type!r}: expected it to start with one of '
            f'{sorted(SUPPORT_LEVEL)}. Classify it explicitly instead of guessing.'
        )
    return level


def build(claims, product_source, dim_source):
    source_type = {row['source_id']: row['source_type'] for row in dim_source}
    by_product = {}
    for row in product_source:
        by_product.setdefault(row['product_id'], []).append(row['source_id'])

    rows = []
    for claim in claims:
        allowed = STATUS_SOURCE_TYPES.get(claim['claim_status'])
        if allowed is None:
            raise ValueError(
                f'{claim["claim_id"]}: claim_status {claim["claim_status"]!r} is not in '
                'STATUS_SOURCE_TYPES. Add it there with the source types it may name.'
            )
        matches = [
            source_id
            for source_id in by_product.get(claim['product_id'], [])
            if source_type[source_id] in allowed
        ]
        if not matches:
            raise ValueError(
                f'{claim["claim_id"]}: no source on product {claim["product_id"]} has a '
                f'source_type in {sorted(allowed)}. The claim names evidence the dataset '
                'does not hold.'
            )
        if len(matches) > 1:
            raise ValueError(
                f'{claim["claim_id"]}: claim_status matches {len(matches)} sources '
                f'{sorted(matches)}. The prose cannot pick between them; record the link by '
                'hand instead of deriving it.'
            )
        matches = sorted(matches, key=lambda s: s != by_product[claim['product_id']][0])
        rows.append(
            {
                'claim_id': claim['claim_id'],
                'source_id': matches[0],
                'support_level': support_level(source_type[matches[0]]),
                'match_basis': MATCH_BASIS,
            }
        )

    rows.sort(key=lambda row: (row['claim_id'], row['source_id']))
    for number, row in enumerate(rows, start=1):
        row['claim_source_id'] = 'CLMSRC%04d' % number
    return rows


def write(rows):
    if OUTPUT in INPUTS:
        raise ValueError('Output cannot overwrite an input')
    with io.open(DATA / (OUTPUT + '.csv'), 'w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(FIELDS))
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        '--check', action='store_true', help='report row counts without writing files'
    )
    args = parser.parse_args(argv)

    rows = build(*(read(name) for name in INPUTS))
    levels = {}
    for row in rows:
        levels[row['support_level']] = levels.get(row['support_level'], 0) + 1
    print(f'{OUTPUT:28s} {len(rows):5d} rows')
    for level in sorted(levels):
        print(f'  {level:26s} {levels[level]:5d}')
    if args.check:
        print('check only, nothing written')
        return 0
    write(rows)
    print('wrote to ' + str(DATA / (OUTPUT + '.csv')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
