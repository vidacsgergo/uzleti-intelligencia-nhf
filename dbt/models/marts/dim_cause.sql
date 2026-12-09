-- dim_cause: keses-ok dimenzio.
-- Itt tortenik az okkod-kategorizalas. A TTC kodrendszer
-- elso betuje adja a kategoriacsaladot; a "WEATHER" leiras elsobbseget elvez
-- (a projekt fo kerdese az idojaras-hatas).

with codes as (
    select mode, code, description
    from {{ ref('stg_codes') }}
),

categorized as (
    select
        mode,
        code,
        description,
        case
            when upper(description) like '%WEATHER%' then 'Weather'
            when left(code, 1) = 'E' then 'Mechanical'
            when left(code, 1) = 'M' then 'Operations'
            when left(code, 1) = 'P' then 'Infrastructure'
            when left(code, 1) = 'S' then 'Security'
            when left(code, 1) = 'T' then 'Transportation'
            else 'Other'
        end as cause_category
    from codes
)

select
    -- Egyedi kulcs: mod + kod (a ket mod kodjai atfedhetnek).
    md5(mode || '|' || code) as cause_key,
    mode,
    code,
    description,
    cause_category
from categorized