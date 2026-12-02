# Airbnb Snowflake + dbt Project Guide

## 1. Project objective

This project implements an ELT analytics workflow using Inside Airbnb open data. Python loads the source CSV files into Snowflake without applying business transformations. dbt builds a layered data model, tests data quality and creates presentation-ready analytics tables. A Streamlit dashboard queries those marts.

The implementation uses Python, Snowflake, dbt Core/dbt-snowflake, SQL/Jinja, pandas, PyYAML, Streamlit and Altair. It does not use Airflow, Spark, Fivetran or AWS S3.

## 2. End-to-end architecture

```mermaid
flowchart TD
    A[Inside Airbnb CSV / GZIP extracts] --> B[Python loader]
    B --> C[Snowflake internal stage]
    C --> D[RAW tables]
    D --> E[STAGING views]
    E --> F[INTERMEDIATE views]
    F --> G[ANALYTICS marts]
    G --> H[Streamlit dashboard]
    G --> I[SQL analysis / dbt docs]
```

### Extract and load

`scripts/load_inside_airbnb_to_snowflake.py` reads credentials from local `profiles.yml` and executes `setup/snowflake_setup.sql`. It uploads each local file using Snowflake `PUT`, creates a RAW table from the CSV header, and executes `COPY INTO`. Raw columns are initially loaded as VARCHAR so that typing and cleaning happen in dbt.

Required input paths:

| RAW table | Local file | Grain |
|---|---|---|
| `RAW.LISTINGS` | `data/raw/listings.csv.gz` | One listing |
| `RAW.CALENDAR` | `data/raw/calendar.csv.gz` | One listing/date |
| `RAW.REVIEWS` | `data/raw/reviews.csv.gz` | One review |
| `RAW.NEIGHBOURHOODS` | `data/raw/neighbourhoods.csv` | One neighbourhood |

The three GZIP extracts are intentionally excluded from this GitHub repository. Obtain the snapshot files as described in [data/raw/README.md](data/raw/README.md) before running the loader.

### Snowflake objects

The setup SQL creates:

- Database: `AIRBNB_ANALYTICS`
- Warehouse: `COMPUTE_WH` (XSMALL, auto-suspends after 60 seconds, auto-resumes)
- Schemas: `RAW`, `STAGING`, `INTERMEDIATE`, `ANALYTICS`
- Internal stage: `RAW.INSIDE_AIRBNB_STAGE`
- CSV file format: `RAW.INSIDE_AIRBNB_CSV_FORMAT`

## 3. dbt transformation layers

### Staging — `AIRBNB_ANALYTICS.STAGING`

Staging models are views. Their job is to select from the raw sources, rename fields, convert text to typed values, normalize blanks and apply basic source-level rules.

| Model | Responsibility |
|---|---|
| `stg_airbnb__listings` | Listing/host attributes, coordinates, property details, dates, ratings, booleans and nightly price |
| `stg_airbnb__calendar` | Listing ID, calendar date, availability flag, calendar/adjusted prices and stay limits |
| `stg_airbnb__reviews` | Review ID, listing ID, review date, reviewer, comment and comment length |
| `stg_airbnb__neighbourhoods` | Distinct neighbourhood names and normalized group values |

`_staging_sources.yml` declares the four RAW tables. `_staging_models.yml` documents columns and attaches generic tests. The cleaning macros convert currency text, percentage text and yes/no flags.

### Intermediate — `AIRBNB_ANALYTICS.INTERMEDIATE`

Intermediate views add business logic that is reused by final models.

| Model | Responsibility |
|---|---|
| `int_airbnb__listing_enriched` | Joins listings to the neighbourhood lookup; derives reporting neighbourhood, host tenure, price band and bedroom bucket |
| `int_airbnb__calendar_enriched` | Joins daily calendar records to listing attributes; derives month, effective nightly price and an unavailable-night revenue proxy |
| `int_airbnb__reviews_enriched` | Joins review rows to listing/host/neighbourhood context and derives review month |

The calendar revenue column is a proxy, not realized revenue. The source does not contain booking/payment transactions. The logic assumes that an unavailable date was booked and uses the best available price; hosts can block dates for other reasons.

### Marts — `AIRBNB_ANALYTICS.ANALYTICS`

| Model | Grain | Materialization | Purpose |
|---|---|---|---|
| `dim_listings` | One row per listing | Table | Listing, host, location, property, price and review attributes |
| `dim_hosts` | One row per host | Table | Host profile and aggregated listing measures |
| `fct_listing_calendar` | One row per listing/date | Incremental table | Daily availability and price measures |
| `fct_reviews` | One row per review | Table | Review facts with listing context |
| `agg_listing_monthly_performance` | One row per listing/month | Table | Monthly availability and estimated-revenue metrics |
| `agg_neighbourhood_monthly_performance` | One row per neighbourhood/month | Table | Neighbourhood roll-up for comparisons |

The incremental calendar fact uses the composite key `listing_id` + `calendar_date`, Snowflake MERGE, and a seven-day lookback window. When replacing the source snapshot, run a full refresh so older snapshot rows are not retained.

## 4. Data quality

The YAML files define generic dbt tests including:

- `not_null`: required key/attribute values are present
- `unique`: an identifier appears only once
- `accepted_values`: a categorical column contains only supported values
- `relationships`: a child key exists in its referenced parent model

The two singular SQL tests look for duplicate listing/date keys and negative prices. A singular test passes when its SQL returns no rows.

The project documentation describes 13 model nodes and 46 tests in its packaged dbt manifest. Treat these as project/manifest counts; actual execution results depend on the source snapshot, current packages and Snowflake environment.

## 5. Dashboard

Run:

```bash
streamlit run dashboard/streamlit_app.py
```

The dashboard reads four mart tables: `DIM_LISTINGS`, `DIM_HOSTS`, `AGG_LISTING_MONTHLY_PERFORMANCE` and `AGG_NEIGHBOURHOOD_MONTHLY_PERFORMANCE`. It includes:

- Date range, neighbourhood, room type and price band filters
- Minimum review count, superhost and availability filters
- KPI values for listings, hosts, average price/rating, availability and unavailable nights/revenue
- Monthly trend and room-type charts
- Neighbourhood comparisons and listing map
- Listing and host detail tables

For snapshots without price data, the dashboard explains that price/revenue metrics are unavailable and uses unavailable nights as the headline measure instead.

## 6. Important interpretation limits

1. **Unavailable is not the same as booked.** The estimated revenue metric is a proxy only.
2. **Missing source prices stay missing.** Do not interpret zero or blank prices as free accommodation.
3. **A snapshot is a point-in-time extract.** It does not provide a full change history.
4. **Reviews are not bookings.** Review counts do not measure all stays.
5. **A source refresh requires a full refresh of the incremental model.**

## 7. Run order

From the project root, with the virtual environment active and a valid local `profiles.yml`:

```bash
python run_pipeline.py
```

The orchestrator performs the raw load, checks the dbt connection, runs models, tests data quality, and generates dbt documentation. Useful individual commands:

```bash
python scripts/load_inside_airbnb_to_snowflake.py
dbt debug --connection --profiles-dir .
dbt run --profiles-dir .
dbt test --profiles-dir .
dbt docs generate --profiles-dir .
streamlit run dashboard/streamlit_app.py
```

After replacing the input snapshot:

```bash
python run_pipeline.py --full-refresh
```

Full installation guidance, Windows/macOS steps, troubleshooting and verification SQL are in [HOW_TO_RUN.md](HOW_TO_RUN.md).

## 8. Credentials and safety

The populated `profiles.yml` contains a Snowflake password and must remain local. Use `profiles.yml.example` as a template, do not paste credentials into source files, and do not commit virtual environments or generated artifacts. See [SECURITY.md](SECURITY.md).
