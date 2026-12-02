# Snowflake + dbt Airbnb Analytics — Technology Inventory

This list is based on the supplied project source files, `requirements.txt`, dbt models, loader, setup SQL, and Streamlit dashboard.

| Technology | Role in this project |
|---|---|
| Python | Local file loader, pipeline runner and Streamlit dashboard |
| SQL | Snowflake setup, dbt transformations and custom tests |
| Snowflake | Cloud warehouse, database, virtual warehouse, schemas, internal stage, file format, tables and views |
| dbt Core 1.11.11 | Model compilation, dependency ordering, tests and documentation |
| dbt-snowflake 1.11.5 | dbt adapter for Snowflake |
| snowflake-connector-python 4.6.0 | Python connection for loading and dashboard queries |
| Jinja | dbt templating, `ref()`, `source()` and reusable macros |
| YAML / PyYAML 6.0.3 | dbt project/profile configuration and Python configuration loading |
| Pandas 2.3.3 | DataFrame-based query results and dashboard filtering/aggregation |
| Streamlit 1.57.0 | Interactive analytics dashboard |
| Altair 6.1.0 | Dashboard charts |
| CSV / GZIP | Inside Airbnb listings, calendar, reviews and neighbourhood source files |

## Implemented data flow

1. `scripts/load_inside_airbnb_to_snowflake.py` reads the four local source files under `data/raw/`.
2. The setup SQL creates the database, warehouse, schemas, internal stage and CSV file format.
3. The Python loader uses Snowflake `PUT` and `COPY INTO` to load the source tables into `RAW`.
4. dbt builds staging, intermediate and marts models.
5. dbt tests validate model columns and custom SQL rules.
6. Streamlit queries the final analytics marts and renders filters, metrics, charts and tables.

## Concepts demonstrated

ELT into a cloud warehouse; Snowflake internal stages, `PUT`, and `COPY INTO`; layered dbt models; views, tables and incremental materialization; dbt sources and references (`source()` / `ref()`); reusable Jinja macros; generic and singular SQL tests; fact/dimension modeling; monthly aggregates; and dashboard consumption.

## Not implemented in this project

The supplied source does not implement Apache Airflow, Fivetran, AWS S3, PySpark, Kafka, or Snowpipe. Do not attribute these technologies to this project.
