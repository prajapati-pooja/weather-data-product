# Docker Build Guide for Airflow

This guide explains how to build and use the custom Airflow Docker image with pre-installed dependencies.

## 🎯 Why Custom Docker Image?

**Problem with Installing on Every Run:**
```python
# ❌ BAD: Installs dependencies every time task runs
bash_command="""
cd /opt/airflow/dbt_project && \
python3 -m pip install -q -r requirements.txt && \  # Slow!
dbt run
"""
```

**Benefits of Custom Image:**
- ✅ **Faster**: No installation time on every task run
- ✅ **Reliable**: Dependencies tested and locked in image
- ✅ **Best Practice**: Standard approach for production Airflow
- ✅ **Efficient**: Reduced network usage and CPU time
- ✅ **Consistent**: Same environment across all workers

---

## 📦 What's Included in the Image

The custom image (`weather-data-product-airflow:latest`) extends the official Apache Airflow image with:

1. **Python Dependencies**:
   - `dbt-core>=1.7.0`
   - `dbt-duckdb>=1.7.0`
   - `requests>=2.31.0`
   - `pyyaml>=6.0.1`
   - `pandas>=2.2.0`
   - `sqlalchemy>=2.0.23`
   - `duckdb==0.10.0`
   - `duckdb-engine>=0.11.0`

2. **System Packages**:
   - `build-essential` (for compiling Python packages)

3. **Build Context**:
   - All requirements.txt files pre-installed
   - Optimized for caching

---

## 🏗️ Building the Image

### Initial Build (Required)

```bash
cd /Users/pprajapati/my-projects/data-product

# Build the custom image
docker compose build

# This will:
# 1. Pull base Apache Airflow image (apache/airflow:2.8.1-python3.11)
# 2. Install system dependencies
# 3. Copy and install all Python requirements
# 4. Tag as weather-data-product-airflow:latest
```

**Expected output:**
```
[+] Building 120.5s (15/15) FINISHED
 => [internal] load build definition from Dockerfile
 => => transferring dockerfile: 1.2kB
 => [internal] load .dockerignore
 => => transferring context: 500B
 => [1/8] FROM apache/airflow:2.8.1-python3.11
 => [2/8] RUN apt-get update && apt-get install...
 => [3/8] COPY requirements.txt /requirements.txt
 => [4/8] COPY ingestion/requirements.txt...
 => [5/8] COPY dbt_project/requirements.txt...
 => [6/8] RUN pip install --no-cache-dir...
 => exporting to image
 => => naming to weather-data-product-airflow:latest
```

### Start Airflow with Custom Image

```bash
# Initialize Airflow database
docker compose up airflow-init

# Start all services with custom image
docker compose up -d

# Verify services are using custom image
docker compose ps
```

---

## 🔄 Rebuilding After Changes

### When to Rebuild

Rebuild the image when you:
- Add new Python dependencies
- Update existing package versions
- Modify the Dockerfile
- Want to update the base Airflow image

### Rebuild Commands

```bash
# Option 1: Rebuild and restart (recommended)
docker compose down
docker compose build --no-cache
docker compose up -d

# Option 2: Rebuild specific service
docker compose build airflow-webserver

# Option 3: Force rebuild everything
docker compose build --pull --no-cache
docker compose up -d --force-recreate
```

### After Updating requirements.txt

```bash
# Example: After adding a new package to dbt_project/requirements.txt

# 1. Edit the requirements file
echo "great-expectations>=0.18.0" >> dbt_project/requirements.txt

# 2. Rebuild the image
docker compose build

# 3. Restart services
docker compose down
docker compose up -d

# 4. Verify new package is installed
docker compose exec airflow-webserver pip list | grep great-expectations
```

---

## 🧪 Testing the Image

### Verify Dependencies are Installed

```bash
# Check Python packages
docker compose exec airflow-webserver pip list

# Check dbt is available
docker compose exec airflow-webserver dbt --version

# Check duckdb
docker compose exec airflow-webserver python -c "import duckdb; print(duckdb.__version__)"

# Run a test command
docker compose exec airflow-webserver bash -c \
  "cd /opt/airflow/dbt_project && dbt debug --profiles-dir /opt/airflow/dbt_project"
```

### Verify DAG Works Without Installing

```bash
# Test extract task (should NOT install dependencies)
docker compose exec airflow-webserver \
  airflow tasks test weather_data_product extract_weather_data 2026-01-30

# Test dbt task (should NOT install dbt)
docker compose exec airflow-webserver \
  airflow tasks test weather_data_product dbt_run_staging 2026-01-30
```

---

## 📊 Performance Comparison

### Before (Installing Every Run)

```
Task: extract_weather_data
├─ pip install requirements.txt: ~30-45 seconds
└─ python extract_weather.py: ~5 seconds
Total: ~35-50 seconds
```

### After (Custom Image)

```
Task: extract_weather_data
└─ python extract_weather.py: ~5 seconds
Total: ~5 seconds

Speed improvement: 7-10x faster! 🚀
```

---

## 🐳 Docker Image Management

### View Images

```bash
# List Docker images
docker images | grep airflow

# Expected output:
# weather-data-product-airflow  latest    abc123def456   2 hours ago   2.1GB
# apache/airflow                2.8.1     xyz789uvw123   1 week ago    1.8GB
```

### Clean Up Old Images

```bash
# Remove dangling images
docker image prune

# Remove old versions (after successful rebuild)
docker rmi weather-data-product-airflow:old-tag

# Remove unused images (careful!)
docker image prune -a
```

### Check Image Size

```bash
docker images weather-data-product-airflow:latest --format "{{.Size}}"

# Typical size: 2.0-2.5 GB
# Base Airflow image: ~1.8 GB
# Additional dependencies: ~200-700 MB
```

---

## 🔧 Advanced: Multi-Stage Builds (Optional)

For even smaller images, you can use multi-stage builds:

```dockerfile
# Stage 1: Build dependencies
FROM apache/airflow:2.8.1-python3.11 as builder
USER airflow
COPY requirements.txt /tmp/
RUN pip install --user --no-cache-dir -r /tmp/requirements.txt

# Stage 2: Runtime image
FROM apache/airflow:2.8.1-python3.11
COPY --from=builder /home/airflow/.local /home/airflow/.local
# ... rest of config
```

---

## 🚀 Production Best Practices

### 1. Version Your Images

```bash
# Tag with version numbers
docker compose build
docker tag weather-data-product-airflow:latest weather-data-product-airflow:1.0.0

# Update docker-compose.yml
image: weather-data-product-airflow:1.0.0
```

### 2. Use CI/CD for Builds

```yaml
# .github/workflows/build-airflow-image.yml
name: Build Airflow Image
on:
  push:
    paths:
      - 'Dockerfile'
      - '**/requirements.txt'
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Build image
        run: docker compose build
      - name: Push to registry
        run: docker push your-registry/weather-data-product-airflow:latest
```

### 3. Pin Dependency Versions

```txt
# requirements.txt - ✅ GOOD
dbt-core==1.7.3
dbt-duckdb==1.7.2
requests==2.31.0

# requirements.txt - ❌ AVOID in production
dbt-core>=1.7.0  # Can cause unexpected updates
requests          # No version control
```

### 4. Use Docker Registry

```bash
# Tag for registry
docker tag weather-data-product-airflow:latest \
  myregistry.com/weather-data-product-airflow:latest

# Push to registry
docker push myregistry.com/weather-data-product-airflow:latest

# Update docker-compose.yml
image: myregistry.com/weather-data-product-airflow:latest
```

---

## 🛠️ Troubleshooting

### Build Fails

```bash
# Check Dockerfile syntax
docker build -t test-build .

# Build with verbose output
docker compose build --progress=plain

# Clean build cache and retry
docker builder prune
docker compose build --no-cache
```

### Container Starts but Commands Fail

```bash
# Check if packages are actually installed
docker compose exec airflow-webserver pip list

# Check Python path
docker compose exec airflow-webserver which python
docker compose exec airflow-webserver which dbt

# Check user permissions
docker compose exec airflow-webserver whoami
docker compose exec airflow-webserver id
```

### Image Too Large

```bash
# Check layer sizes
docker history weather-data-product-airflow:latest

# Reduce size by:
# 1. Using --no-cache-dir with pip
# 2. Cleaning apt cache
# 3. Combining RUN commands
# 4. Using .dockerignore
```

---

## 📝 Quick Reference

```bash
# Build image
docker compose build

# Rebuild from scratch
docker compose build --no-cache

# Start with custom image
docker compose up -d

# Verify installation
docker compose exec airflow-webserver dbt --version

# Check logs
docker compose logs airflow-webserver

# Clean up
docker compose down
docker image prune
```

---

## ✅ Checklist

After setup, verify:
- [ ] Custom image builds successfully
- [ ] All services start with custom image
- [ ] `dbt --version` works in container
- [ ] DAG runs without installing dependencies
- [ ] Tasks complete faster than before
- [ ] No "command not found" errors

---

**Result**: Your Airflow deployment now follows production best practices with pre-installed dependencies! 🎉
