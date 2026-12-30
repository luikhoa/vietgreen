# `#products` — Products

## Purpose and users

The consumer entry surface. **Relaxed density** (OD-8). P2 consumer primarily, P3 secondarily.

**[Measured]** 13 of 30 products carry an `image_path`; all 13 files exist. The other 17 carry an
empty path, so no `<img>` is emitted and the "No photograph held" frame renders directly.

## Primary tasks

1. Find a product by name or brand.
2. See at a glance whether any claim is recorded and whether anything backs it.
3. Enter a product record.

## Information hierarchy

1. Title + purpose line
2. Toolbar — search, company filter, claim-evidence filter, count, clear
3. Card grid — photo · company · name · pack/variant · evidence state · claim count

## Layout

### Desktop

```
Workspace / Products
Products                                               (h1)
Product variant records, sustainability claims, and source evidence.

[Search products or brands…] [All companies ▾] [Claims: any ▾]  30 products  [Clear]

┌ .product-card ────┐ ┌───────────────────┐ ┌───────────────────┐
│ ┌───────────────┐ │ │ ┌───────────────┐ │ │ ┌ ─ ─ ─ ─ ─ ─ ─┐ │
│ │   [photo]     │ │ │ │   [photo]     │ │ │ │ No photograph│ │ ← .empty frame,
│ └───────────────┘ │ │ └───────────────┘ │ │ │ held         │ │   dashed, NOT an
│ HABECO            │ │ Vinamilk          │ │ └ ─ ─ ─ ─ ─ ─ ─┘ │   error
│ Hanoi Premium –   │ │ Green Farm …      │ │ Minh Phú          │
│ Lon Sleek         │ │                   │ │ …                 │
│ 330 ml; 24 cans   │ │ 1 L; carton       │ │ …                 │
│ ◻ No product-level│ │ ◆ 2 claims        │ │ ◻ No claims       │ ← text + colour,
│   evidence        │ │   1 third-party   │ │                   │   never colour alone
└───────────────────┘ └───────────────────┘ └───────────────────┘
```

### Mobile (≤750)

```
┌─────────────────────────────┐
│ ☰  Products          [VI]   │
│ Products                (h1)│
│ [Search products or brands] │ ← 48px (relaxed)
│ [All companies ▾]           │
│ [Claims: any ▾]             │
│ 30 products         [Clear] │
│ ┌─────────────────────────┐ │
│ │     [photo]             │ │
│ │ HABECO                  │ │
│ │ Hanoi Premium – Lon     │ │
│ │ Sleek                   │ │
│ │ 330 ml; 24 cans/carton  │ │
│ │ ◻ No product-level      │ │
│ │   evidence              │ │
│ └─────────────────────────┘ │
└─────────────────────────────┘
```

## Components and density

`.toolbar` · `.product-card` · `.product-photo-frame` · `.empty` · `.tag`. **Relaxed** — 18px
body, 20/28 padding, 48px controls.

## Data and API

`/api/catalog` only. `dim_product`, `dim_brand`, `dim_company`,
`fact_product_sustainability_claim`, `fact_product_verification`, `bridge_claim_source`.
**No network request on filter** — in-memory over `D`.

**[Proposed] Align the claim filter with `#claims`.** Today it is binary (has / hasn't) while
`#claims` filters by **support level** — the same concept at two resolutions. Offer the same
support-level vocabulary here: _any · third-party backed · self-declared · none recorded_.

## States

| State         | Treatment                                                                           |
| ------------- | ----------------------------------------------------------------------------------- |
| No photograph | `.empty` frame reading "No photograph held" — a **measured absence**, not a failure |
| No claims     | `.tag` "No claims recorded" — a result                                              |
| No evidence   | `.tag` "No product-level evidence"                                                  |
| Empty filter  | `.empty` — "No product matches these filters."                                      |

**[Measured] Latent risk.** `imageOrInitial()` (`app.js:31`) uses an inline `onerror`, which
**does not fire under `script-src 'self'`** — empirically confirmed. It is unreachable today
because every referenced file exists, but it defeats this page's primary absence state the moment
one does not. **AC-17.**

## Bilingual

Product names, brands, pack descriptions are **data** — unchanged in both locales. Everything else
from the catalogue. **[Measured]** Several card strings are currently English literals.

## Accessibility

Cards are `<a>`, one tab stop. Photo `alt` is the product name; the "No photograph held" frame is
text, not a decorative placeholder. Evidence state is text + colour.

## Disclosures

No aggregate per product. **No badge summarising whether a product is "green".** **[Constraint]**
Evidence counts show availability, not verification.

## Acceptance criteria

AC-5, AC-6, AC-7, AC-11, AC-17, AC-19, AC-21, AC-22.
