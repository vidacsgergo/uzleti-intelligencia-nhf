-- dim_weather: orankenti idojaras-dimenzio, szarmaztatott savokkal.
-- A nyers ertekek melle kategoriakat kepezunk (fagypont, csapadek, ho),
-- mert ezek hasznalhatobbak a dashboardon es az elemzesben.

with w as (
    select * from {{ ref('stg_weather') }}
)

select
    -- Kulcs: az ora YYYYMMDDHH formaban (pl. 2024011514), egeszkent.
    cast(strftime(weather_hour, '%Y%m%d%H') as bigint) as weather_key,
    weather_hour,
    temperature_c,
    precipitation_mm,
    snowfall_cm,

    -- Homerseklet-sav.
    case
        when temperature_c < -10 then 'Extreme cold (<-10C)'
        when temperature_c < 0   then 'Below freezing (-10..0C)'
        when temperature_c < 10  then 'Cold (0..10C)'
        when temperature_c < 20  then 'Mild (10..20C)'
        else 'Warm (>=20C)'
    end as temp_band,

    -- Csapadek jelenlete.
    case when precipitation_mm > 0 then true else false end as has_precipitation,

    -- Havazas jelenlete.
    case when snowfall_cm > 0 then true else false end as is_snowing
from w