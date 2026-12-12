# Flat observation source

`build_seed.py`, `build_ecolabel_registry.py` and `build_pgi_registry.py` project these onto the
star schema in `backend/data/`. They are the input, not the output — do not hand-edit them, and do not hand-edit `backend/data/` either. Change the
data by ingesting a new batch and regenerating.

| file                                     | what it is                                                                                                    |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `environment_metrics_ingest_updated.csv` | the current canonical flat table, 2,302 observations in 30 columns. This is the `--base` for the next ingest. |
| `environment_source_records_2019.csv`    | the 2019 batch merged in to produce it (259 source records → 256 new observations)                            |
| `nstvn_ecolabel_register.csv`            | the ministry's Vietnam Ecolabel register, projected onto `dim_ecolabel_certificate`                           |
| `pgi_provincial_index.csv`               | VCCI's Provincial Green Index, 2022-2024, projected onto `dim_province` and the index fact                    |

## Regenerating `backend/data/`

```bash
python backend/tools/build_seed.py            # defaults to the file above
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
