-- Create the Snowflake database, warehouse, schemas, internal stage and CSV format.
-- This setup script is also invoked by scripts/load_inside_airbnb_to_snowflake.py.
create database if not exists AIRBNB_ANALYTICS;

create warehouse if not exists COMPUTE_WH
    warehouse_size = XSMALL
    auto_suspend = 60
    auto_resume = true
    initially_suspended = true;

use database AIRBNB_ANALYTICS;
use warehouse COMPUTE_WH;

create schema if not exists RAW;
create schema if not exists STAGING;
create schema if not exists INTERMEDIATE;
create schema if not exists ANALYTICS;

create or replace stage RAW.INSIDE_AIRBNB_STAGE;

create or replace file format RAW.INSIDE_AIRBNB_CSV_FORMAT
    type = CSV
    field_delimiter = ','
    field_optionally_enclosed_by = '"'
    escape_unenclosed_field = NONE
    skip_header = 1
    skip_blank_lines = true
    null_if = ('', 'NULL', 'null')
    empty_field_as_null = true
    compression = AUTO
    error_on_column_count_mismatch = false;
