"""
Weather Data Product Backfill DAG

This DAG is used for one-time backfills or historical data loads.
It's similar to the main pipeline but allows for manual execution and full refresh.
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup

default_args = {
    'owner': 'weather-analytics-team',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=3),
}

with DAG(
    dag_id='weather_data_product_backfill',
    default_args=default_args,
    description='Manual backfill DAG for historical weather data',
    schedule=None,  # Manual trigger only
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=['data_product', 'weather', 'backfill', 'manual'],
    doc_md="""
    # Weather Data Product Backfill
    
    Use this DAG for:
    - Historical data backfills
    - Full refresh after schema changes
    - Recovery from data quality issues
    - Development/testing in production
    
    **Note**: This DAG uses `--full-refresh` flag which will rebuild all tables from scratch.
    """,
) as dag:

    extract_weather = BashOperator(
        task_id='extract_weather_data',
        bash_command="""
        cd /opt/airflow/ingestion && \
        python3 -m pip install -q -r requirements.txt && \
        python3 extract_weather.py
        """,
    )

    with TaskGroup(group_id='dbt_full_refresh') as dbt_refresh:
        
        dbt_deps = BashOperator(
            task_id='install_dbt_deps',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            python3 -m pip install -q -r requirements.txt && \
            dbt deps --profiles-dir /opt/airflow/dbt_project
            """,
        )

        # Full refresh of all models
        dbt_run_full = BashOperator(
            task_id='run_dbt_full_refresh',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --full-refresh --profiles-dir /opt/airflow/dbt_project
            """,
        )

        dbt_test = BashOperator(
            task_id='run_dbt_tests',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt test --profiles-dir /opt/airflow/dbt_project
            """,
        )

        dbt_deps >> dbt_run_full >> dbt_test

    extract_weather >> dbt_refresh
