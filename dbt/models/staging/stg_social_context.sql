{{ config(materialized='view', schema='staging') }}

select
    post_key,
    cause_category,
    cause_direction,
    context_keywords,
    confidence,
    model_version,
    event_date
from {{ source('silver_social', 'social_context') }}
