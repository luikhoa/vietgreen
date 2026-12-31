# Seed rebuild and the 2019 ingest

> **Historical context, added 2026-12-30.** This runbook describes the warehouse as it stood on
> **2026-12-10, at 2,046 rows**, and it is preserved unchanged: its phases, decisions and
> "Verified facts" are a record of that state, not of the current one. **The fact table now
> holds 2,751 rows** — the 2019 ingest described here was completed and merged (PR #8), and the
> 2025 tranche was merged afterwards in `ee2f500`. Every row count, distribution and year span
> below should therefore be read as _then_, not _now_; re-measure against `backend/data/` for
> current figures, or see the dataset snapshot in `CLAUDE.md`. What remains current is the
> **flat → star mapping contract** and the `build_seed.py` procedure, which is why the document
> is kept rather than archived.

Runbook. Written 2026-12-10, before any code was changed. Follow the phases in order.
If you are a fresh session picking this up: everything you need is in this file. The
"Verified facts" below were measured, not assumed — do not re-derive them, and do not
re-litigate the decisions in "Scope fence".

## Why this exists

`backend/data/` arrived fully formed in the initial commit (`aac1ab4`). No script that
builds it has ever existed in this repo. The star schema is therefore a 2,046-row artifact
with **no reproducible provenance** — nobody can regenerate it from the flat CSV that is
actually its source of truth.

This runbook does two things at once:

1. closes that hole, by writing the flat -> star normalizer that was always missing;
2. lands the finished 2019 extraction (259 source records) through it.

Doing (2) by hand would have been faster once and wrong three times, because the 2020
tranche is next and larger.

## The two pipelines are not the same thing

Easy to confuse, so state it plainly:

- `backend/pipeline/` (in this repo) is **evidence document capture**: fetch registered
  URLs, stage immutable versions, extract pages with pdfplumber, publish after dbt tests.
  Its contract is explicitly non-inferential — `processing.py` says "never infer
  environmental metrics". It does not touch the star schema. **Do not put the normalizer
  here.**
- `vietgreen_environment_pipeline.py` (outside this repo, in the data estate) is the
  **merge/dedupe** tool for the flat 30-column table. It is where observations come from.

The normalizer is a third, new thing, and it belongs in `backend/tools/`.

## Where the data lives

Base of the data estate (outside this repo, not in git):

```
<ICLOUD>/Uni/Seminar/AI In Green Production/data/
```

Referred to below as `$DATA`. Key paths:

```
$DATA/CLAUDE.md                        pipeline rules — READ THIS BEFORE RUNNING IT
$DATA/staging/                         the finished 2019 extraction (3 CSVs + build scripts)
$DATA/data source/f & b/vinamilk_esg_pipeline_demo/vietgreen_pipeline_bundle/
    vietgreen_environment_pipeline.py  the merge tool
    data/environment_metrics_base.csv  1,675 rows — OLD, historical, not the base
    output/environment_metrics_ingest_updated.csv   2,046 rows — THE CURRENT BASE
```

## Verified facts (measured 2026-12-10 — historical; see the notice at the top)

**The mapping contract is proven.** For all 2,046 rows, `observation_id` joins 1:1 between
the flat CSV and `fact_environment_metric.csv`, and all seven mappings below hold with zero
mismatches. The normalizer is fully determined by this:

| flat (30 col)                 | fact (25 col)           | how                                                 |
| ----------------------------- | ----------------------- | --------------------------------------------------- |
| `company`                     | `company_id`            | via `dim_company.company_name`                      |
| `unit`                        | `unit_id`               | via `dim_unit.unit_code`                            |
| `source_file`                 | `report_id`             | via `dim_report.source_file` (+ company must agree) |
| `metric_name_vi`              | `source_metric_name_vi` | renamed, kept as-reported                           |
| `metric_id`                   | `metric_id`             | natural key, unchanged                              |
| `industry`, `is_food_company` | —                       | dropped; live in `dim_company` / `dim_industry`     |
| `category`                    | —                       | dropped; lives in `dim_metric`                      |
| `report_type`, `report_year`  | —                       | dropped; live in `dim_report`                       |

The other 21 columns carry across unchanged. 21 kept + 1 renamed + 2 keyed + `report_id` = 25.

**The 2019 batch merges clean.** Dry-run of the real merge tool, exit 0:

```
baseline_rows        2046
source_records        259
observations_added    256     (3 cross-file KEY dupes merge rather than add)
total_rows           2302
new_numeric_records   255
new_null_records        1
new_by_company       Vinamilk 225, TH True Milk 19, SABECO 7, HABECO 5
```

- All three staging CSVs are schema-exact against the 30-column base.
- `record_id` unique within and across the three files; **zero** collisions with the
  2021–2022 batch or with the base.
- All `observation_id` / `record_id` are 24-hex; they carry over as-is.
- Vinamilk's 225 rows span **2017–2019**, not just 2019. They are new observations against
  the base and merge clean, so they are in scope despite the "2019" label.

**Dimension rows needed:**

| table          | add | detail                                                                                         |
| -------------- | --- | ---------------------------------------------------------------------------------------------- |
| `dim_company`  | 1   | `COM007,TH True Milk,IND002,TRUE` — `IND002` = `food_dairy`, matching the extraction's own tag |
| `dim_unit`     | 8   | `UNIT045`–`UNIT052`; max existing is `UNIT044`                                                 |
| `dim_metric`   | 32  | of 66 metric_ids in the batch; 34 already exist                                                |
| `dim_report`   | 5   | `RPT035`–`RPT039`; max existing is `RPT034`                                                    |
| `dim_source`   | 0   | that table is product evidence, unrelated                                                      |
| `dim_industry` | 0   | all four needed industries exist                                                               |

All 32 new metrics **already carry** `metric_name_vi` in the batch, and all 5 categories
they use already exist in the 10-category vocabulary. No naming judgment is required.

**The 2019 coverage gaps are real source gaps, not missed work** (documented in
`$DATA/staging/build_others_2019_raw.py`, both PDFs fully reviewed):

- Minh Phú and Vĩnh Hoàn 2019: narrative/policy text only, no quantitative environmental data.
- `masan_ar_2019.pdf` is actually Masan's **2018** annual report despite the filename
  (title on p4, FY2018 actuals, auditor's report dated 7 March 2019). Unusable as a 2019 source.

Do not go looking for this data again. It is not there.

## Scope fence — what this work does NOT do

Added because scope drift mid-task is the main risk here.

- **No scoring, no ranking, no VGPI/VGCI.** The open question in `NOTES.md` stays open. This
  task is data integration only; it commits the project to nothing either way.
- **No product-side rebuild.** The normalizer covers `fact_environment_metric` and its four
  dims only. `dim_product`, the three bridges, claims and verification stay hand-maintained
  and must come out of the script byte-identical. (`fact_product_curated_merged_v4_sorted.csv`
  in the data estate may be their missing source — unverified, separate task, not this one.)
- **No 2020 ingest.** 2020 is the next tranche and larger. The point of the script is that
  2020 becomes cheap; it is not in this change.
- **No frontend work.** A visual redesign is explicitly off the table (see `NOTES.md`).
- **No touching `$DATA` inputs.** The merge tool refuses to overwrite its own inputs; keep it
  that way, always write to a fresh `--out`.

## Why the dims cannot be regenerated (measured 2026-12-10)

The existing surrogate ids encode the order of historical build passes, which is information
the data no longer contains:

- `dim_unit` rows are sorted by `unit_code`, but ids were assigned in some other order —
  `UNIT039` is the 4th row. That original order is unrecoverable.
- `dim_report` runs `RPT001`–`RPT021` and then restarts at `RPT022` back at `COM001`: two
  separate build passes.
- `dim_metric.metric_name_vi` is a **curated pick** among observed variants. All 390 values do
  appear in the flat data, but no rule reproduces which one was chosen (most-common: 387/390;
  alphabetical-first: 379/390; shortest: 379/390).

Hence: **never recompute a surrogate id or a curated label.** Read them from the committed
CSVs, and only mint ids for natural keys that do not yet appear. This is ordinary warehouse
practice, not a workaround.

### Derivation rules that ARE exact (all verified 390/390 against the current seed)

| column                              | rule                                                         |
| ----------------------------------- | ------------------------------------------------------------ |
| `dim_metric.category`               | the metric's single `category` in the flat data              |
| `dim_metric.name_variant_count`     | count of distinct `metric_name_vi` for that `metric_id`      |
| `dim_metric.unit_variant_count`     | count of distinct `unit` for that `metric_id`                |
| `dim_metric.default_unit_id`        | the unit's id when `unit_variant_count == 1`, else **blank** |
| `dim_metric.needs_review`           | `'true'` iff either variant count > 1, else `'false'`        |
| `dim_unit.unit_name`                | always equal to `unit_code` (44/44)                          |
| `fact_environment_metric` row order | `(company, entity, boundary, category, metric_id, year)`     |
| `dim_metric` row order              | sorted by `metric_id`                                        |
| `dim_company` row order / ids       | sorted by `company_name`, ids sequential                     |

Boolean spellings differ per file and must be preserved: `dim_metric.needs_review` is lowercase
`true`/`false`, `dim_company.is_food_company` is uppercase `TRUE`/`FALSE`, and
`fact_environment_metric.is_aggregate` is capitalised `True`/`False`.

### Naming decisions for the 2 ambiguous new metrics (user, 2026-12-10)

30 of the 32 new metrics have exactly one name variant, so the label is forced. These two had
several, and were decided by the user following the repo's existing curation precedent:

- `annual_electricity_consumption` -> **`Điện tiêu thụ năm`** (closest to the metric_id; the
  rejected `Điện năng toàn công ty` states a boundary, which is already its own column)
- `electricity_intensity_milk` -> **`Tỷ lệ cường độ năng lượng điện tại trang trại và nhà máy sữa`**
  (the scope matters: the short form is indistinguishable from `electricity_intensity_sugarcane`)

4 new metrics have 2 unit variants (`co2_emissions_intensity_product`,
`diesel_do_mass_intensity`, `gas_intensity`, `gasoline_mass_intensity`) — all `kg/tonne_product`
vs `kg/self_transporting_tonne_product`. No decision needed: `default_unit_id` blanks by rule.

## Phases

### Phase 1 — produce the merged flat CSV

- [x] Combine the three staging CSVs into one 259-row source batch, written to a **new** file
      `$DATA/.../vietgreen_pipeline_bundle/data/environment_source_records_2019.csv`
      (permanent record of the batch; never overwrite an existing input)
- [x] Run the merge tool into a **fresh** output dir:
      `--base output/environment_metrics_ingest_updated.csv`
      `--sources data/environment_source_records_2019.csv`
      `--out output_2019`
- [x] Confirm `validation_summary.json` matches the numbers under "Verified facts" exactly.
      If it does not, **stop** and find out why before going further.
- [x] Keep `merge_audit.csv` and `observations_added.csv` as the audit trail

### Phase 2 — write the normalizer

- [x] `backend/tools/build_seed.py`, implementing the proven mapping contract above
- [x] **Preserve-and-extend for the dims, full regeneration for the fact table.** Corrected
      2026-12-10 — the original instruction here said "total rebuild from scratch", which turned
      out to be impossible. See "Why the dims cannot be regenerated" below.
- [x] Deterministic ordering, new `UNIT`/`RPT`/`COM` ids continue from the current max
- [x] **Encoding quirks** (both cost a full-file diff if missed): all five files are **CRLF**
      (csv's default `lineterminator`, so do not override it). `dim_unit`, `dim_metric`,
      `dim_report` and `fact_environment_metric` are UTF-8 **with** BOM; `dim_company.csv` has
      **no BOM**. Trailing newline, minimal csv quoting.
- [x] Headers must stay lowercase snake_case — `db.load_files()` rejects anything else

### Phase 3 — prove the script before trusting it

This is the gate that makes the whole approach safe. Do it before Phase 4.

- [x] Run the normalizer against the **current 2,046-row** flat CSV
- [x] `git diff backend/data/` must come back **empty**. If the script cannot reproduce the
      committed seed exactly, the mapping is wrong — fix it, do not adjust the expected output.
- [x] Commit the script with a unit test covering key resolution, in the style of
      `backend/pipeline/tests/`

### Phase 4 — land the 2019 data

- [x] Re-run the normalizer against the **2,302-row** output from Phase 1
- [x] Review `git diff backend/data/` — expect +256 fact rows, +32 metrics, +8 units,
      +5 reports, +1 company, and **no** change to any product table
- [x] **17 existing `dim_metric` rows will also change, and that is correct.** Their
      `name_variant_count` / `unit_variant_count` describe the data, and the data grew; 7 of
      them gain a second unit and so lose `default_unit_id` (it blanks by rule), which flips
      `needs_review` to `true`. An earlier version of this runbook wrongly promised "no
      modifications to existing rows". Existing **ids, curated names and fact rows** stay
      untouched; only these derived counts move.

### Phase 5 — verification gates (all must pass)

- [x] `db.load_files()` — PK uniqueness, orphan FKs, and the fact/report company-consistency check
- [x] Four unit suites green (smoke 6, insights 2, overview, pipeline 5)
- [x] `ruff format --check . && ruff check .` and `npx prettier --write .` clean
- [x] **Reseed from zero volumes**: `docker compose down -v && docker compose up web db --wait`
      — proves the seed path self-heals, which is the part that actually matters
- [x] `backend/tests/e2e/http_smoke.py` green, including `test_static_assets_served`
- [x] UI reports **7 companies / 2,302 observations**

### Phase 6 — docs and PR

- [x] Update the scale line in `CLAUDE.md` (6 companies, 2,046 obs, 390 metrics ->
      7 companies, 2,302 obs, 422 metrics)
- [x] Log the ingest in `NOTES.md`; note that the seed now has a builder
- [x] Branch `data/ingest-2019-batch`, PR, **user merges** (do not self-merge)

## Closed loose end: the COM007 logo

Resolved 2026-12-10. `logo_path` points at `/images/logos/COM007.png`, which 404s, and that is
fine: `imageOrInitial` in `frontend/app.js` carries
`onerror="this.hidden=true;this.nextElementSibling.hidden=false"`, so the broken image is
hidden and a letter avatar ("T") shows instead. No asset was invented. Drop a real
`COM007.png` in whenever one exists and it will simply start rendering.

## Progress log

Append one line per session. Keep it short.

- 2026-12-10 — runbook written, nothing executed yet. Mapping contract verified against all
  2,046 rows; 2019 merge dry-run verified (exit 0, 2302 rows) in scratchpad only. No repo
  files changed, no files written into `$DATA`.
- 2026-12-10 — **Phase 1 done.** Combined batch written to
  `vietgreen_pipeline_bundle/data/environment_source_records_2019.csv` (259 rows, 30 cols).
  Merge run into `output_2019/`, exit 0; `validation_summary.json` matches the verified numbers
  exactly (2046 → 2302, +256). Base input md5 unchanged (`3b08ef1c…`), `merge_audit.csv`
  header-only, and **all 2,046 pre-existing rows byte-identical with 0 modified** — the
  precondition Phase 3's empty-diff test relies on. One new `conflicting_publications` flag
  fired (Vinamilk `renewable_energy_share` 2019: SR p85 says 94%, AR p66 says 94.01%); SR won
  per precedence, row marked `needs_review` with both sources cited. 83 of the 84 total flags
  were already in the base. Repo unchanged apart from this runbook.
- 2026-12-10 — **Phase 2 + Phase 3 done.** `backend/tools/build_seed.py` written, plus
  `backend/tests/test_build_seed.py` (12 tests, green). Phase 3 result: **4 of 5 files
  reproduce byte-for-byte**; `fact_environment_metric` reproduces all 2,046 rows with
  **0 rows differing in content**, but **2 rows swap position** — one unreproducible tie
  (`COM005/factories/factories/water/water_intensity_milk/2024`, `target` vs `actual`) whose
  committed order came from the merge tool's set-union iteration, not a rule. The script now
  imposes an explicit total order (`… + measurement_type + observation_id`) so output is stable
  between runs; that costs a 1-line diff against the committed seed, content-neutral and
  proven so. `db.load_files()` passes on the regenerated seed; all five suites and both
  formatters green. **Awaiting the user's call on accepting that 1-line reorder** before
  Phase 4.
- 2026-12-10 — **Phases 4 and 5 done.** Seed regenerated from the 2,302-row merge: 7 companies,
  2,302 observations, 422 metrics, 39 reports, 52 units. Diff matched the expectation exactly
  (+1 company, +32/~17 metrics, +5 reports, +8 units, +256 fact rows; all 14 product/other
  tables untouched; `metric_id`/`metric_name_vi`/`category` never changed on an existing row).
  A bug was caught here by diff review that the row counts had hidden: minting ids inside
  `setdefault()` burned one per row, so new units came out `UNIT045, 048, 058 … 095`. Fixed,
  and two regression tests added — now a contiguous `UNIT045`–`UNIT052`. Scale assertions in
  `test_smoke.py`, `e2e/http_smoke.py` and `frontend/tests/browser_smoke.py` updated to
  7/2302/151. Gates: `db.load_files()`, five suites (14 build_seed tests), three formatters,
  `docker compose down -v` + rebuild + `--wait`, and `http_smoke.py` on fresh Postgres — all
  green. Live API confirms 7 companies / 2,302 observations / 422 metrics, years 2017–2040.
  **Phase 6 not started: nothing committed, no branch, no PR.**
- 2026-12-10 — **Phase 6 done. PR #8 open, CI green, awaiting the user's merge.** Three commits
  on `data/ingest-2019-batch`: tooling + source, the regenerated seed + scale assertions, then
  the CI gate (ordered so each commit is self-consistent — the gate cannot precede the data it
  checks). Decided with the user: the seed data **is** pushed (it is what `db.load_files()`
  seeds from, and CI's stack job boots from a clean clone, so a script-only repo could not boot
  or test), and the flat source is pushed too (~1.1 MB) so `build_seed.py` is runnable by anyone
  and the empty-diff gate can run in CI. Source report PDFs and the archive zips stay out.
  Both CI jobs green including the new "Seed is reproducible from source" step.

  Minor history untidiness: a prettier whitespace fix to `tools/source/README.md` landed on the
  CI commit rather than the commit that introduced the file. Harmless — CI tests branch head and
  the PR merges as a unit.

- 2026-12-11 — **2020 tranche landed (+165 observations, 2,302 → 2,467).** Four companies:
  HABECO 19, SABECO 13, TH True Milk 47, Vinamilk 86. Extraction staged outside the repo in
  `AI In Green Production/data/staging_2020/` (one build script per company, each with its
  own provenance docstring); `environment_source_records_2020.csv` is committed to
  `backend/tools/source/` alongside the merged flat table, so a fresh clone can still
  reproduce `backend/data` with `build_seed.py`.

  What this tranche actually closed: `dim_report` held **no 2020 report at all** while the
  fact table carried 123 observations dated 2020 — every one of them restated from a later
  report's historical table rather than read from a 2020 primary document. There are now
  4 registered 2020 reports (RPT040-043) and 165 observations sourced directly from them.
  2020 observations: 123 → 284.

  **A 2019 error was found and corrected on the way.** SR2019 p80 and SR2020 p38 print the
  member-company columns in the same order, `Thực phẩm sữa TH` then `Sữa TH`, and the 2019
  batch filed them swapped — 48,378,060 kWh (plus the matching intensity and diesel rows) went
  to `Sua_TH_JSC` when it belongs to `Thuc_Pham_Sua_TH_JSC`. Verified by a 170dpi render, by
  column geometry (94.1pt pitch, headers and values in lockstep), and by SR2020's KPI box
  whose stated totals only reconcile under the correct order. `entity` is part of the merge
  key, so this had to be fixed _before_ merging or TH would carry two crossed series from 2020
  onward. `staging_2020/fix_th_2019_entity_swap.py` relabels exactly 6 rows — `entity` and
  `boundary` only, no value, id, unit, page or note touched — and asserts the post-swap values
  match what the page prints.

  Seed after rebuild: 7 companies, 2,467 observations, 441 metrics (+19, all from the HABECO
  and SABECO vocabulary already documented in `staging_2020/PROGRESS.md`; the TH and Vinamilk
  scripts introduced none), 43 reports (+4), 52 units (unchanged). Fact diff: 165 added,
  0 removed, 8 modified — the 6 relabels plus 2 HABECO `source_count` 1→2 restatements — and
  **no value changed on any existing row**. `dim_metric` gained 19 rows and modified 16, all
  of them `name_variant_count` increments (8 of which flip `needs_review` to true, the drift
  guard working as designed); no curated `metric_name_vi` and no `default_unit_id` changed.

  10 new `conflicting_publications` flags, every one deliberate and explained in the row's
  `note`: TH's SR contradicts itself on THM carbon intensity (1,68 vs 0,168 kg CO2/L), on the
  scope label for THMF's 1,26, on THM water discharge (448,778 vs 451,397 m³) and on THM diesel
  (66,348 kg vs 66,348.13 L); DLM's water components do not sum to its own total; and
  Vinamilk's `total_water_consumption` disagrees with both its components and its own per-ton
  average for two of four segments. None is silently resolved.

  Gates: `db.load_files()`, ruff format + check, five suites, prettier, the frontend test, and
  both reproducibility checks — all green. Scale assertions updated to 2,467 in
  `test_smoke.py`, `e2e/http_smoke.py` and `browser_smoke.py`; the 151 missing-value count is
  unchanged.
