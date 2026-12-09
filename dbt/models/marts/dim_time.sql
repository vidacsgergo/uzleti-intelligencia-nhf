-- dim_time: napon beluli ido-dimenzio (oraszintu).
-- Egy sor = egy ora (0-23), napszak-besorolassal.

with hours as (
    select distinct hour(event_ts) as hour_of_day
    from {{ ref('stg_delays') }}
    where event_ts is not null
)

select
    hour_of_day as time_key,   -- a kulcs maga az ora (0-23)
    hour_of_day,
    case
        when hour_of_day between 6 and 8   then 'Morning rush'
        when hour_of_day between 9 and 14  then 'Midday'
        when hour_of_day between 15 and 18 then 'Afternoon rush'
        when hour_of_day between 19 and 23 then 'Evening'
        else 'Night'
    end as day_part
from hours