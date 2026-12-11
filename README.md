# Toronto Transit Pulse

Toronto felszíni tömegközlekedésének (busz + villamos) késéseit elemző üzleti
intelligencia (BI) rendszer. A valós, historikus késési adatokat időjárással
kötjük össze, hogy kiderüljön, mikor, hol és miért késnek a járatok, és hogy a
késések előrejelezhetők-e.

> Üzleti Intelligencia nagy házi feladat · Vidács Gergely (VNNQWH) · 2026 ősz

## Mit csinál a rendszer?

Nyers adat (letöltött TTC fájlok + Open-Meteo időjárás API) végigmegy egy
rétegelt feldolgozási folyamaton, és a végén interaktív, lefúrható
dashboardokon elemezhető.

```
Források → Airflow (extract) → stage → raw (pandas) → dbt (dwh, DuckDB)
        → scikit-learn (predikció) → Superset (dashboard)
```

## Technológiák

- **Apache Airflow** – a feldolgozási lépések ütemezése és futtatása
- **Python** (pandas, requests, scikit-learn) – letöltés, tisztítás, predikció
- **DuckDB** – analitikus adattárház (egyetlen fájl)
- **dbt** – SQL transzformációk és adattesztek a tárházban
- **Apache Superset** – dashboardok és riportok
- **Docker Compose** – az egész rendszer futtatása egy paranccsal

## Adatforrások

- **TTC Bus / Streetcar Delay Data** – City of Toronto Open Data (CKAN API).
  A 2014–2024 évek XLSX-ek, 2025-től összevont CSV; az `extract_ttc` a CKAN
  `package_show` API-ból dinamikusan oldja fel a letöltő URL-eket.
- **TTC Code Descriptions** – késési okkód-szótár (busz és villamos külön).
- **Open-Meteo** – historikus óránkénti időjárás Toronto egy pontjára
  (hőmérséklet, csapadék, hó), kulcs nélkül.

## Architektúra: rétegek és csillagséma

| Réteg | Tartalom |
|---|---|
| `stage/` | nyers fájlok Parquet-ként, eredeti oszlopok, minimális átalakítás |
| `raw/` + DuckDB `raw` | típuskonvertált, egységesített, deduplikált rekordok |
| DuckDB `staging` | tiszta nézetek (dbt) a raw fölött |
| DuckDB `dwh` | **csillagséma**: `fact_delay` + `dim_date/time/route/location/mode/cause/weather` |
| DuckDB `reports` | riport-nézetek a dashboardokhoz |
| DuckDB `dwh.pred_delay` | esemény-szintű késés-predikció (scikit-learn) |

## Futtatás nulláról

Előfeltétel: Docker + Docker Compose.

```bash
# 1. Konfiguráció
cp .env.example .env

# 2. A pipeline image megépítése
docker compose build project-shell

# 3a. Teljes pipeline Airflow-val (ajánlott, hű a specifikációhoz)
docker compose --profile airflow build airflow-webserver
docker compose --profile airflow run --rm airflow-webserver db migrate
docker compose --profile airflow run --rm airflow-webserver users create \
  --username admin --password admin --firstname Admin --lastname User \
  --role Admin --email admin@example.com
docker compose --profile airflow up -d
# Airflow UI: http://localhost:8080 (admin/admin) -> ttpulse_pipeline DAG indítása

# 3b. VAGY a pipeline lépései kézzel, Airflow nélkül
docker compose run --rm project-shell python scripts/run_extract_ttc.py --mode bus --year 2024
docker compose run --rm project-shell python scripts/run_extract_ttc.py --mode streetcar --year 2025
docker compose run --rm project-shell python scripts/run_extract_weather.py --start 2024-01-01 --end 2025-12-31
docker compose run --rm project-shell python scripts/run_load_codes.py
docker compose run --rm project-shell python scripts/run_transform_clean.py
docker compose run --rm project-shell python scripts/run_load_raw.py
docker compose run --rm dbt build
docker compose run --rm project-shell python scripts/run_train_predict.py

# 4. Dashboardok (lásd superset/README.md a részletes inicializáláshoz)
docker compose --profile superset up -d superset
# Superset UI: http://localhost:8088 (admin/admin)
```

## Tesztek

```bash
docker compose run --rm project-shell python -m pytest tests/ -v   # ETL smoke tesztek
docker compose run --rm dbt test                                   # dbt adattesztek
```

- **12 Python smoke teszt** (extract, clean, predikció-előkészítés)
- **33 dbt adatteszt** (`not_null`, `unique`, `relationships`, `accepted_values`)

## Dokumentáció

- Architektúra-ábra (adatfolyam): [`docs/architektura.md`](docs/architektura.md)
- Részletes megvalósítási terv és döntésnapló: [`docs/PLAN.md`](docs/PLAN.md)
- Beadandó dokumentáció: [`docs/DOKUMENTACIO.md`](docs/DOKUMENTACIO.md)
- Superset dashboardok és reprodukálás: [`superset/README.md`](superset/README.md)

## Főbb következtetések

A 2024–2025 adatokon (211 738 késési esemény, busz + villamos) az alábbi valós
összefüggések rajzolódtak ki.

**Időjárás-hatás.** Havazáskor mindkét módnál érezhetően hosszabb a késés:
a buszoknál átlag ~21 → ~26 perc, a villamosoknál ~17 → ~23 perc
(kb. +26%, illetve +32%). A sínhez kötött villamos érzékenyebbnek tűnik.

**Időjárás-érzékeny útvonalak.** Egyes útvonalak aránytalanul rosszul viselik a
havat: pl. a 55 WARREN PARK busz átlag késése hó nélkül ~38 perc, havazáskor
~213 perc (több mint +175 perc többlet). Ezek célzott beavatkozásra érdemesek.

**Késés-okok.** A legtöbb és leghosszabb késést az üzemeltetési (Operations)
és a mechanikai (Mechanical) okok adják. A terelés (diversion) ritka, de
kiugróan hosszú késéseket okoz.

**Predikció.** A "jelentős késés (≥20 perc) valószínűsége" klasszifikációs
modell (RandomForest) AUC ≈ 0,65 – érdemben jobb a véletlennél, de nem erős
jós, ami a zajos valós adatnál reális. A legfontosabb előrejelző jellemző az
**ok-kategória**, nem az időjárás: az időjárás inkább a késések *kontextusát*
befolyásolja (mennyi és milyen helyzetben), egy adott esemény *súlyosságát*
viszont elsősorban az oka dönti el.

> A modell csak a már bekövetkezett késéseket látja (nincs "nem késett" eset),
> ezért azt becsüli, hogy egy *bekövetkező* késés jelentős lesz-e, nem azt,
> hogy lesz-e egyáltalán késés.
