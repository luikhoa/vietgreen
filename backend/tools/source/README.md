# Flat observation source

This directory holds two different kinds of file, and the distinction matters: **three are read
by a builder on every CI run, and three are archived merge inputs that no builder opens.**
Both kinds are input, never output — do not hand-edit them, and do not hand-edit `backend/data/`
either. Change the data by ingesting a new batch and regenerating.

## Read by a builder

`build_seed.py`, `build_ecolabel_registry.py` and `build_pgi_registry.py` project these onto the
star schema in `backend/data/`. These three files, and only these three, are what the
reproducibility gate reads.

| file                                     | read by                      | what it is                                                                                                    |
| ---------------------------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `environment_metrics_ingest_updated.csv` | `build_seed.py`              | the current canonical flat table, 2,751 observations in 30 columns. This is the `--base` for the next ingest. |
| `nstvn_ecolabel_register.csv`            | `build_ecolabel_registry.py` | the ministry's Vietnam Ecolabel register, projected onto `dim_ecolabel_certificate`                           |
| `pgi_provincial_index.csv`               | `build_pgi_registry.py`      | VCCI's Provincial Green Index, 2022-2024, projected onto `dim_province` and the index fact                    |

## Archived merge inputs

Each batch that was merged into the canonical table above, kept for provenance. **No builder
reads these**, so changing one changes nothing until it is merged by the external merge tool and
the canonical table is regenerated. They are here so every observation can be traced back to the
batch it arrived in.

| file                                  | records | new observations | running total |
| ------------------------------------- | ------- | ---------------- | ------------- |
| `environment_source_records_2019.csv` | 259     | 256              | 2,046 → 2,302 |
| `environment_source_records_2020.csv` | 167     | 165              | 2,302 → 2,467 |
| `environment_source_records_2025.csv` | 284     | 284              | 2,467 → 2,751 |

Record counts are `csv.DictReader` rows, header excluded — `wc -l` on these files reads one
too many.

The 2019 and 2020 figures are the ones recorded in `docs/SEED_REBUILD.md`; they are verified
facts there and are not re-derived here. The 2025 counts were measured from this repository:
all 284 records yielded exactly one new observation each, where the two earlier batches
yielded 3 and 2 fewer than their record counts. Why 2025 merged one-to-one is not recorded
anywhere in the repo, so no reason is asserted for it. The 2025 tranche also has no entry in
`NOTES.md`, unlike 2019 and 2020 — the merge itself is undocumented beyond this table.

## Regenerating `backend/data/`

```bash
python backend/tools/build_seed.py            # defaults to environment_metrics_ingest_updated.csv
python backend/tools/build_seed.py --check    # report counts, write nothing
python backend/tools/build_ecolabel_registry.py
python backend/tools/build_pgi_registry.py
```

CI runs this and fails if `backend/data/` comes out different, so the committed seed is always
exactly what the script produces from this input.

## What is not here

The merge tool that _produces_ this table (`vietgreen_environment_pipeline.py`) and the source
report PDFs live outside the repo, in the data estate — see `docs/SEED_REBUILD.md` for the
paths and the ingest procedure. The PDFs are hundreds of megabytes and deliberately not in git.
