-- Staging: vekony, tiszta nezet a raw.delays folott.
-- Kivalasztjuk a lenyegi oszlopokat, elhagyjuk a technikai metaadatokat.
-- A tovabbi (uzleti) logika a marts retegben (dimenziok, fact) jon.

select
    delay_key,
    _mode        as mode,
    event_ts,
    route,
    location,
    direction,
    day_of_week,
    cause_raw,
    min_delay,
    min_gap
from {{ source('raw', 'delays') }}