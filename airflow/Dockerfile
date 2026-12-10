# A hivatalos Airflow kepre epitjuk ra a sajat pipeline-fuggosegeinket,
# hogy a DAG-ok importalni tudjak a pipeline/ kodot es futtassak a dbt-t.
FROM apache/airflow:2.10.4-python3.11

# A projekt fuggosegei (pandas, duckdb, dbt, scikit-learn, requests...).
COPY requirements.txt /tmp/project-requirements.txt
RUN pip install --no-cache-dir -r /tmp/project-requirements.txt

# A pipeline/ csomag importalhato legyen a DAG-okbol.
ENV PYTHONPATH=/opt/project