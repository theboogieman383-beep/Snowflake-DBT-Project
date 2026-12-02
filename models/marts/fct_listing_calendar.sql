{#
================================================================================
models/marts/fct_listing_calendar.sql              LAYER: marts
MATERIALIZATION: incremental table
================================================================================
PURPOSE
  One row = one Airbnb listing on one calendar date. This is the large daily
  fact table used by monthly aggregates and dashboard availability metrics.

INCREMENTAL DESIGN
  The composite key is listing_id + calendar_date. Each subsequent run scans a
  7-day lookback to reprocess recent dates, while MERGE updates matching rows
  and inserts new ones. Use --full-refresh after replacing the source snapshot.
================================================================================
#}

{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key=['listing_id', 'calendar_date'],
        on_schema_change='sync_all_columns',
        cluster_by=['calendar_date']
    )
}}

with calendar as (

    select * from {{ ref('int_airbnb__calendar_enriched') }}

    {% if is_incremental() %}
        where calendar_date >= (
            select dateadd(day, -7, coalesce(max(calendar_date), '1900-01-01'::date))
            from {{ this }}
        )
    {% endif %}

)

select
    listing_id,
    calendar_date,
    calendar_month,
    is_available,
    calendar_price,
    adjusted_price,
    effective_nightly_price,
    minimum_nights,
    maximum_nights,
    host_id,
    reporting_neighbourhood,
    reporting_neighbourhood_group,
    room_type,
    property_type,
    accommodates,
    estimated_unavailable_night_revenue,
    current_timestamp() as transformed_at
from calendar
