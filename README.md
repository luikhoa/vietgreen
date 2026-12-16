# VietGreen

[![CI](https://github.com/luikhoa/vietgreen/actions/workflows/ci.yml/badge.svg)](https://github.com/luikhoa/vietgreen/actions/workflows/ci.yml)

A research instrument for sustainability reporting: a dashboard over environmental metrics, product certifications, and awards for a set of companies, backed by an evidence pipeline that ingests and validates source documents.

## Structure

```
backend/    Python API (stdlib http.server), SQLite/Postgres data layer, and the ingestion pipeline
  server.py, db.py, insights.py
  pipeline/   source registry, extraction, dbt models, Airflow DAG
  data/       seed CSVs (dimensions, facts, bridges)
  tests/      unit + integration tests; tests/e2e/ needs a running server
frontend/   static UI served by the backend (no build step)
  index.html, app.js, overview.js, style.css, brand/, images/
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
   `db.py`, `insights.py` and `server.py`, which are pure standard library.
2. **Set Root Directory to the repository root** on the import screen, and leave Framework
   Preset as _Other_ (`vercel.json` already pins `"framework": null`). If Vercel offers a
   subdirectory as the project root, that is the misdetection, not a hint to follow.

No environment variables are required. `DATABASE_URL` is explicitly unset by the build, so
even if one is configured for another purpose the build still reads `backend/data`.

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

The dashboard also builds to a static site with no server and no database:

```bash
python3 backend/tools/build_static_site.py   # writes dist/
```

Every API response is pre-rendered by the same functions that serve it live — the build seeds
a throwaway SQLite database from `backend/data`, then calls `server.catalog()` and
`insights.trend_insights()` directly, so there is no second implementation of them. The two
endpoints that take arbitrary parameters, `/api/metrics` and `/api/company-metrics`, cannot be
enumerated, so `frontend/static-api.js` computes those in the browser over a pre-rendered
`observations.json`. That _is_ a second implementation, so
`backend/tests/test_static_parity.py` runs it against the SQL for 28 queries chosen to probe
where they could disagree, and fails if a single row differs.

`frontend/static-api.js` is injected into the built `index.html` by the build and is absent
when the backend serves the app, so there is one frontend rather than two.

`vercel.json` points Vercel at that build command. First load is about 26 KB gzipped
(`catalog.json`); the fact table and per-company insights load only when a page needs them.
