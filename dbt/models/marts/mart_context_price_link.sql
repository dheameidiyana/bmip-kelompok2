{{ config(materialized='table', schema='gold') }}

with context_hours as (

    select distinct topic, window_start
    from {{ ref('int_social_context_1h') }}

),

context_rows as (

    select * from {{ ref('int_social_context_1h') }}

),

bullish as (

    select
        topic,
        window_start,
        category,
        cast(sum(post_count) as bigint) as post_count
    from context_rows
    where direction = 'bullish'
    group by 1, 2, 3

),

bearish as (

    select
        topic,
        window_start,
        category,
        cast(sum(post_count) as bigint) as post_count
    from context_rows
    where direction = 'bearish'
    group by 1, 2, 3

),

dominant_up as (

    select topic, window_start, category as dominant_cause_up
    from (
        select
            topic,
            window_start,
            category,
            row_number() over (
                partition by topic, window_start
                order by post_count desc, category asc
            ) as rn
        from bullish
    ) ranked
    where rn = 1

),

dominant_down as (

    select topic, window_start, category as dominant_cause_down
    from (
        select
            topic,
            window_start,
            category,
            row_number() over (
                partition by topic, window_start
                order by post_count desc, category asc
            ) as rn
        from bearish
    ) ranked
    where rn = 1

),

market as (

    select
        symbol,
        window_start,
        cast(log_return_1h as double) as log_return_1h
    from {{ ref('int_market_ohlcv_1h') }}

)

select
    h.topic as symbol,
    h.window_start,
    m.log_return_1h as next_1h_return,
    case
        when m.log_return_1h > 0 then 'up'
        when m.log_return_1h < 0 then 'down'
        else 'flat'
    end as price_move,
    u.dominant_cause_up,
    d.dominant_cause_down,
    cast(now() as timestamp with time zone) as updated_at,
    cast(h.window_start as date) as event_date
from context_hours h
join market m
    on h.topic = m.symbol
    and h.window_start + interval 1 hour = m.window_start
left join dominant_up u
    on h.topic = u.topic
    and h.window_start = u.window_start
left join dominant_down d
    on h.topic = d.topic
    and h.window_start = d.window_start
where h.topic <> 'MARKET'
