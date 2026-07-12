"""
wfi_capstone_dag.py
Orchestrates the WFI Capstone ELT pipeline across three data sources:
Matches, Teams, and Standings -- extract -> GCS -> Sensor -> BigQuery raw ->
staging -> gold.
"""

from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.providers.google.cloud.sensors.gcs import GCSObjectExistenceSensor
from airflow.providers.google.cloud.transfers.gcs_to_bigquery import GCSToBigQueryOperator
from airflow.providers.google.cloud.operators.bigquery import BigQueryInsertJobOperator

PROJECT_ID = "wfi-capstone"
BUCKET_NAME = "wfi-capstone-raw-data"

with DAG(
    dag_id="wfi_capstone_pipeline",
    description="Extract WC matches/teams/standings, load to BigQuery, transform to staging/gold",
    schedule=None,
    start_date=datetime(2026, 7, 1),
    catchup=False,
    tags=["wfi-capstone"],
    template_searchpath=["/opt/airflow/sql"],
) as dag:

    endpoints = {
        "matches": "raw_data.wc_matches",
        "teams": "raw_data.wc_teams",
        "standings": "raw_data.wc_standings",
    }

    load_tasks = []

    for endpoint, destination_table in endpoints.items():
        extract = BashOperator(
            task_id=f"extract_{endpoint}",
            bash_command=f"python /opt/airflow/scripts/extract_football_data.py {endpoint}",
        )

        upload = BashOperator(
            task_id=f"upload_{endpoint}",
            bash_command=(
                f"python /opt/airflow/scripts/gcs_upload.py "
                f"{{{{ ti.xcom_pull(task_ids='extract_{endpoint}') }}}}"
            ),
        )

        sensor = GCSObjectExistenceSensor(
            task_id=f"sensor_{endpoint}",
            bucket=BUCKET_NAME,
            object="raw/{{ ti.xcom_pull(task_ids='extract_%s').split('/')[-1] }}" % endpoint,
            timeout=120,
            poke_interval=10,
        )

        load = GCSToBigQueryOperator(
            task_id=f"load_{endpoint}_raw",
            bucket=BUCKET_NAME,
            source_objects=[
                "raw/{{ ti.xcom_pull(task_ids='extract_%s').split('/')[-1] }}" % endpoint
            ],
            destination_project_dataset_table=f"{PROJECT_ID}.{destination_table}",
            source_format="NEWLINE_DELIMITED_JSON",
            autodetect=True,
            write_disposition="WRITE_TRUNCATE",
            create_disposition="CREATE_IF_NEEDED",
            location="EU",
        )

        extract >> upload >> sensor >> load
        load_tasks.append(load)

    run_staging_sql = BigQueryInsertJobOperator(
        task_id="run_staging_sql",
        configuration={
            "query": {
                "query": "{% include 'staging_wc_matches.sql' %}",
                "useLegacySql": False,
            }
        },
        location="EU",
    )

    run_gold_sql = BigQueryInsertJobOperator(
        task_id="run_gold_sql",
        configuration={
            "query": {
                "query": "{% include 'wfi_gold.sql' %}",
                "useLegacySql": False,
            }
        },
        location="EU",
    )

    load_tasks >> run_staging_sql >> run_gold_sql