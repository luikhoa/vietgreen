# VietGreen Design System — MASTER

**Direction:** _The Instrument_ — a scientific research observatory — incorporating the
accessibility floor of _The Public Register_ and the scientific figure captions of _The Record_.

**Palette status:** The proposed _Instrument_ palette (§3.2) is **the selected target identity**
(OA-3). The current palette (§3.1) remains documented as the migration baseline.

**Document status:** Specification only. **No application source modified, no brand asset
replaced, no font installed, no deployment configuration changed, no test altered.** Logo assets
remain unchanged until separately approved.

**Revision 2** — incorporates owner corrections to Revision 1. Changes are listed in §17.

Provenance marks: **[Measured]** = computed or read from this repository · **[Retrieved]** =
quoted from the UI UX Pro Max corpus · **[Proposed]** = specification · **[Constraint]** = a
standing VietGreen rule.

---

## 1. Principles

1. **A figure never travels without its conditions** — entity, boundary, unit, measurement type, qualifier.
2. **Absence is typeset like presence** — four distinct states, never merged. **[Constraint]** `docs/SCOPE.md`.
3. **The caveat travels with the figure**, never only with the topic.
4. **Vietnamese is the design language; English is the translation.**
5. **Density serves reading, not impressiveness.**
6. **Refusal is a feature and must look like one.**
7. **Every figure in the interface is queried, never written.** **[Constraint]** Mirrors the rule
   `public_site.py` already enforces: _"Every figure is queried at build time and never written
   into the prose — `docs/` records two counts that shipped wrong from memory."_

**Prohibited by construction.** No component in this system aggregates an entity into a single
quality figure: no score, grade, rating, risk indicator, cross-company ranking or verdict badge.
**[Constraint]** `evidence-guardrails`, `docs/DESIGN.md`.

---

## 2. Accessibility targets — project policy, not a standards claim

**This distinction matters and Revision 1 blurred it.**

| Target                                 | Source                                                 | Status                                                                                                          |
| -------------------------------------- | ------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| All text ≥ **4.5:1**                   | WCAG 2.1 AA (1.4.3)                                    | **External standard.** Non-negotiable.                                                                          |
| Non-text / functional UI ≥ **3:1**     | WCAG 2.1 AA (1.4.11)                                   | **External standard.** Non-negotiable.                                                                          |
| Focus visible, never suppressed        | WCAG 2.1 AA (2.4.7)                                    | **External standard.**                                                                                          |
| Focus not obscured by sticky chrome    | WCAG 2.2 AA (2.4.11)                                   | **External standard.**                                                                                          |
| Body text ≥ **7:1**                    | —                                                      | **Project target.** Equals AAA (1.4.6) but adopted as _our_ policy for body copy only, not a conformance claim. |
| Body font ≥ **16px**                   | —                                                      | **Project target (OA-5).** WCAG specifies **no** minimum font size.                                             |
| Minimum rendered text **12px**         | —                                                      | **Project target.**                                                                                             |
| Interactive targets ≥ **44×44 CSS px** | WCAG 2.2 AAA (2.5.5) at 44px; AA (2.5.8) requires 24px | **Project target at 44.** Exceeds AA deliberately.                                                              |
| Focus ring **3px**                     | —                                                      | **Project target.** WCAG specifies contrast and area, not width.                                                |

**We do not claim WCAG AAA conformance.** AAA has requirements this product does not meet and
does not intend to (e.g. 1.4.8 user-selectable line spacing). We claim **AA conformance plus
project-specific targets that exceed it in named areas.**

---

## 3. Palettes

**[Constraint]** `frontend/brand/*.svg` fix `#173f30`, `#b9d98d`, `#f4f7eb` and **stay
unchanged** until a logo redesign is separately approved (OA-3, §14).

### 3.1 Current palette — baseline during migration

| Token                                                   | Value                                         | Note                                                                              |
| ------------------------------------------------------- | --------------------------------------------- | --------------------------------------------------------------------------------- |
| `--brand-forest` / `--brand-lime` / `--brand-ivory`     | `#173f30` / `#b9d98d` / `#f4f7eb`             | Fixed by logo assets                                                              |
| `--paper` / `--leaf` / `--paper-sunk` / `--paper-green` | `#f7f5ef` / `#fffefa` / `#f1efe6` / `#e9efe2` | Warm stone                                                                        |
| `--ink` / `--ink-2` / `--ink-3`                         | `#14201b` / `#4b5a53` / **`#6c7a71`**         | **[Measured]** `--ink-3` fails AA on all four surfaces: 4.47 / 4.13 / 3.91 / 3.84 |
| `--ok` / `--caution` / `--broken` / `--quiet`           | `#37664f` / `#80621f` / `#92392c` / `#5f6d64` | All ≥4.5                                                                          |

**OA-4 — required while this palette remains in use:** `--ink-3` → **`#5f6d64`**
(**[Measured]** 5.39 / 4.99 / 4.73 / 4.64 — clears 4.5 on all four). One token value. This is a
live AA failure and is fixed in Task 08 regardless of migration timing.

### 3.2 Target palette — _The Instrument_ (selected)

Achromatic ground, one accent, saturated colour reserved for meaning. **[Measured] Every ratio
computed, not estimated.** Light theme only — see §3.5.

**Surfaces**

| Token         | Value     | Role                                      |
| ------------- | --------- | ----------------------------------------- |
| `--surface-0` | `#eceeed` | Page ground                               |
| `--surface-1` | `#f9fbfa` | Panel, card, table body                   |
| `--surface-2` | `#e0e4e3` | Sunk, zebra, table header                 |
| `--surface-3` | `#d4d9d8` | Deep sunk — **non-text except `--ink-1`** |

**Ink** (ratios vs `--surface-1` / `-0` / `-2` / `-3`)

| Token     | Value     | s1    | s0    | s2    | s3    | Permitted use                                                            |
| --------- | --------- | ----- | ----- | ----- | ----- | ------------------------------------------------------------------------ |
| `--ink-1` | `#0e1715` | 17.54 | 15.64 | 14.21 | 12.77 | **Body text.** The only token clearing the 7:1 project target everywhere |
| `--ink-2` | `#3a4744` | 9.34  | 8.32  | 7.57  | 6.80  | Secondary text. **Not on `--surface-3`**                                 |
| `--ink-3` | `#51605c` | 6.36  | 5.67  | 5.15  | 4.63  | **Labels, captions, eyebrows only — never running prose**                |

**Accent, status, and their grounds** — every ground keeps its own ink ≥ 5.9

| Token         | Value     | Ground token       | Ground value          | Ink-on-ground |
| ------------- | --------- | ------------------ | --------------------- | ------------- |
| `--accent`    | `#0c5f55` | `--accent-ground`  | `#dfecea`             | **6.22**      |
| `--on-accent` | `#ffffff` | —                  | (on solid `--accent`) | **7.54**      |
| `--ok`        | `#1b5e46` | `--ok-ground`      | `#e2ebe6`             | **6.31**      |
| `--caution`   | `#6f5410` | `--caution-ground` | `#f0eadb`             | **5.93**      |
| `--broken`    | `#8a2e21` | `--broken-ground`  | `#f3e4e1`             | **6.82**      |
| `--quiet`     | `#4b5956` | `--quiet-ground`   | `#e8ebea`             | **6.11**      |

**[Measured]** Grounds sit at 1.15–1.19 against `--surface-1` — deliberately subtle. **A ground
is never the only signal**; the text or icon inside it carries the meaning. **[Retrieved]**
`ux-guidelines.csv` → _Color Only_, severity High.

**Lines**

| Token             | Value         | Gate                                            | Use                                                          |
| ----------------- | ------------- | ----------------------------------------------- | ------------------------------------------------------------ |
| `--border-subtle` | `#c2c9c7`     | none (decorative)                               | Dividers, table rules, card edges                            |
| `--border-strong` | **`#6b7673`** | **≥3:1 — [Measured] 4.53 / 4.04 / 3.67 / 3.30** | Selected, active, error boundary, any border conveying state |
| `--focus`         | `#8a6a24`     | **4.85:1 on `--surface-1`**                     | Focus ring only                                              |

**[Measured] Correction.** Revision 1 proposed `#8a9693` for `--border-strong` and asserted it
cleared 3:1 **without computing it**. It does not: **2.94 / 2.62 / 2.39 / 2.14 — fails on every
surface.** `#707c79` passes (3.04 worst, on `--surface-3`) but with no margin; **`#6b7673` is
specified** for its 3.30 worst case. If a future surface is darker than `--surface-3`, this must
be recomputed, not assumed.

### 3.3 Shape and elevation

| Token             | Value                                                           | Note                                                                             |
| ----------------- | --------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| `--radius`        | `4px`                                                           | Tightened from the current 6px — _The Instrument_ reads as constructed, not soft |
| `--radius-lg`     | `8px`                                                           | Dialog only                                                                      |
| `--radius-pill`   | `999px`                                                         | Status chips only                                                                |
| `--shadow-dialog` | `0 2px 4px rgb(14 23 21 / 8%), 0 16px 40px rgb(14 23 21 / 12%)` | **The only shadow in the system**                                                |

**[Proposed]** Cards and panels use a 1px `--border-subtle` rule, never a shadow. Elevation is
reserved for the one surface that genuinely floats: `#evidence`.

### 3.4 Data-visualisation tokens — §8

### 3.5 Dark mode — deferred

Revision 1 published a dark palette. **It is withdrawn.** It defined only four tokens, had no
status grounds, no border tokens, no chart series, and was never validated against a rendered
page.

**[Proposed]** Dark mode ships only when a _complete_ dark token set exists — every token in §3.2
and §8 — and has been independently validated at all four viewports in both locales. Until then
the system is **light-only**, and `color-scheme: light` is declared explicitly so the browser does
not auto-invert form controls. Dark mode is a future task with its own acceptance criteria.

---

## 4. Semantic tokens — complete inventory

**[Constraint]** One `:root`. Semantic names only. Adding a colour means adding a _meaning_.

```
Surface    --surface-0 --surface-1 --surface-2 --surface-3
Ink        --ink-1 --ink-2 --ink-3
Accent     --accent --accent-ground --on-accent
Status     --ok --ok-ground  --caution --caution-ground
           --broken --broken-ground  --quiet --quiet-ground
Line       --border-subtle --border-strong --focus
Shape      --radius --radius-lg --radius-pill --shadow-dialog
Type       --font-ui --font-figure
Scale      --t-xs --t-sm --t-base --t-md --t-lg --t-xl --t-2xl --t-3xl
Leading    --lh-tight --lh-body --lh-loose
Space      --s-1 … --s-8
Layout     --pad-card --pad-gutter --measure --header-h --sidebar-w
Density    --row-h --cell-pad-y --cell-pad-x --stack-gap --control-h
Data       --series-1 … --series-5 --grid --axis --marker
```

Every status token is paired with a `-ground`, so a state can be a chip, a row tint or a border
without inventing a colour at the point of use.

---

## 5. Typography, spacing, layout

### 5.1 Type roles

**[Proposed] Two roles, not three.** The serif role is deleted; the display role becomes the sans
at display settings. Rationale and font budget: §6.

| Token           | Role                                  | Family                          | Fallback                                              |
| --------------- | ------------------------------------- | ------------------------------- | ----------------------------------------------------- |
| `--font-ui`     | All interface text, headings included | IBM Plex Sans (variable `wght`) | `system-ui, "Segoe UI", Roboto, sans-serif`           |
| `--font-figure` | **Figures only — never labels**       | IBM Plex Mono                   | `ui-monospace, "SF Mono", Menlo, Consolas, monospace` |

Every fallback covers Vietnamese on modern macOS, Windows and Android, so both the unstyled and
failed-load states remain legible in the primary language.

### 5.2 Type scale

| Token      | px     | Role                              | Weight        | Leading      |
| ---------- | ------ | --------------------------------- | ------------- | ------------ |
| `--t-3xl`  | 40     | Page title (h1)                   | 600, −0.02em  | `--lh-tight` |
| `--t-2xl`  | 32     | Section (h2)                      | 600, −0.015em | `--lh-tight` |
| `--t-xl`   | 24     | Subsection (h3)                   | 600           | `--lh-tight` |
| `--t-lg`   | 20     | Lead, large figure                | 500           | `--lh-body`  |
| `--t-md`   | 18     | Emphasised body, relaxed body     | 400           | `--lh-body`  |
| `--t-base` | **16** | **Body floor (OA-5)**             | 400           | `--lh-body`  |
| `--t-sm`   | 14     | Table cells, dense UI             | 400           | `--lh-body`  |
| `--t-xs`   | **12** | **Labels, captions — hard floor** | 500, +0.02em  | `--lh-tight` |

`--lh-tight: 1.2` · `--lh-body: 1.6` · `--lh-loose: 1.75`

**[Proposed]** `--lh-body: 1.6` is a Vietnamese requirement, not a preference: stacked diacritics
(`ắ ằ ế ộ ự`) need vertical room that 1.4 does not give. **[Retrieved]** `ux-guidelines.csv` →
_Typography / Line Height_: _"Use 1.5–1.75 for body text."_

**[Retrieved]** _Typography / Line Length_: _"Limit to 65–75 characters."_ `--measure: 68ch` complies.

### 5.3 Case convention

**[Proposed] Sentence case for all interface labels, table headers, buttons and nav items, in
both locales.**

**[Measured] Correction to Revision 1.** Revision 1 claimed uppercase "destroys tone marks."
**That is wrong.** Vietnamese uppercase letters carry their diacritics correctly — `Ắ Ằ Ẳ Ế Ệ Ổ
Ộ Ờ Ợ Ử Ữ Ự` are well-formed characters, and competent fonts render them. The real reasons for
sentence case are narrower and worth stating accurately:

1. **Vertical crowding.** Uppercase Vietnamese with stacked diacritics needs more line box than
   uppercase Latin; in a tight `--t-xs` label row this is where clipping actually occurs.
2. **Rendering variance.** Diacritic placement on capitals is less consistently hinted across
   fonts and platforms than on lowercase.
3. **Length.** Vietnamese runs 10–30% longer; uppercase widens it further.
4. **Consistency.** One convention across both locales is simpler to review than a per-locale rule.

Letter-spacing of `+0.02em` on `--t-xs` is retained for small-label legibility. **Uppercase is
permitted only for warehouse identifiers** (`COM005`, `RPT016`), which are data, not labels.

### 5.4 Spacing — strict 4px grid

**[Measured] Correction to Revision 1.** Revision 1 declared a 4px grid and then listed `--s-5:
22px` and `--s-6: 30px`, which are not multiples of 4. Those values were inherited from the
current `tokens.css`. Resolved by moving to a strict grid:

| Token   | Value    | Was (current `tokens.css`) |
| ------- | -------- | -------------------------- |
| `--s-1` | 4px      | 4px                        |
| `--s-2` | 8px      | 8px                        |
| `--s-3` | 12px     | 12px                       |
| `--s-4` | 16px     | 16px                       |
| `--s-5` | **24px** | 22px                       |
| `--s-6` | **32px** | 30px                       |
| `--s-7` | 40px     | 40px                       |
| `--s-8` | 56px     | 56px                       |

Layout uses `gap` on flex/grid containers, never per-child margins.

### 5.5 Layout tokens

| Token          | > 1240 | ≤ 1240 | ≤ 860      | ≤ 750      |
| -------------- | ------ | ------ | ---------- | ---------- |
| `--pad-gutter` | 40px   | 32px   | 24px       | 16px       |
| `--sidebar-w`  | 248px  | 224px  | off-canvas | off-canvas |
| `--header-h`   | 64px   | 64px   | 56px       | 56px       |
| `--measure`    | 68ch   | 68ch   | 68ch       | 100%       |

`scroll-padding-top: var(--header-h)` is mandatory — **[Retrieved]** WCAG 2.2 AA _Focus Not
Obscured (Minimum)_: _"Offset sticky UI with scroll-padding."_

### 5.6 Density variants (OD-8)

**One axis, one attribute, token-level.** `data-density="standard" | "relaxed"`. **No component
is redefined** — only these tokens change.

| Token                           | Standard        | Relaxed         |
| ------------------------------- | --------------- | --------------- |
| `--row-h`                       | **44px**        | **52px**        |
| `--control-h`                   | **44px**        | **48px**        |
| `--cell-pad-y` / `--cell-pad-x` | 12 / 16         | 16 / 20         |
| `--stack-gap`                   | `--s-4` (16)    | `--s-6` (32)    |
| `--pad-card`                    | 20px            | 28px            |
| Body size                       | `--t-base` (16) | `--t-md` (18)   |
| Table cell size                 | `--t-sm` (14)   | `--t-base` (16) |

**[Measured] Correction to Revision 1**, which set `--row-h: 40px` at standard density while also
adopting a 44px target minimum — a direct contradiction, since table rows are interactive
(`role="button"`, Enter/Space). **Both densities now meet 44px.** Arithmetic check: 14px text ×
1.6 leading = 22.4px + (2 × 12px padding) = 46.4px ≥ 44 ✓.

**Assignment:** `#products`, `#product/<id>` → **relaxed** (consumer surfaces, OD-8). All other
routes → **standard**.

**Two rules.** Relaxed is not a separate design — same tokens, same components, same copy. And
**density never changes what is disclosed**: no caveat, omission count or scale note may be
dropped at either density.

**[Retrieved]** `styles.csv` → `data-dense-dashboard` proposes `font-size: 12-14px` and
`--table-row-height: 36px`. **Both rejected** — they violate the 16px body floor and the 44px
target minimum adopted here.

### 5.7 Breakpoints

**[Measured]** Current: `max-width` 1240 / 860 / 750, desktop-first. Audit confirmed zero
horizontal page scroll at 375 / 768 / 1024 / 1440. Retain all three, plus `prefers-reduced-motion`.

| Breakpoint | Behaviour                                                                                           |
| ---------- | --------------------------------------------------------------------------------------------------- |
| > 1240     | Sidebar + content; full table                                                                       |
| ≤ 1240     | Narrower gutters; card grid 3 → 2                                                                   |
| ≤ 860      | Sidebar off-canvas; grid → 1 column                                                                 |
| ≤ 750      | Header reduces to menu + section + language; table scroll affordance; charts switch to tall variant |

---

## 6. Font strategy and budget

### 6.1 Why two roles

**[Measured]** None of the current `--font-display` serifs (`Iowan Old Style`, `Palatino`, `Book
Antiqua`, `Georgia`) carries reliable Vietnamese diacritic coverage — which is why `vi()` exists
and why Vietnamese never receives the product's voice face.

Deleting the serif role **resolves that asymmetry by construction**: with no serif role, there is
no role Vietnamese can be excluded from. **`vi()`'s font-swap becomes unnecessary; the `vi()`
wrapper and `lang` attribute stay**, because they still drive hyphenation, line-breaking and
screen-reader language switching.

### 6.2 Budget — 200 KB compressed, first load

| File                         | Content                                                                                                        | Estimate      |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------- | ------------- |
| `plex-sans-var.<hash>.woff2` | IBM Plex Sans variable, **`wght` only** (`wdth` instanced at 100), subset `latin` + `latin-ext` + `vietnamese` | 70–95 KB      |
| `plex-mono-400.<hash>.woff2` | IBM Plex Mono Regular, same subset                                                                             | 28–38 KB      |
| **First load**               |                                                                                                                | **98–133 KB** |
| `plex-mono-600.<hash>.woff2` | Deferred — table headers, ledger figures                                                                       | 28–38 KB      |

**Worst case all three: 126–171 KB.**

> **These are estimates from metadata, not measurements.** AC-1 (§13) makes measurement of the
> actual binaries a Task 08 gate. **Metadata is not verification** — see §6.3.

**Justified exception:** dropping the `wdth` axis forfeits condensed widths. Two-axis variable
fonts carry materially more data and no component in §7 requires a condensed width. Adding one
later is a budget revision, not a silent addition.

**Fallback order if measurement exceeds budget:** (1) drop `plex-mono-600`, set table headers in
Plex Sans SemiBold; (2) substitute JetBrains Mono variable for both mono files; (3) substitute
Public Sans variable for Plex Sans.

### 6.3 Validation requirements — metadata is not proof

**[Measured]** What has been verified so far is **metadata only**: `google-fonts.csv` declares a
`vietnamese` subset for every candidate, and `google-font-licenses.json` records OFL. Neither is
evidence about a binary we have not obtained.

**Task 08 must verify against the actual files:**

| #   | Check                                          | Method                                                                                                         |
| --- | ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| V1  | Licence text present in the downloaded package | Read `OFL.txt`; confirm it covers the exact family and version                                                 |
| V2  | Glyph coverage                                 | Enumerate the font's `cmap` and assert every codepoint in `U+1EA0–1EF9`, `U+0300–0323` and `U+20AB` is present |
| V3  | Rendering quality                              | Visually inspect `ắ ằ ẳ ẵ ặ ế ệ ổ ỗ ộ ờ ở ỡ ợ ử ữ ự Ắ Ế Ộ Ự` at 12px, 16px and 40px                            |
| V4  | Compressed size                                | `ls -l` the subset `.woff2` after build                                                                        |
| V5  | Browser behaviour                              | Confirm swap, no CLS, correct variable-axis instancing in Chromium and WebKit                                  |
| V6  | Both deployment modes                          | Live backend **and** built `dist/`                                                                             |

**If V2 or V3 fails for IBM Plex, the fallback order in §6.2 applies.** A family is not adopted on
the strength of a CSV row.

### 6.4 `@font-face` and caching

```css
@font-face {
  font-family: 'Plex Sans VG';
  src: url('fonts/plex-sans-var.<hash>.woff2') format('woff2-variations');
  font-weight: 100 700;
  font-display: swap;
  unicode-range: U+0000-00FF, U+0100-024F, U+0300-0323, U+1EA0-1EF9, U+20AB;
}
```

**Content-hashed filenames are mandatory.** **[Measured] Correction to Revision 1**, which
recommended adding `fonts` to `vercel.json`'s `immutable` rule without requiring hashing.
`immutable` on a stable filename means a corrected font cannot be shipped to anyone who has
cached it — for up to a year. **Immutable caching is permitted only for content-hashed assets.**

Because the frontend has no build step, the hash is produced manually and embedded in the
filename when the font is added. This is deployment planning only (OA-1); no configuration is
changed in this task.

**[Measured]** Static-deployment compatibility is confirmed: `copy_frontend()` copies directories
wholesale, so `frontend/fonts/` lands at `/app/fonts/`, and `@font-face src` resolves relative to
the **stylesheet**, as the build's own comment states for `tokens.css`. **No `APP_ASSET_REFS`
entry is required.** CSP `font-src 'self'` permits same-origin fonts.

**Metric-compatible fallback.** Specify `size-adjust`, `ascent-override`, `descent-override` on a
paired fallback `@font-face` so the swap does not reflow. **[Retrieved]** _Typography / Font
Loading_: _"Reserve space with fallback font."_

---

## 7. Component specifications

Specs map to **existing class names** (Task 03 inventory) so implementation is a restyle, not a
rewrite. **[Constraint]** The 8 static DOM IDs (`sidebar nav menu breadcrumb lang content evidence
evidence-body`) survive unchanged; `#content` remains a single wholesale-replaced render target.

### 7.1 Absence states — four, never merged

**[Constraint]** `docs/SCOPE.md`. The system's most important component family.

| Component     | Means                           | Treatment                                                                       | Example                                        |
| ------------- | ------------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------- |
| `.value-zero` | **A measured zero**             | Identical weight, size, alignment to a non-zero figure. Never greyed, never `—` | `0` products                                   |
| `.empty`      | **No evidence recorded**        | Dashed `--border-subtle`, `--ink-2` body, ≥56px tall                            | "No product claims."                           |
| `.note.scope` | **Not available at this grain** | Solid left rule `--caution`, ground `--caution-ground`                          | "Company metrics are not a product footprint." |
| `.planned`    | **Descoped**                    | `--ink-3` on `--surface-2`, `aria-disabled`, status label                       | `Đã loại khỏi phạm vi`                         |

**AC-7:** distinguishable from one another in a screenshot with the copy removed.

### 7.2 Table (`.tablewrap`, `table`, `.metricrow`)

- Wrapper `overflow-x: auto`; the page never scrolls sideways.
- Sticky header on `--surface-2`; headers `--t-xs`, `--ink-2`, **sentence case** (§5.3).
- Numeric cells `--font-figure` with `tabular-nums`, right-aligned. **Text cells never mono.**
- Row height `--row-h` (44 / 52); zebra `--surface-2`.
- Rows keep `tabindex="0"`, `role="button"`, Enter/Space parity, 3px focus ring.
- **New — `.tablewrap--scrollable`:** when `scrollWidth > clientWidth`, a persistent right-edge
  gradient plus a `--t-xs` label naming the hidden columns. **[Measured]** At 375 the table is
  680px in a 307px box with no indication the columns exist.

### 7.3 Evidence dialog (`#evidence`) — preserve, restyle only

**[Measured]** Verified correct by real key events in Task 04: focus enters on open, `Escape`
closes, **focus returns to the exact triggering row**. Non-negotiable; AC-9 regression-tests it.

Restyle only: `--surface-1`, `--radius-lg`, `--shadow-dialog`, 3px focus ring, close button
**44×44** (currently 40), `--t-xs`/`--ink-3` terms and `--t-base`/`--ink-1` descriptions.

**New — `.dl__absent`:** a provenance field with no value renders "Not recorded" in `--ink-3`
italic, never as a blank cell.

### 7.4 Provenance strip (new, `.provenance`)

```
742 t CO₂e  ·  actual  ·  company  ·  operational control  ·  SR2024 p.31  ·  ✓ link resolves
└ figure ─┘   └──────────── conditions, --t-xs --ink-3 ───────────┘   └ --ok ┘
```

Collapses to two lines at ≤750. **Never to zero lines** — tier 1 disclosure (§9).

### 7.5 Reporting span (new, `.reporting-span`) — OD-4

Replaces the bare `2019–2040`.

```
Reported   2020–2025                      ← actuals only, --ink-1
Targets    2030, 2040 (beyond reported)   ← --t-xs --ink-3, only when present
```

**[Measured] Three data facts this component must handle** — all verified against
`backend/data/fact_environment_metric.csv`, not assumed:

1. **`measurement_type` has ten values, not two.** `actual` 2670 · `reported_reduction` 47 ·
   `capacity` 9 · `target` 9 · `annualized_saving` 7 · `reported_increase` 3 · `neutralization` 3
   · `saving` 1 · `design_requirement` 1 · `narrative` 1. "Actuals vs targets" is a **false
   binary**. **81 rows are non-actual; 72 are neither actual nor target**
   (2,751 − 2,670 − 9 = 72). Revision 2 stated 81 for both, conflating "not actual" with
   "neither" — recounted directly from `backend/data/fact_environment_metric.csv`.
2. **Only COM004 changes.** Its span is `2019–2040` today and `2020–2025` on actuals — **both
   ends move.** Revision 1 gave "2019–2025" as the example; that was wrong, derived from memory
   rather than query. Every other company's span is unchanged by this fix.
3. **Targets are not always future.** COM005 has targets at **2019 and 2024**, inside its
   reported span (2017–2025). The label "beyond reported" is applied **per year**, only where
   `year > last_actual_year` — never to the block.

Where no target exists, the Targets line is **absent**, not empty.

### 7.6 Coverage summary (new, `.coverage-summary`) — OD-5

Replaces the featured company on `#home`. Aggregate, dataset-wide, no entity named.

**[Constraint] Every figure is queried at render time. None is written into the markup.**
**[Measured]** Current values, confirmed against `backend/data/` for specification purposes only —
these are **illustrative of shape, not literals to ship**:

```
7 companies · 2,751 observations · 450 metrics · 30 products · 20 claims · 49 sources
Reported 2017–2025. Some records are forward-looking targets.
```

Each figure binds to a catalog field; the reported range binds to the **actuals-only** bounds
(§7.5). **AC-14** forbids naming a single company here. **AC-21** forbids a hardcoded figure.

### 7.7 Cards, chips, controls, nav

- `.card` — `--surface-1`, 1px `--border-subtle`, `--radius`, `--pad-card`. Hairline rules over
  shadows; `--shadow-dialog` is for `#evidence` only.
- `.tag` — status chip, `--radius-pill`, always **icon or text plus colour**, never colour alone.
- `.toolbar` — all controls `--control-h` (44 / 48). Result count adjacent, `aria-live="polite"`.
  **New:** a "Clear filters" control appears once any filter is active.
- `.skip-link`, `#nav` active state with `aria-current="page"` — **[Measured]** already correct;
  preserve. **[Retrieved]** _Navigation / Active State_.

---

## 8. Data visualisation

### 8.1 Series tokens

| Token        | Value        | Use                                      |
| ------------ | ------------ | ---------------------------------------- |
| `--series-1` | `#0c5f55`    | Primary series                           |
| `--series-2` | `#8a6a24`    | Second                                   |
| `--series-3` | `#4b5956`    | Third                                    |
| `--series-4` | `#8a2e21`    | Fourth                                   |
| `--series-5` | `#1b5e46`    | Fifth                                    |
| `--grid`     | `#dfe4e2`    | Gridlines — decorative, no contrast gate |
| `--axis`     | `--ink-3`    | Axis text (≥4.5 on all surfaces)         |
| `--marker`   | `--series-N` | Point fill                               |

**AC-8: no chart colour is a literal.** **[Measured]** `#eaf0e3`, `#417a4a`, `#56825b` are
hardcoded at `app.js:642,656,659` and will not follow a palette change. Migrate **with** the
palette, not after.

Beyond 3 series: add dash pattern and direct end-of-line labels. **[Retrieved]** `charts.csv`:
_"never encode category solely by bar color."_

### 8.2 Mandatory furniture — all four, both densities

1. **Numbered figure caption** — _"Figure 3. Hazardous waste, Masan High-Tech Materials, 2018–2025."_
2. **Omission count** — _"7 exact points · 0 observations omitted (missing, estimated, inequality-qualified, or more than one value in a year)."_
3. **Scale note when truncated** — _"Axis starts at 20.05, not zero."_
4. **Unit**, stated once, never converted.

**AC-10:** items 2 and 3 are not optional and not collapsible. The caption absorbs them; it does
not replace them.

### 8.3 Chart typography — fixes audit D4

**[Measured]** Text declared at 11px renders at **4.53px** at 375 and 15.63px at 1440 because it
scales with `viewBox="0 0 750 230"`.

**[Proposed]** SVG text is not scaled: render labels as HTML positioned over the SVG, or hold the
SVG at a fixed intrinsic size and let the _container_ scroll. Axis and marker text resolve to
`--t-xs` (12px) at every viewport. Tall variant at ≤750: ~375×280, fewer x-labels, same data,
same disclosures.

### 8.4 Rules the data imposes — non-negotiable

**[Constraint]** All implemented and verified; carry forward intact.

- `chartablePoints()` — no interpolation, no averaging within a year, no inequality-qualified
  values, no null years.
- A gap between non-adjacent years is drawn as a **gap**.
- Year-over-year only between genuinely adjacent years.
- PGI `edition_year` is an **edition label, not a time axis** — never charted as a trend.
- The published PGI overall index is **never recomputed or summed**.
- **No cross-company ranking.** Province ranking within one edition is permitted — provinces are
  governments, not the companies the rule protects.

---

## 9. Evidence and provenance

**Three tiers.**

1. **Always visible:** figure, unit, measurement type, and any caveat that changes meaning.
2. **One interaction:** full 13-field provenance (dialog), other sources (`<details>`).
3. **A page away:** methodology, full register, exports.

**The rule that makes tiering safe: a caveat may never be demoted to tier 2 or 3.** Progressive
disclosure applies to _detail_, never to _qualification_.

**Link health** renders as text + colour + date — _"Link resolves (checked 12 Dec 2026)"_ — never
a bare coloured dot.

**Claim–evidence separation.** A claim and its backing are different objects, never merged into
one indicator. Absent backing: _"The claim is recorded; its backing is not."_

**Caveat placement** (audit D5 was a placement failure):

| Caveat                                   | Must appear at                        |
| ---------------------------------------- | ------------------------------------- |
| Some records are forward-looking targets | Every reporting span (§7.5)           |
| Metric names retain source language      | The metric search input               |
| PGI editions are not a time series       | PGI page (already correct)            |
| Axis does not start at zero              | Each affected chart (already correct) |
| Company metrics ≠ product footprint      | Each product page (already correct)   |

---

## 10. Accessibility requirements

Targets and their provenance are in §2.

| #   | Requirement                                                              | Current state                                                    |
| --- | ------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| A1  | Body ≥7:1 (project); all text ≥4.5:1 (AA) on every surface it appears on | **[Measured]** `--ink-3` fails at 3.84–4.47                      |
| A2  | Functional borders / non-text UI ≥3:1 (AA)                               | `--border-subtle` 1.62 — decorative only; `--border-strong` 3.30 |
| A3  | Focus ring 3px, 2px offset, never removed                                | 2px today                                                        |
| A4  | Interactive targets ≥44×44 (project)                                     | 42px controls at 375; 40px dialog close                          |
| A5  | Minimum rendered text 12px, **SVG included**                             | 4.53px in charts                                                 |
| A6  | Never colour alone                                                       | Status chips already pair text + colour                          |
| A7  | Keyboard parity for every pointer action                                 | Already correct                                                  |
| A8  | Focus returns to trigger on dialog close                                 | **Already correct — preserve**                                   |
| A9  | `prefers-reduced-motion` honoured                                        | Already correct                                                  |
| A10 | One `<h1>`; landmarks; `aria-current` on nav                             | Already correct                                                  |
| A11 | Focus not obscured by sticky chrome (WCAG 2.2 AA)                        | `scroll-padding-top: var(--header-h)`                            |
| A12 | `color-scheme: light` declared while dark mode is deferred               | Not declared                                                     |

---

## 11. Bilingual requirements

### 11.1 Design rules

1. **Compose and review in Vietnamese first.** English is the translation.
2. **Every component validated against the longer string.** Vietnamese runs ~10–30% longer.
3. **No component may depend on a typeface that cannot set Vietnamese** — satisfied by §5.1.
4. **Sentence case** in both locales (§5.3).
5. **No drop caps, no `::first-letter` styling.** A drop cap on `Đ`, `Ư` or `Ấ` clips the
   diacritic or breaks the baseline. **[Retrieved]** A direct rejection of `styles.csv` →
   `editorial-grid-magazine`, which prescribes both.
6. **`--lh-body: 1.6` minimum** for Vietnamese body text.
7. **Never truncate mid-diacritic**; prefer wrapping to ellipsis.

### 11.2 Locale initialisation — fixes audit D1 and D2

**[Measured]** `renderNav()` runs at `app.js:170`; `setLocale(detect())` at `:1270`. The nav is
built in the default locale and `apply()` cannot repair it — it writes plain `<span>`s with no
`data-i18n`. Result: a permanently mixed interface for every English-first visitor.

- **AC-13a:** locale resolves **before any render**; no component may assume its text is static.
- **AC-13b:** the breadcrumb renders **translated** labels. It currently prints the raw key —
  `Workspace / nav.companies` — in both locales, because `app.js:1243` takes the key, not
  `tr(key)`. "Workspace" and "Profile" become catalogue keys.

### 11.3 Translation regression gate (OD-6 / OA-2)

**[Measured]** `scan_untranslated.py` reports **327** — exactly its recorded baseline, unmoved.
The raw count is **not** a valid gate: it mixes chrome with data that must stay English.

**Classification**

| Class                         | Content                                                                                 | Gated?                                           |
| ----------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------ |
| **A — Actionable chrome**     | Headings, labels, buttons, notes, empty states, table headers                           | **Yes — target 0**                               |
| **B — Source data**           | Company/brand/report/facility names, `dim_source.source_type`, `dim_province.region_en` | No — exempt. Translating these is a _data error_ |
| **C — Warehouse identifiers** | `COM005`, `RPT016`, `bridge_product_award`                                              | No — exempt                                      |
| **D — Unlisted coded values** | `PRODUCT_IDENTITY_ONLY`, `DIRECT_PRODUCT`                                               | **Yes** — fix by adding to `CODES` in `i18n.js`  |
| **E — Mixed lines**           | Chrome and data on one line                                                             | Split, then classify each part                   |

**The gate must be identity-based, not count-based.** **[Measured] Correction to Revision 1**,
which proposed a ratchet on `count(A) + count(D)`. A bare count is **maskable**: translating one
existing string while adding one new untranslated string leaves the total unchanged and the
regression invisible — exactly the failure mode this gate exists to prevent.

**[Proposed] Mechanism:**

1. A committed **inventory** of every known class-A/D string, keyed by a stable fingerprint
   (normalised text + route), each with its classification and, for B/C, a one-line justification.
2. CI fails if **any string appears that is not in the inventory** — regardless of the total.
3. CI fails if the total **increases**.
4. Removing an entry (translating it) is a normal, reviewable diff; **adding** one requires an
   explicit inventory update, which is visible in review.

So: a new untranslated string fails on rule 2 even when rule 3 passes. Both are required; neither
alone is sufficient.

**[Measured] Why this is needed at all:** `test_i18n.js` asserts catalogue **symmetry**, never
**coverage**. It passes today with 327 English lines on Vietnamese pages and always would.

**Sequencing (OD-7):** restructure `#reports` first — 102 of the 327 lines live there — then
classify, then ratchet.

---

## 12. Preserved behaviours — non-negotiable

Verified working in Task 04. A redesign that loses any of these has failed regardless of how it looks.

1. Evidence dialog focus lifecycle (enter → Escape → **return to trigger**).
2. Table rows: `tabindex="0"`, `role="button"`, Enter/Space parity.
3. `chartablePoints()` — no interpolation, no averaging, no fabricated adjacency.
4. Both `.scale-note` implementations.
5. Chart omission counts.
6. Counted-not-written summaries (`supportSummary`, `citationSummary`).
7. Dashed absence frames and "No photograph held".
8. `Descoped` / `Partial` rail labels.
9. Zero horizontal page scroll at all four viewports.
10. Zero page errors and console warnings across all routes.
11. One `:root`, semantic names, single stylesheet layer.

---

## 13. Acceptance criteria, allocated to tasks

**[Measured] Correction to Revision 1**, which presented these as a single "Task 07" list. Task 07
is a planning task; criteria requiring application code belong to Tasks 08–11.

| #     | Criterion                                                                                          | Owning task | Verified by                                 |
| ----- | -------------------------------------------------------------------------------------------------- | ----------- | ------------------------------------------- |
| AC-1  | First-load font payload ≤200 KB compressed, **measured**                                           | 08          | `ls -l` on built `dist/`                    |
| AC-2  | OFL licence text ships in `frontend/fonts/`; covers the exact family and version                   | 08          | File inspection (V1)                        |
| AC-3  | Vietnamese glyph coverage verified from the **binary**; rendering inspected at 12/16/40px          | 08          | `cmap` enumeration (V2) + visual (V3)       |
| AC-4  | `unicode-range` includes `U+1EA0–1EF9`, `U+0300–0323`, `U+20AB`                                    | 08          | CSS inspection                              |
| AC-5  | No text renders below 12px anywhere, SVG included                                                  | 10          | Browser pass                                |
| AC-6  | No page-level horizontal scroll at 375/768/1024/1440, both locales                                 | 11          | Browser pass                                |
| AC-7  | The four absence states are mutually distinguishable with copy removed                             | 09          | Visual diff                                 |
| AC-8  | No colour literal in `app.js` / `overview.js`                                                      | 10          | `grep -E '#[0-9a-fA-F]{3,6}'` → empty       |
| AC-9  | Evidence dialog focus lifecycle intact                                                             | 11          | Keyboard test (Task 04 harness)             |
| AC-10 | Every chart: caption, omission count, unit; scale note when truncated                              | 10          | Browser pass                                |
| AC-11 | Every component validated in both locales at all four viewports                                    | 11          | Browser pass                                |
| AC-12 | Reporting spans show actuals only; targets labelled per year. **`summary.observations` unchanged** | 10          | `test_static_build.js:89` passes            |
| AC-13 | Locale resolves before first render; breadcrumb shows translated labels                            | 09          | Browser pass, both locales                  |
| AC-14 | No single company featured on `#home` in a position implying selection                             | 10          | Visual review                               |
| AC-15 | All four existing suites pass; `test_static_parity.py` green                                       | 11          | CI                                          |
| AC-16 | `#reports` restructured **before** its content is translated                                       | 10          | Sequencing (OD-7)                           |
| AC-17 | No inline event handlers anywhere in markup                                                        | 09          | `grep -E 'on(click\|error\|load)='` → empty |
| AC-18 | Contrast matrix published; every token passes its gate                                             | 08          | Computed table in the PR                    |
| AC-19 | `prefers-reduced-motion` honoured; no layout-shifting hover                                        | 09          | Browser pass                                |
| AC-20 | One `:root`, one stylesheet layer, no `--legacy-*`, no appended override block                     | 08          | Code review                                 |
| AC-21 | **No aggregate figure or date range is hardcoded** — all bind to queried data                      | 10          | Code review + `grep` for literal counts     |
| AC-22 | Interactive targets ≥44×44 at both densities                                                       | 09          | Measured in browser                         |
| AC-23 | `color-scheme: light` declared; no dark-mode tokens shipped                                        | 08          | CSS inspection                              |
| AC-24 | Translation inventory committed; identity-based gate active                                        | 11          | CI (OA-2)                                   |

**[Measured] AC-17 is empirically grounded.** Under `script-src 'self'` the inline handler does
not fire, the fallback stays hidden, and the browser logs _"Executing inline event handler
violates the following Content Security Policy directive 'script-src'"_. `imageOrInitial()`
(`app.js:31`) carries exactly such a handler. Latent today — all 13 referenced product images and
all 7 logos exist — but it defeats the "No photograph held" state the moment one does not.

---

## 14. Logo design brief (OD-3b / OA-3) — brief only

**[Constraint]** `frontend/brand/*.svg` stay byte-identical until separately approved.

**What the mark must say:** a _record_ of what was disclosed — an instrument reading, not a leaf.
The mark must not imply endorsement, growth or approval. **Avoid:** leaves, checkmarks, shields,
globes, upward arrows, gradients.

**Form:** geometric, constructed, legible at 16px favicon and in one colour. Suggested territory —
a measurement mark: a gauge tick, a baseline with a datum, a bracket denoting a bounded quantity.
The existing `V` monogram is a reasonable base and need not be abandoned.

**Colour:** must work in one ink. Under the adopted palette: `--ink-1` on `--surface-1` and the
reverse. The accent appears only if it survives greyscale.

**Vietnamese:** if the wordmark sets Vietnamese, diacritics must be drawn, not auto-composed.

**Deliverables when commissioned:** monogram, horizontal lockup, reversed, favicon ≤16px,
one-colour variant, clear-space and minimum-size rules.

**Coordination (OA-3):** the adopted palette is achromatic-plus-teal; the existing mark fixes
`#173f30` and `#b9d98d`. During migration the mark keeps its own colours and is treated as a
fixed asset placed on the new ground — **[Measured]** `#173f30` on `--surface-1 #f9fbfa` is
**11.04:1**, so the existing mark remains legible on the new palette. The redesign is a
coordinated future task, not a blocker for Tasks 08–11.

---

## 15. Open items for the owner

| ID   | Item                                                      | Status                                                                                                        |
| ---- | --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| OA-1 | Font caching                                              | **Planning approved.** Content-hashed filenames are a precondition (§6.4). No deployment change in this task. |
| OA-2 | Classified translation gate                               | **Approved in principle.** Identity-based mechanism specified (§11.3). CI change is Task 11.                  |
| OA-3 | Palette adopted; logo redesign coordinated later          | **Approved.** §14 carries the brief and the migration note.                                                   |
| OA-4 | `--ink-3` → `#5f6d64` while the current palette is in use | **Approved.** Task 08.                                                                                        |
| OA-5 | 16px body                                                 | **Approved.** §5.2.                                                                                           |

---

## 16. What this system deliberately does not define

No score, grade, rating, index or composite. No cross-company ranking. No "greenwashing risk"
indicator. No verdict badge. No per-product summary marker. No trend across PGI editions. No
company→province join. No dark mode (deferred, §3.5).

**[Constraint]** These are not gaps. Each is a documented decision in `docs/DESIGN.md`,
`docs/SCOPE.md`, `docs/PROVINCIAL_GREEN_INDEX.md` or the `evidence-guardrails` skill. A request to
add one is a request to change the product's stance, and belongs to the owner.

---

## 17. Revision 2 — changes from Revision 1

| #   | Change                                                                         | Reason                                                                                                                                                                                                                       |
| --- | ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | `--border-strong` `#8a9693` → **`#6b7673`**                                    | **[Measured]** `#8a9693` fails 3:1 on all four surfaces (2.14–2.94). `#707c79` passes at 3.04 worst; `#6b7673` gives 3.30. Revision 1 asserted the gate without computing it.                                                |
| 2   | `--row-h` 40 → **44**; `--control-h` **44/48** added                           | Revision 1 adopted a 44px minimum and then specified 40px interactive rows — a contradiction.                                                                                                                                |
| 3   | Sentence case specified; uppercase claim corrected                             | Revision 1 claimed uppercase "destroys tone marks." **Wrong** — `Ắ Ế Ộ Ự` are well-formed. Real reasons restated accurately (§5.3).                                                                                          |
| 4   | Dark mode **withdrawn**                                                        | Revision 1 shipped four dark tokens with no grounds, borders or series, unvalidated.                                                                                                                                         |
| 5   | All grounds, `--on-accent`, radii, shadow, layout tokens given concrete values | Revision 1 named them without values.                                                                                                                                                                                        |
| 6   | `--s-5` 22→**24**, `--s-6` 30→**32**                                           | Revision 1 declared a 4px grid and listed non-multiples.                                                                                                                                                                     |
| 7   | §2 added: targets separated into external standards vs project policy          | Revision 1 implied 16px and 7:1 were WCAG requirements. They are not.                                                                                                                                                        |
| 8   | §6.3 added: binary-level font validation (V1–V6)                               | Revision 1 treated CSV metadata as verification.                                                                                                                                                                             |
| 9   | Content-hashed font filenames required before immutable caching                | Revision 1 recommended `immutable` on stable filenames — uncorrectable for a year.                                                                                                                                           |
| 10  | Translation gate made **identity-based**, not count-based                      | A bare ratchet is maskable: translate one string, add one, total unchanged.                                                                                                                                                  |
| 11  | §7.5 / §7.6 rewritten from queried data                                        | Revision 1 gave SABECO as "2019–2025" from memory. **[Measured]** It is **2020–2025** — both ends move. Also: `measurement_type` has ten values, not two; and COM005's targets (2019, 2024) fall _inside_ its reported span. |
| 12  | AC table allocated to Tasks 08–11                                              | Revision 1 presented them as one Task 07 list.                                                                                                                                                                               |
| 13  | Section cross-references corrected                                             | Revision 1 cited `§9.4` and `§7 ReportingSpan`, neither of which existed.                                                                                                                                                    |

---

## 18. Revision 3 — corrections made during Task 08 implementation

| #   | Change                                                                                                                           | Reason                                                                                                                                                                                                                                                   |
| --- | -------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **`measurement_type` arithmetic corrected**: 81 rows are _non-actual_; **72** are neither actual nor target (2,751 − 2,670 − 9). | Revision 2 conflated the two figures. Recounted from the warehouse CSV.                                                                                                                                                                                  |
| 2   | **`--on-accent-muted: #cddedb` added** (5.41:1 on `--accent`).                                                                   | Browser validation found the only contrast failure in the build: `--rail-muted` on an accent ground measured **3.03:1**. Neither `--ink-3` nor `--rail-muted` is legible there, so muted-on-accent needed its own token.                                 |
| 3   | **Fonts are static faces, not variable.** Sans Regular 400 + SemiBold 600, Mono Regular 400.                                     | §6.2 assumed a variable `wght` axis. The official `@ibm/plex-sans` 2.0.0 and `@ibm/plex-mono` 2.5.0 packages ship **no variable font** — statics only. The measured static set fits the budget, so no subsetting and no `brotli` dependency is required. |
| 4   | **Measured payload replaces the estimate**: 183,716 B = **179.41 KB** (budget 200 KB, headroom 21,084 B).                        | §6.2 gave 98–133 KB estimated from metadata. AC-1 required measurement.                                                                                                                                                                                  |
| 5   | **`--brand-ivory` removed from interface text** (9 call sites → `--on-accent`).                                                  | It is a _logo_ colour. Using it as interface text is the drift the one-authoritative-palette rule exists to prevent; `--on-accent` also measures higher (7.54 vs 6.95).                                                                                  |
| 6   | **Global `small { font-size: max(var(--t-xs), 0.83em) }`.**                                                                      | `<small>` inherits ~0.83em and computed to 10px inside `--t-xs` parents — 175 instances per page, below the 12px floor, invisible to a CSS grep.                                                                                                         |
| 7   | **`--surface-rail` / `--surface-rail-deep` added.**                                                                              | The dark sidebar is always-dark _chrome_, not dark mode. §3.5 defers dark mode but the rail still needed named tokens rather than reusing brand greens.                                                                                                  |
