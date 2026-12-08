# 2026-12-08: backend / frontend / docs restructure

Repo was flat (`app/`, `pipeline/`, `data/`, three separate `tests/` locations, loose root files). Moved to a `backend/` / `frontend/` / `docs/` split for a clearer boundary between API+pipeline, static UI, and documentation.

## Layout

```
backend/     server.py, db.py, insights.py, pipeline/, data/, tests/
frontend/    index.html, app.js, overview.js, style.css, brand/, images/, tests/
docs/        DESIGN.md, UI_UX_AUDIT.md, brand-concepts/, fonts/, ui-review/
```

Full rationale and run/test commands: see [README.md](../README.md).

## What moved where (old -> new)

- `app/server.py`, `app/db.py`, `app/insights.py` -> `backend/`
- `app/static/*` -> `frontend/*` (flat, no `static/` subdir)
- `pipeline/` -> `backend/pipeline/`
- `data/` -> `backend/data/`
- root `requirements.txt`, `Dockerfile` -> `backend/`
- `tests/test_insights.py`, `test_smoke.py` -> `backend/tests/`
- `tests/http_smoke.py` -> `backend/tests/e2e/` (needs a running server)
- `tests/browser_smoke.py`, `tests/test_overview.js`, `tests/Dockerfile` -> `frontend/tests/`
- `docs/VIETGREEN_DESIGN.md` -> `docs/DESIGN.md`
- `UI_UX_AUDIT.md` (root) -> `docs/UI_UX_AUDIT.md`

`pipeline/tests/` kept colocated at `backend/pipeline/tests/` (package owns its own tests).

## Code/config paths actually changed (not just file moves)

- `backend/server.py`: `STATIC` now `Path(__file__).parent.parent/'frontend'` (was `parent/'static'`)
- `backend/db.py`: default `DATA` now `Path(__file__).resolve().parent/'data'` (was `.parents[1]/'data'`, one level removed since `db.py` no longer sits inside an `app/` subdir)
- `backend/Dockerfile`: `COPY backend/requirements.txt`, `COPY backend/server.py backend/db.py backend/insights.py ./`, `COPY frontend/ ./frontend` (was `COPY app/ ./`)
- `backend/pipeline/Dockerfile`: `COPY backend/pipeline/requirements.txt`, `COPY backend/pipeline /opt/vietgreen/pipeline` (destination path inside the image is unchanged, so `PYTHONPATH=/opt/vietgreen` + `import pipeline.processing` still resolves)
- `compose.yaml`: `web.build` now `{context: ., dockerfile: backend/Dockerfile}` (was `build: .`); `web.volumes` now `./backend/data:/data:ro`; `airflow.build.dockerfile` now `backend/pipeline/Dockerfile`
- `backend/tests/test_smoke.py`, `backend/tests/test_insights.py`: `sys.path` inserts updated to point at `backend/` directly (no more `/app` suffix)
- `frontend/tests/test_overview.js`: fixture path `app/static/overview.js` -> `frontend/overview.js`
- `docs/DESIGN.md`: one prose reference `app/static/brand/` -> `frontend/brand/`
- `.gitignore`: `pipeline/dbt/{target,logs}/` -> `backend/pipeline/dbt/{target,logs}/`

Verified after the move, all passing: `backend/tests/test_smoke.py` (6 tests), `backend/tests/test_insights.py` (2 tests), `node frontend/tests/test_overview.js`, and `pipeline.tests.test_processing` (5 tests, run with `backend/` as cwd). Only `backend/pipeline/tests/failure_recovery.py` and the `e2e`/browser checks still need a running stack. Pipeline imports (`from pipeline.processing import ...`) are unaffected by the move — they need `backend/` on `PYTHONPATH`, the same arrangement the Airflow image uses.

A `.venv/` (gitignored, already listed in `.gitignore`) was created for local runs; `backend/requirements.txt` installs cleanly on Python 3.14 (cp314 wheels exist for `psycopg[binary]==3.2.13`). See README for setup.

## Judgment calls made during the move

- **`report_figures/` (root) vs `docs/ui-review/`**: same four filenames, different image bytes, neither referenced from any doc/code. `report_figures/` was untracked by git entirely (local-only scratch output) — deleted it. `docs/ui-review/` (tracked, and the only copy with `before-overview.png`) is now the single source.
- **`skills-lock.json` (root)**: Claude Code skill-tooling metadata, unrelated to the app — removed from git.
- **`backend/pipeline/` + `backend/data/`**: nested under `backend/` rather than kept top-level, per an explicit backend/frontend/docs split request.

## Known pre-existing, unrelated to this restructure

`HUONG_DAN_VAN_HANH.txt` and `docs/bao-cao-danh-gia-vietgreen.{pdf,tex}` were missing from the working tree before this restructure started — not deleted by any command here. All three have been restored from git and are tracked and unmodified; the operating guide now lives at `docs/HUONG_DAN_VAN_HANH.txt`. Whether those files should stay in the repo at all is still an open decision, deliberately left alone.

## Root-level files: what can and cannot be consolidated

Most root files are pinned there by the tools that read them, so the root listing stays longer than it looks like it should:

- `.dockerignore` — Docker only reads it from the build-context root
- `compose.yaml`, `.env.example`, `README.md` — run-from-root and GitHub conventions
- `.git-blame-ignore-revs` — GitHub auto-detects this filename _at the root_ for its blame view; relocating it keeps `git` working but loses the web UI behaviour
- `ruff.toml` — Python is not confined to `backend/` (`frontend/tests/browser_smoke.py`), so the config has to sit above both
- `package.json` / `package-lock.json` — npm resolves from its own directory, and prettier also covers markdown at the root and in `docs/`
- `.prettierignore` — prettier supports config in `package.json` but has no equivalent for ignore patterns

Consolidated where it was actually possible: the prettier config moved from `.prettierrc` into the `"prettier"` key of `package.json`, and the operating guide moved into `docs/`.
