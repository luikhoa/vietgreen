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
docs/       design rationale, UI/UX audit, brand concepts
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
