-- dim_cause: egyseges keses-ok dimenzio mindket modra.
--
-- A ket forras mas absztrakcios szinten adja az okot:
--  - streetcar: nyers okkod (pl. MTSAN), a szotarbol feloldva
--  - bus (regi XLSX): mar kesz cimkek (pl. "Mechanical", "Diversion")
-- Itt egyetlen kozos kategoriarendszerbe soroljuk mindkettot, hogy a
-- dashboard es az idojaras-elemzes modtol fuggetlenul mukodjon.
--
-- A kategorizalas forras-alapu (terv 15-16. pont):
--  1) WEATHER leiras -> Weather
--  2) bus kesz cimkek -> kezi lekepezes
--  3) streetcar kod elso betuje -> kategoriacsalad (szotar logika)

with raw_causes as (
    -- Minden tenylegesen elofordulo (mod, cause_raw) par.
    select distinct mode, cause_raw
    from {{ ref('stg_delays') }}
    where cause_raw is not null
),

-- A szotar (feloldashoz + leirashoz), kodhoz rendelt kategoriaval.
code_dict as (
    select
        mode,
        upper(code) as code,
        description,
        case
            when upper(description) like '%WEATHER%' then 'Weather'
            when left(upper(code), 1) = 'E' then 'Mechanical'
            when left(upper(code), 1) = 'M' then 'Operations'
            when left(upper(code), 1) = 'P' then 'Infrastructure'
            when left(upper(code), 1) = 'S' then 'Security'
            when left(upper(code), 1) = 'T' then 'Transportation'
            else 'Other'
        end as cause_category
    from {{ ref('stg_codes') }}
),

enriched as (
    select
        rc.mode,
        rc.cause_raw,
        -- Ha a cause_raw egy ismert kod, a szotarbol hozzuk a leirast.
        cd.description as code_description,
        cd.cause_category as code_category
    from raw_causes rc
    left join code_dict cd
        on cd.mode = rc.mode
        and cd.code = upper(rc.cause_raw)
)

select
    md5(mode || '|' || cause_raw) as cause_key,
    mode,
    cause_raw,
    -- Olvashato leiras: ha kod volt, a szotari leiras, kulonben maga a cimke.
    coalesce(code_description, cause_raw) as description,
    case
        -- 1) Weather minden esetben elsobbseget elvez (leiras vagy cimke alapjan).
        when upper(cause_raw) like '%WEATHER%' then 'Weather'
        when upper(coalesce(code_description, '')) like '%WEATHER%' then 'Weather'

        -- 2) Ha a cause_raw KOD-szeru (nagybetuvel kezdodik, max 6 karakter,
        --    csak betu+szam), a kod ELSO BETUJE dont -- fuggetlenul attol,
        --    hogy a (mod-specifikus) szotarban szerepel-e. A kodrendszer elso
        --    betuje modtol fuggetlenul ugyanazt a csaladot jelenti.
        when regexp_full_match(cause_raw, '[A-Z][A-Z0-9]{1,5}') then
            case left(upper(cause_raw), 1)
                when 'E' then 'Mechanical'
                when 'M' then 'Operations'
                when 'P' then 'Infrastructure'
                when 'S' then 'Security'
                when 'T' then 'Transportation'
                else 'Other'
            end

        -- 3) Bus kesz cimkek kezi lekepezese kozos kategoriakra.
        when cause_raw = 'Mechanical' then 'Mechanical'
        when cause_raw = 'Vision' then 'Mechanical'
        when cause_raw = 'Operations - Operator' then 'Operations'
        when cause_raw = 'Cleaning - Unsanitary' then 'Operations'
        when cause_raw = 'General Delay' then 'Operations'
        when cause_raw = 'Utilized Off Route' then 'Operations'
        when cause_raw = 'Diversion' then 'Operations'
        when cause_raw = 'Road Blocked - NON-TTC Collision' then 'Operations'
        when cause_raw = 'Security' then 'Security'
        when cause_raw = 'Emergency Services' then 'Security'
        when cause_raw = 'Investigation' then 'Security'
        when cause_raw = 'Collision - TTC' then 'Transportation'
        else 'Other'
    end as cause_category

from enriched