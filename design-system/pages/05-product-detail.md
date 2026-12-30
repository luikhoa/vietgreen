# `#product/<id>` — Product record

## Purpose and users

**[Measured]** The best-composed page in the product today (audit §6). P2 consumer, P3
investigator. **Relaxed density.**

## Primary tasks

1. See what is recorded about this product.
2. See which claims exist and what backs each.
3. Understand what is _not_ known, and why.
4. Reach the company profile.

## Information hierarchy

1. Hero — photo, name, company link, pack, **evidence coverage panel**
2. Tabs — Overview · Sustainability claims · Sources & evidence · Data quality
3. Overview: product information · environmental evidence (with the grain caveat) · company link
4. Certifications · Awards · Claims — each with its own absence state

## Layout

### Desktop

```
Workspace / Products / COM001-P001
┌ .hero ─────────────────────────────────────────────────────────────┐
│ ┌────────┐  Product record · COM001-P001                           │
│ │ [photo]│  Hanoi Premium – Lon Sleek              (h1)            │
│ └────────┘  HABECO ↗ · 330 ml; 24 cans/carton                      │
│             [Beer] [Sleek can]        ┌ Evidence coverage ───────┐ │
│                                       │ 2 sources                │ │ ← figure mono,
│                                       │ 0 claims recorded        │ │   LABEL NOT mono
│                                       │ No product-level         │ │   (§5.1 fix)
│                                       │ environmental evidence   │ │
│                                       └──────────────────────────┘ │
└────────────────────────────────────────────────────────────────────┘
[Overview] Sustainability claims  Sources & evidence  Data quality
┌ Product information ─────────┐  ┌ Environmental evidence ─────────┐
│ Brand        Hanoi Premium   │  │ ◻ No product-level evidence     │
│ Variant      Sleek can       │  │ Exact ingredient list is        │
│ Size / pack  330 ml; 24      │  │ intentionally left blank rather │
│ Packaging    Sleek aluminium │  │ than inferred.                  │
│ Ingredients  Not recorded    │  │ ┌ .note.scope ────────────────┐ │
│ ABV (%)      4.9             │  │ │ Product-level indicators    │ │
│ Record grain 1 row = 1       │  │ │ are not available in this   │ │
│              package variant │  │ │ dataset. Company metrics    │ │
└──────────────────────────────┘  │ │ are not a product footprint.│ │
                                  │ └─────────────────────────────┘ │
┌ Certifications & scope ──────┐  ┌ Awards ─────────────────────────┐
│ ┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐ │  │ ┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐ │
│ │ No certifications in    │ │  │ │ No awards recorded.         │ │
│ │ the dataset.            │ │  │ └ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘ │
│ └ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘ │  └─────────────────────────────────┘
└──────────────────────────────┘
```

**[Measured] Fix:** three large near-identical dashed boxes currently stack vertically, giving a
great deal of vertical space to "nothing here". **Pair them two-up** at >860 and compress empty
frames to `--s-7` height when the section has no content at all.

### Mobile (≤750)

```
┌─────────────────────────────┐
│ ☰  Product           [VI]   │
│ ┌─────────┐                 │
│ │ [photo] │                 │
│ └─────────┘                 │
│ Hanoi Premium – Lon     (h1)│
│ HABECO ↗ · 330 ml           │
│ ┌ Evidence coverage ──────┐ │
│ │ 2 sources               │ │
│ │ 0 claims recorded       │ │ ← .value-zero, full weight
│ └─────────────────────────┘ │
│ ◀ Overview │ Claims │ So… ▶ │
│ Product information         │
│ Brand         Hanoi Premium │
│ …                           │
│ ┌ ─ No certifications ─ ─ ┐ │
│ └ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘ │
└─────────────────────────────┘
```

## Components and density

`.hero` · `.tabs` · `.dl` · `.note.scope` · `.empty` · `.tag` · `.product-photo-frame` ·
`.claim` (shared with `#claims`). **Relaxed.**

## Data and API

`/api/catalog` only. `dim_product`, `fact_product_verification`,
`fact_product_sustainability_claim`, `bridge_product_source`, `bridge_product_certification`,
`bridge_product_award`, `bridge_claim_source`, `dim_source`, `fact_source_check`.

## States

Four distinct absences appear on this one page, which makes it the best test of §7.1:

| State                       | Example                                                                                |
| --------------------------- | -------------------------------------------------------------------------------------- |
| Measured zero               | "0 claims recorded" — `.value-zero`, full weight                                       |
| No evidence recorded        | "No certifications in the dataset." — `.empty`                                         |
| Not available at this grain | "Company metrics are not a product footprint." — `.note.scope`                         |
| Deliberately not inferred   | "Exact ingredient list is intentionally left blank rather than inferred." — body prose |

**AC-7** is effectively verified on this page.

## Bilingual

**[Measured] Vocabulary fix for P2.** "Record grain", "Evidence coverage" and raw coded values
(`PRODUCT_IDENTITY_ONLY`) are warehouse vocabulary on the most consumer-facing page. Coded values
belong in `CODES` (class D, §11.3); "Record grain" needs a plain-language label in both locales.

## Accessibility

Company link is a real `<a>` with an external-link indicator where it leaves the app. Tabs
`aria-selected`. Empty frames are readable text, not `aria-hidden` decoration.

## Disclosures

The grain caveat appears **here**, at the point of use. No summarising badge. No verdict.

## Acceptance criteria

AC-5, AC-6, **AC-7**, AC-11, AC-17, AC-19, AC-21, AC-22.
