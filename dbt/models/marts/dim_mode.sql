-- dim_mode: kozlekedesi mod dimenzio (bus / streetcar).

with modes as (
    select distinct mode
    from {{ ref('stg_delays') }}
)

select
    mode as mode_key,       -- a kulcs maga a mod neve
    mode,
    case mode
        when 'bus' then 'Bus'
        when 'streetcar' then 'Streetcar'
        else mode
    end as mode_name
from modes