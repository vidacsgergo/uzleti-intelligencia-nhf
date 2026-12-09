-- fact_delay: a csillagsema tenytablaja.
-- Egy sor = egy kesesi esemeny. Minden dimenziohoz kulcsot kepez (ugyanazzal
-- a logikaval, mint a dimenziok), es megtartja a meroszamokat.
-- Az idojaras-kulcs az esemeny ORARA kerekitett idopontjabol szarmazik.

with d as (
    select * from {{ ref('stg_delays') }}
)

select
    -- A keses sajat kulcsa (az M2 raw retegbol).
    delay_key,

    -- Dimenziokulcsok (a dim_* tablakkal egyezo kepzes).
    cast(strftime(event_ts, '%Y%m%d') as integer)       as date_key,
    hour(event_ts)                                       as time_key,
    mode                                                 as mode_key,
    md5(mode || '|' || route)                            as route_key,
    md5(mode || '|' || location)                         as location_key,
    md5(mode || '|' || cause_raw)                        as cause_key,
    cast(strftime(date_trunc('hour', event_ts), '%Y%m%d%H') as bigint) as weather_key,

    -- Meroszamok.
    min_delay,
    min_gap,

    -- Nehany attributum a kenyelmes szureshez (a dimenziokbol is elerheto,
    -- de a factben tartva gyorsabb a dashboard).
    event_ts,
    direction
from d
where event_ts is not null