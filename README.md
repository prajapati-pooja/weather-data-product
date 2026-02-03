# Weather Analytics Data Product

A production-ready data product built following [Data Mesh Architecture](https://www.datamesh-architecture.com/) principles.

## Overview

This data product ingests weather data from the Open-Meteo API, transforms it using dbt, and produces analytical datasets for downstream consumers.

## Data Mesh Principles Applied

### 1. Domain Ownership
- **Domain**: Weather Analytics
- **Owner**: Weather Analytics Team
- **Accountability**: Full lifecycle ownership from ingestion to output

### 2. Data as a Product
- Well-defined data contracts
- Quality guarantees (SLAs)
- Documentation and discoverability
- Versioned output schemas

### 3. Self-serve Data Platform
- Automated ingestion pipelines
- dbt transformations
- Monitoring and data quality tests

### 4. Federated Governance
- Standardized data contracts (YAML)
- Quality checks and tests
- Documentation standards

## Project Structure

```
weather-data-product/
├── README.md                          # This file
├── data-product-canvas.md             # Product design documentation
├── data-contract.yml                  # Output data contract
├── docs/                              # Additional documentation
├── ingestion/                         # Data ingestion layer
│   ├── requirements.txt
│   ├── config.yml
│   └── extract_weather.py
├── dbt_project/                       # dbt transformation layer
│   ├── dbt_project.yml
│   ├── profiles.yml.example
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   ├── core/
│   │   └── marts/
│   ├── macros/
│   ├── tests/
│   └── seeds/
├── orchestration/                     # Airflow DAG definitions
│   ├── airflow_dag.py                 # Main pipeline DAG
│   └── weather_backfill_dag.py        # Backfill DAG
├── docker-compose.yml                 # Airflow infrastructure
└── .env                               # Environment configuration
```

## Quick Start

### Prerequisites

- Python 3.9+
- **DuckDB** (embedded, no server needed!) or PostgreSQL/Snowflake
- dbt 1.7+ with dbt-duckdb adapter

### Option A: Quick Install (All Dependencies)

```bash
# Install everything at once
pip install -r requirements.txt
```

### Option B: Step-by-Step Install

#### 1. Set Up Ingestion

```bash
cd ingestion
pip install -r requirements.txt

# Database is already configured for DuckDB!
# config.yml is ready - no editing needed

# Run ingestion (creates database automatically)
python extract_weather.py
```

#### 2. Run dbt Transformations

```bash
cd dbt_project

# Install dbt and dbt-duckdb adapter
pip install -r requirements.txt

# Install dbt package dependencies
dbt deps

# Run models (uses DuckDB file created above)
dbt run

# Run tests
dbt test

# Generate documentation
dbt docs generate
dbt docs serve
```

#### 3. Access Output Data

```bash
# Query with DuckDB CLI
duckdb data/weather_analytics.duckdb

# Then run SQL:
SELECT * FROM weather_daily_summary LIMIT 10;
SELECT * FROM weather_weekly_trends;
SELECT * FROM temperature_extremes WHERE severity_score >= 8;
```

The data product exposes these output ports (tables):

- `weather_daily_summary` - Daily weather aggregations
- `weather_weekly_trends` - Weekly patterns
- `temperature_extremes` - Extreme weather events

## 🚀 Production Orchestration with Airflow

Automate your pipeline with Apache Airflow:

```bash
# 1. Build custom Docker image (first time only)
docker compose build

# 2. Start Airflow (Docker Compose)
docker compose up -d

# 3. Access Airflow UI
open http://localhost:8080
# Username: airflow
# Password: airflow

# 4. Enable the DAG "weather_data_product"
# Automatically runs daily at 6 AM UTC
```

**Features**:
- ✅ Automated daily pipeline execution
- ✅ Retry logic and error handling
- ✅ Task monitoring and logging
- ✅ Email/Slack alerts (configurable)
- ✅ Backfill support for historical data

**📖 Full Guide**: See [AIRFLOW_SETUP.md](./AIRFLOW_SETUP.md) for complete setup instructions.

## Data Contract

See `data-contract.yml` for the complete data contract specification including:
- Schema definitions
- Quality guarantees
- SLAs
- Usage terms

## Monitoring

- Freshness: Daily by 8 AM UTC
- Quality: 99.5% availability SLA
- Tests: 15+ dbt data quality tests

## 📚 Documentation

- **[🚀 START HERE: Deployment Steps](./AIRFLOW_DEPLOYMENT_STEPS.md)** - Complete step-by-step guide
- **[Airflow Quick Start](./AIRFLOW_QUICKSTART.md)** - ⚡ 5-minute setup guide
- **[Docker Build Guide](./DOCKER_BUILD_GUIDE.md)** - 🐳 Custom image with pre-installed dependencies
- **[Airflow Setup Guide](./AIRFLOW_SETUP.md)** - Production orchestration with Apache Airflow
- **[Airflow Troubleshooting](./AIRFLOW_TROUBLESHOOTING.md)** - 🔧 Common issues and solutions
- **[Data Product Canvas](./data-product-canvas.md)** - Complete design using 8-block canvas  
- **[Data Contract](./data-contract.yml)** - Formal output specification
- **[DuckDB Setup Guide](./DUCKDB_SETUP.md)** - Detailed DuckDB setup
- **[Project Summary](./PROJECT_SUMMARY.md)** - Complete architecture overview
- **[Setup Guide](./docs/SETUP.md)** - Detailed setup instructions
- **[Usage Guide](./docs/USAGE_GUIDE.md)** - How to use and extend

## Support

- **Team**: Weather Analytics Team
- **Slack**: #weather-analytics
- **On-call**: weather-oncall@company.com

## License

Internal use only - See data contract for usage terms
