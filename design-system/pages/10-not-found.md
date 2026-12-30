# Unmatched hash — record not found

## Purpose

**[Measured]** An implemented route behaviour, not a page: `missing()` (`app.js:1230`) is the
`|| missing` fallback in the dispatch object. Reached by an unknown route name **or** a known
route with an id that does not resolve (`companyDetail` / `productDetail` call it directly).

## Observed behaviour

**[Measured]** At `#nope/xyz`: `h1` is absent, breadcrumb reads `Workspace / Profile / xyz`, and
`#content` holds `"Record not found. Back to overview →"`. Nav shows no active item.

## Required changes

| #   | Issue                                                                   | Fix                                                                           |
| --- | ----------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| 1   | **No `<h1>`**                                                           | Every rendered view needs exactly one `<h1>` (A10). Add "Record not found"    |
| 2   | **Breadcrumb shows `Profile` and a raw id**                             | `Profile` is a hardcoded English literal; it becomes a catalogue key (AC-13b) |
| 3   | Does not distinguish _unknown route_ from _known route, unknown record_ | Two different facts; two messages                                             |

## Layout

```
Workspace / Not found
┌───────────────────────────────────────────────────────────────┐
│ Record not found                                         (h1) │
│                                                               │
│ No record in this dataset matches COM999.                     │ ← names what was sought
│                                                               │
│ [Back to overview →]  [Browse companies →]  [Browse products →]│
└───────────────────────────────────────────────────────────────┘
```

Mobile: identical, single column, links stack at `--control-h`.

## Components and density

`.empty` · page heading · link row. **Standard.**

## Data and API

None. Rendered entirely from the hash.

## Bilingual

Both messages come from the catalogue. The id is data and renders verbatim — **escaped**, since it
is user-controlled input echoed into markup (`esc()` already handles this).

## Accessibility

`#content` has `tabindex="-1"` and receives focus on route change, so the new heading is announced.
Links ≥44px.

## Disclosures

**[Proposed]** The copy must not imply the record exists elsewhere or that the dataset is
incomplete. "No record in this dataset matches X" is accurate; "This page is not available yet"
would wrongly suggest unfinished work — the distinction §7.1 exists to protect.

## Acceptance criteria

AC-5, AC-6, AC-11, AC-13, AC-22.
