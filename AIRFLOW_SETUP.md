# Apache Airflow Setup Guide

Complete guide to set up and run Apache Airflow locally to orchestrate your weather data product pipeline.

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   Apache Airflow                         │
│  ┌────────────────────────────────────────────────┐     │
│  │  DAG: weather_data_product                      │     │
│  │                                                 │     │
│  │  ┌──────────────┐    ┌─────────────────────┐  │     │
│  │  │   Extract    │───▶│  dbt Transformations│  │     │
│  │  │   Weather    │    │  - staging          │  │     │
│  │  │   Data       │    │  - intermediate     │  │     │
│  │  │              │    │  - core             │  │     │
│  │  │  (Python)    │    │  - marts            │  │     │
│  │  └──────────────┘    └─────────────────────┘  │     │
│  │                                                 │     │
│  │                      ┌─────────────────────┐  │     │
│  │                      │  dbt Tests          │  │     │
│  │                      │  (Data Quality)     │  │     │
│  │                      └─────────────────────┘  │     │
│  └────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────┘
```

## 📋 Prerequisites

- **Docker Desktop** installed and running
- **Docker Compose** v2.0+
- At least **4GB RAM** allocated to Docker
- Ports available: `8080` (Airflow UI), `5432` (PostgreSQL)

## 🚀 Quick Start

### 1. Build Custom Docker Image

```bash
cd /Users/pprajapati/my-projects/data-product

# Set the Airflow user ID (for file permissions)
echo "AIRFLOW_UID=$(id -u)" >> .env

# Create necessary directories
mkdir -p ./logs ./plugins ./config ./data

# Build custom Airflow image with pre-installed dependencies (~2-3 minutes)
docker compose build
```

**Why build a custom image?** 
- Pre-installs dbt, Python packages, and all dependencies
- Tasks run 7-10x faster (no installation on every run)
- Production best practice
- See [DOCKER_BUILD_GUIDE.md](./DOCKER_BUILD_GUIDE.md) for details

### 2. Initialize Airflow

```bash
# Initialize the database and create admin user
docker compose up airflow-init
```

### 3. Start Airflow

```bash
# Start all services (webserver, scheduler, postgres)
docker compose up -d

# Check services are running
docker compose ps
```

Expected output:
```
NAME                              STATUS
data-product-airflow-scheduler-1  running
data-product-airflow-webserver-1  running
data-product-postgres-1           running
```

### 4. Access Airflow UI

Open your browser and navigate to:
```
http://localhost:8080
```

**Default credentials**:
- Username: `airflow`
- Password: `airflow`

### 5. Enable and Run the DAG

1. In the Airflow UI, find `weather_data_product`
2. Toggle the DAG to "ON" (unpause)
3. Click "▶ Trigger DAG" to run manually
4. Monitor the progress in the Graph or Grid view

## 📦 What's Included

### DAGs Location

All DAG files are in the `orchestration/` folder, which is mounted as `/opt/airflow/dags` in the Airflow container.

### DAGs Created

#### 1. `weather_data_product` (Main Pipeline)
**Schedule**: Daily at 6 AM UTC

**Tasks**:
1. **extract_weather_data**: Fetch weather from Open-Meteo API
2. **dbt_transformations** (Task Group):
   - `install_dbt_deps`: Install dbt packages
   - `run_dbt_models`: Execute all dbt transformations
   - `run_dbt_tests`: Validate data quality
   - `generate_dbt_docs`: Create documentation
3. **log_pipeline_summary**: Log execution summary

#### 2. `weather_data_product_backfill` (Backfill)
**Schedule**: Manual trigger only

Use for:
- Historical data backfills
- Full refresh after schema changes
- Testing and development

## 🔧 Configuration

### Environment Variables (`.env`)

```bash
# Airflow User
AIRFLOW_UID=50000

# Database Connection
AIRFLOW__CORE__SQL_ALCHEMY_CONN=postgresql+psycopg2://airflow:airflow@postgres/airflow

# Executor (LocalExecutor for single machine)
AIRFLOW__CORE__EXECUTOR=LocalExecutor

# Don't load example DAGs
AIRFLOW__CORE__LOAD_EXAMPLES=False
```

### Project Volumes

The following directories are mounted into Airflow containers:
- `./orchestration` → `/opt/airflow/dags` (Your DAG files)
- `./logs` → `/opt/airflow/logs` (Execution logs)
- `./data` → `/opt/airflow/data` (DuckDB database)
- `./ingestion` → `/opt/airflow/ingestion` (Python extraction scripts)
- `./dbt_project` → `/opt/airflow/dbt_project` (dbt models)

## 📊 Monitoring Your Pipeline

### View DAG Run Status

1. **Grid View**: Timeline of all DAG runs
2. **Graph View**: Visual task dependencies
3. **Calendar View**: Success/failure by date
4. **Task Logs**: Click any task → "Log" button

### Check Data Products

After successful run:

```bash
# Query the output data products
docker compose exec airflow-webserver bash -c \
  "duckdb /opt/airflow/data/weather_analytics.duckdb \
   'SELECT * FROM main_marts.weather_daily_summary LIMIT 5;'"
```

## 🛠️ Common Operations

### Stop Airflow

```bash
docker compose down
```

### Stop and Remove All Data

```bash
# WARNING: This deletes the Airflow database
docker compose down --volumes --remove-orphans
```

### Restart Services

```bash
docker compose restart
```

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f airflow-scheduler
docker compose logs -f airflow-webserver
```

### Execute Airflow CLI Commands

```bash
# List DAGs
docker compose exec airflow-webserver airflow dags list

# Test a task
docker compose exec airflow-webserver \
  airflow tasks test weather_data_product extract_weather_data 2026-01-30

# Trigger DAG manually
docker compose exec airflow-webserver \
  airflow dags trigger weather_data_product
```

## 🐛 Troubleshooting

### Issue: Port 8080 Already in Use

```bash
# Check what's using port 8080
lsof -i :8080

# Change Airflow port in docker-compose.yml
# Under airflow-webserver service:
ports:
  - "8081:8080"  # Changed from 8080:8080
```

### Issue: Permission Denied Errors

```bash
# Fix file permissions
sudo chown -R $(id -u):$(id -g) ./logs ./plugins

# Rebuild with correct UID
echo "AIRFLOW_UID=$(id -u)" >> .env
docker compose down
docker compose up -d
```

### Issue: DAG Not Appearing

1. Check DAG file syntax:
```bash
docker compose exec airflow-webserver python /opt/airflow/dags/airflow_dag.py
```

2. Check scheduler logs:
```bash
docker compose logs airflow-scheduler | grep weather_data_product
```

3. Refresh DAG list in UI: Wait 30 seconds or click "Refresh" button

### Issue: Task Fails with Import Error

The container might be missing Python packages. Install them in the DAG:

```python
# Already handled in our DAGs with:
bash_command="""
cd /opt/airflow/ingestion && \
python3 -m pip install -q -r requirements.txt && \
python3 extract_weather.py
"""
```

## 🔒 Security Best Practices

### Change Default Password

```bash
# Access Airflow CLI
docker compose exec airflow-webserver airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@example.com \
    --password <your-secure-password>
```

### Rotate Fernet Key

```bash
# Generate new key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Update .env with new key
AIRFLOW__CORE__FERNET_KEY=<your-new-key>

# Restart services
docker compose down
docker compose up -d
```

## 📈 Scaling Considerations

### Current Setup: LocalExecutor
- Good for: Development, testing, small workloads
- Limitations: Single machine, limited parallelism

### Production Options:

1. **CeleryExecutor**: Distributed task execution
2. **KubernetesExecutor**: Run tasks in Kubernetes pods
3. **Managed Services**: AWS MWAA, Google Cloud Composer, Astronomer

## 📚 Resources

- [Official Airflow Docs](https://airflow.apache.org/docs/)
- [Docker Compose Setup](https://airflow.apache.org/docs/apache-airflow/stable/howto/docker-compose/index.html)
- [Best Practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)
- [dbt + Airflow Integration](https://docs.getdbt.com/docs/deploy/deployment-tools)

## ✅ Verification Checklist

After setup, verify:

- [ ] Airflow UI accessible at http://localhost:8080
- [ ] Both DAGs visible in UI
- [ ] Manual trigger of `weather_data_product` succeeds
- [ ] All tasks show green (success)
- [ ] Data products created in DuckDB
- [ ] dbt docs generated successfully
- [ ] Logs show no errors

## 🎯 Next Steps

1. **Schedule the Pipeline**: The DAG is already scheduled for daily 6 AM UTC
2. **Set Up Alerts**: Configure email/Slack notifications for failures
3. **Add Monitoring**: Integrate with Prometheus/Grafana for metrics
4. **CI/CD Integration**: Deploy DAGs automatically from Git
5. **Expand Pipeline**: Add more data sources or transformations

---

**Need Help?**
- Check logs: `docker compose logs -f`
- Review DAG code: `orchestration/airflow_dag.py`
- Contact: Weather Analytics Team (#weather-analytics)
