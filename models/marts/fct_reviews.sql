{#
================================================================================
models/marts/fct_reviews.sql                     LAYER: marts     BUILT AS: table
================================================================================
PURPOSE
  One row = one guest review. Review records include listing, host,
  neighbourhood and room-type attributes for reporting.
================================================================================
#}
select
    review_id,
    listing_id,
    host_id,
    review_date,
    review_month,
    reviewer_id,
    reviewer_name,
    review_comments,
    review_comment_length,
    has_review_comment,
    reporting_neighbourhood,
    reporting_neighbourhood_group,
    room_type
from {{ ref('int_airbnb__reviews_enriched') }}
