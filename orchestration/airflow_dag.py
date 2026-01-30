"""
Airflow DAG for Weather Data Product
Orchestrates daily ingestion and transformation
Following Data Mesh principles

Updated to work with DuckDB and Docker Compose setup
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup

# Default arguments
default_args = {
    'owner': 'weather-analytics-team',
    'depends_on_past': False,
    'email': ['weather-oncall@company.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=1),
}

# DAG definition
with DAG(
    'weather_data_product',
    default_args=default_args,
    description='Weather Analytics Data Product Pipeline',
    schedule_interval='0 6 * * *',  # Daily at 6 AM UTC
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=['data_product', 'weather', 'analytics', 'daily'],
    doc_md="""
    # Weather Data Product Pipeline
    
    This pipeline implements the Weather Analytics data product following Data Mesh principles.
    
    ## Stages
    1. **Extract**: Fetch weather data from Open-Meteo API
    2. **Load**: Store raw data in database
    3. **Transform**: Run dbt models to create data products
    4. **Test**: Validate data quality
    5. **Publish**: Generate documentation
    
    ## Data Contract
    See `data-contract.yml` for full specification.
    
    ## SLA
    - Completion by 8 AM UTC
    - 99.5% success rate
    
    ## Support
    - Team: Weather Analytics
    - On-call: weather-oncall@company.com
    - Slack: #weather-analytics
    """,
) as dag:
    
    # Task Group: Extract and Load
    with TaskGroup('extract_load', tooltip='Extract from API and load to raw') as extract_load:
        
        # Install dependencies and run extraction
        extract_weather = BashOperator(
            task_id='extract_weather_data',
            bash_command="""
            cd /opt/airflow/ingestion && \
            python3 -m pip install -q -r requirements.txt && \
            python3 extract_weather.py
            """,
            doc_md="""
            ### Extract Weather Data
            Fetches weather data from Open-Meteo API and loads to DuckDB raw layer.
            """,
        )
    
    # Task Group: dbt Transformations
    with TaskGroup('transform', tooltip='dbt transformations') as transform:
        
        dbt_deps = BashOperator(
            task_id='dbt_deps',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            python3 -m pip install -q -r requirements.txt && \
            dbt deps --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_run_staging = BashOperator(
            task_id='dbt_run_staging',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models staging --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_run_intermediate = BashOperator(
            task_id='dbt_run_intermediate',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models intermediate --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_run_core = BashOperator(
            task_id='dbt_run_core',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models core --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_run_marts = BashOperator(
            task_id='dbt_run_marts',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models marts --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        # Define transformation flow
        dbt_deps >> dbt_run_staging >> dbt_run_intermediate >> dbt_run_core >> dbt_run_marts
    
    # Task Group: Data Quality Tests
    with TaskGroup('test', tooltip='Data quality validation') as test:
        
        dbt_test_staging = BashOperator(
            task_id='dbt_test_staging',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt test --models staging --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_test_core = BashOperator(
            task_id='dbt_test_core',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt test --models core --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_test_marts = BashOperator(
            task_id='dbt_test_marts',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt test --models marts --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        # Run tests in parallel
        [dbt_test_staging, dbt_test_core, dbt_test_marts]
    
    # Task: Source freshness check
    dbt_source_freshness = BashOperator(
        task_id='dbt_source_freshness',
        bash_command="""
        cd /opt/airflow/dbt_project && \
        dbt source freshness --profiles-dir /opt/airflow/dbt_project
        """,
    )
    
    # Task: Generate documentation
    generate_docs = BashOperator(
        task_id='generate_docs',
        bash_command="""
        cd /opt/airflow/dbt_project && \
        dbt docs generate --profiles-dir /opt/airflow/dbt_project
        """,
    )
    
    # Task: Notify success
    def notify_success(**context):
        """Send success notification"""
        from airflow.models import Variable
        import requests
        
        # In production, send to Slack, email, etc.
        print("Weather data product pipeline completed successfully!")
        print(f"Execution date: {context['execution_date']}")
        print(f"Duration: {context['dag_run'].end_date - context['dag_run'].start_date}")
    
    success_notification = PythonOperator(
        task_id='success_notification',
        python_callable=notify_success,
    )
    
    # Define DAG flow
    dbt_source_freshness >> extract_load >> transform >> test >> generate_docs >> success_notification


# Configuration Notes:
# - Uses DuckDB (embedded database, no connection needed)
# - Paths are configured for Docker Compose setup
# - All dependencies installed via requirements.txt in each task
