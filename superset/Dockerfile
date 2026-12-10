# A hivatalos Superset kepre epitjuk ra a DuckDB-csatlakozot (duckdb-engine).
FROM apache/superset:4.1.1

USER root
# A duckdb-engine a SQLAlchemy-driver a DuckDB-hez; a duckdb maga is kell.
RUN pip install --no-cache-dir duckdb-engine==0.17.0 duckdb==1.1.3
USER superset