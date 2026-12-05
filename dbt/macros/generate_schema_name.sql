-- Felulirja a dbt alapertelmezett sema-nevkepzeset.
-- Alapbol a dbt osszefuzi a profil semajat az egyeni semaval (dwh + staging
-- = dwh_staging). Mi a megadott egyeni semat pontosan ugy hasznaljuk
-- (staging, dwh), hogy tiszta semaneveink legyenek.

{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- set default_schema = target.schema -%}
    {%- if custom_schema_name is none -%}
        {{ default_schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
