{{ config(materialized='view', schema='staging') }}

select
    post_key,
    topic,
    match_type,
    confidence,
    event_date
from {{ source('silver_social', 'social_post_topic') }}
