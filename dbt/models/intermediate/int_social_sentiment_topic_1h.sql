{{ config(materialized='table', schema='intermediate') }}

with joined as (

    select
        t.topic,
        p.post_key,
        p.author_key,
        p.event_ts,
        p.hashtags,
        p.like_count,
        p.repost_count,
        p.reply_count,
        s.sentiment_score,
        s.sentiment_label,
        s.sentiment_model_version
    from {{ ref('stg_social_post_topic') }} t
    join {{ ref('stg_social_post') }} p
        on t.post_key = p.post_key
    join {{ ref('stg_social_sentiment') }} s
        on t.post_key = s.post_key

),

hourly as (

    select
        topic,
        date_trunc('hour', event_ts) as window_start,
        cast(count(*) as bigint) as post_count,
        cast(count(distinct author_key) as bigint) as unique_authors,
        cast(avg(sentiment_score) as double) as mean_sentiment,
        cast(
            avg(case when sentiment_label = 'positive' then 1.0 else 0.0 end) as double
        ) as positive_share,
        cast(
            avg(case when sentiment_label = 'negative' then 1.0 else 0.0 end) as double
        ) as negative_share,
        cast(
            avg(case when sentiment_label = 'neutral' then 1.0 else 0.0 end) as double
        ) as neutral_share,
        cast(
            cast(sum(like_count + repost_count + reply_count) as double) / count(*)
            as double
        ) as engagement_per_post,
        max(sentiment_model_version) as sentiment_model_version
    from joined
    group by 1, 2

),

hashtags as (

    select
        topic,
        date_trunc('hour', event_ts) as window_start,
        tag,
        cast(count(*) as bigint) as n
    from (
        select
            t.topic,
            p.event_ts,
            unnest(p.hashtags) as tag
        from {{ ref('stg_social_post_topic') }} t
        join {{ ref('stg_social_post') }} p
            on t.post_key = p.post_key
    ) exploded
    where tag is not null and tag <> ''
    group by 1, 2, 3

),

top_hashtags as (

    select
        topic,
        window_start,
        list(tag order by n desc, tag asc)[1:5] as top_hashtags
    from hashtags
    group by 1, 2

)

select
    h.topic,
    h.window_start,
    h.post_count,
    h.unique_authors,
    h.mean_sentiment,
    h.positive_share,
    h.negative_share,
    h.neutral_share,
    h.engagement_per_post,
    coalesce(t.top_hashtags, cast([] as varchar[])) as top_hashtags,
    coalesce(
        h.sentiment_model_version,
        '{{ var("sentiment_model_version", "vaderSentiment-3.3.2") }}'
    ) as sentiment_model_version,
    cast(now() as timestamp with time zone) as updated_at
from hourly h
left join top_hashtags t
    on h.topic = t.topic
    and h.window_start = t.window_start
