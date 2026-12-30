# Font provenance

Self-hosted per `design-system/MASTER.md` §6. No third-party CDN: the deployed CSP sends
`font-src 'self'`, which permits same-origin fonts only.

| File                                  | Family        | Version | Source                       | sha256 (first 8) | Bytes  |
| ------------------------------------- | ------------- | ------- | ---------------------------- | ---------------- | ------ |
| `IBMPlexSans-Regular.78efbe80.woff2`  | IBM Plex Sans | 3.006   | `@ibm/plex-sans` 2.0.0 (npm) | `78efbe80`       | 65,080 |
| `IBMPlexSans-SemiBold.0fe2655c.woff2` | IBM Plex Sans | 3.006   | `@ibm/plex-sans` 2.0.0 (npm) | `0fe2655c`       | 69,388 |
| `IBMPlexMono-Regular.ba204497.woff2`  | IBM Plex Mono | 2.005   | `@ibm/plex-mono` 2.5.0 (npm) | `ba204497`       | 49,248 |

**Total first load: 183,716 B = 179.41 KB.** Budget 200 KB; headroom 21,084 B.

Package integrity verified against the npm registry `dist.shasum` at download time:
`@ibm/plex-sans` 2.0.0 → `ebf105b7fb4bbf3381ba6bfd884966e8ee19934b`;
`@ibm/plex-mono` 2.5.0 → `152c0b1dda619ef5f032db258bda798cf278125e`.

**Licence:** SIL Open Font License 1.1 — `OFL-IBMPlex.txt`, shipped as the licence requires.

**Vietnamese coverage, verified from the binaries** (`fontTools` over the `.woff` siblings,
which are zlib-based and readable without brotli):
both families carry all 90 codepoints of U+1EA0–1EF9, the five combining marks
U+0300/0301/0303/0309/0323, and U+20AB (đồng). Plex Mono reports `isFixedPitch = 1`.

**Why static faces rather than variable.** The npm packages ship **no variable font** — only
static weights. The measured static set fits the budget without subsetting, so no font tooling
is required. Subsetting to Latin-only would cut this to roughly 60–70 KB but needs the `brotli`
Python extension, which is not installed; that is a future optimisation, not a requirement.

Filenames are content-hashed so immutable caching can be enabled safely later (MASTER §6.4).
Replacing a font means a new hash and a new filename.
