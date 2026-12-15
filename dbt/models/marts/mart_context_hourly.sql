{{ config(materialized='table', schema='gold') }}

select
    topic,
    window_start,
    category,
    direction,
    post_count,
    share,
    top_keywords,
    updated_at,
    cast(window_start as date) as event_date
from {{ ref('int_social_context_1h') }}
