-- rpt_weather_impact: keses idojaras-savonkent (3. dashboard).
-- Homerseklet-sav / csapadek / ho szerint, modonkent aggregalva.

select
    mode_name,
    temp_band,
    has_precipitation,
    is_snowing,
    count(*)                 as delay_count,
    round(avg(min_delay), 1) as avg_delay_min,
    median(min_delay)        as median_delay_min
from {{ ref('rpt_delays') }}
group by mode_name, temp_band, has_precipitation, is_snowing