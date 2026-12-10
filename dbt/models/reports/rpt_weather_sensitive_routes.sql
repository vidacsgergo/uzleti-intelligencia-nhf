-- rpt_weather_sensitive_routes: idojaras-erzekeny utvonalak (3. dashboard).
-- Utvonalankent: atlag keses havazaskor vs. anelkul, es a kulonbseg.
-- Csak eleg adatu utvonalak (mindket allapotban van megfigyeles).

with per_route as (
    select
        mode_name,
        route,
        count(*) as total_count,
        round(avg(case when is_snowing then min_delay end), 1) as avg_delay_snow,
        round(avg(case when not is_snowing then min_delay end), 1) as avg_delay_no_snow,
        sum(case when is_snowing then 1 else 0 end) as snow_count,
        sum(case when not is_snowing then 1 else 0 end) as no_snow_count
    from {{ ref('rpt_delays') }}
    group by mode_name, route
)

select
    mode_name,
    route,
    total_count,
    snow_count,
    no_snow_count,
    avg_delay_snow,
    avg_delay_no_snow,
    round(avg_delay_snow - avg_delay_no_snow, 1) as snow_extra_min
from per_route
-- Csak ahol mindket allapotban van eleg megfigyeles (megbizhato osszehasonlitas).
where snow_count >= 10 and no_snow_count >= 10
order by snow_extra_min desc