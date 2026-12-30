# `#quality` — Method and scope

## Purpose and users

**[Measured]** 389 words, 4 `<h2>`. Content is excellent and under-trafficked. Renamed from "Data
Quality" — "quality" invites reading as a grade.

**[Measured] Critical placement finding (audit D5).** This page already carries the
forward-looking-targets caveat (`app.js:1208`) while the misleading reporting span appears on
`#companies`. Under §9 the caveat now travels with the figure — but it stays here too, as the
canonical statement.

## Primary tasks

1. Understand how observations were reviewed and what the review statuses mean.
2. Understand what each observation measures and what may not be compared.
3. Understand what the dataset refuses to do.

## Information hierarchy

1. Title + purpose line
2. **How the observations were reviewed** — the review-status ledger
3. **What each observation measures** — measurement types, including targets
4. **Product-level environmental evidence** — the grain limitation
5. **How to read these records** — the four interpretation rules

## Layout

### Desktop

```
Workspace / Method and scope
Method and scope                                          (h1)
What the dataset records about its own reliability. Read this
before using a figure.

── How the observations were reviewed ──────────────────────────────
┌ .ledger ──────────────────────────────────────────────────────────┐
│ Extracted      2,328  ██████████████████████░░   --ok              │
│ Needs review     274  ███░░░░░░░░░░░░░░░░░░░░░   --caution         │
│ Not reported     149  ██░░░░░░░░░░░░░░░░░░░░░░   --quiet           │
└───────────────────────────────────────────────────────────────────┘
"Not reported" is a measured result: the source was read and the
figure was absent.                           ← absence as a finding

── What each observation measures ──────────────────────────────────
┌ .matrix ──────────────────────────────────────────────────────────┐
│ actual                2,670   Reported for a stated period        │
│ reported_reduction       47   A change the source states           │
│ capacity                  9   Installed capability, not output     │
│ target                    9   A commitment, NOT a result           │
│ annualized_saving         7   …                                    │
│ …                                                                 │
└───────────────────────────────────────────────────────────────────┘
Reporting spans on company pages count ACTUALS only. Targets are
listed separately and are not a reported result.    ← canonical note

── How to read these records ───────────────────────────────────────
1. Values and units are preserved — nothing converted or summed.
2. Scope matters — entity, boundary and measurement type must match.
3. There is no green score, no company ranking, no life-cycle
   assessment. Coverage counts describe what was found.
4. Absence is a result, not a gap.
```

### Mobile (≤750)

```
┌─────────────────────────────┐
│ ☰  Method & scope    [VI]   │
│ Method and scope        (h1)│
│ How the observations were   │
│ reviewed                    │
│ Extracted      2,328        │
│ ████████████████░░░░        │
│ Needs review     274        │
│ ███░░░░░░░░░░░░░░░░         │
│ Not reported     149        │
│ ██░░░░░░░░░░░░░░░░░         │
│ "Not reported" is a         │
│ measured result…            │
│ What each observation       │
│ measures                    │
│ actual          2,670       │
│ target              9       │
│ …                           │
└─────────────────────────────┘
```

## Components and density

`.ledger` · `.ledger-row` · `.matrix` · `.note` · `.overview-guide`. **Standard.**

## Data and API

`/api/catalog` — `quality` (review-status counts), `measurement_types`, `summary`,
`fact_product_verification`.

**[Measured] Every figure on this page is counted at render time.** `supportSummary()` /
`citationSummary()` already follow this rule — _"Counted rather than written down, so the
sentences stay true as evidence changes."_ Extend it to the measurement-type table: there are
**ten** measurement types, not two, and the list must enumerate what the data holds, not a
remembered subset. **AC-21.**

**[Measured] Documentation drift, for the owner (not fixed here).** `CLAUDE.md` records
review_status as _"extracted 1638 / needs_review 260 / not_reported 148"_. The committed data is
**2,328 / 274 / 149** — the note predates the 2025 ingest. The page must render the live counts;
the stale note is a docs issue, logged in the implementation plan.

## States

| State                           | Treatment                                                      |
| ------------------------------- | -------------------------------------------------------------- |
| Measured zero in a ledger row   | `.value-zero`, full weight, track visible at zero width        |
| A measurement type with no rows | Omitted from the table, since the table enumerates what exists |

## Bilingual

Measurement types and review statuses are **coded values** — class D (§11.3). Each must exist in
`CODES` for both locales. **[Measured]** Several currently render as raw codes, which is the
designed failure mode for an unlisted value (visibly a code rather than invented English), but it
is still an incomplete catalogue.

## Accessibility

Ledger bars decorative; figures are the accessible content. The four rules are an ordered list
because they are genuinely sequential guidance.

## Disclosures

This page _is_ the disclosure. Its statements are canonical; the point-of-use caveats elsewhere
are excerpts that must not contradict it.

## Acceptance criteria

AC-5, AC-6, AC-7, AC-11, AC-19, **AC-21**, AC-22.
