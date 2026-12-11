# Superset dashboardok

A projekt 4 dashboardja a DuckDB tárház `reports` sémájára épül (a dbt
riport-nézetek: `rpt_delays`, `rpt_route_reliability`, `rpt_weather_impact`,
`rpt_weather_sensitive_routes`, `rpt_prediction`).

## Dashboardok

1. **Megbízhatóság** – KPI (átlagos késés), legrosszabb útvonalak,
   késések ok-kategóriánként. Szűrők: mód, évszak, ok-kategória.
2. **Idő szerinti elemzés** – trend, napszak, évszak, lefúrás
   útvonal → megálló → irány. Szűrők: mód, időszak, évszak.
3. **Időjárás-hatás** – hó-hatás, hőmérséklet-sáv, időjárás-érzékeny
   útvonalak. Szűrő: mód.
4. **Predikció** – előrejelzés vs. tény, legkockázatosabb útvonalak,
   kockázat napszakonként. Szűrők: mód, ok-kategória.

## Indítás

```bash
docker compose --profile superset up -d superset
# http://localhost:8088  (admin / admin)
```

Elso inditaskor egyszer le kell futtatni az inicializalast:

```bash
docker compose --profile superset run --rm superset superset fab create-admin \
  --username admin --firstname Admin --lastname User \
  --email admin@example.com --password admin
docker compose --profile superset run --rm superset superset db upgrade
docker compose --profile superset run --rm superset superset init
```

A DuckDB tarhaz-kapcsolat letrehozasa:

```bash
docker compose --profile superset exec superset superset set_database_uri \
  -d "TTPulse DuckDB" \
  -u "duckdb:////opt/project/data/warehouse.duckdb?access_mode=read_only"
```

## Dashboardok visszatöltése (reprodukálás)

A `export/ttpulse_export/` mappa tartalmazza a dashboardok, chartok és
datasetek YAML-definícióját. Visszatöltés egy friss Supersetbe:

```bash
# A mappat elobb ZIP-be kell csomagolni, majd importalni:
cd superset/export && zip -r ttpulse_export.zip ttpulse_export
docker cp ttpulse_export.zip ttpulse-superset:/tmp/
docker compose --profile superset exec superset \
  superset import-dashboards -p /tmp/ttpulse_export.zip -u admin
```
