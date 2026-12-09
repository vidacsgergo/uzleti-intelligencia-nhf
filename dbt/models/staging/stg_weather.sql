-- Staging: tiszta nezet a raw.weather folott.
-- Orankenti idojaras; az idobelyeget orara kerekitve tartjuk (a join kulcsa).

select
    date_trunc('hour', time)   as weather_hour,
    temperature_2m             as temperature_c,
    precipitation              as precipitation_mm,
    snowfall                   as snowfall_cm
from {{ source('raw', 'weather') }}
where time is not null