# Setup Guide - Weather Data Product

## Prerequisites

- Python 3.9 or higher
- PostgreSQL 13+ (or Snowflake/BigQuery)
- dbt 1.7+
- Git

## Step 1: Clone Repository

```bash
git clone https://github.com/company/weather-data-product.git
cd weather-data-product
```

## Step 2: Database Setup

### PostgreSQL

```bash
# Create database
createdb weather_analytics

# Connect and create schemas
psql weather_analytics << EOF
CREATE SCHEMA raw;
CREATE SCHEMA staging;
CREATE SCHEMA intermediate;
CREATE SCHEMA core;
CREATE SCHEMA marts;
CREATE SCHEMA seeds;
EOF
```

### Snowflake

```sql
CREATE DATABASE weather_analytics;

CREATE SCHEMA weather_analytics.raw;
CREATE SCHEMA weather_analytics.staging;
CREATE SCHEMA weather_analytics.intermediate;
CREATE SCHEMA weather_analytics.core;
CREATE SCHEMA weather_analytics.marts;
```

## Step 3: Configure Ingestion

```bash
cd ingestion

# Install Python dependencies
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure database connection
cp config.yml.example config.yml
# Edit config.yml with your database credentials
```

Example `config.yml`:
```yaml
database:
  type: postgresql
  host: localhost
  port: 5432
  database: weather_analytics
  schema: raw
  username: your_username
  password: your_password

api:
  base_url: "https://api.open-meteo.com/v1/forecast"
  timeout: 30
  retry_attempts: 3
```

## Step 4: Run Initial Ingestion

```bash
# Test the ingestion
python extract_weather.py
```

You should see logs indicating successful data extraction for 5 locations.

## Step 5: Configure dbt

```bash
cd ../dbt_project

# Install dbt (if not already installed)
pip install -r requirements.txt  # For DuckDB (includes dbt-core and dbt-duckdb)
# Or: pip install dbt-postgres, dbt-snowflake, dbt-bigquery for other databases

# Configure dbt profile
mkdir -p ~/.dbt
cp profiles.yml.example ~/.dbt/profiles.yml
# Edit ~/.dbt/profiles.yml with your credentials

# Test connection
dbt debug

# Install dbt packages
dbt deps
```

Example `~/.dbt/profiles.yml`:
```yaml
weather_analytics:
  target: dev
  outputs:
    dev:
      type: postgres
      host: localhost
      port: 5432
      user: your_username
      password: your_password
      dbname: weather_analytics
      schema: dbt_dev
      threads: 4
```

## Step 6: Run dbt Models

```bash
# Run all models
dbt run

# Run tests
dbt test

# Generate documentation
dbt docs generate
dbt docs serve  # Opens browser at localhost:8080
```

Expected output:
```
Completed successfully

Done. PASS=13 WARN=0 ERROR=0 SKIP=0 TOTAL=13
```

## Step 7: Verify Data Products

```sql
-- Check daily summary
SELECT 
    COUNT(*) as row_count,
    COUNT(DISTINCT location_name) as location_count,
    MIN(date) as earliest_date,
    MAX(date) as latest_date
FROM marts.weather_daily_summary;

-- Should see: 5 locations, current date data
```

## Step 8: Schedule with Airflow (Optional)

```bash
cd ../orchestration

# Copy DAG to Airflow
cp airflow_dag.py $AIRFLOW_HOME/dags/

# Set Airflow variables
airflow variables set project_path /path/to/weather-data-product

# Create connection
airflow connections add weather_analytics_db \
  --conn-type postgres \
  --conn-host localhost \
  --conn-schema weather_analytics \
  --conn-login your_username \
  --conn-password your_password \
  --conn-port 5432

# Test DAG
airflow dags test weather_data_product 2026-01-30
```

## Step 9: Monitoring

### Data Freshness
```sql
SELECT 
    location_name,
    MAX(last_updated_at) as last_update
FROM marts.weather_daily_summary
GROUP BY location_name;
```

### Test Results
```bash
dbt test --store-failures
# Check test_results schema for failures
```

### Source Freshness
```bash
dbt source freshness
```

## Troubleshooting

### Issue: "Database connection failed"
- Verify credentials in config.yml and profiles.yml
- Check database is running: `pg_isready` (PostgreSQL)
- Test connection: `psql weather_analytics`

### Issue: "API request failed"
- Check internet connection
- Verify Open-Meteo API is accessible
- Check retry settings in config.yml

### Issue: "dbt models failed"
- Run `dbt debug` to check configuration
- Verify raw data exists: `SELECT COUNT(*) FROM raw.raw_weather_api_response`
- Check logs: `tail -f logs/dbt.log`

### Issue: "Tests failing"
- Review test output: `dbt test --store-failures`
- Check data quality in raw layer
- Verify expected value ranges

## Production Deployment

1. **Use environment variables for secrets**
   ```bash
   export DB_PASSWORD="your_password"
   ```

2. **Schedule with Airflow/Cron**
   ```bash
   # Crontab example
   0 6 * * * cd /path/to/ingestion && python extract_weather.py
   0 7 * * * cd /path/to/dbt_project && dbt run && dbt test
   ```

3. **Set up monitoring**
   - Configure Airflow alerts
   - Set up dbt Cloud (if using)
   - Monitor query performance

4. **Backup strategy**
   - Regular database backups
   - Version control for code
   - Document changes

## Next Steps

- Review the [Usage Guide](USAGE_GUIDE.md) for querying data
- Read the [Data Product Canvas](../data-product-canvas.md)
- Review the [Data Contract](../data-contract.yml)
- Join #weather-analytics on Slack

## Support

- **Issues**: Create ticket in Jira
- **Questions**: #weather-analytics on Slack
- **Emergency**: weather-oncall@company.com
