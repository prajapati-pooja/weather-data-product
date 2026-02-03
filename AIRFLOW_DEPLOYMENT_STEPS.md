# Airflow Deployment Steps - Start Here!

Follow these steps **in exact order** to deploy Airflow successfully.

## 🚨 Common Errors & Fixes

### Error: "Maximum number of retries reached"
**Cause**: Trying to run services before building the custom Docker image.

**Solution**: Follow the steps below in order!

---

## ✅ Step-by-Step Deployment

### Step 1: Clean Up (If you have issues)

```bash
cd /Users/pprajapati/my-projects/data-product

# Stop all services
docker compose down

# Remove volumes (if you want fresh start)
docker compose down --volumes

# Clean up old images (optional)
docker system prune -f
```

### Step 2: Set Environment Variables

```bash
# Set Airflow UID for file permissions
echo "AIRFLOW_UID=$(id -u)" > .env

# Verify .env was created
cat .env
# Should show: AIRFLOW_UID=501 (or similar)
```

### Step 3: Create Required Directories

```bash
# Create all necessary directories
mkdir -p logs plugins config data

# Set correct permissions
chmod 755 logs plugins config data
```

### Step 4: Build Custom Docker Image ⚠️ IMPORTANT

```bash
# This must be done BEFORE running airflow-init!
# Takes 2-3 minutes first time
docker compose build

# Verify image was created
docker images | grep weather-data-product
# Should show: weather-data-product-airflow  latest  ...
```

**Why this step is critical:**
- The `airflow-init` service needs this image to exist
- Without it, you'll get "Maximum retries" error
- Only needs to be done once (or when dependencies change)

### Step 5: Start PostgreSQL First

```bash
# Start just PostgreSQL to ensure it's ready
docker compose up -d postgres

# Wait for it to be healthy (30-45 seconds)
docker compose ps postgres

# Should show: "healthy" status
# If not healthy, wait 10 more seconds and check again
```

### Step 6: Initialize Airflow Database

```bash
# Now run the initialization
docker compose up airflow-init

# This will:
# - Wait for PostgreSQL to be ready
# - Create database tables
# - Create admin user (airflow/airflow)

# Expected output:
# airflow-init-1  | ....................
# airflow-init-1  | Admin user created successfully
# airflow-init-1 exited with code 0
```

**If you see errors:**
- Check PostgreSQL is running: `docker compose ps postgres`
- Check logs: `docker compose logs postgres`
- Ensure custom image exists: `docker images | grep weather`

### Step 7: Start All Services

```bash
# Start webserver and scheduler
docker compose up -d

# Verify all services are running
docker compose ps

# Expected output:
# NAME                              STATUS
# data-product-airflow-scheduler-1  running
# data-product-airflow-webserver-1  running  
# data-product-postgres-1           running (healthy)
```

### Step 8: Access Airflow UI

```bash
# Wait 30 seconds for webserver to start
sleep 30

# Open Airflow UI
open http://localhost:8080

# Login:
# Username: airflow
# Password: airflow
```

### Step 9: Verify Installation

```bash
# Check if dbt is installed in container
docker compose exec airflow-webserver dbt --version

# Should show: dbt version 1.7.x

# Check Python packages
docker compose exec airflow-webserver pip list | grep dbt

# List DAGs
docker compose exec airflow-webserver airflow dags list

# Should show: weather_data_product
```

### Step 10: Run Your First DAG

1. In Airflow UI, find `weather_data_product`
2. Toggle switch to **ON** (unpause)
3. Click **▶ Trigger DAG**
4. Monitor in **Graph** view

---

## 🔧 Troubleshooting

### Issue: "Port 5432 already in use"

```bash
# Check what's using port 5432
lsof -i :5432

# Stop the process
kill -9 <PID>

# Or change PostgreSQL port in docker-compose.yml:
# ports:
#   - "5433:5432"  # Changed from 5432:5432
```

### Issue: "Port 8080 already in use"

```bash
# Check what's using port 8080
lsof -i :8080

# Stop the process
kill -9 <PID>

# Or change Airflow port in docker-compose.yml:
# ports:
#   - "8081:8080"  # Changed from 8080:8080
```

### Issue: Build fails with "context deadline exceeded"

```bash
# Your Docker daemon might be slow or network issues
# Try building with more verbose output
docker compose build --progress=plain

# Or increase timeout
export DOCKER_CLIENT_TIMEOUT=300
export COMPOSE_HTTP_TIMEOUT=300
docker compose build
```

### Issue: "Permission denied" errors

```bash
# Fix permissions on project directories
sudo chown -R $(id -u):$(id -g) logs plugins config data

# Ensure .env has correct UID
echo "AIRFLOW_UID=$(id -u)" > .env

# Restart
docker compose down
docker compose up -d
```

### Issue: PostgreSQL won't start

```bash
# Check logs
docker compose logs postgres

# Common fix: Remove old volume and start fresh
docker compose down --volumes
docker volume rm data-product_postgres-db-volume
docker compose up -d postgres
```

### Issue: Airflow webserver won't start

```bash
# Check logs
docker compose logs airflow-webserver

# Common fixes:
# 1. Ensure init completed successfully
docker compose up airflow-init

# 2. Restart services
docker compose restart airflow-webserver

# 3. Check if port 8080 is available
lsof -i :8080
```

---

## 📝 Quick Command Reference

```bash
# Check status
docker compose ps

# View logs
docker compose logs -f airflow-scheduler
docker compose logs -f airflow-webserver
docker compose logs postgres

# Restart services
docker compose restart

# Stop everything
docker compose down

# Nuclear option (fresh start)
docker compose down --volumes
rm -rf logs/* plugins/* config/*
docker compose build --no-cache
docker compose up airflow-init
docker compose up -d
```

---

## ✅ Success Checklist

After deployment, verify:
- [ ] Custom Docker image built: `docker images | grep weather`
- [ ] PostgreSQL running and healthy: `docker compose ps postgres`
- [ ] Airflow webserver accessible: http://localhost:8080
- [ ] Can login with airflow/airflow
- [ ] DAG `weather_data_product` visible in UI
- [ ] dbt installed in container: `docker compose exec airflow-webserver dbt --version`
- [ ] No errors in logs: `docker compose logs | grep ERROR`

---

## 🎯 Common Mistakes to Avoid

1. ❌ Running `docker compose up -d` before `docker compose build`
2. ❌ Running `airflow-init` before postgres is healthy
3. ❌ Not setting AIRFLOW_UID in .env
4. ❌ Not creating logs/plugins/config directories
5. ❌ Expecting services to start instantly (wait 30-60 seconds)

---

## 📚 Next Steps

Once deployed successfully:
1. Read [DOCKER_BUILD_GUIDE.md](./DOCKER_BUILD_GUIDE.md) - Understand custom images
2. Read [AIRFLOW_TROUBLESHOOTING.md](./AIRFLOW_TROUBLESHOOTING.md) - Common issues
3. Trigger your first DAG run
4. Explore dbt docs in Airflow

---

**Need Help?** 
- Check logs: `docker compose logs -f`
- Review [AIRFLOW_TROUBLESHOOTING.md](./AIRFLOW_TROUBLESHOOTING.md)
- Verify each step was completed successfully

**Last Updated:** 2026-01-30
