# Architektúra – Toronto Transit Pulse

A rendszer adatfolyama a forrásoktól a dashboardokig. A GitHub automatikusan
rendereli a Mermaid-diagramot.

```mermaid
flowchart LR
    subgraph SRC[Források]
        A1[TTC Bus/Streetcar<br/>Open Data CKAN]
        A2[TTC okkód-szótár]
        A3[Open-Meteo<br/>óránkénti időjárás]
    end

    subgraph AF[Airflow DAG - ütemezés]
        E[extract jobok]
    end

    S[(stage<br/>Parquet)]
    R[(raw<br/>Parquet + DuckDB)]

    subgraph DBT[dbt - DuckDB]
        ST[staging nézetek]
        DW[dwh csillagséma<br/>fact_delay + 7 dim]
        RP[reports nézetek]
    end

    ML[scikit-learn<br/>predikció → pred_delay]
    BI[Apache Superset<br/>4 dashboard]

    A1 --> E
    A2 --> E
    A3 --> E
    E --> S --> R --> ST --> DW --> RP --> BI
    DW --> ML --> RP
```

## Rétegek

| Réteg | Tartalom |
|---|---|
| stage | nyers fájlok Parquet-ként, eredeti oszlopok |
| raw | egységesített, deduplikált rekordok (Parquet + DuckDB `raw`) |
| staging | tiszta dbt-nézetek a raw fölött |
| dwh | csillagséma: `fact_delay` + 7 dimenzió |
| reports | riport-nézetek a dashboardokhoz |
| pred_delay | esemény-szintű késés-predikció (scikit-learn) |
