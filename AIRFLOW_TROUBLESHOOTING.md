# Airflow Troubleshooting Guide

Common issues and solutions when running the Weather Data Product pipeline with Airflow.

## ✅ Issues Fixed

### 1. Exit Code 127 - Command Not Found
**Error Message:**
```
Bash command failed. The command returned a non-zero exit code 127.
```
**Status:** ✅ FIXED - Dependencies now pre-installed in custom Docker image

### 2. Maximum Number of Retries Reached
**Error Message:**
```
ERROR! Maximum number of retries (20) reached.
The container is run as root user. For security, consider using a regular user account.
```

**Cause:** Running `docker compose up airflow-init` BEFORE building the custom Docker image.

**Solution:** Use the automated fix script:
```bash
cd /Users/pprajapati/my-projects/data-product
./fix-airflow-init.sh
```

Or manually:
```bash
# 1. Stop everything
docker compose down

# 2. Build image FIRST
docker compose build

# 3. Start PostgreSQL
docker compose up -d postgres
sleep 30

# 4. Then run init
docker compose up airflow-init

# 5. Start services
docker compose up -d
```

**Status:** ✅ FIXED - See AIRFLOW_DEPLOYMENT_STEPS.md for correct order

---

## Common Issues

### 1. DAG Not Appearing in Airflow UI

**Symptoms:**
- DAG doesn't show up in the UI
- No errors in logs

**Solutions:**

```bash
# Check DAG syntax
docker compose exec airflow-webserver python /opt/airflow/dags/airflow_dag.py

# Check scheduler logs
docker compose logs airflow-scheduler | grep ERROR

# Restart scheduler
docker compose restart airflow-scheduler

# Wait 30-60 seconds for DAG to parse
```

### 2. Database Connection Issues

**Symptoms:**
```
Can't connect to DuckDB
FATAL: table does not exist
```

**Solutions:**

```bash
# Check if database file exists
ls -lh data/weather_analytics.duckdb

# If missing, run ingestion manually first:
cd ingestion
python extract_weather.py

# Or run the extract_weather task in Airflow first
```

### 3. Permission Denied Errors

**Symptoms:**
```
PermissionError: [Errno 13] Permission denied
```

**Solutions:**

```bash
# Fix directory permissions
sudo chown -R $(id -u):$(id -g) ./logs ./plugins ./data

# Restart Airflow
docker compose down
docker compose up -d
```

### 4. Task Hangs or Times Out

**Symptoms:**
- Task runs for a long time
- Eventually times out

**Solutions:**

```bash
# Check task logs in UI or:
docker compose logs airflow-scheduler | tail -100

# Increase timeout in DAG default_args if needed
# execution_timeout: timedelta(hours=2)  # Default is 1 hour

# Check Docker resources (CPU/Memory)
docker stats
```

### 5. dbt Models Fail

**Symptoms:**
```
Runtime Error in model stg_weather
Catalog Error: Table does not exist
```

**Solutions:**

```bash
# Run tasks in order - check dependencies
# 1. extract_weather must run first
# 2. Then dbt transformations

# Check profiles.yml path
docker compose exec airflow-webserver cat /opt/airflow/dbt_project/profiles.yml

# Manually test dbt inside container
docker compose exec airflow-webserver bash
cd /opt/airflow/dbt_project
pip install -r requirements.txt
dbt debug --profiles-dir /opt/airflow/dbt_project
dbt run --profiles-dir /opt/airflow/dbt_project
```

### 6. SMTP/Email Configuration Warnings

**Symptoms:**
```
section/key [smtp/smtp_user] not found in config
Failed to send email to: ['weather-oncall@company.com']
```

**Status:** Expected behavior - email is disabled by default

**To Enable Email (Optional):**

1. Update `.env` file:
```bash
# Add SMTP configuration
AIRFLOW__SMTP__SMTP_HOST=smtp.gmail.com
AIRFLOW__SMTP__SMTP_PORT=587
AIRFLOW__SMTP__SMTP_USER=your-email@gmail.com
AIRFLOW__SMTP__SMTP_PASSWORD=your-app-password
AIRFLOW__SMTP__SMTP_MAIL_FROM=your-email@gmail.com
```

2. Update DAG default_args:
```python
'email_on_failure': True,  # Change to True
```

3. Restart Airflow:
```bash
docker compose restart
```

### 7. Port Already in Use

**Symptoms:**
```
Error starting userland proxy: listen tcp4 0.0.0.0:8080: bind: address already in use
```

**Solutions:**

```bash
# Find what's using port 8080
lsof -i :8080

# Kill the process
kill -9 <PID>

# Or change Airflow port in docker-compose.yml
# Under airflow-webserver service:
ports:
  - "8081:8080"  # Changed from 8080:8080
```

### 8. Out of Memory / Container Crashes

**Symptoms:**
```
Container exited with code 137 (OOM killed)
```

**Solutions:**

```bash
# Check Docker resource limits
docker stats

# Increase Docker memory (Docker Desktop Settings):
# - Open Docker Desktop
# - Settings → Resources → Advanced
# - Increase Memory to 6-8 GB
# - Click Apply & Restart

# Reduce concurrent tasks in DAG
# Change concurrency settings in docker-compose.yml or .env
```

### 9. DAG Import Errors

**Symptoms:**
```
Broken DAG: [/opt/airflow/dags/airflow_dag.py]
```

**Solutions:**

```bash
# Check Python syntax
docker compose exec airflow-webserver python -m py_compile /opt/airflow/dags/airflow_dag.py

# Check for import errors
docker compose exec airflow-webserver python /opt/airflow/dags/airflow_dag.py

# View detailed error in UI:
# Airflow UI → DAGs → Click on broken DAG
```

### 10. Database Locked (DuckDB Specific)

**Symptoms:**
```
database is locked
FATAL: could not open database
```

**Solutions:**

```bash
# Stop all Airflow services
docker compose down

# Check for .wal (Write-Ahead Log) files
ls -la data/*.wal

# Remove WAL files if safe (no active writes)
rm data/*.duckdb.wal

# Restart Airflow
docker compose up -d
```

---

## Debugging Commands

### View Container Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f airflow-scheduler
docker compose logs -f airflow-webserver
docker compose logs -f postgres

# Last 100 lines
docker compose logs --tail=100 airflow-scheduler

# Follow logs with grep
docker compose logs -f airflow-scheduler | grep ERROR
```

### Execute Commands in Container

```bash
# Access webserver shell
docker compose exec airflow-webserver bash

# Access scheduler shell
docker compose exec airflow-scheduler bash

# Run Airflow CLI commands
docker compose exec airflow-webserver airflow dags list
docker compose exec airflow-webserver airflow tasks list weather_data_product
docker compose exec airflow-webserver airflow dags trigger weather_data_product

# Check dbt
docker compose exec airflow-webserver bash -c "cd /opt/airflow/dbt_project && dbt --version"

# Query DuckDB
docker compose exec airflow-webserver \
  duckdb /opt/airflow/data/weather_analytics.duckdb \
  "SELECT COUNT(*) FROM raw_weather_api_response;"
```

### Check Service Status

```bash
# List running containers
docker compose ps

# Check resource usage
docker stats

# Check container health
docker compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Health}}"

# Inspect specific service
docker compose logs airflow-webserver | grep -i error
```

### Reset Everything (Nuclear Option)

```bash
# WARNING: This deletes all data and logs!

# Stop all services
docker compose down

# Remove all volumes (deletes database, logs, etc.)
docker compose down --volumes --remove-orphans

# Remove local artifacts
rm -rf logs/* plugins/* config/*

# Remove DuckDB (if you want fresh data)
rm -f data/*.duckdb data/*.duckdb.wal

# Start fresh
docker compose up airflow-init
docker compose up -d
```

---

## Best Practices

### 1. Always Check Logs First
```bash
docker compose logs -f airflow-scheduler
```

### 2. Test DAG Syntax Before Deploying
```bash
docker compose exec airflow-webserver python /opt/airflow/dags/airflow_dag.py
```

### 3. Run Tasks Manually for Testing
```bash
docker compose exec airflow-webserver \
  airflow tasks test weather_data_product extract_weather_data 2026-01-30
```

### 4. Monitor Resource Usage
```bash
docker stats
```

### 5. Keep Docker Updated
```bash
docker --version
docker compose version
```

---

## Getting Help

If you're still stuck:

1. **Check logs**: `docker compose logs -f`
2. **Search error**: Copy exact error message and search online
3. **Review documentation**: 
   - [Airflow Documentation](https://airflow.apache.org/docs/)
   - [dbt Documentation](https://docs.getdbt.com/)
   - Project docs: `AIRFLOW_SETUP.md`, `README.md`

---

## Quick Reference

```bash
# Start Airflow
docker compose up -d

# Stop Airflow
docker compose down

# Restart Airflow
docker compose restart

# View logs
docker compose logs -f airflow-scheduler

# Trigger DAG
docker compose exec airflow-webserver \
  airflow dags trigger weather_data_product

# Access UI
open http://localhost:8080
```

---

**Last Updated:** 2026-01-30
**Status:** All known issues documented and resolved
