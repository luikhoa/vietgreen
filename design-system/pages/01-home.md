# `#home` — Overview

## Purpose and users

Orientation and method. Answers _what is in this dataset, how was it gathered, and where does it
stop_ — before a reader reaches any single company. Serves all four personas as the entry point.

**[Measured]** Today it is the most overloaded page: 1,904 words, 6 SVGs, 2 tables, 44 focusable
elements, and its **first `<h2>` is a specific company's name** — which reads as selection on a
platform that forbids ranking (audit §6).

## Primary tasks

1. Understand the dataset's size and boundaries.
2. Understand the method and its refusals (no score, no ranking).
3. Reach a company, product or claim.

## Information hierarchy

1. **Coverage summary** (aggregate, no entity named) — OD-5
2. **What the evidence supports / where it runs out** — the method statement
3. **Explore** — routes into the three list pages
4. **Insight spotlight** — observed changes, each labelled as a comparison of like-for-like actuals

## Layout and content structure

Narrative band and tool band are **visually distinguished** — audit found them interleaved with
no separation between "read this" and "use this".

### Desktop (>1240)

```
┌──────────┬──────────────────────────────────────────────────────────────┐
│ sidebar  │ Workspace / Overview                      [Tiếng Việt] […]   │
│          ├──────────────────────────────────────────────────────────────┤
│ #nav     │ Published environmental disclosure, traced to source   (h1)  │
│          │ Lead paragraph, --measure 68ch                               │
│          │                                                              │
│          │ ┌─ .coverage-summary ────────────────────────────────────┐   │
│          │ │ 7 companies · 2,751 observations · 450 metrics         │   │
│          │ │ 30 products · 20 claims · 49 sources                   │   │
│          │ │ Reported 2017–2025. Some records are forward-looking   │   │
│          │ │ targets.                        ← queried, not written │   │
│          │ └────────────────────────────────────────────────────────┘   │
│          │ ───────────────────────── rule ───────────────────────────   │
│          │ NARRATIVE BAND                                               │
│          │ What the evidence supports    │  Where the coverage runs out │
│          │ (counted sentences)           │  (counted sentences)         │
│          │ ───────────────────────── rule ───────────────────────────   │
│          │ TOOL BAND                                                    │
│          │ Explore: [Companies →] [Products →] [Claims →]               │
│          │ ───────────────────────── rule ───────────────────────────   │
│          │ Observed changes (figure captions, §8.2)                     │
└──────────┴──────────────────────────────────────────────────────────────┘
```

### Mobile (≤750)

```
┌───────────────────────────────┐
│ ☰  Overview        [VI]       │ ← header reduced, audit D6
├───────────────────────────────┤
│ Published environmental …(h1) │
│ Lead paragraph                │
│ ┌─ .coverage-summary ───────┐ │
│ │ 7 companies               │ │
│ │ 2,751 observations        │ │ ← stacks, --stack-gap
│ │ 450 metrics               │ │
│ │ Reported 2017–2025        │ │
│ └───────────────────────────┘ │
│ ──────── rule ──────────────  │
│ What the evidence supports    │
│ Where the coverage runs out   │
│ ──────── rule ──────────────  │
│ [Companies →][Products →]     │
│ [Claims →]                    │
│ ──────── rule ──────────────  │
│ Observed changes (1 col)      │
└───────────────────────────────┘
```

## Navigation and entry points

Entry: `/` → `/app/`, the brand link, or a direct hash. Exits: the three list pages, plus each
insight's "Explore metric" deep link carrying `?metric=&entity=&boundary=&unit=&type=`.

## Components and density

`.coverage-summary` (new) · `.overview-section` · `.finding` · `.pair-chart` · `.note` ·
`.empty`. **Density: standard.**

## Data and API

`/api/catalog` (dimensions, `summary`, `years`, `company_stats`, `company_categories`, `quality`)
and `/api/insights`. Static: `catalog.json`, `insights.json`. `data/home.json` is held to a
**10 KB budget** by `test_static_build.js` — the coverage summary must not inflate it.

## States

| State            | Treatment                                                                            |
| ---------------- | ------------------------------------------------------------------------------------ |
| Loading          | `#content` shows the shell's `.loading`; catalog `.then()` performs the first render |
| Error            | Error card + **Retry button with a JS-attached listener** (CSP)                      |
| Empty            | Not reachable — the catalog always returns rows                                      |
| Missing evidence | "Where the coverage runs out" is counted from data, never written                    |

## Bilingual

All chrome from the catalogue. Company and metric names are **data** and stay in source language.
The coverage sentence must be composed, not concatenated — Vietnamese word order differs.

## Accessibility

One `<h1>`. Band headings are `<h2>`. The Explore links are links, not buttons. Charts follow §8.2
in full.

## Disclosures

Dataset bounds and the forward-looking-targets note appear **here**, not only on `#quality`.

## Acceptance criteria

AC-5, AC-6, AC-10, AC-11, AC-13, **AC-14** (no company featured), **AC-21** (no hardcoded figure).
