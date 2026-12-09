-- dim_date: naptar-dimenzio a kesesek napjaibol szarmaztatva.
-- Egy sor = egy naptari nap, kiegeszitve ev/honap/evszak/hetvege mezokkel.

with days as (
    -- A kesesekben elofordulo osszes egyedi nap.
    select distinct cast(event_ts as date) as date_day
    from {{ ref('stg_delays') }}
    where event_ts is not null
)

select
    -- Kulcs: a datum YYYYMMDD formaban (pl. 20240115), egesz szamkent.
    cast(strftime(date_day, '%Y%m%d') as integer) as date_key,
    date_day,
    year(date_day)                      as year,
    month(date_day)                     as month,
    day(date_day)                       as day,
    dayofweek(date_day)                 as day_of_week_num,  -- 0=vasarnap
    strftime(date_day, '%A')            as day_name,
    week(date_day)                      as week_of_year,
    case when dayofweek(date_day) in (0, 6) then true else false end as is_weekend,
    case
        when month(date_day) in (12, 1, 2)  then 'Winter'
        when month(date_day) in (3, 4, 5)   then 'Spring'
        when month(date_day) in (6, 7, 8)   then 'Summer'
        else 'Autumn'
    end as season
from days