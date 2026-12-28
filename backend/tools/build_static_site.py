#!/usr/bin/env python3
"""Render the whole deployment as static files: no server, no database, no runtime dependencies.

The dashboard is a provenance browser over a dataset of a couple of thousand rows. Nothing it
does needs a server at request time, and a serverless deployment would be actively worse --
``db.connect()`` opens a connection per call, which is fine for one long-lived process and
pathological for a function that cold-starts per request.

So the API is pre-rendered. Everything the frontend asks for is computed once here and written
as files the CDN can serve:

    index.html, check/, explore/, …   the public site, one directory per route
    site.css, site.js                 its stylesheet and the /explore search
    app/index.html, app/app.js, …     the dashboard, served from its own prefix
    tokens.css, brand/, images/       assets both surfaces share, at the paths both expect
    data/catalog.json                 the /api/catalog response
    data/observations/<company>.json  the fact table, sharded one file per company
    data/insights.json                the /api/insights response, unfiltered
    data/insights/<company>.json      the same response filtered to one company
    data/province-index.json          the /api/province-index response, the PGI reference data
    data/home.json                    the figures the public front page is rendered from
    data/search-index.json            pages the /explore search can return
    data/export/<table>.csv           what /api/export returns for each table

Two surfaces, one dataset. The public site at the root is pre-rendered HTML at clean URLs so a
shared link or a search result lands on a real page with its own title; ``public_site.py``
builds it. The dashboard keeps its hash routing under ``/app/``, unchanged -- it is the
deep-dive tool, reached from the public site rather than replacing it.

The two endpoints that take arbitrary parameters -- /api/metrics (filter, search, paginate)
and /api/company-metrics -- cannot be enumerated, so the frontend does that work itself over
the observation shards. ``frontend/static-api.js`` holds that logic and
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
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Directories under frontend/ that are not part of the dashboard bundle: its own test harness,
# and the public site's assets, which belong at the root rather than under /app/.
SKIP_DIRS = {'tests', '__pycache__', 'public'}

# Assets both surfaces load from the same absolute path. index.html already asks for
# /brand/icon.svg and dim_company.logo_path already reads /images/logos/..., so these have to
# sit at the root whatever else moves. tokens.css is copied to both places rather than shared
# by reference: style.css imports it relatively from /app/ and site.css absolutely from /.
SHARED_ASSETS = {'brand', 'images', 'tokens.css'}

# Where the dashboard lives once the public site owns the root.
APP_PREFIX = 'app'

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
SCRIPT_INJECTED = '    <script src="/app/static-api.js"></script>\n' + SCRIPT_ANCHOR

# The dashboard's own asset references, which are relative in the source because the Python
# backend serves it from the root. Deployed it answers at /app/, and the platform is
# configured with trailingSlash:false -- so a visitor arriving at /app (no slash) gets this
# document with a base of /, and every relative reference resolves to a file that is not
# there. Making them absolute removes the whole class of problem rather than depending on the
# slash surviving. style.css's own `@import url("tokens.css")` needs no help: a stylesheet's
# relative URL resolves against the stylesheet, not the document.
APP_ASSET_REFS = {
    '<link rel="stylesheet" href="style.css" />': '<link rel="stylesheet" href="/app/style.css" />',
    '<script src="i18n.js"></script>': '<script src="/app/i18n.js"></script>',
    '<script src="icons.js"></script>': '<script src="/app/icons.js"></script>',
    '<script src="overview.js"></script>': '<script src="/app/overview.js"></script>',
    SCRIPT_ANCHOR: '    <script src="/app/app.js"></script>',
}


def prepare_app_index(app_dir):
    """Inject the static adapter and absolutise the dashboard's asset references."""
    index = app_dir / 'index.html'
    html = index.read_text(encoding='utf-8')
    if html.count(SCRIPT_ANCHOR) != 1:
        raise ValueError(
            f'index.html must contain exactly one {SCRIPT_ANCHOR.strip()!r} to inject before'
        )
    # The injected tag points at /app/static-api.js, so it does not match the anchor again and
    # the loop below rewrites exactly the one remaining app.js reference.
    html = html.replace(SCRIPT_ANCHOR, SCRIPT_INJECTED)
    for source, absolute in APP_ASSET_REFS.items():
        if html.count(source) != 1:
            raise ValueError(f'index.html must contain exactly one {source!r} to rewrite')
        html = html.replace(source, absolute)
    index.write_text(html, encoding='utf-8')


def copy_frontend(out):
    """Dashboard to /app/, shared assets and the public site's own files to the root."""
    app_dir = out / APP_PREFIX
    app_dir.mkdir(parents=True, exist_ok=True)
    for item in sorted(FRONTEND.iterdir()):
        if item.name in SKIP_DIRS or item.name.startswith('.'):
            continue
        target_root = out if item.name in SHARED_ASSETS else app_dir
        if item.is_dir():
            shutil.copytree(item, target_root / item.name, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target_root / item.name)
    # style.css does `@import url("tokens.css")`, so the dashboard needs its own copy beside it.
    shutil.copy2(FRONTEND / 'tokens.css', app_dir / 'tokens.css')
    for item in sorted((FRONTEND / 'public').iterdir()):
        if item.name.startswith('.'):
            continue
        shutil.copy2(item, out / item.name)
    return app_dir


def write_json(path, payload):
    # Separators matter: the default ', ' / ': ' adds ~8% before compression for nothing.
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'
    )
    return path.stat().st_size


def shard_observations(out, observations):
    """One file per company, plus a manifest naming them.

    The whole fact table is 2.4 MB, and the dashboard pulled all of it to render a page about
    one company. Every company-scoped call -- /api/series, /api/company-metrics, and any
    /api/metrics with a company filter -- needs exactly one of these shards instead.

    The unfiltered case still needs them all, and static-api.js reassembles the global order
    rather than trusting concatenation. Its comparator is the one piece of ordering logic this
    split introduces, so test_static_parity.py checks it against the SQL's own ORDER BY.
    """
    by_company = {}
    for row in observations:
        company = row['company_id']
        if not company:
            # The shard name is the company id, so a row without one could not be addressed.
            # Fail the build rather than invent a bucket: nothing in the dataset does this,
            # and if something starts to, this is where it should become visible.
            raise ValueError(f'Observation {row["observation_id"]} has no company_id to shard on')
        by_company.setdefault(company, []).append(row)
    sizes = {}
    for company, rows in sorted(by_company.items()):
        sizes[company] = write_json(out / 'data' / 'observations' / (company + '.json'), rows)
    write_json(out / 'data' / 'observations' / 'index.json', sorted(by_company))
    return sizes


def resolve_base_url(explicit):
    """Absolute URLs are needed for canonical tags and the sitemap, so the host must be known.

    Vercel exposes the production host during the build, which is the right answer when it is
    there. Otherwise take SITE_URL, and fall back to the default deployment name so a local
    build still produces a well-formed sitemap rather than half-written tags.
    """
    if explicit:
        return explicit
    vercel = os.getenv('VERCEL_PROJECT_PRODUCTION_URL')
    if vercel:
        return 'https://' + vercel
    return os.getenv('SITE_URL') or 'https://vietgreen.vercel.app'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', default='dist', help='output directory (default: dist)')
    parser.add_argument(
        '--base-url',
        default=None,
        help='absolute site URL for canonical tags and sitemap.xml '
        '(default: $VERCEL_PROJECT_PRODUCTION_URL, then $SITE_URL)',
    )
    args = parser.parse_args(argv)

    out = (ROOT / args.out).resolve()
    if out == ROOT or FRONTEND in out.parents or out == FRONTEND:
        raise ValueError('Output cannot overwrite the repository or the frontend')
    if out.exists():
        shutil.rmtree(out)
    (out / 'data' / 'export').mkdir(parents=True)
    base_url = resolve_base_url(args.base_url)

    # A throwaway database so the real handlers can run unchanged. Never the dev one.
    with tempfile.TemporaryDirectory() as scratch:
        os.environ.pop('DATABASE_URL', None)
        os.environ['SQLITE_PATH'] = str(Path(scratch) / 'build.db')
        import db
        import public_site
        import server
        from insights import trend_insights

        counts = db.import_data()
        observations = db.query(ENRICH_SQL)
        insight_rows = trend_insights(db.query(INSIGHTS_SQL))
        payloads = {
            'catalog.json': server.catalog(),
            'insights.json': insight_rows,
            'province-index.json': db.query(server.PROVINCE_INDEX_SQL),
        }
        sizes = {name: write_json(out / 'data' / name, body) for name, body in payloads.items()}
        shards = shard_observations(out, observations)

        # The home page needs the whole ordered list; a company page needs one slice of it.
        # Writing both means a company page does not pull 95 KB to render three cards. The
        # filter is the handler's own -- `[x for x in result if x['company_id'] == ...]`.
        (out / 'data' / 'insights').mkdir()
        for company in sorted({row['company_id'] for row in insight_rows}):
            write_json(
                out / 'data' / 'insights' / (company + '.json'),
                [x for x in insight_rows if x['company_id'] == company],
            )

        for table in db.ORDER:
            text = export_csv(db.query('SELECT * FROM ' + table))
            (out / 'data' / 'export' / (table + '.csv')).write_text(text, encoding='utf-8')

        # The public site is rendered from the same database, by the same handlers, and
        # carries its own figures in the HTML -- so its front page needs no fetch at all.
        site, page_count = public_site.build(out, db, server, insight_rows, base_url)
        sizes['home.json'] = write_json(out / 'data' / 'home.json', site.home_payload())
        sizes['search-index.json'] = write_json(
            out / 'data' / 'search-index.json', site.search_index()
        )

    app_dir = copy_frontend(out)
    prepare_app_index(app_dir)

    print(f'wrote {out}  (base URL {base_url})')
    print(f'  {sum(counts.values()):,} rows across {len(counts)} tables')
    print(f'  {page_count} public pages at clean URLs, dashboard at /{APP_PREFIX}/')
    for name in sorted(sizes):
        print(f'  data/{name:<22} {sizes[name] / 1024:8.0f} KB')
    print(
        f'  data/observations/     {len(shards):3d} company shards, '
        f'largest {max(shards.values()) / 1024:.0f} KB, total {sum(shards.values()) / 1024:.0f} KB'
    )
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
