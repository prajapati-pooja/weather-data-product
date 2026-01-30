# Data Flow Diagram

## 🌊 Complete Data Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                          EXTERNAL SOURCE                             │
│                                                                      │
│  🌐 Open-Meteo API (https://open-meteo.com)                        │
│     • Free, open source, no API key                                 │
│     • 5 locations: London, New York, Tokyo, Sydney, São Paulo      │
│     • Current weather + daily forecast                              │
│     • Updates: Real-time                                            │
│                                                                      │
└──────────────────────────────┬──────────────────────────────────────┘
                                │
                                │ HTTP REST API
                                │ JSON Response
                                │
                    ┌───────────▼────────────┐
                    │   INGESTION LAYER      │
                    │                        │
                    │  📦 Python Script      │
                    │  extract_weather.py    │
                    │                        │
                    │  • Retry logic (3x)    │
                    │  • Error handling      │
                    │  • Parallel extraction │
                    │  • Metadata enrichment │
                    │                        │
                    │  Run: Daily 6 AM UTC   │
                    └───────────┬────────────┘
                                │
                                │ SQL INSERT
                                │ via SQLAlchemy
                                │
┌───────────────────────────────▼────────────────────────────────────┐
│                        RAW LAYER (Immutable)                        │
│                                                                     │
│  📊 Schema: raw                                                     │
│  Table: raw_weather_api_response                                   │
│                                                                     │
│  Columns:                                                           │
│  • id (PK)                                                          │
│  • location_name, latitude, longitude                               │
│  • extracted_at (timestamp)                                         │
│  • current_temp, humidity, precipitation                            │
│  • weather_code, wind_speed                                         │
│  • daily_temp_max, daily_temp_min                                  │
│  • api_response_json (JSONB) ← Full payload                        │
│  • created_at                                                       │
│                                                                     │
│  Properties:                                                        │
│  ✓ Append-only (immutable audit trail)                             │
│  ✓ Stores complete API response                                    │
│  ✓ Enables replay if transformations change                        │
│  ✓ Partitioned by date                                             │
│                                                                     │
└─────────────────────────────┬───────────────────────────────────────┘
                               │
                               │ dbt source
                               │
┌──────────────────────────────▼────────────────────────────────────┐
│                      dbt TRANSFORMATION PIPELINE                   │
│                                                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  LAYER 1: STAGING                                        │   │
│  │  📋 Schema: staging                                       │   │
│  │                                                           │   │
│  │  Model: stg_weather (VIEW)                              │   │
│  │  • Clean and type cast                                   │   │
│  │  • Deduplicate (latest per location/day)                │   │
│  │  • Validate ranges                                       │   │
│  │  • Extract from JSONB                                    │   │
│  │                                                           │   │
│  │  Tests: 8                                                │   │
│  └─────────────────────┬────────────────────────────────────┘   │
│                        │                                          │
│  ┌─────────────────────▼───────────────────────────────────┐   │
│  │  LAYER 2: INTERMEDIATE                                   │   │
│  │  🔄 Schema: intermediate                                 │   │
│  │                                                           │   │
│  │  Model: int_weather_with_conditions (VIEW)              │   │
│  │  • Map weather codes → readable conditions              │   │
│  │  • Add weather intensity (Light/Moderate/Heavy)         │   │
│  │  • Calculate derived fields                              │   │
│  │  • Business logic application                            │   │
│  │                                                           │   │
│  └─────────────────────┬────────────────────────────────────┘   │
│                        │                                          │
│  ┌─────────────────────▼───────────────────────────────────┐   │
│  │  LAYER 3: CORE (Dimensional Model)                       │   │
│  │  💎 Schema: core                                          │   │
│  │                                                           │   │
│  │  ┌────────────────────────────────────────────┐         │   │
│  │  │ dim_location (TABLE, SCD Type 2)           │         │   │
│  │  │ • location_key (PK, surrogate)             │         │   │
│  │  │ • location_name, lat, lon                  │         │   │
│  │  │ • region, climate_zone, hemisphere         │         │   │
│  │  │ • valid_from, valid_to, is_current         │         │   │
│  │  └────────────────────────────────────────────┘         │   │
│  │                                                           │   │
│  │  ┌────────────────────────────────────────────┐         │   │
│  │  │ fct_weather_daily (INCREMENTAL)            │         │   │
│  │  │ • weather_daily_key (PK, surrogate)        │         │   │
│  │  │ • location_key (FK)                         │         │   │
│  │  │ • recorded_date, recorded_at                │         │   │
│  │  │ • Temperature metrics (avg, min, max)       │         │   │
│  │  │ • precipitation_mm, wind_speed_kmh          │         │   │
│  │  │ • weather_condition, weather_intensity      │         │   │
│  │  │ • Extreme weather flags                     │         │   │
│  │  │                                              │         │   │
│  │  │ ⚡ Only processes new dates (incremental)   │         │   │
│  │  └────────────────────────────────────────────┘         │   │
│  │                                                           │   │
│  │  Tests: 5 (referential integrity, uniqueness)            │   │
│  └─────────────────────┬────────────────────────────────────┘   │
│                        │                                          │
│  ┌─────────────────────▼───────────────────────────────────┐   │
│  │  LAYER 4: MARTS (Data Products) 🎁                       │   │
│  │  ✨ Schema: marts                                         │   │
│  │                                                           │   │
│  │  ┌──────────────────────────────────────────┐           │   │
│  │  │ 1. weather_daily_summary (TABLE)         │           │   │
│  │  │    Primary output port                    │           │   │
│  │  │    • Daily metrics by location            │           │   │
│  │  │    • Consumer-ready format                │           │   │
│  │  │    • 13 columns with metadata             │           │   │
│  │  │    • Data contract v1.0.0                 │           │   │
│  │  └──────────────────────────────────────────┘           │   │
│  │                                                           │   │
│  │  ┌──────────────────────────────────────────┐           │   │
│  │  │ 2. weather_weekly_trends (TABLE)         │           │   │
│  │  │    Weekly aggregations                    │           │   │
│  │  │    • ISO week aggregations                │           │   │
│  │  │    • Trend analysis metrics               │           │   │
│  │  │    • Pattern identification               │           │   │
│  │  └──────────────────────────────────────────┘           │   │
│  │                                                           │   │
│  │  ┌──────────────────────────────────────────┐           │   │
│  │  │ 3. temperature_extremes (TABLE)          │           │   │
│  │  │    Extreme weather events                 │           │   │
│  │  │    • Severity scoring (0-10)              │           │   │
│  │  │    • Deviation from average               │           │   │
│  │  │    • Event classification                 │           │   │
│  │  └──────────────────────────────────────────┘           │   │
│  │                                                           │   │
│  │  Tests: 10+ (contract validation, quality checks)        │   │
│  │  Total Pipeline Tests: 26+                               │   │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  Run Schedule: Daily at 6:30 AM UTC                             │
│  Runtime: ~5 minutes                                            │
│                                                                  │
└──────────────────────────────┬───────────────────────────────────┘
                                │
                                │ SQL Queries
                                │
┌───────────────────────────────▼────────────────────────────────────┐
│                         DATA CONSUMERS                              │
│                                                                     │
│  🎯 Marketing Team          🚚 Operations Team                     │
│  • Campaign optimization    • Logistics planning                   │
│  • Seasonal targeting       • Route optimization                   │
│  • Weather-based ads        • Delivery predictions                 │
│                                                                     │
│  💰 Sales Team              📊 Analytics Team                      │
│  • Demand forecasting       • Correlation analysis                 │
│  • Inventory planning       • Feature development                  │
│  • Pricing strategy         • A/B test context                     │
│                                                                     │
│  Access Methods:                                                   │
│  ✓ Direct SQL queries (PostgreSQL/Snowflake)                      │
│  ✓ BI Tools (Looker, Tableau, Power BI)                           │
│  ✓ Python/R (pandas, tidyverse)                                   │
│  ✓ APIs (if built on top)                                         │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## 🔄 Orchestration (Airflow DAG)

```
┌────────────────────────────────────────────────────────────────┐
│                     DAILY PIPELINE (6 AM UTC)                   │
│                                                                 │
│  health_check                                                   │
│       ↓                                                         │
│  dbt_source_freshness (Check raw data age)                     │
│       ↓                                                         │
│  [extract_load]                                                │
│       ├─→ extract_weather_data (Python)                        │
│       ↓                                                         │
│  [transform]                                                   │
│       ├─→ dbt_deps (Install packages)                          │
│       ├─→ dbt_run_staging                                      │
│       ├─→ dbt_run_intermediate                                 │
│       ├─→ dbt_run_core                                         │
│       ├─→ dbt_run_marts                                        │
│       ↓                                                         │
│  [test]                                                        │
│       ├─→ dbt_test_staging    ┐                               │
│       ├─→ dbt_test_core       ├─→ (Parallel)                 │
│       ├─→ dbt_test_marts      ┘                               │
│       ↓                                                         │
│  generate_docs (dbt docs generate)                             │
│       ↓                                                         │
│  success_notification (Slack/Email)                            │
│                                                                 │
│  Total Duration: ~10 minutes                                   │
│  SLA: Data available by 8 AM UTC                               │
│                                                                 │
└────────────────────────────────────────────────────────────────┘
```

## 📊 Data Lineage

```
Open-Meteo API
    ↓
raw.raw_weather_api_response
    ↓
staging.stg_weather
    ↓
intermediate.int_weather_with_conditions
    ↓
    ├─→ core.dim_location ─────────┐
    │                               │
    └─→ core.fct_weather_daily ────┼─→ marts.weather_daily_summary
                                    │
                                    ├─→ marts.weather_weekly_trends
                                    │
                                    └─→ marts.temperature_extremes
```

## 🎯 Data Volumes (Estimated)

```
Daily:
├─ API Calls: 5 (one per location)
├─ Raw Records: ~5 new rows
├─ Staging Records: ~5 rows (after dedup)
├─ Fact Records: ~5 new rows (incremental)
└─ Mart Records: ~5-15 rows updated

Yearly:
├─ Raw Layer: ~1,825 rows (5 locations × 365 days)
├─ Core Layer: ~1,825 fact rows
└─ Marts: ~1,825 daily + ~260 weekly + ~50-100 extremes

Growth Rate: Linear with days and locations
```

## 🔒 Data Governance

```
┌─────────────────────────────────────────────────────────┐
│              FEDERATED GOVERNANCE                        │
│                                                          │
│  ┌────────────────────────────────────────────┐        │
│  │ Data Contract (data-contract.yml)          │        │
│  │ • Schema definitions                        │        │
│  │ • Quality requirements                      │        │
│  │ • SLA guarantees                            │        │
│  │ • Usage terms                               │        │
│  └────────────────────────────────────────────┘        │
│                                                          │
│  ┌────────────────────────────────────────────┐        │
│  │ Quality Tests (dbt tests)                  │        │
│  │ • 26+ automated tests                       │        │
│  │ • Run on every transformation               │        │
│  │ • Block deployment on failure               │        │
│  └────────────────────────────────────────────┘        │
│                                                          │
│  ┌────────────────────────────────────────────┐        │
│  │ Documentation (dbt docs)                   │        │
│  │ • Auto-generated from code                  │        │
│  │ • Lineage visualization                     │        │
│  │ • Column-level descriptions                 │        │
│  └────────────────────────────────────────────┘        │
│                                                          │
│  ┌────────────────────────────────────────────┐        │
│  │ Monitoring (Airflow)                       │        │
│  │ • Pipeline success/failure                  │        │
│  │ • Duration tracking                         │        │
│  │ • Alerting on issues                        │        │
│  └────────────────────────────────────────────┘        │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

## 🎨 Tech Stack Summary

```
┌─────────────────────────────────────────────────────────┐
│                    TECHNOLOGY STACK                      │
│                                                          │
│  Ingestion:      Python 3.9+                            │
│                  requests, pandas, SQLAlchemy            │
│                                                          │
│  Storage:        PostgreSQL 13+ (or Snowflake/BigQuery) │
│                  Schemas: raw, staging, core, marts      │
│                                                          │
│  Transformation: dbt 1.7+                               │
│                  dbt-utils, dbt-expectations             │
│                                                          │
│  Orchestration:  Apache Airflow 2.8+                    │
│                  Daily schedule, retries, monitoring     │
│                                                          │
│  Testing:        dbt tests (built-in + custom)          │
│                  26+ quality checks                      │
│                                                          │
│  Documentation:  Markdown (8 docs)                      │
│                  dbt docs (auto-generated)               │
│                                                          │
│  Version Control: Git                                    │
│                  .gitignore for credentials              │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

## 💡 Key Design Patterns

1. **Layered Architecture**: Raw → Staging → Intermediate → Core → Marts
2. **Incremental Processing**: Only process new data in fact tables
3. **Idempotency**: Safe to re-run transformations
4. **Data Contracts**: Formal agreements between producer/consumer
5. **SCD Type 2**: Track historical changes in dimensions
6. **Testing as Code**: Quality checks version controlled
7. **Documentation as Code**: Generated from source
8. **Separation of Concerns**: Extract, load, transform in separate stages

---

**This diagram shows the complete end-to-end data flow following Data Mesh Architecture principles**
