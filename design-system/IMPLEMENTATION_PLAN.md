# VietGreen Redesign — Implementation Plan

Phased plan for Tasks 08–11, mapped to actual source files. **Planning only — no application
source, test, backend, CI or deployment file is modified by Task 07.**

Companion documents: `design-system/MASTER.md` (Revision 2), `design-system/pages/*.md`.

---

## 1. Source map — what exists and what changes

| File                     | Lines | Role                                 | Touched in                                       |
| ------------------------ | ----- | ------------------------------------ | ------------------------------------------------ |
| `frontend/tokens.css`    | 86    | All design tokens, one `:root`       | **08** (rewritten)                               |
| `frontend/style.css`     | 1,864 | Single stylesheet layer, 16 sections | **08, 09, 10**                                   |
| `frontend/index.html`    | 62    | Static shell, 8 fixed IDs            | **09** (header, `color-scheme`)                  |
| `frontend/i18n.js`       | 743   | Engine + vi/en catalogue (170 keys)  | **09, 10** (keys), **09** (no engine change)     |
| `frontend/icons.js`      | 24    | 11 Lucide geometries                 | 09 if icons change                               |
| `frontend/app.js`        | 1,304 | State, router, pages, chart, dialog  | **09, 10**                                       |
| `frontend/overview.js`   | 288   | `home()` and its helpers             | **10**                                           |
| `frontend/static-api.js` | 239   | Static adapter                       | **not touched** — see §5                         |
| `frontend/fonts/`        | —     | **New directory**                    | **08**                                           |
| `backend/server.py`      | 209   | API                                  | **10 — requires separate backend approval** (§6) |

**No new file is added to `index.html`.** The two fonts are referenced from `@font-face` in
`style.css`, which resolves relative to the stylesheet — so `APP_ASSET_REFS` needs no entry.

---

## 2. Task 08 — Global Design Foundation

**Goal:** tokens, typography, accessibility floor. No component or page work.

| #   | Work                                                                                                                                                                                                                                           | File              | Effort |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------- | ------ |
| 8.1 | Rewrite `tokens.css` to the §4 inventory — surfaces, ink, accent + grounds, status + grounds, `--border-subtle` / `--border-strong` `#6b7673` / `--focus`, shape, type scale (16px base), leading, strict-4px spacing, layout, density, series | `tokens.css`      | M      |
| 8.2 | Declare `color-scheme: light`; ship **no** dark tokens (AC-23)                                                                                                                                                                                 | `tokens.css`      | XS     |
| 8.3 | Acquire IBM Plex Sans + Mono; subset to `latin`+`latin-ext`+`vietnamese`; content-hash filenames                                                                                                                                               | `frontend/fonts/` | M      |
| 8.4 | Run font validation **V1–V6** (MASTER §6.3) against the binaries                                                                                                                                                                               | —                 | M      |
| 8.5 | `@font-face` with `unicode-range` incl. `U+1EA0–1EF9`, `U+0300–0323`, `U+20AB`; metric-compatible fallback                                                                                                                                     | `style.css`       | S      |
| 8.6 | Measure first-load payload ≤200 KB (AC-1)                                                                                                                                                                                                      | built `dist/`     | S      |
| 8.7 | Publish the computed contrast matrix (AC-18)                                                                                                                                                                                                   | PR body           | S      |
| 8.8 | **OA-4 fallback:** if migration is staged, set current `--ink-3` → `#5f6d64` first                                                                                                                                                             | `tokens.css`      | XS     |
| 8.9 | Base typography in `style.css` §base — 16px body, 1.6 leading, sentence case                                                                                                                                                                   | `style.css`       | M      |

**AC owned:** AC-1, AC-2, AC-3, AC-4, AC-18, AC-20, AC-23.
**Exit:** every token resolves, every ratio passes its gate, fonts measured, nothing visually
finished. **Blocks:** 09 and 10 entirely.

---

## 3. Task 09 — Shared UI Components

**Goal:** shared components, navigation, and the two localisation defects.

| #    | Work                                                                                                                                 | File / function           | Effort                           |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------- | -------------------------------- |
| 9.1  | **Fix D1** — move `renderNav()` (`app.js:170`) to after `setLocale`/`apply` (`:1270-1271`)                                           | `app.js`                  | **XS — one line, highest value** |
| 9.2  | **Fix D2** — breadcrumb renders `tr(key)` not the key (`app.js:1243`); add catalogue keys for `Workspace`, `Profile`, `nav.notFound` | `app.js`, `i18n.js`       | S                                |
| 9.3  | Four absence components — `.value-zero`, `.empty`, `.note.scope`, `.planned` (AC-7)                                                  | `style.css`               | M                                |
| 9.4  | `.provenance` strip (new)                                                                                                            | `style.css`, `app.js`     | M                                |
| 9.5  | `.reporting-span` (new) — renders actuals span + per-year target labels                                                              | `style.css`, `app.js`     | M                                |
| 9.6  | Table system — sticky header, 44px rows, zebra, `.tablewrap--scrollable` affordance                                                  | `style.css`               | M                                |
| 9.7  | `#evidence` restyle; close button 40→**44px**; `.dl__absent`                                                                         | `style.css`, `app.js`     | S                                |
| 9.8  | Interaction states — all seven, 3px focus ring, no layout-shifting hover (AC-19, AC-22)                                              | `style.css`               | M                                |
| 9.9  | Header reduction ≤750 (audit D6); `scroll-padding-top: var(--header-h)`                                                              | `style.css`, `index.html` | S                                |
| 9.10 | **Replace the inline `onerror`** in `imageOrInitial()` (`app.js:31`) with an attached listener (AC-17)                               | `app.js`                  | S                                |
| 9.11 | `.toolbar` — 44px controls, `aria-live` count, "Clear filters"                                                                       | `style.css`, `app.js`     | M                                |

**AC owned:** AC-7, AC-13, AC-17, AC-19, AC-22.
**Depends on:** 08. **Blocks:** 10.

> **9.1 and 9.2 are the cheapest high-value fixes in the programme.** Both are localisation
> defects visible on every page, and 9.1 is a single statement moved.

---

## 4. Task 10 — Page and Module Redesign

Order matters: **10.1 before 10.2** (OD-7), charts before pages that embed them.

| #     | Work                                                                                                            | File                               | Effort | Note                                    |
| ----- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------- | ------ | --------------------------------------- |
| 10.1  | **Restructure `#reports`** into four groups via existing `tabs()`; keep the ecolabel register standalone        | `app.js`                           | L      | **Before any translation of this page** |
| 10.2  | Translate class-A/D chrome, route by route                                                                      | `app.js`, `overview.js`, `i18n.js` | **XL** | 327 scanner lines; `#reports` holds 102 |
| 10.3  | **Chart rewrite** — tokenised colours (AC-8), fixed-size text (AC-5), tall mobile variant, numbered caption     | `app.js:586-660`                   | L      | Highest regression risk                 |
| 10.4  | `overview.js` chart alignment — `pairChart()` must match                                                        | `overview.js`                      | M      | `test_overview.js` runs this in a `vm`  |
| 10.5  | `#home` — coverage summary replaces the featured company; narrative/tool bands                                  | `overview.js`                      | L      | AC-14, AC-21                            |
| 10.6  | `#companies` — explicit name sort; `.reporting-span`                                                            | `app.js:271,231`                   | S      |                                         |
| 10.7  | `#company/<id>` — hero, tabs, table, chart; metric-search locale note                                           | `app.js:340-448`                   | L      |                                         |
| 10.8  | `#products` / `#product/<id>` — **relaxed density**; align claim filter to support level; plain-language labels | `app.js:293,662`                   | M      |                                         |
| 10.9  | `#claims` — restyle; standing note before toolbar in DOM order                                                  | `app.js:1070,733`                  | M      |                                         |
| 10.10 | `#provinces` — **province search, region grouping, pagination** (OD-6)                                          | `app.js`                           | L      | Absolute ranks across pages             |
| 10.11 | `#quality` — enumerate all ten measurement types from data                                                      | `app.js`                           | M      | AC-21                                   |
| 10.12 | `missing()` — `<h1>`, two distinct messages                                                                     | `app.js:1230`                      | S      |                                         |
| 10.13 | **Reporting-span data contract** — §6                                                                           | `server.py` + `app.js`             | M      | **Separate backend approval**           |

**AC owned:** AC-5, AC-8, AC-10, AC-12, AC-14, AC-16, AC-21.
**Depends on:** 08, 09.

---

## 5. Static / live parity

**[Constraint]** `static-api.js` reimplements `/api/metrics`, `/api/series` and
`/api/company-metrics` in JS; `backend/tests/test_static_parity.py` fails if the two disagree on
a single row.

| Change                                      | Parity impact                                                                                                                                            |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tokens, typography, components, page layout | **None** — presentation only                                                                                                                             |
| Chart rewrite                               | **None** — consumes the same rows                                                                                                                        |
| `#provinces` search / pagination            | **None** — `/api/province-index` is pre-rendered whole; filtering is client-side                                                                         |
| `#reports` restructure                      | **None** — reads `/api/catalog`                                                                                                                          |
| **Reporting-span fields (§6)**              | **None, by design** — `/api/catalog` is pre-rendered whole into `catalog.json`; the adapter does not reimplement it. New keys flow through automatically |

**No change in this plan requires editing `static-api.js`.** That is a deliberate property of the
design: every change is either presentational or confined to the catalog, which is pre-rendered.

**[Constraint]** `data/home.json` is held to a **10 KB budget** by `test_static_build.js`. The
coverage summary (10.5) must bind to existing catalog fields rather than adding a new aggregate.

---

## 6. Reporting-span data contract (OD-4) — migration proposal

**Requires separate backend approval. Not implemented in Task 07.**

### Findings that constrain the design

**[Measured]** from `backend/data/fact_environment_metric.csv`:

1. **`measurement_type` has ten values**, not two: `actual` 2670 · `reported_reduction` 47 ·
   `capacity` 9 · `target` 9 · `annualized_saving` 7 · `reported_increase` 3 · `neutralization` 3
   · `saving` 1 · `design_requirement` 1 · `narrative` 1. **81 rows are non-actual; 72 are neither actual nor
   target** (2,751 − 2,670 − 9 = 72).
2. **Only COM004 changes.** `2019–2040` today → `2020–2025` on actuals. **Both ends move.**
3. **Targets are not always future.** COM005 has targets at **2019 and 2024**, inside its
   reported span (2017–2025).

### Proposed change — purely additive

```sql
-- server.py catalog(), company_stats
SELECT company_id,
       COUNT(*)                   AS observations,      -- UNCHANGED
       COUNT(DISTINCT metric_id)  AS metrics,           -- UNCHANGED
       MIN(year)                  AS first_year,        -- UNCHANGED
       MAX(year)                  AS last_year,         -- UNCHANGED
       MIN(CASE WHEN measurement_type='actual' THEN year END) AS first_actual_year,  -- NEW
       MAX(CASE WHEN measurement_type='actual' THEN year END) AS last_actual_year    -- NEW
FROM fact_environment_metric GROUP BY company_id
```

```sql
-- NEW: result['company_target_years']
SELECT company_id, year FROM fact_environment_metric
WHERE measurement_type='target' AND year IS NOT NULL
GROUP BY company_id, year ORDER BY company_id, year
```

The same two `CASE` expressions are added to the dataset-wide `summary`.

### Why this shape

| Property                                 | Consequence                                                                                                                    |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `observations` **unchanged**             | `test_static_build.js:89` (`first.total === catalog.summary.observations`) keeps passing. **A filtered count would break it.** |
| `first_year` / `last_year` **unchanged** | The five existing consumers keep working during migration                                                                      |
| New fields **additive**                  | `catalog.json` gains keys; no adapter change; no parity change                                                                 |
| `GROUP BY company_id, year`              | Uses `?` placeholders only; `ORDER` whitelisting unaffected                                                                    |
| Target years as **rows, not a span**     | Required by finding 3 — a min/max would mislabel COM005                                                                        |

### Frontend consumption

| Call site                     | Change                                                         |
| ----------------------------- | -------------------------------------------------------------- |
| `companyCard` (`app.js:236`)  | `.reporting-span` using `first_actual_year`/`last_actual_year` |
| `companyDetail` hero (`:351`) | Same; tag text "Reported" refers to actuals only               |
| `overview.js:40`              | Dataset-wide actual bounds                                     |
| `app.js:1208`                 | **Keeps mentioning targets** — it is the canonical caveat      |
| `#quality`                    | Enumerates all ten types (10.11)                               |

### Migration sequence

1. Backend adds fields (approval required) → old fields still present.
2. Frontend switches to new fields.
3. `#quality` enumerates types.
4. Old fields removed **only after** nothing reads them — a later cleanup, not this cycle.

**`D.years`, which drives the year filter, is NOT filtered** — target rows still appear in the
table and must remain selectable.

---

## 7. Contracts that must survive

### 7.1 DOM IDs — static, in `index.html`

`sidebar` `nav` `menu` `breadcrumb` `lang` `content` `evidence` `evidence-body`
Renaming any breaks `app.js` silently: `$()` returns `null` and the next property access throws.

### 7.2 JS-generated IDs — renameable only in lockstep

`#search` `#results` `#count` are reused by **three** pages (`companyList`, `productList`,
`claimsPage`), each binding its own `run()` closure. A new global search must **not** become a
fourth user.
Also: `#metricq` `#metricyear` `#metrictable` `#trendmetric` `#trendseries` `#chart` `#chartnote`
`#tabbody` `#prev` `#next` `#retry` `#export` `#exporttable` `#if-*` `#ex-*`.

### 7.3 Event-binding model

- `#content` is replaced **wholesale**; listeners die with their nodes. This is why
  `element.onclick = fn` is used — it cannot double-bind.
- `document`-level listeners (Escape, click-outside, skip-link) must stay attached once.
- `[data-row]` carries the index into `observations`; the dialog breaks if it moves.
- **No inline handlers.** Empirically confirmed to fail under `script-src 'self'`.

### 7.4 Four classic scripts, one global scope

No ES modules. No new top-level name that could collide with `app.js` globals (`D`, `requestId`,
`observations`, `page`, `selectedTab`) — the `static-api.js` comment records that such a collision
is a `SyntaxError` that blanks the built site while the dev server works.

### 7.5 API contracts

Seven endpoints, unchanged except the additive catalog fields in §6.

### 7.6 i18n dependencies

`test_i18n.js` asserts catalogue **symmetry** both directions, per-domain code symmetry, no empty
values, and **no identical vi/en pairs**. Every key added in 9.2 / 10.2 needs both locales, and
the two must differ.

### 7.7 Chart dependencies

`chartablePoints()` · `seriesGroups()` · `densestDefault()` · `drawChart()` · `axisFormat()` ·
`overview.js:pairChart()`. `test_overview.js` runs `overview.js` in a `vm` with a hand-supplied
global list (`esc`, `fmt`, `Intl`, `by`, …) — **a new global dependency in `overview.js` breaks
the harness** until the stub list is extended.

---

## 8. Task 11 — Validation and Regression Testing

| #     | Validation                                                                                                                                                                                      | Method                                         | AC    |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- | ----- |
| 11.1  | **Keyboard** — tab order, Enter/Space on rows, dialog focus enters/returns, Escape, skip-link                                                                                                   | Playwright real key events (Task 04 harness)   | AC-9  |
| 11.2  | **Screen reader** — VoiceOver and NVDA on home, company detail, claims, evidence dialog                                                                                                         | Manual. **Task 04 explicitly did not do this** | A10   |
| 11.3  | **Vietnamese typography** — stacked diacritics at 12/16/40px; no clipping, no mid-diacritic truncation; both locales at 4 viewports                                                             | Visual + screenshot diff                       | AC-11 |
| 11.4  | **Font payload** — measured compressed first-load ≤200 KB                                                                                                                                       | `ls -l` on `dist/`                             | AC-1  |
| 11.5  | **Contrast** — recompute every token pair from the live DOM                                                                                                                                     | Task 04 contrast harness                       | AC-18 |
| 11.6  | **Responsive** — no page-level horizontal scroll at 375/768/1024/1440 × 2 locales                                                                                                               | Browser sweep                                  | AC-6  |
| 11.7  | **Both deployment modes** — live backend **and** built `dist/`                                                                                                                                  | `build_static_site.py --out /tmp/…` then serve | AC-15 |
| 11.8  | **Existing suites** — `test_smoke`, `test_insights`, `pipeline.tests`, `test_overview.js`, `test_i18n.js`, `test_static_build.js`, `test_static_parity.py`, `http_smoke.py`, `browser_smoke.py` | CI + local                                     | AC-15 |
| 11.9  | **Translation inventory + identity gate**                                                                                                                                                       | New test (OA-2)                                | AC-24 |
| 11.10 | **Zero page errors / console warnings** across all routes × locales                                                                                                                             | Playwright console capture                     | —     |
| 11.11 | **Colour-literal scan** — `grep -E '#[0-9a-fA-F]{3,6}' frontend/*.js`                                                                                                                           | CI                                             | AC-8  |
| 11.12 | **Inline-handler scan** — `grep -E 'on(click\|error\|load)='`                                                                                                                                   | CI                                             | AC-17 |

### Tests requiring update (Tasks 10–11, not Task 07)

| Test                                  | Why                                                                                                                                                              |
| ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `frontend/tests/browser_smoke.py`     | **Asserts literal English headings** — e.g. `get_by_role('heading', name='Published environmental disclosure, traced to source')`. Copy changes in 10.5 break it |
| `frontend/tests/test_overview.js`     | `vm` stub list must extend if `overview.js` gains a global                                                                                                       |
| `frontend/tests/test_static_build.js` | May add an assertion for `first_actual_year`                                                                                                                     |
| `frontend/tests/scan_untranslated.py` | Gains the classifier + inventory + identity gate (OA-2)                                                                                                          |
| `backend/tests/e2e/http_smoke.py`     | `test_static_assets_served` must cover `/app/fonts/*`                                                                                                            |

**[Constraint]** No test is weakened to accommodate a defect. A test that fails because behaviour
legitimately changed is updated with the behaviour, in the same commit, with the reason stated.

---

## 9. Dependencies

```mermaid
graph TD
  T08["Task 08 — Foundation<br/>tokens · fonts · a11y floor"] --> T09
  T09["Task 09 — Shared components<br/>D1/D2 fixes · absence states · table · dialog"] --> T10
  T10["Task 10 — Pages"] --> T11["Task 11 — Validation"]
  T08 -.->|"contrast matrix AC-18"| T11
  T08 -.->|"font payload AC-1"| T11
  BE["Backend approval<br/>server.py catalog fields"] -.->|"gates 10.13 only"| T10
  DEP["Deployment approval<br/>vercel.json font cache"] -.->|"gates nothing;<br/>post-08 operational"| T11
  subgraph inside10["Inside Task 10 — order is load-bearing"]
    R1["10.1 Restructure #reports"] --> R2["10.2 Translate (OD-7)"]
    C1["10.3 Chart rewrite"] --> C2["10.4 overview.js alignment"]
    C1 --> P1["10.5 / 10.7 pages embedding charts"]
  end
```

**Critical path:** 08 → 09 → 10.3 → 10.7 → 11.
**Longest single item:** 10.2 (translation), which is parallelisable by route once 10.1 is done.
**Only external gate:** backend approval for 10.13, which blocks nothing else.

---

## 10. Regression risks

| #   | Risk                                                                                                                                 | Likelihood | Impact       | Mitigation                                                                             |
| --- | ------------------------------------------------------------------------------------------------------------------------------------ | ---------- | ------------ | -------------------------------------------------------------------------------------- |
| R1  | **Chart rewrite breaks `chartablePoints()` honesty rules** — interpolation, averaging, or a line across non-adjacent years reappears | Medium     | **Critical** | Treat `chartablePoints()` as frozen; rewrite only rendering. AC-10 + visual review     |
| R2  | **Absence states collapse into one look** during restyle                                                                             | Medium     | **Critical** | AC-7: screenshot test with copy removed                                                |
| R3  | A caveat is demoted behind a disclosure during density work                                                                          | Medium     | High         | §9 tier rule; AC-10                                                                    |
| R4  | Renaming a static DOM ID blanks a page silently                                                                                      | Low        | High         | §7.1 freeze list; `test_static_assets_served` does not catch this — browser smoke does |
| R5  | `overview.js` gains a global and breaks the `vm` harness                                                                             | Medium     | Medium       | Extend the stub list in the same commit                                                |
| R6  | Font fails V2/V3 after acquisition                                                                                                   | Medium     | Medium       | Fallback order in MASTER §6.2                                                          |
| R7  | Font payload exceeds 200 KB                                                                                                          | Medium     | Low          | Drop `plex-mono-600` first                                                             |
| R8  | New untranslated strings introduced _while_ translating                                                                              | **High**   | Medium       | Identity-based gate (MASTER §11.3) — a count-based ratchet would hide exactly this     |
| R9  | `summary.observations` filtered by mistake                                                                                           | Low        | High         | §6 makes the change additive; `test_static_build.js:89` catches it                     |
| R10 | Province pagination restarts ranks at 1 per page                                                                                     | Medium     | Medium       | Absolute ranks specified in `08-provinces.md`                                          |
| R11 | An inline handler is reintroduced in a template literal                                                                              | Medium     | Medium       | AC-17 grep in CI; works locally, dies under CSP                                        |
| R12 | Hardcoded figures reappear in new copy                                                                                               | Medium     | **High**     | AC-21; the rule `public_site.py` already enforces                                      |
| R13 | Vietnamese text overflows a component sized to English                                                                               | **High**   | Medium       | AC-11: every component reviewed in both locales                                        |

---

## 11. Effort summary

Relative sizes — XS < S < M < L < XL. **Estimates, not commitments**; translation in particular
depends on how much copy is rewritten rather than translated.

| Task   | Items | Bulk    | Notes                                                        |
| ------ | ----- | ------- | ------------------------------------------------------------ |
| **08** | 9     | **M–L** | Font acquisition and validation dominate                     |
| **09** | 11    | **L**   | 9.1 is XS and the single highest-value fix                   |
| **10** | 13    | **XL**  | 10.2 translation is the largest item in the programme        |
| **11** | 12    | **M–L** | 11.2 screen-reader and 11.3 Vietnamese typography are manual |

---

## 12. Items needing owner action before or during implementation

| ID         | Item                                                                                                                                                                                                 | Needed by     |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------- |
| **BE-1**   | Approve the additive `server.py` catalog fields (§6)                                                                                                                                                 | Task 10.13    |
| **DEP-1**  | Approve `vercel.json` font cache rule — **only with content-hashed filenames**                                                                                                                       | After Task 08 |
| **OA-2**   | Approve the translation gate as a CI change                                                                                                                                                          | Task 11.9     |
| **DOC-1**  | `CLAUDE.md` records review_status as _1638 / 260 / 148_; committed data is **2,328 / 274 / 149**. **[Measured]** The note predates the 2025 ingest. Documentation drift only — no code depends on it | Any time      |
| **LOGO-1** | Commission the logo redesign per MASTER §14                                                                                                                                                          | After Task 11 |

**[Measured]** DOC-1 is recorded, not fixed: `CLAUDE.md` is gitignored and owner-maintained, and
nothing in the application reads those numbers. The `#quality` page renders live counts (10.11).
