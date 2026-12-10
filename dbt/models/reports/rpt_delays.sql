-- rpt_delays: "szeles" esemenytabla a dashboardokhoz.
-- Minden keses + az osszes dimenzio-attributum egy sorban, hogy a Superset
-- szabadon szurhessen/aggregalhasson (KPI, trend, lefuras utvonal->megallo).

select
    f.delay_key,
    f.event_ts,
    f.min_delay,
    f.min_gap,
    (f.min_delay >= 20) as is_significant,   -- a predikcio celjaval egyezo kuszob

    -- Mod
    m.mode_name,

    -- Ido (datum + napon beluli)
    d.date_day,
    d.year,
    d.month,
    d.day_name,
    d.is_weekend,
    d.season,
    t.hour_of_day,
    t.day_part,

    -- Hely / utvonal / irany (lefurashoz)
    r.route,
    l.location,
    f.direction,

    -- Ok
    c.cause_category,
    c.description as cause_description,

    -- Idojaras
    w.temperature_c,
    w.temp_band,
    w.has_precipitation,
    w.is_snowing
from {{ ref('fact_delay') }} f
join {{ ref('dim_mode') }} m     on f.mode_key = m.mode_key
join {{ ref('dim_date') }} d     on f.date_key = d.date_key
join {{ ref('dim_time') }} t     on f.time_key = t.time_key
join {{ ref('dim_route') }} r    on f.route_key = r.route_key
join {{ ref('dim_location') }} l on f.location_key = l.location_key
join {{ ref('dim_cause') }} c    on f.cause_key = c.cause_key
join {{ ref('dim_weather') }} w  on f.weather_key = w.weather_key