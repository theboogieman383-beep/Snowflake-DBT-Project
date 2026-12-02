# Files and Folders Explained

This guide explains the purpose of the files in this repository and how they work together. For the end-to-end data flow, see [PROJECT_GUIDE.md](PROJECT_GUIDE.md). For installation and commands, see [HOW_TO_RUN.md](HOW_TO_RUN.md).

## Project layout

```text
Snowflake-DBT-Project/
├── dashboard/
│   └── streamlit_app.py
├── data/raw/
│   ├── README.md
│   ├── neighbourhoods.csv
│   ├── listings.csv.gz       # download separately; see data/raw/README.md
│   ├── calendar.csv.gz       # download separately; see data/raw/README.md
│   └── reviews.csv.gz        # download separately; see data/raw/README.md
├── macros/
│   ├── cleaning.sql
│   └── generate_schema_name.sql
├── models/
│   ├── staging/
│   │   ├── _staging_sources.yml
│   │   ├── _staging_models.yml
│   │   ├── stg_airbnb__listings.sql
│   │   ├── stg_airbnb__calendar.sql
│   │   ├── stg_airbnb__reviews.sql
│   │   └── stg_airbnb__neighbourhoods.sql
│   ├── intermediate/
│   │   ├── _intermediate_models.yml
│   │   ├── int_airbnb__listing_enriched.sql
│   │   ├── int_airbnb__calendar_enriched.sql
│   │   └── int_airbnb__reviews_enriched.sql
│   └── marts/
│       ├── _marts_models.yml
│       ├── dim_listings.sql
│       ├── dim_hosts.sql
│       ├── fct_listing_calendar.sql
│       ├── fct_reviews.sql
│       ├── agg_listing_monthly_performance.sql
│       └── agg_neighbourhood_monthly_performance.sql
├── scripts/
│   └── load_inside_airbnb_to_snowflake.py
├── setup/
│   └── snowflake_setup.sql
├── tests/
│   ├── assert_no_duplicate_listing_calendar.sql
│   └── assert_non_negative_prices.sql
├── dbt_project.yml
├── profiles.yml.example
├── requirements.txt
├── run_pipeline.py
├── setup_windows.bat
├── README.md
├── PROJECT_GUIDE.md
├── HOW_TO_RUN.md
├── FILES_AND_FOLDERS.md
├── TECHNOLOGY_STACK.md
├── START_HERE.txt
└── SECURITY.md
```

## Root-level files

| File | Purpose |
|---|---|
| `README.md` | Project summary, stack, architecture, source-data note and entry links |
| `PROJECT_GUIDE.md` | Explains ingestion, transformations, data model, tests and dashboard |
| `HOW_TO_RUN.md` | Full Windows/macOS setup and operating instructions |
| `FILES_AND_FOLDERS.md` | This repository map |
| `TECHNOLOGY_STACK.md` | Technology inventory and each component's role |
| `START_HERE.txt` | Quick starting pointers |
| `SECURITY.md` | Credential and repository hygiene guidance |
| `dbt_project.yml` | dbt project identity, paths, model materializations and schema configuration |
| `profiles.yml.example` | Safe template for the local Snowflake connection profile |
| `requirements.txt` | Pinned Python dependencies |
| `run_pipeline.py` | Orchestrates data loading, dbt checks, model builds, tests and docs |
| `setup_windows.bat` | Creates a Windows virtual environment, installs packages and copies the profile template |

## Data and loading

### `data/raw/`

Contains the original Inside Airbnb CSV extracts. The loader expects these exact files:

- `listings.csv.gz`
- `calendar.csv.gz`
- `reviews.csv.gz`
- `neighbourhoods.csv`

The compressed listing, calendar and review files are not tracked in this GitHub repository; download the matching snapshot as described in [data/raw/README.md](data/raw/README.md). `neighbourhoods.csv` is present in the repository. These are source data, not transformed outputs.

### `setup/snowflake_setup.sql`

Creates the `AIRBNB_ANALYTICS` database, `COMPUTE_WH` warehouse, RAW/STAGING/INTERMEDIATE/ANALYTICS schemas, internal stage and CSV file format. The Python loader runs this script.

### `scripts/load_inside_airbnb_to_snowflake.py`

Reads the connection from local `profiles.yml`, runs the setup SQL, uploads each local source file to the Snowflake internal stage with `PUT`, creates a RAW table from its CSV header, and loads it with `COPY INTO`. It preserves the source columns as text for dbt to type and clean.

## dbt configuration and transformation folders

### `models/staging/` — source-facing cleaning

- `_staging_sources.yml` declares the four RAW tables as dbt sources.
- `_staging_models.yml` documents the staging models and attaches generic data tests.
- `stg_airbnb__listings.sql` parses listing attributes, identifiers, dates, booleans and prices.
- `stg_airbnb__calendar.sql` parses listing/date availability and price fields.
- `stg_airbnb__reviews.sql` parses review identifiers, dates and comment fields.
- `stg_airbnb__neighbourhoods.sql` deduplicates and cleans the neighbourhood lookup.

These models are configured as views in the STAGING schema.

### `macros/` — reusable Jinja/SQL functions

- `cleaning.sql` defines `clean_price`, `clean_percent` and `to_boolean`.
- `generate_schema_name.sql` overrides dbt's schema-name behavior so custom schemas are named STAGING, INTERMEDIATE and ANALYTICS rather than being prefixed with the target schema.

### `models/intermediate/` — joins and reusable business logic

- `int_airbnb__listing_enriched.sql` adds reporting neighbourhood, host tenure and descriptive buckets.
- `int_airbnb__calendar_enriched.sql` adds listing attributes to each date row and derives effective price and an unavailable-night revenue proxy.
- `int_airbnb__reviews_enriched.sql` adds host and listing context to each review.
- `_intermediate_models.yml` documents these models and defines data tests.

These models are configured as views in INTERMEDIATE.

### `models/marts/` — analytics-ready tables

- `dim_listings.sql`: one row per listing.
- `dim_hosts.sql`: one row per host, aggregated from listings.
- `fct_listing_calendar.sql`: one row per listing and calendar date; incremental MERGE model using a composite key and a seven-day lookback.
- `fct_reviews.sql`: one row per review.
- `agg_listing_monthly_performance.sql`: one row per listing per month.
- `agg_neighbourhood_monthly_performance.sql`: one row per neighbourhood per month.
- `_marts_models.yml`: model descriptions and generic data tests.

Marts are materialized as tables in ANALYTICS, except the calendar fact, which is incremental.

### `tests/`

Contains singular SQL tests. A dbt singular test passes when its query returns zero rows.

- `assert_no_duplicate_listing_calendar.sql` checks that no listing/date key occurs more than once.
- `assert_non_negative_prices.sql` finds negative price values in the relevant marts.

The YAML properties files also define generic tests such as `not_null`, `unique`, `accepted_values` and `relationships`.

## Dashboard

`dashboard/streamlit_app.py` reads the analytics marts from Snowflake. It provides date, neighbourhood, room-type, price-band, review and host filters; KPI summaries; monthly and neighbourhood charts; a listing map; and listing/host tables. It is read-only and does not write to Snowflake.

## Local-only files and generated folders

Create `profiles.yml` by copying `profiles.yml.example`, then add your own Snowflake account, username and password. Never commit the populated profile.

The following are generated locally and should not be committed:

- `.venv/`: Python virtual environment
- `target/`: dbt compiled SQL and generated documentation artifacts
- `logs/`: dbt logs
- `__pycache__/`: Python bytecode cache
- `profiles.yml`: private credentials

The repository's `.gitignore` excludes these files and folders.
