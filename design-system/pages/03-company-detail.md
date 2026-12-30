# `#company/<id>` — Company profile

## Purpose and users

The analytical core. **[Measured]** 4 tabs, a 25-row paginated table, a live chart, 50 focusable
elements. P1 researcher.

## Primary tasks

1. Read a multi-year series for one metric, with its scope.
2. Scan all observations; filter by text and year; page through.
3. Open any observation's full provenance.
4. Reach the company's products and reports.

## Information hierarchy

1. Hero — name, industry, **reporting span**, coverage figures
2. Tabs — Overview & metrics · Products · Reports & evidence · Data notes
3. Overview: observed changes → coverage by category → **metric trend chart** → observations table

## Layout

### Desktop

```
Workspace / Companies / COM002
┌ .hero ─────────────────────────────────────────────────────────────┐
│ [logo]  Company profile · COM002                                   │
│         Masan High-Tech Materials               (h1)               │
│         Materials & Mining · Vietnam                               │
│         ┌ .reporting-span ─────────────┐   ┌ .hero-side ─────────┐ │
│         │ Reported  2018–2025          │   │ Evidence and coverage││
│         │ (no targets recorded)        │   │ 5 reports            ││
│         └──────────────────────────────┘   │ 63 metrics · 742 obs ││
└────────────────────────────────────────────┴──────────────────────┴─┘
[Overview & metrics] Products  Reports & evidence  Data notes   ← .tabs
─────────────────────────────────────────────────────────────────────
Observed changes          (h2)   — .finding cards, like-for-like actuals only
─────────────────────────────────────────────────────────────────────
Environmental data coverage (h2) — .coverage-list by category
─────────────────────────────────────────────────────────────────────
Metric trends             (h2)
[metric ▾] [series: entity · boundary · unit · type ▾]
┌───────────────────────────────────────────────────────────────────┐
│  t                                                                │
│  3.2k ┤        ●───●                                              │ ← --series-1
│  2.1k ┤   ●───●     ╲                                             │
│  1.0k ┤  ╱           ●        ○ gap = non-adjacent years          │
│       └──┬────┬────┬────┬────┬──                                  │
│         2018 2019 2020 2021 2022                                  │
└───────────────────────────────────────────────────────────────────┘
Figure 1. Hazardous waste, Masan High-Tech Materials, 2018–2025.    ← §8.2
7 exact points · 0 observations omitted (missing, estimated,
inequality-qualified, or more than one value in a year). Unit: t.
Axis starts at 1,240 t, not zero.                                   ← .scale-note
─────────────────────────────────────────────────────────────────────
Environmental observations (h2)
[Search metrics…] [All years ▾]   742 observations        [Clear]
┌ .tablewrap ───────────────────────────────────────────────────────┐
│ Metric            │ Year │  Value │ Unit │ Scope │ Review          │ ← sentence case
│ Chất thải nguy hại│ 2025 │ 11,881 │ t    │ comp. │ Extracted       │ ← row 44px
└───────────────────────────────────────────────────────────────────┘
                                      ← Previous  page 1 of 30  Next →
```

### Mobile (≤750)

```
┌─────────────────────────────┐
│ ☰  Company          [VI]    │
│ [logo] Masan High-Tech  (h1)│
│ Reported 2018–2025          │
│ 5 reports · 63 metrics      │
│ ◀ Overview │ Products │ R…▶ │ ← tabs scroll horizontally
│ Observed changes            │
│ … .finding cards, 1 col     │
│ Metric trends               │
│ [metric ▾]                  │
│ [series ▾]                  │
│ ┌─────────────────────────┐ │
│ │   tall chart variant    │ │ ← ~375×280, axis text 12px
│ │   fewer x labels        │ │    NOT scaled (audit D4)
│ └─────────────────────────┘ │
│ Figure 1. Hazardous waste…  │
│ 7 points · 0 omitted        │
│ Observations                │
│ ┌─────────────────────────┐ │
│ │Metric    │Year│  Value →│ │
│ │…         │2025│  11,881 │ │
│ └─────────────────────────┘ │
│ ▸ Scroll for unit, scope,   │ ← .tablewrap--scrollable
│   review                    │
│ ◀ Prev   1 of 30   Next ▶   │
└─────────────────────────────┘
```

## Components and density

`.hero` · `.tabs` · `.reporting-span` · `.finding` · `.coverage-list` · chart + caption ·
`.tablewrap--scrollable` · `.metricrow` · `#evidence` · `.paging`. **Standard.**

## Data and API

`/api/catalog` (company, products, reports, `company_categories`), `/api/metrics?company_id=…
&page=&q=&year=`, `/api/company-metrics?company_id=`, `/api/series?company_id=&metric_id=`,
`/api/insights?company_id=`.

**[Constraint]** The last three are **reimplemented in `static-api.js`** and held to the SQL by
`test_static_parity.py`. Any change to filtering, ordering or paging must move in lockstep.

## States

| State               | Treatment                                                                                                    |
| ------------------- | ------------------------------------------------------------------------------------------------------------ |
| Loading (table)     | `.empty` "Loading…" written into `#metrictable` before `await`; request-token guard discards stale responses |
| Loading (chart)     | Same pattern in `#chart`                                                                                     |
| Empty filter        | "No observation matches these filters." — not "0 results"                                                    |
| No chartable points | "No unique values qualify for this chart. See the observations table." — a **finding**, not an error         |
| Error               | `.error` inside the panel; `target.isConnected` guard prevents writing to a dead node                        |
| Unknown id          | `missing()` → see `10-not-found.md`                                                                          |

## Bilingual

**[Measured]** The metric search queries `metric_name_vi` / `source_metric_name_vi` only
(`server.py:92`). An English-locale user searching English metric names gets nothing. **The search
input must state that it matches Vietnamese source names** — copy fix, no backend change.

Metric labels: Vietnamese shows `metric_name_vi`; English shows `metric_name_en`, which
`dim_metric` marks as editorial. Neither is invented at render time.

## Accessibility

Rows: `tabindex="0"`, `role="button"`, Enter/Space → dialog; focus returns to the row on close
(**preserve — AC-9**). Tabs are buttons with `aria-selected`. Chart has `role="img"` and a
descriptive `aria-label`. Pagination buttons ≥44px and announce the new page via `aria-live`.

## Disclosures

Reporting span (§7.5) · chart caption, omission count, scale note (§8.2) · "Review status is shown
for each record" · the data-notes tab's scope rules.

## Acceptance criteria

AC-5, AC-6, AC-8, AC-9, AC-10, AC-11, AC-12, AC-15, AC-19, AC-21, AC-22.
