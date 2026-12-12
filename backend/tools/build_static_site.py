#!/usr/bin/env python3
"""Render the dashboard as a static site: no server, no database, no runtime dependencies.

The dashboard is a provenance browser over a dataset of a couple of thousand rows. Nothing it
does needs a server at request time, and a serverless deployment would be actively worse --
``db.connect()`` opens a connection per call, which is fine for one long-lived process and
pathological for a function that cold-starts per request.

So the API is pre-rendered. Everything the frontend asks for is computed once here and written
as files the CDN can serve:

    index.html, app.js, …          the frontend, copied verbatim
    data/catalog.json              the /api/catalog response
    data/observations.json         every fact row, enriched exactly as /api/metrics enriches
    data/insights.json             the /api/insights response, unfiltered
    data/province-index.json       the /api/province-index response, the PGI reference data
    data/insights/<company>.json   the same response filtered to one company
    data/export/<table>.csv        what /api/export returns for each table

The two endpoints that take arbitrary parameters -- /api/metrics (filter, search, paginate)
and /api/company-metrics -- cannot be enumerated, so the frontend does that work itself over
``observations.json``. ``frontend/static-api.js`` holds that logic and
``backend/tests/test_static_parity.py`` runs it against this module's filter for the same
queries, so the two cannot silently drift.

Nothing here reimplements the API. The build imports ``server.catalog``,
``insights.trend_insights`` and the same SQL the handlers use, and seeds a throwaway SQLite
database from backend/data to run them against. Same code, same results, computed early.

Stdlib only, on purpose: a hosting provider's build image can be relied on for Python itself
and not much else.

    python backend/tools/build_static_site.py            # writes dist/
    python backend/tools/build_static_site.py --out www  # somewhere else
"""

import argparse
import csv
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND = ROOT / 'backend'
FRONTEND = ROOT / 'frontend'
sys.path.insert(0, str(BACKEND))

# Directories under frontend/ that are the frontend's own test harness, not part of the site.
SKIP_DIRS = {'tests', '__pycache__'}

ENRICH_SQL = """
    SELECT f.*, m.metric_name_vi, m.category, u.unit_code, c.company_name,
           r.source_file, r.report_type, r.report_year
    FROM fact_environment_metric f
    LEFT JOIN dim_metric m ON m.metric_id=f.metric_id
    LEFT JOIN dim_unit u ON u.unit_id=f.unit_id
    LEFT JOIN dim_company c ON c.company_id=f.company_id
    LEFT JOIN dim_report r ON r.report_id=f.report_id
    ORDER BY f.year DESC, f.observation_id
"""

INSIGHTS_SQL = """
    SELECT f.*, m.metric_name_vi, u.unit_code, r.source_file
    FROM fact_environment_metric f
    LEFT JOIN dim_metric m ON m.metric_id=f.metric_id
    LEFT JOIN dim_unit u ON u.unit_id=f.unit_id
    LEFT JOIN dim_report r ON r.report_id=f.report_id
"""


def export_csv(rows):
    """Byte-for-byte what the /api/export handler returns, mitigation included."""
    buff = io.StringIO()
    buff.write('﻿')
    if rows:
        writer = csv.DictWriter(buff, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: "'" + value
                    if isinstance(value, str) and value.startswith(('=', '+', '-', '@'))
                    else value
                    for key, value in row.items()
                }
            )
    return buff.getvalue()


# app.js looks for window.STATIC_API. Only the built site provides it, so the tag is added
# here rather than in frontend/index.html -- served by the backend the app must use the real
# API, and a frontend that behaved differently depending on a file's presence would be worse.
SCRIPT_ANCHOR = '    <script src="app.js"></script>'
SCRIPT_INJECTED = '    <script src="static-api.js"></script>\n' + SCRIPT_ANCHOR


def inject_static_api(out):
    index = out / 'index.html'
    html = index.read_text(encoding='utf-8')
    if html.count(SCRIPT_ANCHOR) != 1:
        raise ValueError(
            f'index.html must contain exactly one {SCRIPT_ANCHOR.strip()!r} to inject before'
        )
    index.write_text(html.replace(SCRIPT_ANCHOR, SCRIPT_INJECTED), encoding='utf-8')


def copy_frontend(out):
    for item in sorted(FRONTEND.iterdir()):
        if item.name in SKIP_DIRS or item.name.startswith('.'):
            continue
        if item.is_dir():
            shutil.copytree(item, out / item.name, dirs_exist_ok=True)
        else:
            shutil.copy2(item, out / item.name)


def write_json(path, payload):
    # Separators matter: the default ', ' / ': ' adds ~8% before compression for nothing.
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'
    )
    return path.stat().st_size


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', default='dist', help='output directory (default: dist)')
    args = parser.parse_args(argv)

    out = (ROOT / args.out).resolve()
    if out == ROOT or FRONTEND in out.parents or out == FRONTEND:
        raise ValueError('Output cannot overwrite the repository or the frontend')
    if out.exists():
        shutil.rmtree(out)
    (out / 'data' / 'export').mkdir(parents=True)

    # A throwaway database so the real handlers can run unchanged. Never the dev one.
    with tempfile.TemporaryDirectory() as scratch:
        os.environ.pop('DATABASE_URL', None)
        os.environ['SQLITE_PATH'] = str(Path(scratch) / 'build.db')
        import db
        import server
        from insights import trend_insights

        counts = db.import_data()
        observations = db.query(ENRICH_SQL)
        payloads = {
            'catalog.json': server.catalog(),
            'observations.json': observations,
            'insights.json': trend_insights(db.query(INSIGHTS_SQL)),
            'province-index.json': db.query(server.PROVINCE_INDEX_SQL),
        }
        sizes = {name: write_json(out / 'data' / name, body) for name, body in payloads.items()}

        # The home page needs the whole ordered list; a company page needs one slice of it.
        # Writing both means a company page does not pull 95 KB to render three cards. The
        # filter is the handler's own -- `[x for x in result if x['company_id'] == ...]`.
        (out / 'data' / 'insights').mkdir()
        for company in sorted({row['company_id'] for row in payloads['insights.json']}):
            write_json(
                out / 'data' / 'insights' / (company + '.json'),
                [x for x in payloads['insights.json'] if x['company_id'] == company],
            )

        for table in db.ORDER:
            text = export_csv(db.query('SELECT * FROM ' + table))
            (out / 'data' / 'export' / (table + '.csv')).write_text(text, encoding='utf-8')

    copy_frontend(out)
    inject_static_api(out)

    print(f'wrote {out}')
    print(f'  {sum(counts.values()):,} rows across {len(counts)} tables')
    for name in sorted(sizes):
        print(f'  data/{name:<22} {sizes[name] / 1024:8.0f} KB')
    per_company = sorted((out / 'data' / 'insights').glob('*.json'))
    print(
        f'  data/insights/         {len(per_company):3d} per-company slices, '
        f'largest {max(f.stat().st_size for f in per_company) / 1024:.0f} KB'
    )
    print(f'  data/export/           {len(db.ORDER):3d} CSVs')
    total = sum(f.stat().st_size for f in out.rglob('*') if f.is_file())
    print(f'  {total / 1024 / 1024:.1f} MB on disk in total (images included)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
