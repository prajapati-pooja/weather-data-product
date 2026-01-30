# Data Product Canvas: Weather Analytics

> Following the [Data Product Canvas](https://www.datamesh-architecture.com/data-product-canvas) framework

## 1. Domain

**Weather Analytics Domain**

- **Accountable**: Weather Analytics Team Lead
- **Product Owner**: Sarah Chen (sarah.chen@company.com)
- **Technical Owner**: Engineering Team
- **On-call Support**: weather-oncall@company.com

### Responsibilities
- Maintain data quality and freshness
- Handle consumer requests and questions
- Fix production issues
- Evolve the product based on consumer needs

---

## 2. Data Product Name

**`weather-insights-daily`**

**Naming Convention**: `{domain}-{purpose}-{granularity}`

**Aliases**:
- weather_analytics
- daily_weather_metrics

---

## 3. Consumer and Use Cases

### Primary Consumers

#### 1. Marketing Team
**Use Cases**:
- Seasonal campaign optimization based on weather patterns
- Ad spend allocation during extreme weather events
- Regional marketing strategy based on climate trends

**Value**: Increase campaign ROI by 15-20% through weather-informed targeting

#### 2. Operations & Logistics Team
**Use Cases**:
- Route optimization based on weather forecasts
- Warehouse staffing predictions
- Delivery delay predictions

**Value**: Reduce delivery delays by 30% through proactive planning

#### 3. Sales & Demand Planning Team
**Use Cases**:
- Demand forecasting for weather-sensitive products
- Inventory optimization
- Pricing strategy adjustments

**Value**: Improve inventory turnover by 25%

#### 4. Product Analytics Team
**Use Cases**:
- Correlation analysis between weather and user behavior
- Feature usage patterns during different weather conditions
- A/B test result interpretation with weather context

**Value**: Better feature development decisions

### Organizational Objectives

1. **Data-Driven Decision Making**: Enable teams to make weather-informed decisions
2. **Operational Efficiency**: Reduce costs through better planning
3. **Customer Experience**: Improve service quality through proactive measures
4. **Revenue Growth**: Optimize pricing and inventory based on weather patterns

---

## 4. Data Contract (Output Ports)

### Output Format
- **Technology**: Database tables/views
- **Location**: `{warehouse}.marts` schema
- **Access Method**: SQL queries, BI tools
- **Update Frequency**: Daily at 6 AM UTC

### Exposed Datasets

#### A. `weather_daily_summary`
**Description**: Daily weather metrics aggregated by location

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| date | DATE | ✓ | Calendar date |
| location_name | STRING | ✓ | City/region name |
| location_key | STRING | ✓ | Unique location identifier |
| avg_temperature_c | FLOAT | ✓ | Average daily temperature (Celsius) |
| min_temperature_c | FLOAT | ✓ | Minimum temperature |
| max_temperature_c | FLOAT | ✓ | Maximum temperature |
| precipitation_mm | FLOAT | ✓ | Total precipitation (millimeters) |
| avg_wind_speed_kmh | FLOAT | ✓ | Average wind speed (km/h) |
| weather_condition | STRING | ✓ | Clear, Cloudy, Rain, Snow, Other |
| is_extreme_weather | BOOLEAN | ✓ | Indicates extreme conditions |
| last_updated_at | TIMESTAMP | ✓ | When record was last updated |

**Primary Key**: (date, location_name)

#### B. `weather_weekly_trends`
**Description**: Weekly aggregated weather patterns

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| location_name | STRING | ✓ | City/region name |
| week_start | DATE | ✓ | Monday of the week |
| days_in_week | INTEGER | ✓ | Number of days with data |
| weekly_avg_temperature_c | FLOAT | ✓ | Average temperature for week |
| weekly_total_precipitation_mm | FLOAT | ✓ | Total weekly precipitation |
| extreme_weather_days | INTEGER | ✓ | Count of extreme weather days |

**Primary Key**: (location_name, week_start)

#### C. `temperature_extremes`
**Description**: Historical temperature extreme events

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| date | DATE | ✓ | Event date |
| location_name | STRING | ✓ | Location of event |
| extreme_type | STRING | ✓ | HEAT, COLD, HEAVY_RAIN |
| temperature_c | FLOAT |  | Temperature if temp extreme |
| precipitation_mm | FLOAT |  | Precipitation if rain extreme |
| deviation_from_avg | FLOAT |  | How far from normal |

### Data Quality Guarantees

- **Completeness**: ≥99% of expected daily records
- **Accuracy**: Source data validated from Open-Meteo API
- **Freshness**: Updated daily by 8 AM UTC
- **Consistency**: No duplicate date-location combinations

### Service Level Agreement (SLA)

- **Availability**: 99.5% uptime
- **Freshness**: Data available by 8 AM UTC daily
- **Support Response**: 2 business hours during work hours
- **Incident Response**: 1 hour for critical issues
- **Retention**: 2 years of historical data

### Terms of Use

- **Access**: Internal use only
- **Privacy**: No PII data
- **Cost**: Free for internal teams
- **Restrictions**: Not for external redistribution
- **Attribution**: Must cite Weather Analytics Team

---

## 5. Sources (Input Ports)

### External API: Open-Meteo

**Provider**: Open-Meteo (https://open-meteo.com/)

**API Details**:
- **Endpoint**: `https://api.open-meteo.com/v1/forecast`
- **Authentication**: None required (open source)
- **Rate Limits**: Reasonable use policy
- **Data License**: CC BY 4.0

**Data Extracted**:
- Current temperature
- Daily min/max temperature
- Precipitation
- Weather codes (condition mapping)
- Wind speed
- Timestamp

**Monitored Locations**:
- London, UK (51.5074°N, 0.1278°W)
- New York, USA (40.7128°N, 74.0060°W)
- Tokyo, Japan (35.6762°N, 139.6503°E)
- Sydney, Australia (33.8688°S, 151.2093°E)
- São Paulo, Brazil (23.5505°S, 46.6333°W)

**Ingestion Method**:
- Python script using `requests` library
- Scheduled daily via Airflow
- Stored in raw layer with full payload

**Fallback Strategy**:
- Retry 3 times with exponential backoff
- Alert on-call if all retries fail
- Continue with partial data if some locations fail

---

## 6. Data Product Architecture

### Technology Stack

- **Ingestion**: Python 3.9+, requests, pandas
- **Storage**: PostgreSQL / Snowflake / BigQuery
- **Transformation**: dbt 1.7+
- **Orchestration**: Apache Airflow 2.8+
- **Testing**: dbt tests, Great Expectations
- **Documentation**: dbt docs
- **Monitoring**: Airflow alerts, dbt test results

### Architecture Layers

```
┌─────────────────────────────────────────────────────────┐
│                    EXTERNAL SOURCE                       │
│              Open-Meteo API (open-meteo.com)            │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP REST API (JSON)
                       │ Python ingestion script
                       ▼
┌─────────────────────────────────────────────────────────┐
│                    RAW LAYER                             │
│  Table: raw.raw_weather_api_response                    │
│  - Full JSON payload stored                              │
│  - Immutable append-only                                 │
│  - Partitioned by date                                   │
└──────────────────────┬──────────────────────────────────┘
                       │ dbt view transformation
                       │ Extract, clean, type cast
                       ▼
┌─────────────────────────────────────────────────────────┐
│                  STAGING LAYER                           │
│  Model: stg_weather                                      │
│  - Cleaned and typed data                                │
│  - Basic validation                                      │
│  - Deduplication                                         │
└──────────────────────┬──────────────────────────────────┘
                       │ dbt transformation
                       │ Enrichment & normalization
                       ▼
┌─────────────────────────────────────────────────────────┐
│               INTERMEDIATE LAYER                         │
│  Models:                                                 │
│  - int_weather_cleaned                                   │
│  - int_weather_with_conditions                          │
└──────────────────────┬──────────────────────────────────┘
                       │ dbt transformation
                       │ Dimensional modeling
                       ▼
┌─────────────────────────────────────────────────────────┐
│                   CORE LAYER                             │
│  Dimensions:                                             │
│  - dim_location (SCD Type 2)                            │
│  - dim_date                                              │
│  Facts:                                                  │
│  - fct_weather_daily                                     │
│  - Incremental, partitioned by date                      │
└──────────────────────┬──────────────────────────────────┘
                       │ dbt transformation
                       │ Business logic & aggregations
                       ▼
┌─────────────────────────────────────────────────────────┐
│              MARTS LAYER (OUTPUT PORTS)                  │
│  Data Products:                                          │
│  ✓ weather_daily_summary                                │
│  ✓ weather_weekly_trends                                │
│  ✓ temperature_extremes                                 │
│  - Optimized for consumer queries                        │
│  - Documented with data contracts                        │
└─────────────────────────────────────────────────────────┘
```

### Key Design Decisions

1. **Idempotency**: All transformations can be safely re-run
2. **Incremental Processing**: Core facts use incremental materialization
3. **Partitioning**: Data partitioned by date for performance
4. **Testing**: Each layer has data quality tests
5. **Documentation**: Every model documented with descriptions
6. **Versioning**: Data contract versioned (currently v1.0.0)

### Data Transformations

#### Cleaning Steps
- Remove duplicates by (location, timestamp)
- Handle null values with defaults
- Validate temperature ranges (-50°C to 60°C)
- Validate precipitation (≥0mm)
- Parse and map weather codes to conditions

#### Enrichment Steps
- Calculate is_extreme_weather flag
- Derive weather_condition from codes
- Add location_key surrogate key
- Calculate weekly aggregations
- Identify temperature anomalies

#### Business Logic
- **Extreme Weather Definition**:
  - Temperature < 0°C or > 35°C
  - Precipitation > 50mm/day
  - Wind speed > 60 km/h

- **Weather Condition Mapping**:
  - Codes 0-1: Clear
  - Codes 2-3: Cloudy
  - Codes 50-69: Rain
  - Codes 70-79: Snow
  - Other: Other

---

## 7. Ubiquitous Language

### Domain Terminology

| Term | Definition | Example |
|------|------------|---------|
| **Weather Condition** | Categorical state of weather at observation time | Clear, Cloudy, Rain, Snow |
| **Extreme Weather** | Weather event exceeding normal thresholds | Temperature > 35°C |
| **Location** | Geographic point with lat/long coordinates | London (51.5074°N, 0.1278°W) |
| **Freshness** | Time between data capture and availability | "6 hours old" |
| **Weather Code** | Numeric identifier from WMO standard | Code 61 = Light rain |
| **Precipitation** | Amount of rain/snow measured in millimeters | 15.5mm |
| **Temperature** | Air temperature in Celsius | 22.5°C |
| **Daily Aggregation** | Summary statistics for 24-hour period | Daily average = 20°C |
| **Output Port** | Consumer-facing dataset interface | `marts.weather_daily_summary` |
| **Input Port** | Data ingestion endpoint | Open-Meteo API endpoint |
| **Data Contract** | Formal agreement between producer and consumers | data-contract.yml |
| **SLA** | Service level agreement for data quality | 99.5% availability |

### Technical Terminology

| Term | Definition |
|------|------------|
| **dbt** | Data build tool for transformations |
| **Materialization** | How dbt persists models (table/view/incremental) |
| **Incremental** | Only process new/changed records |
| **Surrogate Key** | Generated unique identifier |
| **SCD Type 2** | Slowly changing dimension with history |
| **Partition** | Logical data subdivision for performance |
| **CTE** | Common table expression in SQL |
| **Idempotent** | Safe to run multiple times with same result |

---

## 8. Classification

**Classification: SOURCE-ALIGNED**

### Rationale

This data product is classified as **source-aligned** because:

1. **Direct Operational Data**: It closely represents data from the operational source system (Open-Meteo API)

2. **Domain-Owned**: The Weather Analytics domain owns both the operational data fetching and analytical processing

3. **Minimal Cross-Domain Aggregation**: Does not combine data from multiple other domains

4. **Domain Events**: Represents immutable weather observations as they occur

### Not Aggregate or Consumer-Aligned Because:

- **Not Aggregate**: Does not combine data products from multiple domains (e.g., not combining weather + sales + logistics)
- **Not Consumer-Aligned**: Not optimized for a specific business department's unique needs; provides general-purpose weather analytics

### Evolution Path

This product may evolve toward:
- **Aggregate**: If combined with sales or logistics domains for comprehensive analysis
- **Consumer-Aligned**: If specific versions are created for Marketing or Operations with their optimized schemas

---

## Implementation Timeline

- [x] Canvas completed
- [ ] Ingestion script implemented
- [ ] dbt models created
- [ ] Data quality tests written
- [ ] Documentation generated
- [ ] Production deployment
- [ ] Consumer onboarding

---

## Success Metrics

### Product Adoption
- Number of active consumers: Target 4 teams
- Query volume: Target 500+ queries/month
- Consumer satisfaction: Target ≥4.5/5

### Operational Excellence
- SLA compliance: Target ≥99.5%
- Data freshness: Target 100% on-time
- Test pass rate: Target 100%
- Incident count: Target <2/month

### Business Value
- Decisions influenced: Track use case impact
- Cost savings: Measure logistics optimization
- Revenue impact: Track marketing campaign lift

---

**Last Updated**: 2026-01-30
**Version**: 1.0.0
**Status**: Design Complete ✓
