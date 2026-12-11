# Házi feladat dokumentáció – Toronto Transit Pulse

Felszíni tömegközlekedési késéselemzés · Üzleti Intelligencia · Félév: 2026 ősz

Vidács Gergely – (VNNQWH) · vidacs.gergely@edu.bme.hu

---

## Bemutatás

A projekt célja Toronto felszíni tömegközlekedésének (busz és villamos)
megbízhatóságát elemző BI-rendszer felépítése. A valós, historikus késési
adatokat időjárási adatokkal kötöm össze, hogy kiderüljön, mikor, hol és miért
késnek a járatok, és hogy a késések előrejelezhetők-e időjárás és időbeli
minták alapján.

A rendszer a specifikációban rögzített technológiai stacken épül fel, végig
Docker Compose-ban futtatva, és egy valódi rétegelt adatarchitektúrát valósít
meg (stage → raw → dwh csillagséma) ütemezett, paraméterezhető ETL-lel, gépi
tanulású predikcióval és interaktív dashboardokkal.

## Főbb funkciók

- Három forrás egységes letöltése, tisztítása és összekapcsolása.
- Rétegelt tárolás: stage (nyers) → raw (egységesített) → dwh (csillagséma).
- Ütemezett, évre paraméterezhető, backfillelhető ETL (Airflow DAG).
- SQL-alapú transzformációk és adattesztek (dbt).
- Jelentős késés valószínűségét becslő klasszifikációs modell (scikit-learn).
- Négy dinamikus, lefúrható Superset dashboard.

## Adattárolás

- **stage** (data/stage/*.parquet): a letöltött adat eredeti oszlopokkal,
  minimális átalakítással. Minden oszlop szövegként olvasva, hogy a régi
  XLSX-ek vegyes típusú oszlopai ne okozzanak hibát. Betöltési metaadatok
  (forrás, mód, év, időbélyeg) minden rekordhoz.
- **raw** (data/raw/delays.parquet + DuckDB raw séma): típuskonvertált,
  egységesített, deduplikált rekordok. Itt áll össze a két forrás egyetlen
  közös sémává (oszlopnév-egységesítés, időbélyeg-képzés, hiánykezelés, dedup).
- **dwh** (DuckDB dwh séma): csillagséma – fact_delay ténytábla a mérőszámokkal
  (késés perc, követési rés) és hét dimenzió: dim_date, dim_time, dim_route,
  dim_location, dim_mode, dim_cause, dim_weather. A predikciók a dwh.pred_delay
  táblába kerülnek.

A tárház DuckDB (egyetlen fájl), a köztes rétegek Parquet formátumúak.

## ETL / ELT jobok

A specifikáció szerinti külön jobok egy Airflow DAG-ban, függőségekkel láncolva:

1. **extract_ttc** – busz/villamos éves fájlok letöltése stage-be (paraméter:
   év, mód; CKAN-alapú dinamikus URL-feloldás).
2. **extract_weather** – Open-Meteo óránkénti időjárás letöltése stage-be.
3. **load_codes** – mindkét mód okkód-szótárának letöltése.
4. **transform_clean** – raw réteg: időbélyeg-parszolás, típuskonverzió,
   hiánykezelés, dedup, stabil sorkulcs (md5) képzése.
5. **build_dwh (dbt)** – dimenziók és fact_delay felépítése, okkód-feloldás és
   kategorizálás, időjárás-join, dbt-adattesztek futtatása.
6. **train_predict** – a modell tanítása és a predikciók dwh-ba írása.

A négy extract párhuzamosan fut, utána a feldolgozó lépések sorban.

## Transzformációk

- **Oszlopnév-egységesítés**: a két korszak/mód eltérő nevei (pl. Route/Line,
  Location/Station, Incident/Code) közös sémára képezve.
- **Típus-/formátumkonverzió**: szövegből szám (késés, rés), külön dátum + idő
  oszlopból egyetlen időbélyeg.
- **Deduplikálás** a lényegi mezőkből képzett md5 kulcs alapján.
- **Idő- és naptárdimenzió**: év, hónap, évszak, hétvége, napszak. A napszak
  határai a City of Toronto hivatalos csúcsidő-definícióját követik (reggeli
  csúcs 6–8, délutáni 15–18).
- **Okkód → kategória**: a TTC kódrendszer első betűje adja a kategóriacsaládot
  (E=Mechanical, M=Operations, P=Infrastructure, S=Security, T=Transportation),
  a „WEATHER" leírás külön Weather kategóriát kap. A régi busz-adat kész
  címkéit kézi leképezés sorolja ugyanezen közös kategóriákba, így mindkét mód
  egységes kategóriarendszerben elemezhető.
- **Forrás-join**: késés → időjárás az esemény órára kerekített időpontja szerint.
- **Aggregációk** a riport-nézetekben (útvonalankénti KPI-k, időjárás-hatás).

## Ütemezés

Apache Airflow DAG (ttpulse_pipeline), napi ütemezéssel, szüneteltetve
létrehozva. A DAG start_year/end_year paraméterekkel évre paraméterezhető, és a
lépések idempotensek, így történeti backfill biztonságosan végezhető. A
hivatalos Airflow képre épül, LocalExecutor-ral és Postgres metaadat-adatbázissal.

## Megjelenítés / riportok

Négy Superset dashboard, dbt riport-nézetekre építve, interaktív szűrőkkel
(mód, időszak, évszak, ok-kategória) és lefúrással:

1. **Megbízhatóság** – KPI-k (átlagos késés), legrosszabb útvonalak rangsora,
   késések ok-kategóriánként.
2. **Idő szerinti elemzés** – késés-trend, napszak és évszak szerinti bontás,
   lefúrás útvonal → megálló → irány.
3. **Időjárás-hatás** – késés hőmérséklet-sáv / csapadék / hó szerint,
   időjárás-érzékeny útvonalak rangsora.
4. **Predikció** – előrejelzés vs. tény (találat/tévesztés), legkockázatosabb
   útvonalak és napszakok.

## Speciális funkciók és tesztek

- **Késés-predikció**: RandomForest klasszifikáció a „jelentős késés (≥20 perc)
  valószínűségére", one-hot kódolt jellemzőkkel (mód, napszak, hétvége, évszak,
  hőmérséklet-sáv, csapadék, hó, ok-kategória). Tanító/teszt szétválasztás,
  AUC-alapú kiértékelés, jellemző-fontosság.
- **Gyökér-ok elemzés**: ok-kategóriánkénti gyakoriság és átlagos késés.
- **Időjárás-érzékenység**: útvonalankénti késés havazáskor vs. anélkül,
  statisztikailag szűrve (min. 10 megfigyelés mindkét állapotban).
- **Tesztek**: 33 dbt-adatteszt (not_null, unique, relationships,
  accepted_values) a referenciális integritásra, és 12 Python smoke teszt az
  ETL-lépésekre.

## Technológiák

Tárolás: DuckDB analitikus tárház, Parquet köztes rétegek. ETL/ütemezés: Apache
Airflow. Egyedi kód: Python (pandas, requests, scikit-learn). Transzformáció:
dbt (SQL + adattesztek). Reporting: Apache Superset. Futtatás: Docker Compose.

Adatfolyam: Források → Airflow (extract) → stage → raw (pandas) → dbt (dwh) →
scikit-learn → Superset.

## Eredmények, következtetések

A 2024–2025 adatokon (211 738 késési esemény) kapott főbb megállapítások:

- **Havazás-hatás**: havazáskor az átlagos késés a buszoknál ~21 → 26 perc
  (+26%), a villamosoknál ~17 → 23 perc (+32%). A sínhez kötött villamos
  érzékenyebbnek tűnik a havazásra.
- **Időjárás-érzékeny útvonalak**: egyes útvonalak kiugróan rosszul viselik a
  havat (pl. 55 WARREN PARK: ~38 → ~213 perc).
- **Okok**: a legtöbb és leghosszabb késés az üzemeltetési és mechanikai
  okokból ered; a terelés ritka, de kiugróan hosszú.
- **Predikció**: AUC ≈ 0,65 (érdemben jobb a véletlennél). A legfontosabb
  előrejelző az ok-kategória, nem az időjárás – az időjárás a késések
  kontextusát befolyásolja, a súlyosságot inkább az ok. A modell a bekövetkező
  késés jelentőségét becsli (az adat csak késéseket tartalmaz, „nem késett"
  esetet nem).

## Limitációk és továbbfejlesztési lehetőségek

- **Időjárás térbeli felbontása**: a késés-adat csak állomásnevet tartalmaz,
  koordinátát nem, ezért az időjárást Toronto egyetlen reprezentatív pontjára
  kötöttem. A helyi (városrész-szintű) időjárási eltéréseket a modell nem látja.
- **Az adat csak késéseket tartalmaz**: nincs „nem késett" referencia-esemény,
  így a modell a bekövetkező késés súlyosságát becsli, nem azt, hogy lesz-e
  egyáltalán késés. Egy valódi menetrendi alapadattal a kérdés „késik-e"
  formában is vizsgálható lenne.
- **A predikció ereje korlátozott** (AUC ≈ 0,65): a késés hosszát sok előre nem
  látható tényező befolyásolja. További jellemzők (útvonal-hossz, forgalom,
  esemény-naptár) és fejlettebb modell javíthatnának rajta.
- **Okkód-besorolás heurisztikus**: a kategóriát a kód első betűjéből és a régi
  busz-címkék kézi leképezéséből képzem, mert hivatalos kategória-szótár nem
  állt rendelkezésre. Ez konzisztens, de nem hivatalosan validált.
- **Adatablak**: alapértelmezésben 2024–2025 (gyors fejlesztés és demó). A
  pipeline paraméterezve a teljes 2014–2025 történetre backfillelhető.

## AI-eszköz használata

A projektet AI-kódasszisztens (Kiro-cli) támogatásával fejlesztettem, de a
tervezési és koncepcionális döntéseket végig én hoztam meg, és minden lépést
magam ellenőriztem.
