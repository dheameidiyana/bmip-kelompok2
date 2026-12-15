{{ config(materialized='table', schema='intermediate') }}

with joined as (

    select
        t.topic,
        p.post_key,
        p.event_ts,
        c.cause_category as category,
        c.cause_direction as direction,
        c.context_keywords
    from {{ ref('stg_social_context') }} c
    join {{ ref('stg_social_post') }} p
        on c.post_key = p.post_key
    join {{ ref('stg_social_post_topic') }} t
        on c.post_key = t.post_key

),

hourly as (

    select
        topic,
        date_trunc('hour', event_ts) as window_start,
        category,
        direction,
        cast(count(distinct post_key) as bigint) as post_count
    from joined
    group by 1, 2, 3, 4

),

totals as (

    select
        topic,
        window_start,
        cast(sum(post_count) as double) as total_posts
    from hourly
    group by 1, 2

),

keywords as (

    select
        topic,
        date_trunc('hour', event_ts) as window_start,
        category,
        direction,
        keyword,
        cast(count(*) as bigint) as n
    from (
        select
            t.topic,
            p.event_ts,
            c.cause_category as category,
            c.cause_direction as direction,
            unnest(c.context_keywords) as keyword
        from {{ ref('stg_social_context') }} c
        join {{ ref('stg_social_post') }} p
            on c.post_key = p.post_key
        join {{ ref('stg_social_post_topic') }} t
            on c.post_key = t.post_key
    ) exploded
    where keyword is not null and keyword <> ''
    group by 1, 2, 3, 4, 5

),

top_keywords as (

    select
        topic,
        window_start,
        category,
        direction,
        list(keyword order by n desc, keyword asc)[1:5] as top_keywords
    from keywords
    group by 1, 2, 3, 4

)

select
    h.topic,
    h.window_start,
    h.category,
    h.direction,
    h.post_count,
    cast(cast(h.post_count as double) / nullif(t.total_posts, 0) as double) as share,
    coalesce(k.top_keywords, cast([] as varchar[])) as top_keywords,
    cast(now() as timestamp with time zone) as updated_at
from hourly h
join totals t
    on h.topic = t.topic
    and h.window_start = t.window_start
left join top_keywords k
    on h.topic = k.topic
    and h.window_start = k.window_start
    and h.category = k.category
    and h.direction = k.direction
