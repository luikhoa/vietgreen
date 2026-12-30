# `#provinces` — Provincial Green Index

## Purpose and users

**[Measured]** The weakest information design in the product (audit §6): **63 bars in a flat list,
no province search, no pagination**, and three stacked caveat blocks before the first control.
P4 policy researcher.

**OD-6: searchable, filterable, paginated — before any map.**

## Primary tasks

1. Find one province's published score.
2. Compare provinces within a single edition.
3. Understand why cross-edition comparison is invalid.
4. Export.

## Information hierarchy

1. Title + purpose line
2. **One** consolidated methodology note (not three stacked blocks)
3. Controls — **province search** (new), edition, component, region, count, clear
4. Results — grouped by region, paginated, with the scale note
5. Source attribution

## Layout

### Desktop

```
Workspace / Provincial Green Index
Provincial Green Index                                    (h1)
882 published scores: 63 provinces, 3 editions, 5 components.
Reference data about provincial government, not about the companies
in this dataset.

┌ .note.warn ───────────────────────────────────────────────────────┐
│ VCCI rebuilt the indicator set between editions, so these are      │
│ three separate cross-sections, not a time series. Ranking          │
│ provinces within one edition is sound; reading one province        │
│ across editions mostly measures methodology. Nothing here is       │
│ joined to any company.                     ← ONE note, not three   │
└───────────────────────────────────────────────────────────────────┘

[Search province…] [2024 edition ▾] [Overall index ▾] [All regions ▾]
                                          63 provinces        [Clear]

Bar axis starts at 20.05, not zero.     Published range 20.709–28.995  ← .scale-note

── Red River Delta ──────────────────────────────────── 11 provinces ── ← region GROUP
 1  Hải Phòng        ████████████████████████████████  28.995
 2  Hà Nam           ██████████████████████████████░░  28.042
 8  Nam Định         ████████████████████████████░░░░  27.107
── Mekong River Delta ───────────────────────────────── 13 provinces ──
 2  Vĩnh Long        ███████████████████████████████░  28.157
 7  Đồng Tháp        █████████████████████████████░░░  27.413
                                   ← Previous   1–20 of 63   Next →
Source: _data_pgi_file_general_file_…_PGI_2024_VN_web_final.xlsx
The published overall index is VCCI's own total, never recomputed here.
```

### Mobile (≤750)

```
┌─────────────────────────────┐
│ ☰  Provincial index  [VI]   │
│ Provincial Green Index  (h1)│
│ ┌ VCCI rebuilt the         │ │
│ │ indicator set…           │ │
│ └─────────────────────────┘ │
│ [Search province…         ] │
│ [2024 edition ▾]            │
│ [Overall index ▾]           │
│ [All regions ▾]             │
│ 63 provinces        [Clear] │
│ Axis starts at 20.05        │
│ ── Red River Delta ──────   │
│  1 Hải Phòng                │
│    ████████████████  28.995 │ ← value right-aligned,
│  2 Hà Nam                   │   --font-figure tabular
│    ██████████████░░  28.042 │
│ ◀ Prev  1–20 of 63  Next ▶  │
└─────────────────────────────┘
```

## Components and density

`.toolbar` (with new province search) · `.bar-row` · `.bar-track` · `.rank` · `.scale-note` ·
`.section-label` (region group header) · `.paging` · `.note.warn`. **Standard.**

## Data and API

`/api/province-index` — pre-rendered whole as `province-index.json` in the static build.
`dim_province`, `dim_pgi_component`, `fact_province_green_index`.

**[Constraint]** Three rules this data carries, all asserted by tests:

1. `edition_year` is an **edition label, not a time axis** — never charted as a trend, never
   offered as a series selector.
2. The published overall index is **never recomputed or summed** from components.
3. There is **deliberately no company→province bridge**. `docs/PROVINCIAL_GREEN_INDEX.md` records
   why (the reports list legal entities, not facilities). The page must not imply one.

## New behaviour (OD-6)

| Addition            | Spec                                                                                                                                       |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| **Province search** | Matches `province_name` and `province_name_en`. Diacritic-insensitive matching is **desirable** but must not alter display text            |
| **Region grouping** | Region becomes a visual group, not only a filter. Group header shows the region name and its count                                         |
| **Pagination**      | 20 per page. **Rank numbers are absolute** — page 2 starts at 21, never restarts at 1                                                      |
| **Ranking**         | Permitted **within one edition**. Provinces are governments, not the companies the no-ranking rule protects — the page already states this |

## States

| State                         | Treatment                                                                                                                                                |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Empty search                  | "No province matches that name."                                                                                                                         |
| Edition with no overall index | **[Measured]** `test_static_build.js` asserts some edition publishes no overall value — that combination must render a `.note.scope`, not an empty chart |
| Zero score                    | `.value-zero` at full weight                                                                                                                             |

## Bilingual

`province_name` (Vietnamese) and `province_name_en` are both **data**. `region_en` is English
data — class B, exempt. Component names exist in both locales in the dimension table. Chrome from
the catalogue.

## Accessibility

Bars are decorative; the numeric value beside each is the accessible content. Region group headers
are real headings so screen-reader users can navigate by region. Pagination announces via
`aria-live`. **Never encode score by bar length alone.**

## Disclosures

The methodology note (consolidated), the scale note, the source filename, and the
never-recomputed statement. **The scale note is mandatory whenever the axis is truncated** —
and it always is here, because scores cluster 20.7–29.0.

## Acceptance criteria

AC-5, AC-6, AC-10, AC-11, AC-19, AC-21, AC-22.
