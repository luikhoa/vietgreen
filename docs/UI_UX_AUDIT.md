# VietGreen UI/UX audit and implementation notes

> **Status notice, added 2026-12-30.** This document is the **original audit, preserved as
> written** — its findings, limitations and remaining-work items describe the interface as it
> stood at the time of the audit, and must not be read as a description of the current
> implementation. Only two things were added later: this notice, and a **status line beneath
> each remaining-work item**, naming the files or checkpoint that resolved it. The items
> themselves are intact, and an item with no status line is still open.

## Findings and priorities

1. **Insight discovery:** The original overview opened with a promotional panel and four coverage counts, requiring users to find trends themselves. The overview now starts with calculated, source-referenced changes and links to the matching company metric and scope.
2. **Interpretation:** Counts of observations and metrics describe reporting coverage, not performance. This distinction is now stated beside company discovery and preserved in company coverage.
3. **Evidence:** Company observations include report names, page numbers and scope; the source PDFs are not included in the demo. Product sources are associated with products, not individual claims. Claim records now explicitly say this and link to available product sources rather than implying independent verification.
4. **Analytical context:** The existing chart already separates entity, boundary, unit and measurement type, excludes ambiguous observations, and preserves values. The chart now breaks its line at missing years. Findings use only unique, exact, consecutive-year actuals with the same recorded series fields and a positive baseline.
5. **Visual hierarchy and accessibility:** The existing green workspace and navigation remain. An editorial findings list, restrained surfaces, readable hierarchy, keyboard focus treatment and responsive layouts improve the overview. Further browser-based contrast and assistive-technology testing is needed.

## Data and calculation limitations

The insight endpoint calculates `(current − previous) / previous × 100` from database records. Each result retains observation IDs, metric, entity, boundary, unit, measurement type, periods, report references, methodology and limitations. Matching recorded scope does not establish that underlying methodologies or boundaries are scientifically comparable, nor does a decrease automatically mean better environmental performance. Records may be extracted without independent review.

Product source links are only product-level associations; certification scope and company data must not be attributed to a product without specific evidence. Company report filenames and page numbers are references, not direct PDF links. The system does not rank companies, assess claims as true or false, or calculate a product footprint.

## Remaining work

Status lines were added 2026-12-30 and verified against the repository and the committed
dataset on that date. They annotate the items; they do not replace them.

- Add explicit claim-to-source relationships and document URLs/pages to the data model before claiming evidence supports a particular claim.

  **Resolved.** `bridge_claim_source` joins all **20** claims to a backing source, derived by
  `backend/tools/build_claim_source_bridge.py`, which resolves each claim's prose
  `claim_status` to the one source on that claim's product whose `source_type` the prose names
  and **raises rather than guessing** when the prose is unlisted, matches nothing, or matches
  more than one. 18 of the 20 resolve to the product's PRIMARY source and **2 to the
  SECONDARY**, so the bridge is not a restatement of "take the primary". Asserted by
  `backend/tests/test_claim_source_bridge.py` (16 tests), which is in CI.
  Document provenance: all **49** `dim_source` rows carry a `source_url`, all **2,751**
  observations carry a `source_page_pdf`, and `fact_source_check` holds a dated link-health
  snapshot for every source (49 rows, last checked 2026-12-11). The claim-level UI still states
  that a recorded backing is not independent verification — the guardrail this item was written
  to protect is unchanged.

- Add reporting methodology and organizational-boundary change metadata, and use it to validate comparisons.

  **Open.** `insights.py` still guards comparability by _matching_ on metric, entity, boundary,
  unit and measurement type and dropping ambiguous pairs, rather than by reading
  methodology-change metadata — which does not exist in the schema. The limitation in _Data and
  calculation limitations_ above therefore still stands as written.

- Add a dedicated multi-company explorer with compatible-series checks and URL-backed period filters; the current explorer uses existing company metric and scope controls.

  **Open.** The dashboard `#home` explorer was rebuilt in Task 10A — it now shares the chart's
  own eligibility rule, states its default-selection rule on the page, and writes the selected
  metric and recorded scope out in full — but it remains **single-company** by design. No
  cross-company comparison has been added, and none should be without an explicit decision:
  `evidence-guardrails` forbids cross-company ranking, and series from different companies are
  not comparable on boundary or method.

- Add related-product comparison and fuller evidence coverage/gap analysis once comparable attributes and claim-level links are available.

  **Open.** Claim-level links now exist (first item), but comparable product attributes do not,
  so the precondition this item sets for itself is only half met.

- Review rendered desktop and mobile screens, keyboard navigation, contrast and screen-reader output; capture screenshots in an environment with a browser and a permitted local server.

  **Partly resolved — screen-reader output is still outstanding.** Rendered screens, keyboard
  navigation and contrast are now covered by browser suites run against both deployment modes:
  `frontend/tests/browser_smoke.py` (in CI, against the live stack), plus
  `frontend/tests/shell_smoke.py` and `frontend/tests/home_smoke.py` locally. Tasks 04, 08 and
  10A each ran a measured sweep at 375/768/1024/1440 in both locales — contrast computed from
  the live DOM, every focus stop checked for an indicator, horizontal overflow and
  below-12px text counted — and screenshots were captured at each stage.
  **Not done:** manual screen-reader verification (VoiceOver, NVDA). It is scheduled as item
  11.2 in `design-system/IMPLEMENTATION_PLAN.md` §8 and is explicitly manual; no automated
  check substitutes for it. One measured defect also remains open: the company-detail chart
  renders its labels inside a scaled `viewBox`, so they fall below the 12px floor at 375, 768
  and 1024 (see `CLAUDE.md`, _Known issues_).
