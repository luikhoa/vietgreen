# `#companies` — Companies

## Purpose and users

A complete, unranked list of the seven companies with their coverage. **[Measured]** The thinnest
page at 112 words. P1 researcher primarily.

## Primary tasks

1. See every company and how much is recorded for each.
2. Filter by industry; find a company by name.
3. Enter a company profile.

## Information hierarchy

1. Page title + purpose line
2. Toolbar — search, industry filter, **result count**, clear-filters
3. Card grid, one per company
4. Each card: name → industry → coverage figures → **reporting span** → enter

## Layout

### Desktop

```
Workspace / Companies
Companies                                              (h1, --t-3xl)
Review data coverage and explore company environmental profiles.

┌ .toolbar ──────────────────────────────────────────────────────────┐
│ [Search companies…      ] [All industries ▾]  7 companies  [Clear] │ ← --control-h 44
└────────────────────────────────────────────────────────────────────┘
┌ .company-card ────┐ ┌───────────────────┐ ┌───────────────────┐
│ [logo] HABECO     │ │ [logo] Masan…     │ │ [logo] Minh Phú   │
│ Food & Beverage   │ │ Materials & Mining│ │ Seafood           │
│ 60     4      23  │ │ 742    4     63   │ │ 319    4     75   │ ← --font-figure
│ Observ. Prod. Met.│ │ …                 │ │ …                 │ ← --t-xs --ink-3
│ ─────────────────  │ │                   │ │                   │
│ Reported 2019–2024│ │ Reported 2018–2025│ │ Reported 2021–2025│ ← .reporting-span
│            View → │ │            View → │ │            View → │
└───────────────────┘ └───────────────────┘ └───────────────────┘
(3 cols >1240 · 2 cols ≤1240 · 1 col ≤860)
```

### Mobile (≤750)

```
┌─────────────────────────────┐
│ ☰  Companies         [VI]   │
├─────────────────────────────┤
│ Companies               (h1)│
│ [Search companies…        ] │ ← full width, 44px
│ [All industries ▾]          │
│ 7 companies         [Clear] │
│ ┌─────────────────────────┐ │
│ │ [logo] HABECO           │ │
│ │ Food & Beverage         │ │
│ │ 60  Observations        │ │ ← stacks
│ │ 4   Products            │ │
│ │ 23  Metrics             │ │
│ │ Reported 2019–2024      │ │
│ │                 View →  │ │
│ └─────────────────────────┘ │
└─────────────────────────────┘
```

## Components and density

`.toolbar` · `.company-card` · `.mini-stats` · `.reporting-span` (new) · `.logo-frame` ·
`.value-zero` · `.empty`. **Standard.**

## Data and API

`/api/catalog` only — `dim_company`, `dim_industry`, `company_stats`, plus `dim_product` for the
product count. **No request is made when filtering**; `run()` filters `D` in memory.

**[Measured] Ordering.** `companyList()` applies **no sort**. The rendered order happens to look
alphabetical because the insertion order in `db.py` lands that way — it is an accident, and would
scramble if a company were added. **Specify an explicit sort by company name.** This is not a
ranking: it is a stable, non-evaluative order.

## States

| State               | Treatment                                                                                                       |
| ------------------- | --------------------------------------------------------------------------------------------------------------- |
| Loading             | Not applicable — data is already in `D`                                                                         |
| Empty filter result | `.empty` — "No company matches these filters. Clear the filters to see all seven." **Never** a bare "0 results" |
| Measured zero       | A company with 0 products renders `0` in `.value-zero`, same weight as any figure                               |
| Error               | Inherited from the catalog failure path                                                                         |

**[Retrieved]** `ux-guidelines.csv` → _Search / No Results_: _"Show 'No results' with
suggestions."_ Applied — **but** the suggestion must not imply the user erred when the dataset
genuinely has no match.

## Bilingual

Chrome from the catalogue. Company names, industry names are data. Card figures use
`--font-figure`; their **labels do not** (§5.1).

## Accessibility

Cards are `<a>`, one tab stop each, 3px focus ring. Result count is `aria-live="polite"`. Search
has a visible label or `aria-label`. Controls ≥44px.

## Disclosures

`.reporting-span` carries the actuals-only bound and, where present, target years (§7.5).

## Acceptance criteria

AC-5, AC-6, AC-7, AC-11, AC-12, AC-13, AC-19, AC-21, AC-22.
