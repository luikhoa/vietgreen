# `#reports` — Sources and data

## Purpose and users

**[Measured]** Today the largest DOM and weakest hierarchy: 2,219 words, 64 focusable elements,
**six unrelated `<h2>` sections**. 102 of the 327 untranslated lines live here. P1 and P4.

**OD-7: restructure before translating.** Otherwise the same prose is translated twice.

## Primary tasks

1. Check whether cited sources still resolve.
2. Browse the source and report register.
3. Consult the Vietnam Ecolabel register.
4. Export a table.

## Information hierarchy — four groups, not six sections (OD-4/D-4)

**[Proposed]** The six sections are genuinely four jobs. Restructure **in place using the existing
`tabs()` component** — no new route, no router change, no static-build change.

| Group                             | Absorbs                                                   | Why                                       |
| --------------------------------- | --------------------------------------------------------- | ----------------------------------------- |
| **1. Citation health**            | _Citation health_                                         | A quality report over `fact_source_check` |
| **2. Source and report register** | _Browse the record_, _Product sources_, _Company reports_ | One register, three current views         |
| **3. Vietnam Ecolabel register**  | _Vietnam Ecolabel register_                               | **Standalone by design** — see below      |
| **4. Take the data**              | _Take the data_                                           | An export tool                            |

**[Constraint] Group 3 must remain visibly separate and joined to nothing.** `CLAUDE.md`:
_"The table is standalone on purpose — no FK to dim_company or dim_product, because none of the 13
holders is a company studied here. That absence is the finding, not a gap."_ The restructure must
not imply a relationship by placing it inside the register.

## Layout

### Desktop

```
Workspace / Sources and data
Sources and data                                          (h1)
Where every figure came from, whether the citation still works,
and how to take the data away.

[Citation health] Register  Ecolabel register  Take the data   ← .tabs

── Citation health ─────────────────────────────────────────────────
┌ .ledger ──────────────────────────────────────────────────────────┐
│ Sources checked      49  ████████████████████░░░░   --ok           │
│ Still resolve        41  ██████████████████░░░░░░                  │
│ Moved host            3  ██░░░░░░░░░░░░░░░░░░░░░░   --caution      │
│ Do not resolve        5  ███░░░░░░░░░░░░░░░░░░░░░   --broken       │
└───────────────────────────────────────────────────────────────────┘
Snapshot dated <checked_at>. Link health is a fact about the citation,
not about the claim it supports.                        ← disclosure

── Register (tab) ──────────────────────────────────────────────────
[Search sources and reports…] [All companies ▾] [Type ▾]   [Clear]
┌ .tablewrap ───────────────────────────────────────────────────────┐
│ Title           │ Company │ Type   │ Year │ Link        │ ID       │
└───────────────────────────────────────────────────────────────────┘
```

### Mobile (≤750)

```
┌─────────────────────────────┐
│ ☰  Sources & data    [VI]   │
│ Sources and data        (h1)│
│ ◀ Health │ Register │ Eco ▶ │
│ ┌ Sources checked    49   ┐ │
│ │ ████████████░░░░        │ │
│ │ Still resolve      41   │ │
│ │ ██████████░░░░░░        │ │
│ └─────────────────────────┘ │
│ Snapshot dated …            │
└─────────────────────────────┘
```

## Components and density

`.tabs` · `.ledger` · `.ledger-row` · `.ledger-bar` · `.legend` · `.tablewrap--scrollable` ·
`.source-item` · `.toolbar` · export buttons. **Standard.**

## Data and API

`/api/catalog` — `dim_source`, `dim_report`, `fact_source_check`, `bridge_product_source`,
`dim_ecolabel_certificate`. Export via `/api/export?table=` (live) or
`window.STATIC_EXPORT_URL(table)` (static).

**[Constraint]** Export is a **navigation, not a fetch** — `app.js` asks for the URL rather than
the body. Any restyle of the export control must keep it an `<a>`/navigation.

**[Constraint]** `check_source_links.py` makes live network requests and is **deliberately not in
the CI reproducibility gate**. The ledger reads a committed snapshot; the page must date it.

## States

| State                                        | Treatment                                                                                     |
| -------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Link resolves / moved / broken / not checked | Four distinct treatments, text + colour + date                                                |
| Measured zero in a ledger row                | `.value-zero`, full weight; bar renders at zero width with the track visible                  |
| Empty filter                                 | "No source matches these filters."                                                            |
| Ecolabel register                            | Standalone; carries its own explanatory note that none of the 13 holders is a studied company |

## Bilingual

**[Constraint]** `dim_source.source_type` is **English data**, not chrome — class B, exempt from
the translation gate (§11.3). Report titles and file names are data. Everything else is chrome and
is in scope for OD-7.

## Accessibility

Tabs `aria-selected`. Ledger bars are decorative; the figure beside each is the accessible value —
**never encode a count in bar width alone**. Export controls are links with explicit file-type text.

## Disclosures

Link-health snapshot date. The statement that link health describes the **citation**, not the
claim. The ecolabel register's standalone status.

## Acceptance criteria

AC-5, AC-6, AC-7, AC-11, **AC-16** (restructure before translation), AC-19, AC-21, AC-22.
