select
    topic,
    window_start,
    count(*) as n
from {{ ref('mart_sentiment_topic') }}
group by 1, 2
having count(*) > 1
