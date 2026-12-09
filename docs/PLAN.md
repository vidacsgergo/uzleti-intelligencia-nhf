# Toronto Transit Pulse – Megvalósítási terv

Üzleti Intelligencia nagy házi feladat · Vidács Gergely (VNNQWH) · 2026 ősz

Ez a dokumentum a projekt közös referenciája. A fejlesztés során végig ezt
követjük, és ha menet közben változtatunk az irányon, itt vezetjük át.

---

## 1. Cél egy mondatban

Toronto felszíni tömegközlekedésének (busz + villamos) késéseit elemző,
időjárással összekötött BI-rendszer: rétegelt tárolás (stage → raw → dwh,
csillagséma), ütemezett és paraméterezhető ETL, lefúrható dashboardok,
késés-predikció.

## 2. Technológiai stack (a specifikáció szerint)

| Réteg | Technológia |
|---|---|
| Orkesztráció / ütemezés | Apache Airflow |
| Egyedi kód (extract, clean, ML) | Python: pandas, requests, scikit-learn |
| Köztes tárolás | Parquet fájlok (stage, raw) |
| Analitikus tárház | DuckDB (egy fájl: `warehouse.duckdb`) |
| Transzformáció + adattesztek | dbt (dbt-duckdb) |
| Riportolás / dashboard | Apache Superset |
| Futtatás | Docker Compose |

**Adatfolyam:**
Források → Airflow (extract) → `stage/` (Parquet) → `raw/` (Parquet, pandas) →
DuckDB `raw` sémák → dbt (`dwh` csillagséma) → scikit-learn (predikció a dwh-ba) →
Superset.

## 3. Megerősített döntések

- **Adatablak:** alapból szűkebb (pl. 2023–2025), de az `extract_ttc` DAG
  évre paraméterezhető és backfillelhető a teljes 2014–2025 történetre.
  Ezzel a "paraméterezhető ETL + történeti backfill" követelmény teljesül,
  a napi fejlesztés és a demó viszont gyors marad.
- **Tárház:** DuckDB (fájl-alapú, erős analitikában, egyszerű Dockerben,
  Superset tudja olvasni).
- **Haladás módja:** kis, egyenként futtatható/ellenőrizhető lépések;
  minden lépést a kódolás előtt megbeszélünk.

## 4. Valós adatforrások – amit a tervezés előtt ellenőriztem

### 4.1 TTC Bus / Streetcar Delay (City of Toronto Open Data, CKAN API)
- A fájlok **nem** egységes "évenkénti CSV 2014–2025". A 2014–2024 évek
  **XLSX**-ek (évenként külön resource), 2025-től egy **összevont** resource,
  amely CSV / JSON / XML formában is letölthető (CKAN datastore).
- Ezért az `extract_ttc` a CKAN **`package_show`** API-ból dinamikusan oldja
  fel a resource-listát, és kezeli az XLSX + CSV vegyes formátumot.
- Bus oszlopok: `Date, Line, Time, Day, Station, Code, Min Delay, Min Gap,
  Bound, Vehicle`. A Streetcar séma hasonló (a route oszlop neve eltérhet:
  `Line` / `Route`), ezt futásidőben, oszlopnév-térképpel kezeljük.

Dataset azonosítók (CKAN `package_show?id=...`):
- `ttc-bus-delay-data`
- `ttc-streetcar-delay-data`

### 4.2 Okkód-szótár (Code Descriptions)
- A bus dataset része, mezői: **csak `CODE, DESCRIPTION`** (≈46 sor,
  pl. `EFB → BODY`, `MFESA`).
- **Nincs beépített ok-kategória.** A specifikációban ígért "kategóriába
  sorolás" ezért egy **általunk definiált szabály** lesz (kódprefix +
  leírás alapján), a `load_codes` job egyik fő transzformációja.
  Tervezett kategóriák: Mechanical, Operations, Security/Emergency,
  Diversion/Traffic, Weather/External, Other.

### 4.3 Open-Meteo historikus óránkénti időjárás
- Archive API, kulcs nélkül, működik:
  `https://archive-api.open-meteo.com/v1/archive`
- Lekért mezők: `temperature_2m` (°C), `precipitation` (mm), `snowfall` (cm),
  óránkénti felbontás, `timezone=America/Toronto`.
- Toronto egyetlen reprezentatív pontja (≈ 43.65, -79.38).

### 4.4 Fontos modellezési korlát (őszintén dokumentálva)
A késés-adatban **nincs megálló-koordináta**, csak állomás/útvonal név.
Ezért a késés ↔ időjárás join reálisan **óránkénti időkulcson**, egyetlen
Toronto-pont időjárásával történik. A `dim_location` megmarad a lefúráshoz
(útvonal → állomás → irány), de a weather join kulcsa az **idő**, nem a hely.

## 5. Tárolási rétegek és csillagséma

```
stage/   nyers, eredeti oszlopok, minimális átalakítás (Parquet)
raw/     típuskonvertált, egységesített, deduplikált, betöltési metaadatokkal
dwh/     csillagséma (DuckDB, dbt építi)
```

**Csillagséma:**
- `fact_delay` — szemcsézet: egy késési esemény.
  Mértékek: `min_delay`, `min_gap`. Kulcsok: `date_key, time_key, route_key,
  location_key, mode_key, cause_key, weather_key`.
- `dim_date` (naptár: év, hónap, nap, hét, hétköznap/hétvége, évszak)
- `dim_time` (óra, napszak)
- `dim_route` (járatszám, név)
- `dim_location` (állomás/megálló, irány)
- `dim_mode` (bus / streetcar)
- `dim_cause` (okkód, leírás, **kategória**)
- `dim_weather` (óránkénti hőmérséklet, csapadék, hó, származtatott sávok)

## 6. ETL/ELT jobok (Airflow DAG-ok)

| Job | Feladat | Paraméterek |
|---|---|---|
| `extract_ttc` | TTC busz/villamos éves fájlok → stage | `year`, `mode` |
| `extract_weather` | Open-Meteo óránkénti időjárás → stage | dátumtartomány |
| `load_codes` | okkód-szótár betöltése + kategorizálás | – |
| `transform_clean` | raw réteg: idő-parszolás, hiánykezelés, dedup, kulcsképzés | – |
| `build_dwh` (dbt) | dimenziók + `fact_delay`, weather-join, okkód-feloldás, dbt-tesztek | – |
| `train_predict` | scikit-learn modell tanítása, predikciók a dwh-ba | – |

Ütemezés: napi/heti DAG, történeti backfill a `year` paraméterrel.

## 7. Transzformációk
Típus/formátum-konverzió, dedup, idő- és naptárdimenzió építés, okkód →
kategória leképezés, forrás-join (késés ↔ időjárás idő szerint), aggregációk.

## 8. Predikció (scikit-learn)
- Cél: egy adott útvonal/napszak/időjárás melletti várható késés (regresszió),
  vagy "jelentős késés" valószínűsége (klasszifikáció). A pontos célváltozót
  az adatfeltárás után rögzítjük.
- Jellemzők: napszak, hétköznap/hétvége, évszak, útvonal, mód, hőmérséklet,
  csapadék, hó, ok-kategória.
- A predikciók külön táblába kerülnek a dwh-ban, Superset ebből olvas
  (predikció vs. tény nézet).

### M4 döntések (adatfeltárásból véglegesítve)
- **Feladat:** klasszifikáció. Cél: `is_significant = (min_delay >= 20)`.
  A 20 perc a p75 (felső negyed), ~26% pozitív arány → jól kiegyensúlyozott.
- **Tanító adat:** csak valódi késések (`min_delay > 0`). A 0 perces események
  (~12 500) nem valódi késések (követési rés / nullára kerekítés), ezek
  hígítanák a jelet; a `fact_delay`-ben maradnak, de a tanításból kimaradnak.
- **Jellemzők:** mód, napszak, hétvége, évszak, hőmérséklet-sáv, csapadék (bool),
  hó (bool), ok-kategória, útvonal. Kategorikusak one-hot kódolással.
- **Kimenet:** `dwh.pred_delay` tábla (esemény-szintű valószínűség + címke),
  a Superset "predikció vs. tény" és "legkockázatosabb" nézethez.

## 9. Riportok / dashboardok (Superset)
1. **Megbízhatósági dashboard** – KPI-k (átl. késés, késésszám, legrosszabb
   útvonalak), szűrés mód/időszak/ok szerint.
2. **Idő szerinti elemzés** – késés napszak/nap/évszak szerint, trend,
   lefúrás útvonal → megálló/irány.
3. **Időjárás-hatás** – késés vs. hőmérséklet/csapadék/hó, időjárás-érzékeny
   útvonalak.
4. **Predikció nézet** – előrejelzés vs. tény, legkockázatosabb útvonalak/időpontok.

## 10. Tesztelés
- **dbt data-tesztek:** `not_null`, `unique`, `relationships` (referenciális
  integritás a fact és dimenziók között).
- **ETL smoke tesztek:** extract letölt-e, raw nem üres, oszlopok megvannak,
  dátumok parszolhatók.

## 11. Tervezett repo-struktúra
```
uzleti-intelligencia-nhf/
├── docker-compose.yml
├── .env.example
├── README.md
├── docs/
│   └── PLAN.md                  # ez a dokumentum
├── airflow/
│   └── dags/                    # extract_ttc, extract_weather, load_codes, ...
├── pipeline/                    # újrahasznosítható Python: extract, clean, ml
│   ├── extract/
│   ├── transform/
│   └── ml/
├── dbt/                         # dbt projekt (staging + marts/csillagséma)
│   ├── models/
│   └── tests/
├── data/
│   ├── stage/
│   ├── raw/
│   └── warehouse.duckdb
├── superset/                    # Superset konfig, dashboard export
└── tests/                       # ETL smoke tesztek (pytest)
```

## 12. Megvalósítási lépések (mérföldkövek)

Minden lépés végén van valami, amit futtatni/ellenőrizni tudunk.

- **M0 – Repo-váz és infrastruktúra.** Könyvtárszerkezet, `.gitignore`,
  `.env.example`, `README`, Docker Compose csontváz. *Ellenőrzés:* `docker
  compose config` hibátlan.
- **M1 – Extract (TTC + weather + codes) stage-be.** CKAN-alapú TTC extractor,
  Open-Meteo extractor, okkód-letöltés. *Ellenőrzés:* Parquet fájlok a
  `stage/`-ben, smoke teszt zöld.
- **M2 – raw réteg (pandas).** Tisztítás, idő-parszolás, dedup, egységesített
  séma, betöltési metaadatok. *Ellenőrzés:* raw Parquet + DuckDB raw séma,
  sorszám-ellenőrzés.
- **M3 – dbt dwh (csillagséma + tesztek).** Dimenziók, `fact_delay`,
  weather-join, okkód-kategória. *Ellenőrzés:* `dbt build` + `dbt test` zöld.
- **M4 – Predikció.** scikit-learn modell, predikciók a dwh-ba.
  *Ellenőrzés:* predikciós tábla kész, alap pontossági metrika kiírva.
- **M5 – Airflow DAG-ok.** A jobok bekötése, paraméterezés, backfill.
  *Ellenőrzés:* DAG-ok lefutnak Airflow-ban.
- **M6 – Superset dashboardok.** 4 dashboard a szekció 9 szerint.
  *Ellenőrzés:* dashboardok megjelennek és szűrhetők.
- **M7 – Dokumentáció + következtetések.** README futtatási útmutató,
  valós következtetések (gyökér-ok, időjárás-érzékenység), leadás.

## 13. Nyitott kérdések (menet közben rögzítjük)
- Predikció pontos célváltozója (regresszió vs. klasszifikáció) — M2 után.
- Alap adatablak évei: **2024–2025** (véglegesítve).

## 14. M1 tanulságai – forrásséma-eltérések (M2-höz)

Élesen letöltve kiderült, hogy a források oszlopnevei és tartalma eltérnek
korszakonként/módonként. A raw réteg (M2) egységesítésének ezt kell kezelnie:

| Egységes mező | Bus 2024 (régi XLSX) | Streetcar 2025 (új CSV) |
|---|---|---|
| `route` | `Route` | `Line` |
| `location` | `Location` | `Station` |
| `cause` | `Incident` (itt leírás-szöveg, pl. "Vision") | `Code` (itt kód, pl. "MTSAN") |
| `direction` | `Direction` | `Bound` |
| (elhagyandó) | – | `_id` (datastore belső sorszám) |

Fontos: az **okkód-oszlop tartalma is eltér** — a régi XLSX-ekben gyakran a
leírás áll, a 2025+ CSV-ben a kód. Az okkód-feloldásnál (M3) ezt kezelni kell:
vagy kód szerint joinolunk (ahol kód van), vagy leírás szerint illesztünk.

A stage rétegben minden oszlopot **szövegként** olvasunk (`dtype=str`), mert a
régi XLSX-ek vegyes típusú oszlopokat tartalmaznak (pl. `Route`: `102` és
`"LINE 2"`). A típuskonverzió M2-ben, kontrolláltan történik.

## 15. Okkód-kategorizálás (M3-ban, dbt-ben)

A szótárban csak `code` + `description` van, kész kategória nincs. A
kategóriát a dbt dimenzióépítéskor (`dim_cause`) képezzük (nem az extractban),
mert ez üzleti transzformáció. A szabály a TTC kódrendszer belső logikáját
követi: a kód **első betűje** a kategóriacsalád (a 2. betű F=bus / T=streetcar
csak a módot jelzi).

**M3.4 pontosítás:** a kategóriát a kód **első betűjéből** képezzük közvetlenül
(regex `[A-Z][A-Z0-9]{1,5}`), NEM a szótári joinból. Ok: a streetcar késés-adat
bus-kódokat is tartalmaz (pl. `EF...`), amik a streetcar szótárban nincsenek,
így a join "Other"-t adna. A szótárt csak a leíráshoz használjuk. A bus régi
XLSX kész címkéit (12 db) kézi leképezés sorolja a közös kategóriákba.

| Kategória | Szabály |
|---|---|
| Weather | a leírás tartalmazza: "WEATHER" (elsobbseget elvez) |
| Mechanical | kód `E`-vel kezdődik |
| Operations | kód `M`-mel kezdődik |
| Infrastructure | kód `P`-vel kezdődik |
| Security | kód `S`-sel kezdődik |
| Transportation | kód `T`-vel kezdődik |
| Other | minden egyéb |

**Encoding-hiba a leírásokban:** a nyers szótárban a hosszú kötőjel (–)
helyenként `â`-ként jelenik meg (pl. `ASSAULT â EMPLOYEE`). Ezt a raw/dbt
rétegben tisztítjuk (M2/M3), a stage a nyershez közeli marad.

## 16. M2 bemeneti tények (adatfeltárásból)

- **Típusok forrásonként eltérnek:** streetcar 2025-ben `Min Delay/Min Gap/
  Vehicle` már `int64`, bus 2024-ben szöveg. → mindent explicit
  `pd.to_numeric(errors="coerce")`-szel konvertálunk, típust nem feltételezünk.
- **Dátum/idő:** bus `Date`=`2024-01-01 00:00:00`, streetcar `Date`=`2025-01-01`;
  mindkettőnél külön `Time`=`HH:MM`. → `event_ts = Date dátumrésze + Time`.
- **Hiányzó értékek:** `Route/Line`, `Direction/Bound`, ritkán `Code`.
  → "Unknown"-ra cseréljük (ne legyen NULL a dimenziókulcsokban).
- **`Bound` adathibák:** `N/S/E/W` mellett `8`, `B` is előfordul.
  → a nem `N/S/E/W` értéket "Unknown"-ra normáljuk.
- **Duplikátumok:** bus 198, streetcar 20 teljesen azonos sor. → dedup.
- **`_id` oszlop** csak a streetcar (datastore) forrásban van. → eldobjuk.
- **`Min Delay/Gap` max 999** – gyanús helykitöltő, nem dobjuk el automatikusan,
  az elemzésnél (M3/M6) nézzük meg, torzít-e.

## 17. Napszak-definíció forrása (dim_time)

A csúcsidők a City of Toronto hivatalos közlekedési definícióját követik
(peak: hétköznap reggel a nap kezdetétől 08:59-ig, délután 15:00–18:59),
forrás: Toronto Waterfront Transit Network Plan háttéranyag
(toronto.ca/legdocs/mmis/2018/ex/bgrd/backgroundfile-110750.pdf). A TTC
hálózat tipikusan ~6:00-tól pörög fel (transittoronto.ca). Besorolás:
Night 0–5, Morning rush 6–8, Midday 9–14, Afternoon rush 15–18, Evening 19–23.
