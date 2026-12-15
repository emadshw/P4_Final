# Used Car Market Analysis in Turkey

COE203 — Advanced Python — Project 4

A reproducible Pandas cleaning pipeline and an interactive local web dashboard using the supplied used-car listing dataset. The dataset contains advertised asking prices, not completed sales.

## Dataset source

The likely upstream dataset is [Used Car Prices in Türkiye 2025 (EN/TR)](https://www.kaggle.com/datasets/bahridgr/used-car-prices-in-trkiye-2025-entr), published by Bahri Dogru. The [matching CSV](https://github.com/BahriDogru/Used_Car_Price_Turkiye2025/blob/main/dataset/test_data.csv) has the same filename, physical line count, displayed size and documented schema. Exact byte identity and redistribution permission are not verified. See `DATA_SOURCE.md` for evidence. Place an authorized local copy at `data/test_data.csv` before running.

## Run (Python 3.10+)

```bash
python -m pip install -r requirements.txt
python pipeline.py
python -m unittest discover -v
python dashboard.py --port 8000
```

Open http://127.0.0.1:8000 in a browser. The dashboard uses locally served Plotly JavaScript, so no external CDN is required. Filter brand and fuel, optionally hide review flags, zoom charts, export filtered data, or open the Pipeline tab. The status area reports matches, empty results, flagged records, and export requests. It does not send external notifications.

## Parquet bonus

```bash
python parquet_export.py
python parquet_reader.py --columns Brand price_try --start 0 --rows 10
python parquet_reader.py --columns Brand year kilometers --start 125 --rows 10
```

The export cleans the original CSV with Pandas and writes 128-row Parquet groups. The separate reader inspects metadata, reads only intersecting row groups and requested columns, then slices to the exact row interval. Boundary groups can contain extra rows. Parquet export and selective reading were successfully demonstrated on the student Windows computer. The dataset has 1,617 original rows; eligibility for the large-dataset bonus is at the instructor's discretion.

## Repository layout

- `data/test_data.csv`: unchanged supplied input (CP1254). Likely upstream file: see DATA_SOURCE.md. Confirm redistribution rights before publishing.
- `pipeline.py`: argument-based CLI, vectorized Pandas transformations, validation and SQLite/CSV output. Column-wise operations are allowed; no per-record Python cleaning loop.
- `dashboard.py`, `dashboard.html`: local web server and interactive interface with pipeline audit, charts, filters and in-app notices.
- `parquet_export.py`, `parquet_reader.py`: Parquet export and projected row-group reader.
- `CLEANING.md`: issue-by-issue cleaning report and limitations.
- `test_pipeline.py`: dataset, output and HTTP smoke tests.
- `requirements.txt`: runtime packages.
- `DATA_SOURCE.md`: source attribution, evidence and limitations.
- `.gitignore`: local environment and generated files excluded.
- `contributions/`: instructions for real individual contribution records.
- `output/`: generated CSV, rejected records, SQLite and JSON audit. Rebuild with pipeline command; not required in Git.

## Results

1,617 raw rows; 491 duplicate rows; 2 malformed records; 31 additional duplicate IDs; 1,093 retained rows. Median asking price: 675,000 TRY. Median mileage: 179,000 km. See CLEANING.md for suspicious-value flags and limitations.

## Submission checklist

Confirm redistribution permission and the upstream file checksum, the instructor's exact previous-project notification/application requirements, and the real team membership and GitHub usernames. Each member must commit their own work and create their own contribution file. Do not invent commit history. Parquet and browser filters were demonstrated locally. Rerun tests after the final HTML label edit before submission.

## Enhanced interface

The market view also supports city and minimum model-year filters, a price histogram and fuel-price box plots. The pipeline view shows missingness and rejection counts. HTTP smoke tests passed; brand, fuel, city, model-year and review-flag filters were demonstrated in the student browser. The audit JSON includes quartiles and Spearman rank correlation.

The pipeline page now exposes actual before/after samples from the run, a raw preview, the SQLite schema and a detailed report. Engine range bounds are stored separately from exact engine values.

## Verification and presentation

`TEST_RESULTS.txt` records the initial build test run. A subsequent Windows run showed eight passing tests (including Parquet) in 1.469 seconds, before the final HTML label change. The accompanying presentation allocates seven slides and at least 70% of suggested speaking time to cleaning. Code fragments on slides are shortened for readability; see pipeline.py for executable implementations.
