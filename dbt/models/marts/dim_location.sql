-- dim_location: hely (allomas/megallo) dimenzio, modonkent.

with locations as (
    select distinct mode, location
    from {{ ref('stg_delays') }}
    where location is not null
)

select
    md5(mode || '|' || location) as location_key,
    mode,
    location
from locations