# The Provincial Green Index, and why it joins to nothing

`dim_province`, `dim_pgi_component` and `fact_province_green_index` hold VCCI's Provincial
Green Index (Chỉ số Xanh cấp tỉnh, PGI) for all 63 provinces across three editions — 882
published scores. This note records two findings that shape how the data is modelled and
displayed, and one thing that was deliberately not built.

## Where it comes from

Three appendix workbooks in the data estate, `open data/pgi/`:

| edition | workbook                                                  |
| ------- | --------------------------------------------------------- |
| 2022    | `…Appendix_6_Table_Indicator_PGI_2022_VIE_final.xlsx`     |
| 2023    | `…Appendix_6_Table_Indicator_PGI_2023_VIE_chuan hoa.xlsx` |
| 2024    | `…Appendix_7_Table_Indicator_PGI_2024_VN_web_final.xlsx`  |

`staging_pgi/build_pgi_provincial_index_raw.py` in the estate reads them once and writes the
flat `backend/tools/source/pgi_provincial_index.csv`; `backend/tools/build_pgi_registry.py`
projects that onto the three tables. openpyxl stays out of the runtime, the same split
`build_seed.py` and `build_ecolabel_registry.py` use. CI reruns the builder and fails on any
diff, so the committed tables are always exactly what the source produces.

Scores are read from each workbook's `Tổng hợp` summary sheet and cross-checked against
column 1 of each component's own sheet — 756 comparisons, all of which must agree, which is
what proves the column mapping is right. Four layout traps are handled and asserted:

- Row 66 of every summary sheet repeats the last province with an empty region cell — a
  spotlight row feeding a chart, not a 64th province. Rows 67–70 are min/median/max/rank. A
  row counts as a province only if it carries a region.
- In 2023 and 2024, component 4's sheet labels column 0 `Province code (PCI)` while still
  holding province names. The name-keyed cross-check confirms it, so the label is ignored.
- Indicator count is the position of the `Vùng` column minus two, not the raw column count —
  counting columns folds the score and the region into the indicator set. (An earlier pass
  did exactly that and inflated every count by two.)
- The 2024 workbook also carries English sheets, whose row 1 is blank. That is what separates
  them from the Vietnamese ones; their own score columns are partly empty and are not read.

Province names differ between editions (`Đắk Lắk`/`Đăk Lăk`, `TP.HCM`/`TP. Hồ Chí Minh`) and
the files mix composed and decomposed forms, so everything is normalised to NFC and mapped to
the full official name. Province ids are assigned on the unaccented name, so they never depend
on a collation setting. English names and regions come from the 2024 English sheet, joined by
unaccented name because the two sheets are ordered differently — except `BRVT`, `TP.HCM` and
`TT-Huế`, which need an explicit cross-language key since unaccenting cannot get from
`Thành phố Hồ Chí Minh` to `HCMC`.

## Finding 1 — three cross-sections, not a time series

VCCI rebuilt the instrument between editions. Indicator counts per component, read off the
workbooks rather than off the methodology note:

| component                   | 2022 | 2023 | 2024 |
| --------------------------- | ---- | ---- | ---- |
| 1. Minimizing risk          | 7    | 15   | 15   |
| 2. Maintaining standards    | 10   | 13   | 11   |
| 3. Environmental leadership | 14   | 11   | 10   |
| 4. Incentives and services  | 10   | 6    | 6    |

All four components changed between 2022 and 2023; components 2 and 3 changed again in 2024.
Component 1 more than doubled its indicator set, component 4 lost four of its ten. The scores
move to match. Hà Nội's component 4:

| edition | score | indicators |
| ------- | ----- | ---------- |
| 2022    | 1.455 | 10         |
| 2023    | 4.810 | 6          |
| 2024    | 7.439 | 6          |

A five-fold "improvement" in two years, most of which is VCCI changing what it asked. The
median overall index moves the same way, 14.703 (2022) to 24.949 (2024).

So `edition_year` is an **edition label, not a time axis**. Comparing provinces within one
edition is sound and is what the dashboard does. Comparing one province across editions is
not, and the dashboard deliberately does not chart it — `trend_insights()` fits a direction
over a year axis, and on PGI that direction would be an artefact of a methodology note.
`indicator_count` sits on every fact row so the limit is visible at the point of use, and
`backend/tests/test_pgi_registry.py::EditionsAreNotComparable` asserts the finding, so it
breaks loudly if VCCI ever stabilises the instrument.

This is also the clearest evidence behind the decision in [SCOPE.md](SCOPE.md) not to build a
composite index of our own: PGI is a carefully constructed composite from a competent
institution, and it still cannot be read as a trend across its own editions.

## Finding 2 — the published overall is not the sum of its components

The 2023 edition publishes no overall index, only its four components. That gap is left as a
gap rather than filled by summing, because the published overall is demonstrably not the sum
of the published components:

| edition | worst gap | province |
| ------- | --------- | -------- |
| 2022    | 0.1477    | Kon Tum  |
| 2024    | 0.0377    | —        |

VCCI totals from unrounded inputs. Summing the four published 2023 components would put a
number in a column where every other value is quoted, and it would be wrong by roughly that
much. `component_number = 0` therefore exists for 2022 and 2024 only, and the UI says so when
you pick the 2023 overall rather than rendering an empty list.

## What was deliberately not built: a company-to-province bridge

The roadmap item this work came from was a company→province join, so provincial governance
could sit beside each company's own figures. **That bridge is not here, and the reason is an
evidence problem, not a modelling one.**

PGI scores a provincial government's environmental governance as reported by businesses
operating there. To join it to a company meaningfully you need the provinces the company
_produces_ in. A registered office will not do: SABECO's office is in District 1, Ho Chi Minh
City, and tells you nothing about where its beer is brewed. So the question is whether the
reports state production locations. Checked against the 2024 reports:

| company   | what the report actually publishes                                         | usable? |
| --------- | -------------------------------------------------------------------------- | ------- |
| Vinamilk  | full facility list with addresses — 13 plants across 9 provinces (SR p110) | yes     |
| Minh Phú  | subsidiary table with province and business line (AR p9–10)                | yes     |
| Masan HTM | both operating subsidiaries at one address in Thái Nguyên (AR p138)        | yes     |
| SABECO    | subsidiaries and 25–45%-owned associates with addresses (AR p32, p34)      | partly  |
| HABECO    | 16 subsidiaries named, **no addresses** (AR p13)                           | no      |
| Vĩnh Hoàn | registered office only                                                     | no      |
| TH        | registered office, narrative farm descriptions                             | no      |

The structural problem is visible in the SABECO row. Annual reports enumerate **legal
entities, not facilities**. SABECO operates roughly 26 breweries; its AR lists neither them nor
their locations, and several of the brewing entities it does list are associates it owns a
third of. A province set built from that list would be incomplete in a way no column could
record honestly.

Building the bridge anyway would mean two well-sourced companies, three partial ones, and two
where the only available answer is the registered office — then joining a provincial
governance score to it. The join would look authoritative and be a mix of facility data,
corporate-structure data, and head-office addresses, with no way for a reader to tell which
row was which. That is the failure mode this project has avoided everywhere else, so the
honest move is to publish the provincial data as reference data, say plainly in the UI that it
is not joined to the companies and why, and leave the bridge until a source that lists
facilities exists.

If it is built later, the shape that would work is `bridge_company_province` with an explicit
`evidence_basis` per row (`STATED_FACILITY_LIST`, `STATED_SUBSIDIARY_ADDRESS`,
`REGISTERED_OFFICE_ONLY`) and the quoted address, so coverage is legible rather than implied.
Company registration filings or the ministry's industrial-zone registers would be the place to
look for the missing provinces.

## Reading it

`/api/province-index` serves the 882 scores joined to both dimensions. It is a separate
endpoint rather than part of `/api/catalog` because the catalog is the first-paint payload and
one panel's fact table does not belong in it — the same reason `fact_environment_metric` has
`/api/metrics`. The dimensions do ride along in the catalog, so a province id resolves without
a second request. In the static build the endpoint is pre-rendered whole as
`data/province-index.json` (18 KB gzipped); it takes no parameters, so nothing about it is
reimplemented in `static-api.js` and there is no parity risk.
