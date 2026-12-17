# VietGreen

[![CI](https://github.com/luikhoa/vietgreen/actions/workflows/ci.yml/badge.svg)](https://github.com/luikhoa/vietgreen/actions/workflows/ci.yml)

A research instrument for sustainability reporting: a dashboard over environmental metrics, product certifications, and awards for a set of companies, backed by an evidence pipeline that ingests and validates source documents.

## Structure

```
backend/    Python API (stdlib http.server), SQLite/Postgres data layer, and the ingestion pipeline
  server.py, db.py, insights.py
  tools/      the builders; build_static_site.py + public_site.py produce the deployed site
  pipeline/   source registry, extraction, dbt models, Airflow DAG
  data/       seed CSVs (dimensions, facts, bridges)
  tests/      unit + integration tests; tests/e2e/ needs a running server
frontend/   static UI served by the backend (no build step)
  index.html, app.js, overview.js, style.css, brand/, images/   the dashboard, deployed at /app/
  public/     site.css, site.js -- the public site's own assets, deployed at the root
  tests/      JS logic tests + Playwright browser checks (need a running stack)
docs/       design rationale, UI/UX audit, brand concepts, data provenance notes
```

## Run it

```
cp .env.example .env   # set POSTGRES_PASSWORD etc.
docker compose up web db
```

Add `--profile pipeline` to also bring up `minio` and `airflow` for the ingestion pipeline.

## Local development

Set up a virtual environment (gitignored) for running the backend and tests outside Docker:

```
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
```

Then a quick preview without Docker (SQLite, no Postgres needed):

```
cd backend && ../.venv/bin/python server.py
```

Note the Python version skew: local development uses whatever `python3` you have, the web
image is `python:3.12-slim`, and the pipeline image is Airflow on Python 3.11.

## Tests

Runnable locally, no services required:

```
.venv/bin/python backend/tests/test_smoke.py              # SQLite integration, 6 tests
.venv/bin/python backend/tests/test_insights.py           # pure logic, 2 tests
.venv/bin/python backend/tests/test_pgi_registry.py       # PGI projection, 18 tests
node frontend/tests/test_overview.js                      # run from repo root
cd backend && ../.venv/bin/python -m unittest pipeline.tests.test_processing   # 5 tests
```

Require a running stack (`docker compose up -d`):

```
BASE_URL=http://localhost:8000 .venv/bin/python backend/tests/e2e/http_smoke.py
.venv/bin/python frontend/tests/browser_smoke.py          # Playwright, see frontend/tests/Dockerfile
```

Require the pipeline profile as well (`docker compose --profile pipeline up -d`), after a
pipeline run has published evidence:

```
VIETGREEN_PIPELINE=1 BASE_URL=http://localhost:8000 \
  .venv/bin/python backend/tests/e2e/http_smoke.py       # adds the published-evidence check
VIETGREEN_ISOLATED_TEST=1 ...  backend/pipeline/tests/failure_recovery.py   # destructive; isolated stack only
```

Without `VIETGREEN_PIPELINE=1`, `http_smoke.py` skips its published-evidence check rather than
failing: `pipeline_document_evidence` is created by the optional pipeline, so on a core stack
`/api/catalog` correctly returns an empty `pipeline_documents` list.

Pipeline tests import `pipeline.*` absolutely, so they need `backend/` as the working
directory (or on `PYTHONPATH`) — the same arrangement the Airflow image uses.

### Deploying it

`vercel.json` runs the build above and serves `dist/`. There is **no Python at runtime** — no
serverless functions, no `api/` directory, no database. The repo is a static site as far as
the platform is concerned.

Two things are needed to keep it that way, because the repository also contains a full Docker
development stack:

1. **`.vercelignore` excludes the service markers.** Vercel's import scan reads a
   `Dockerfile`, a `requirements.txt` or a Compose file as evidence of a deployable service,
   and without this it offers `backend/` and `backend/pipeline/` as separate Python apps.
   The file excludes those markers and nothing the build reads; the build imports only
   `db.py`, `insights.py`, `server.py` and `tools/public_site.py`, which are pure standard
   library.
2. **Set Root Directory to the repository root** on the import screen, and leave Framework
   Preset as _Other_ (`vercel.json` already pins `"framework": null`). If Vercel offers a
   subdirectory as the project root, that is the misdetection, not a hint to follow.

No environment variables are required. `DATABASE_URL` is explicitly unset by the build, so
even if one is configured for another purpose the build still reads `backend/data`.

`vercel.json` also sets, and each one matters:

- **`cleanUrls` and `trailingSlash: false`** — one canonical spelling per route, matching the
  `<link rel="canonical">` each page carries. Without a single spelling the same page is
  indexable at two addresses.
- **A Content-Security-Policy** of `default-src 'self'` with `script-src 'self'`. Nothing is
  loaded from a CDN, so this costs nothing — but it does mean **no inline event handlers in
  markup**: `app.js` attaches its Retry listener in JavaScript for exactly this reason. Add an
  `onclick="…"` attribute and it will silently not fire on the deployed site. `style-src`
  keeps `'unsafe-inline'` because both surfaces set data-driven bar widths as `style`
  attributes.
- **Immutable caching for `/brand/` and `/images/`**, with `/data/` left on
  `must-revalidate` so a rebuild is picked up immediately.

The build reads `$VERCEL_PROJECT_PRODUCTION_URL` for the absolute URLs in canonical tags and
`sitemap.xml`, falling back to `$SITE_URL` and then to the default deployment host. **Set a
custom domain and the tags follow it automatically**; nothing needs editing.

## Provincial reference data

`dim_province`, `dim_pgi_component` and `fact_province_green_index` hold VCCI's Provincial
Green Index for all 63 provinces across the 2022, 2023 and 2024 editions. It scores provincial
governments, not companies, and is **not** joined to the companies in this dataset — the
annual reports publish lists of legal entities rather than lists of production sites, so the
link could not be sourced evenly enough to publish. The editions are also not a time series:
VCCI rebuilt the indicator set between them, so comparing one province across editions mostly
measures the methodology changing.

Both points, the extraction, and the shape a bridge would need are in
[docs/PROVINCIAL_GREEN_INDEX.md](docs/PROVINCIAL_GREEN_INDEX.md).

## Module scope

Of the six modules in the originating vision document, two are **formally descoped**: the
Green Consumption Observatory (Module 3) and the Green AI Assistant (Module 6). Both are
withdrawn rather than deferred, on methodological grounds —
[docs/SCOPE.md](docs/SCOPE.md) is the authoritative record and states the status of all six.

## Static deployment

The whole deployment builds to static files with no server and no database:

```bash
python3 backend/tools/build_static_site.py                 # writes dist/
python3 backend/tools/build_static_site.py --out /tmp/www  # somewhere else
python3 backend/tools/build_static_site.py --base-url https://example.org
```

It produces **two surfaces over one dataset**:

| Surface     | Where   | What it is                                                                                                             |
| ----------- | ------- | ---------------------------------------------------------------------------------------------------------------------- |
| Public site | `/`     | Pre-rendered HTML, one directory per route, responsive from phone to desktop. Built by `backend/tools/public_site.py`. |
| Dashboard   | `/app/` | The existing hash-routed single page, unchanged. Reached from the public site.                                         |

The public site exists because a hash-routed app cannot be a search result or a shared link:
every route is the same document with the same title. So each public route is written as a
real file with its own `<title>`, description, canonical URL and content — 74 pages, including
one per company, per product and per claim — plus `sitemap.xml` and a `robots.txt` that keeps
`/app/` out of the index. Nothing on the public front page is fetched at runtime; the figures
are rendered into the HTML from the same query results that produce `data/home.json`.

Every API response is pre-rendered by the same functions that serve it live — the build seeds
a throwaway SQLite database from `backend/data`, then calls `server.catalog()` and
`insights.trend_insights()` directly, so there is no second implementation of them. The three
endpoints that take arbitrary parameters, `/api/metrics`, `/api/company-metrics` and
`/api/series`, cannot be enumerated, so `frontend/static-api.js` computes those in the browser.
That _is_ a second implementation, so `backend/tests/test_static_parity.py` runs it against the
SQL for every query shape it enumerates and fails if a single row differs.

The fact table ships as **one file per company** (`data/observations/<company>.json`, with an
`index.json` manifest) rather than as a single 2.4 MB file. Every company-scoped call needs
exactly one shard; only an unfiltered `/api/metrics` loads them all, and that path reassembles
the query's global order in `orderObservations()`. Because that comparator is now the one piece
of ordering logic the split introduces, the parity suite feeds it both the shard concatenation
and a seeded shuffle and compares the full id list to the database's own `ORDER BY`.

`frontend/static-api.js` is injected into the built `app/index.html` by the build and is absent
when the backend serves the app, so there is one frontend rather than two. The build also
rewrites that file's asset references to absolute `/app/…` paths: `vercel.json` sets
`trailingSlash: false`, so a visitor arriving at `/app` resolves relative URLs against the root.

First load of the public front page is HTML only. The dashboard's first load is about 26 KB
gzipped (`catalog.json`); a company page then pulls one ~40 KB shard rather than the whole
table.

**Do not keep this repository inside iCloud Drive.** It used to live under
`~/Library/Mobile Documents/`, and sync corrupted it twice over: it raced the build's
`rmtree` by resurrecting just-deleted directories under a `" 2"` suffix, leaving real routes
without their `index.html`, and it did the same inside `.git`, which cost the repository its
entire commit history on 2026-12-16. The working copy now lives at `~/seminar/vietgreen-main`.

If you must work from a synced folder anyway, build somewhere outside it and point the
checker at the result:

```bash
python3 backend/tools/build_static_site.py --out /tmp/vietgreen-dist
DIST=/tmp/vietgreen-dist node frontend/tests/test_static_build.js
```

Linux CI and the platform build are unaffected.
