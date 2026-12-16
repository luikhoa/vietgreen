# Module scope: what this project builds, and what it does not

The originating vision document specifies six modules. Four are addressed to varying depth.
Two — **Module 3 (Green Consumption Observatory)** and **Module 6 (Green AI Assistant)** — are
**formally descoped**. This note is the authoritative record of that decision.

Both are withdrawn rather than deferred. The obstacle in each case is methodological, not a
shortage of implementation time, so neither belongs on a roadmap.

| #   | Module                        | Status            | Basis                                                                                                                                                 |
| --- | ----------------------------- | ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Green Production Observatory  | Partial           | 2,467 observations, 7 companies, 441 metrics. No composite production index (VGPI) — see Module 3's third argument, which applies here too.           |
| 2   | Green Product Observatory     | Partial           | 30 products with certifications, awards, packaging attributes. No per-product carbon figure, no barcode lookup.                                       |
| 3   | Green Consumption Observatory | **Descoped**      | Requires consumer-side data the project does not have and cannot obtain within its method.                                                            |
| 4   | Greenwashing Detector         | Partial, reframed | Evidence linking and citation health implemented and measured. Automated claim _evaluation_ deliberately not built.                                   |
| 5   | Green Knowledge Graph         | Partial           | Entities modeled relationally, not in a graph database. The Location entity exists as provincial reference data; Material, Factory and Review do not. |
| 6   | Green AI Assistant            | **Descoped**      | Incompatible with the provenance guarantee that is this project's contribution.                                                                       |

## Module 3 — Green Consumption Observatory

Specified to characterise consumer behaviour and publish a Vietnam Green Consumption Index
(VGCI). Three independent reasons, any one sufficient.

**The data does not exist here, and getting it is a different research method.** Every
document ingested is a producer-side disclosure: 62 annual and sustainability reports, the
government ecolabel register, a provincial governance survey. Consumption data — purchase
frequency, willingness to pay, substitution, disposal — comes from survey or panel
instrumentation. Obtaining it means primary human-subjects research with its own sampling
frame, instrument design and ethics approval. That is a legitimate study; it is not this one,
whose method is documentary extraction and dimensional modeling of published disclosure.

**A consumption index inferred from producer disclosures has no construct validity.** The only
route to a VGCI without consumer data is to proxy demand from supply-side signals —
certification counts, product launches, reported volumes. Such a proxy cannot be validated,
because validating it would require the very consumer data whose absence motivated it. The
output would be a number with a plausible name and no defensible referent.

**It is a composite index, and the design stance refuses composite scoring.** `DESIGN.md`:
coverage counts are descriptive, never sustainability scores; no cross-company performance
ranking. A published index relaxes exactly the commitment that makes the rest trustworthy.

That last point is not hypothetical, and the evidence for it is in this repository.
[PROVINCIAL_GREEN_INDEX.md](PROVINCIAL_GREEN_INDEX.md) documents VCCI's Provincial Green Index
— a carefully built composite from a competent institution — whose indicator set was rebuilt
between every edition, so that a province's apparent five-fold improvement over two years is
substantially an artefact of the instrument. Building an unvalidated composite of our own
while documenting that failure mode in someone else's would be incoherent.

## Module 6 — Green AI Assistant

Specified as a conversational interface over the warehouse. Descoped because it is in direct
tension with the property this project exists to demonstrate.

**A generative layer cannot carry the provenance guarantee.** Every figure served traces to a
document, page and extraction method, enforced mechanically: content-hash versioning,
deterministic builders, and a CI gate that fails if a generated table differs by one byte from
what its builder produces. A generated answer has no such chain — not reproducible across
runs, not diffable, not gateable. It would put the system's most prominent surface outside the
system's central guarantee.

**It inverts the fail-closed principle.** The architecture refuses rather than approximates:
`trend_insights()` declines a comparison whose scope does not match; the schema declines a
claim-to-source link it cannot evidence. A conversational model does the opposite by
construction — it produces fluent output under uncertainty. Fluency under uncertainty is the
failure mode of greenwashing, which makes it poor ground for an anti-greenwashing instrument.

**The error mode is unusually costly here, and could not be measured honestly.** An assistant
stating a claim is verified when the data records it as self-declared does active harm — and
"20 of 20 claims are self-declared" is exactly the nuance a fluent summary erases. Quantifying
the risk needs a gold-standard QA set for Vietnamese sustainability disclosure. None exists,
and building one is a research project in itself. Shipping an unevaluated assistant would
violate the project's own evidentiary standard.

**What remains legitimate.** A _retrieval-only_ interface — returning stored rows with their
citations, generating no prose — has none of these properties, because nothing is synthesised.
That stays open as future work, and is deliberately not called an assistant.

## Known inconsistency

`frontend/app.js` still lists Consumption and AI Assistant under "Coming next" as **Planned**.
That is now inaccurate: both are withdrawn, not forthcoming. Either the labels change to
reflect this note, or they are removed. Recorded here so the gap is a decision rather than an
oversight.

## Where this is also written

The thesis report carries the same argument in academic form, in its Chapter 1 section
"Module Scope: Two Planned Modules Formally Descoped", with the provincial-index evidence in
Chapter 5. The thesis lives outside this repository, in the data estate.
