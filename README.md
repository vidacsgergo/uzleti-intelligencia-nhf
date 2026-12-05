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

## Dokumentáció

A részletes megvalósítási terv és a haladás: [`docs/PLAN.md`](docs/PLAN.md).

## Jelenlegi állapot

🚧 Fejlesztés alatt. Elkészült: **M0 – repo-váz és infrastruktúra**.

## Fejlesztői indulás

```bash
cp .env.example .env     # másold le a konfigurációs mintát
docker compose config    # ellenőrzi, hogy a Compose-leíró érvényes-e
```

(A tényleges szolgáltatások a következő mérföldköveknél kerülnek be.)
