"""
wfi_capstone_dag.py
Orchestrates the WFI Capstone ELT pipeline:
extract -> upload to GCS -> load raw to BigQuery -> staging -> gold
"""

from datetime import datetime

from airflow import DAG
#from airflow.operators.bash import BashOperator
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.google.cloud.transfers.gcs_to_bigquery import GCSToBigQueryOperator
from airflow.providers.google.cloud.operators.bigquery import BigQueryInsertJobOperator

PROJECT_ID = "wfi-capstone"
BUCKET_NAME = "wfi-capstone-raw-data"

with DAG(
    dag_id="wfi_capstone_pipeline",
    description="Extract WC matches, load to BigQuery, transform to staging/gold",
    schedule=None,  # manual trigger only, for now
    start_date=datetime(2026, 7, 1),
    catchup=False,
    tags=["wfi-capstone"],
    template_searchpath=["/opt/airflow/sql"],
) as dag:

    extract_matches = BashOperator(
        task_id="extract_matches",
        bash_command="python /opt/airflow/scripts/extract_football_data.py",
    )

    upload_to_gcs = BashOperator(
        task_id="upload_to_gcs",
        bash_command=(
            "python /opt/airflow/scripts/gcs_upload.py "
            "{{ ti.xcom_pull(task_ids='extract_matches') }}"
        ),
    )

    load_raw_to_bigquery = GCSToBigQueryOperator(
        task_id="load_raw_to_bigquery",
        bucket=BUCKET_NAME,
        source_objects=[
            "raw/{{ ti.xcom_pull(task_ids='extract_matches').split('/')[-1] }}"
        ],
        destination_project_dataset_table=f"{PROJECT_ID}.raw_data.wc_matches",
        source_format="NEWLINE_DELIMITED_JSON",
        autodetect=True,
        write_disposition="WRITE_TRUNCATE",
        create_disposition="CREATE_IF_NEEDED",
        location="EU",
    )

    run_staging_sql = BigQueryInsertJobOperator(
        task_id="run_staging_sql",
        configuration={
            "query": {
                #"query": "{% include '/opt/airflow/sql/staging_wc_matches.sql' %}",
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
                #"query": "{% include '/opt/airflow/sql/wfi_gold.sql' %}",
                "query": "{% include 'wfi_gold.sql' %}",
                "useLegacySql": False,
            }
        },
        location="EU",
    )

    extract_matches >> upload_to_gcs >> load_raw_to_bigquery >> run_staging_sql >> run_gold_sql