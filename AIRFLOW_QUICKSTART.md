# Airflow Quick Start

5-minute guide to get your data product pipeline running with Airflow.

## 🚀 Start Airflow (3-4 minutes)

⚠️ **IMPORTANT**: Follow these steps in order!

```bash
cd /Users/pprajapati/my-projects/data-product

# Step 1: Create required directories
mkdir -p ./logs ./plugins ./config ./data

# Step 2: Set environment variable
echo "AIRFLOW_UID=$(id -u)" > .env

# Step 3: Build custom Docker image (first time only, ~2-3 minutes)
# This MUST be done BEFORE airflow-init!
docker compose build

# Verify image was built
docker images | grep weather-data-product

# Step 4: Start PostgreSQL first
docker compose up -d postgres

# Wait for PostgreSQL to be healthy (30-45 seconds)
docker compose ps postgres

# Step 5: Initialize Airflow database
docker compose up airflow-init

# Step 6: Start all services
docker compose up -d
```

**If you get "Maximum retries" error**: You skipped Step 3 (build). Run `docker compose build` first!

## ✅ Verify Services (30 seconds)

```bash
# Check all services are running
docker compose ps

# Expected output:
# NAME                              STATUS
# data-product-airflow-scheduler-1  running
# data-product-airflow-webserver-1  running
# data-product-postgres-1           running
```

## 🌐 Access Airflow UI (30 seconds)

Open browser: **http://localhost:8080**

- **Username**: `airflow`
- **Password**: `airflow`

## ▶️ Run Your First Pipeline (2 minutes)

1. Find `weather_data_product` in the DAG list
2. Toggle the switch to **ON** (unpause)
3. Click **▶ Trigger DAG** button
4. Watch the progress in **Graph** view

Expected duration: ~2 minutes

## ✅ Verify Data Products (1 minute)

```bash
# Query the generated data products
docker compose exec airflow-webserver bash -c \
  "duckdb /opt/airflow/data/weather_analytics.duckdb \
   'SELECT * FROM main_marts.weather_daily_summary;'"
```

## 📅 Schedule

The DAG runs **automatically daily at 6 AM UTC** once enabled.

## 🛑 Stop Airflow

```bash
# Stop all services
docker compose down

# Stop and remove all data (including database)
docker compose down --volumes
```

## 🐛 Troubleshooting

### Port 8080 already in use
```bash
lsof -i :8080  # Find process
# Change port in docker-compose.yml if needed
```

### Permission errors
```bash
sudo chown -R $(id -u):$(id -g) ./logs ./plugins
docker compose down
docker compose up -d
```

### DAG not appearing
- Wait 30 seconds for scheduler to parse DAG
- Check syntax: `docker compose exec airflow-webserver python /opt/airflow/dags/airflow_dag.py`
- Check logs: `docker compose logs airflow-scheduler`

## 📖 Full Documentation

See [AIRFLOW_SETUP.md](./AIRFLOW_SETUP.md) for:
- Complete configuration options
- Monitoring and alerting
- Production considerations
- Advanced troubleshooting

## 🎯 What's Next?

- **Configure Alerts**: Set up email/Slack notifications
- **Monitor**: Check execution logs and metrics
- **Scale**: Move to CeleryExecutor or KubernetesExecutor
- **CI/CD**: Automate DAG deployment from Git

---

**Need help?** Check `docker compose logs` or see the full setup guide.
