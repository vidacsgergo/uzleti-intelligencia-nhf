-- dim_route: utvonal (jarat) dimenzio, modonkent.
-- Egy route szam elofordulhat buszon es villamoson is, ezert a kulcs mod+route.

with routes as (
    select distinct mode, route
    from {{ ref('stg_delays') }}
    where route is not null
)

select
    md5(mode || '|' || route) as route_key,
    mode,
    route
from routes