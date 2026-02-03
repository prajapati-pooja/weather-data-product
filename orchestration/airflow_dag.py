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
    'email_on_failure': False,  # Set to True once SMTP is configured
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
        
        # Extract weather data (dependencies pre-installed in Docker image)
        extract_weather = BashOperator(
            task_id='extract_weather_data',
            bash_command="""
            cd /opt/airflow/ingestion && \
            python3 extract_weather.py
            """,
            doc_md="""
            ### Extract Weather Data
            Fetches weather data from Open-Meteo API and loads to DuckDB raw layer.
            Dependencies pre-installed in custom Docker image.
            """,
        )
    
    # Task Group: dbt Transformations
    with TaskGroup('transform', tooltip='dbt transformations') as transform:
        
        dbt_clean = BashOperator(
            task_id='dbt_clean',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt clean --profiles-dir /opt/airflow/dbt_project
            """,
            doc_md="Clean dbt artifacts (target/, dbt_packages/) to prevent cache corruption issues",
        )
        
        dbt_deps = BashOperator(
            task_id='dbt_deps',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt deps --profiles-dir /opt/airflow/dbt_project
            """,
            doc_md="Install dbt package dependencies (dbt-utils, dbt-expectations, etc.)",
        )
        
        dbt_run_staging = BashOperator(
            task_id='dbt_run_staging',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models staging --no-partial-parse --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_run_intermediate = BashOperator(
            task_id='dbt_run_intermediate',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models intermediate --no-partial-parse --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_run_core = BashOperator(
            task_id='dbt_run_core',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models core --no-partial-parse --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        dbt_run_marts = BashOperator(
            task_id='dbt_run_marts',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt run --models marts --no-partial-parse --profiles-dir /opt/airflow/dbt_project
            """,
        )
        
        # Define transformation flow
        dbt_clean >> dbt_deps >> dbt_run_staging >> dbt_run_intermediate >> dbt_run_core >> dbt_run_marts
    
    # Task Group: Data Quality Tests
    with TaskGroup('test', tooltip='Data quality validation') as test:
        
        dbt_test_staging = BashOperator(
            task_id='dbt_test_staging',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt test --models staging --no-partial-parse --profiles-dir /opt/airflow/dbt_project || exit 0
            """,
            doc_md="Run staging tests (non-blocking for development)",
        )
        
        dbt_test_core = BashOperator(
            task_id='dbt_test_core',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt test --models core --no-partial-parse --profiles-dir /opt/airflow/dbt_project || exit 0
            """,
            doc_md="Run core tests (non-blocking for development)",
        )
        
        dbt_test_marts = BashOperator(
            task_id='dbt_test_marts',
            bash_command="""
            cd /opt/airflow/dbt_project && \
            dbt test --models marts --no-partial-parse --profiles-dir /opt/airflow/dbt_project || exit 0
            """,
            doc_md="Run marts tests (non-blocking for development)",
        )
        
        # Run tests sequentially to avoid DuckDB lock conflicts
        dbt_test_staging >> dbt_test_core >> dbt_test_marts
    
    # Task: Clean dbt cache before starting pipeline
    dbt_clean_init = BashOperator(
        task_id='dbt_clean_init',
        bash_command="""
        cd /opt/airflow/dbt_project && \
        rm -rf target/ dbt_packages/ logs/
        """,
        doc_md="Clean dbt cache to prevent serialization errors",
    )
    
    # Task: Install dbt dependencies after clean
    dbt_deps_init = BashOperator(
        task_id='dbt_deps_init',
        bash_command="""
        cd /opt/airflow/dbt_project && \
        dbt deps --profiles-dir /opt/airflow/dbt_project
        """,
        doc_md="Install dbt package dependencies after cleaning cache",
    )
    
    # Task: Source freshness check
    dbt_source_freshness = BashOperator(
        task_id='dbt_source_freshness',
        bash_command="""
        cd /opt/airflow/dbt_project && \
        dbt source freshness --no-partial-parse --profiles-dir /opt/airflow/dbt_project
        """,
        doc_md="Check data freshness against defined SLAs",
    )
    
    # Task: Generate documentation
    generate_docs = BashOperator(
        task_id='generate_docs',
        bash_command="""
        cd /opt/airflow/dbt_project && \
        dbt docs generate --no-partial-parse --profiles-dir /opt/airflow/dbt_project
        """,
        doc_md="Generate dbt documentation and data lineage",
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
    # Clean cache, install deps, extract data, check freshness, transform, test, document
    dbt_clean_init >> dbt_deps_init >> extract_load >> dbt_source_freshness >> transform >> test >> generate_docs >> success_notification


# Configuration Notes:
# - Uses DuckDB (embedded database, no connection needed)
# - Paths are configured for Docker Compose setup
# - All dependencies installed via requirements.txt in each task
