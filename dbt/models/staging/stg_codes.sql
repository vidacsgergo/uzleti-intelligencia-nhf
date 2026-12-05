-- Staging: tiszta nezet a raw.codes (okkod-szotar) folott.
-- Itt javitjuk az encoding-hibat (a hosszu kotojel 'â'-kent jott be).
-- A kategoriaba sorolas kesobb, a dim_cause dimenzioban tortenik.

select
    _mode as mode,
    upper(trim(code)) as code,
    -- A hibas en-dash szekvenciat (U+2013 rosszul dekodolva 3 kulon karakterre:
    -- chr(226)||chr(128)||chr(147)) rendes kotojelre csereljuk, majd trimmeljuk.
    trim(replace(description, chr(226) || chr(128) || chr(147), '-')) as description
from {{ source('raw', 'codes') }}
where code is not null