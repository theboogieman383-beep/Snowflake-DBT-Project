# Airbnb Snowflake dbt Analytics Project

An end-to-end analytics engineering project that loads the Inside Airbnb open dataset into Snowflake, transforms it with dbt, tests the resulting models, and presents analytics through a Streamlit dashboard.

Read [PROJECT_GUIDE.md](PROJECT_GUIDE.md) for the project walkthrough and [HOW_TO_RUN.md](HOW_TO_RUN.md) for Mac and Windows setup instructions. [FILES_AND_FOLDERS.md](FILES_AND_FOLDERS.md) explains the repository layout.

## Verified technology stack

| Area | Technology |
|---|---|
| Language / query | Python, SQL, Jinja, YAML |
| Cloud data warehouse | Snowflake |
| ELT transformation | dbt Core 1.11.11, dbt-snowflake 1.11.5 |
| Python connector | snowflake-connector-python 4.6.0 |
| Dashboard | Streamlit 1.57.0, Altair 6.1.0 |
| Data processing / configuration | pandas 2.3.3, PyYAML 6.0.3 |
| Source data | Inside Airbnb CSV and GZIP files |
| Loading mechanism | Python, Snowflake internal stage, `PUT`, `COPY INTO` |
| Validation | dbt generic tests and singular SQL tests |

The supplied implementation does **not** use Apache Airflow, PySpark, Fivetran, or AWS S3. The Python loader reads local files from `data/raw/` and uploads them to a Snowflake internal stage.

## Architecture

```mermaid
flowchart LR
    A[Inside Airbnb CSV/GZIP files] --> B[Python loader: PUT + COPY INTO]
    B --> C[Snowflake RAW]
    C --> D[dbt STAGING views]
    D --> E[dbt INTERMEDIATE views]
    E --> F[dbt ANALYTICS marts]
    F --> G[Streamlit dashboard]
```

The dbt project organizes transformations into 4 staging views, 3 intermediate views, and 6 marts (5 tables and 1 incremental table). The packaged dbt manifest contains 13 model nodes and 46 test nodes. These are manifest counts, not a claim that this repository was freshly executed against a live Snowflake account during publishing.

## Run it

After installing requirements, downloading the four source files into `data/raw/`, and creating a private `profiles.yml` from the safe template:

```bash
python run_pipeline.py
```

Optional commands:

```bash
python run_pipeline.py --full-refresh
python run_pipeline.py --dashboard
streamlit run dashboard/streamlit_app.py
dbt docs serve --profiles-dir .
```

See [HOW_TO_RUN.md](HOW_TO_RUN.md) for the full instructions.

## Data files

The raw Albany, New York Inside Airbnb snapshot from 15 February 2026 is **not included** in this Git repository. Download the matching `listings.csv.gz`, `calendar.csv.gz`, `reviews.csv.gz`, and `neighbourhoods.csv` files from [Inside Airbnb – Get the Data](https://insideairbnb.com/get-the-data/) and place them in `data/raw/`. Required paths and the snapshot details are documented in [data/raw/README.md](data/raw/README.md).

The source README notes that this snapshot has no prices in the listing and calendar data; price/revenue measures are therefore empty or zero for this snapshot. Also, Inside Airbnb does not provide booking transactions: the project treats unavailable nights as booked for its estimated revenue proxy.

## Repository hygiene

The private `profiles.yml`, virtual environments, caches, generated dbt artifacts and logs are excluded. Copy `profiles.yml.example` to `profiles.yml`, fill in your Snowflake credentials locally, and never commit the populated file. See [SECURITY.md](SECURITY.md).
