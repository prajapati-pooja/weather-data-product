# Architecture Documentation

## Data Mesh Principles Implementation

### 1. Domain Ownership ✓

**Implementation**:
- Weather Analytics team owns the entire lifecycle
- Clear accountability defined in data-product-canvas.md
- Team manages ingestion, transformation, and output ports
- On-call rotation for 24/7 support

**Benefits**:
- Domain experts maintain the data
- Faster iteration and improvements
- Better understanding of consumer needs

### 2. Data as a Product ✓

**Implementation**:
- Formal data contract (data-contract.yml)
- SLA guarantees (99.5% availability, daily freshness)
- Versioned schemas (v1.0.0)
- Consumer-focused documentation
- Multiple output ports for different use cases

**Benefits**:
- Clear expectations for consumers
- Quality guarantees enforced
- Discoverable and documented

### 3. Self-serve Data Platform ✓

**Implementation**:
- Automated ingestion pipeline (Python + Open-Meteo API)
- dbt for transformations (SQL-based, maintainable)
- Built-in data quality tests (15+ tests)
- Generated documentation (dbt docs)
- Standard tools and patterns

**Benefits**:
- Team can independently maintain pipeline
- Low operational overhead
- Reusable patterns for other data products

### 4. Federated Governance ✓

**Implementation**:
- Standardized data contract format (YAML)
- Common naming conventions
- Consistent metadata (owner, SLA, terms)
- Quality checks as code (dbt tests)
- Documentation standards

**Benefits**:
- Interoperability with other data products
- Consistent experience for consumers
- Automated policy enforcement

---

## Layered Architecture

```
┌─────────────────────────────────────┐
│     EXTERNAL SOURCE                 │
│   Open-Meteo API                    │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│     RAW LAYER (Immutable)           │
│   raw_weather_api_response          │
│   - Full JSON payloads              │
│   - Append-only                     │
│   - No transformations              │
└──────────────┬──────────────────────┘
               │ dbt view
               ▼
┌─────────────────────────────────────┐
│     STAGING LAYER (Cleaned)         │
│   stg_weather                       │
│   - Type casting                    │
│   - Deduplication                   │
│   - Basic validation                │
└──────────────┬──────────────────────┘
               │ dbt view
               ▼
┌─────────────────────────────────────┐
│   INTERMEDIATE LAYER (Enriched)     │
│   int_weather_with_conditions       │
│   - Weather code mapping            │
│   - Calculated fields               │
│   - Business logic                  │
└──────────────┬──────────────────────┘
               │ dbt table/incremental
               ▼
┌─────────────────────────────────────┐
│     CORE LAYER (Dimensional)        │
│   Dimensions:                       │
│   - dim_location (SCD Type 2)       │
│   Facts:                            │
│   - fct_weather_daily (incremental) │
└──────────────┬──────────────────────┘
               │ dbt table
               ▼
┌─────────────────────────────────────┐
│   MARTS LAYER (Data Products)       │
│   Output Ports:                     │
│   ✓ weather_daily_summary           │
│   ✓ weather_weekly_trends           │
│   ✓ temperature_extremes            │
└─────────────────────────────────────┘
```

### Layer Responsibilities

**Raw Layer**:
- Store exact API responses
- Immutable audit trail
- Enable replay if needed

**Staging Layer**:
- Clean and type data
- Remove duplicates
- Basic quality checks
- Source of truth for transformations

**Intermediate Layer**:
- Enrich with business logic
- Map codes to readable values
- Prepare for dimensional modeling

**Core Layer**:
- Dimensional model (star schema)
- Optimized for queries
- Incremental processing
- Historical tracking (SCD Type 2)

**Marts Layer**:
- Consumer-facing datasets
- Implement data contracts
- Optimized for specific use cases
- Production-ready outputs

---

## Data Flow

### Daily Pipeline

```
6:00 AM UTC  → Airflow triggers DAG
6:01 AM      → Python extracts from Open-Meteo API
6:05 AM      → Raw data loaded to database
6:10 AM      → dbt runs staging models
6:15 AM      → dbt runs intermediate models
6:20 AM      → dbt runs core models (incremental)
6:25 AM      → dbt runs mart models
6:30 AM      → dbt runs all tests
6:35 AM      → dbt generates documentation
6:40 AM      → Success notification sent
8:00 AM      → SLA: Data available to consumers
```

### Incremental Processing

The `fct_weather_daily` model uses incremental materialization:

```sql
{% if is_incremental() %}
  where recorded_date > (select max(recorded_date) from {{ this }})
{% endif %}
```

Benefits:
- Only process new data
- Faster runs (seconds vs minutes)
- Lower compute costs
- Same accuracy as full refresh

---

## Technology Decisions

### Why Open-Meteo API?
- ✓ Free and open source
- ✓ No API key required
- ✓ Good coverage and quality
- ✓ Well-documented
- ✗ Rate limited (but sufficient for our use case)

### Why dbt?
- ✓ SQL-based (accessible to analysts)
- ✓ Built-in testing framework
- ✓ Version control friendly
- ✓ Great documentation generation
- ✓ Incremental materialization
- ✓ Large community

### Why PostgreSQL?
- ✓ Open source
- ✓ Excellent for analytics (JSONB, window functions)
- ✓ Good performance for our data volume
- ✓ Easy to run locally
- ✓ Can migrate to Snowflake/BigQuery later

### Why Python for Ingestion?
- ✓ Rich ecosystem (requests, pandas)
- ✓ Easy error handling and retries
- ✓ Good for API interactions
- ✓ Widely known by data teams

---

## Scalability Considerations

### Current Scale
- 5 locations
- 1 record per location per day
- ~1,800 records per year per location
- Total: ~9,000 records/year (very small)

### Growth Path

**To 50 locations**:
- No architecture changes needed
- Same pipeline works
- Slightly longer run times

**To hourly data**:
- Change API params
- Update incremental logic
- Partition by date
- Still manageable with current architecture

**To 500+ locations or real-time**:
- Consider streaming (Kafka)
- Event-driven architecture
- Separate pipeline per region
- Distributed query engine (Presto/Trino)

---

## Monitoring & Observability

### Data Quality
- dbt tests (15+ tests)
- Source freshness checks
- Schema validation
- Value range checks

### Pipeline Health
- Airflow task success/failure
- Run duration tracking
- Retry counts
- Error notifications

### Business Metrics
- Consumer query patterns
- Data usage by team
- SLA compliance
- Cost per query

---

## Security & Compliance

### Data Classification
- **Public**: Weather data (non-sensitive)
- **No PII**: No personal information
- **Internal use**: Not for external distribution

### Access Control
- Role-based access in database
- Read-only for most consumers
- Write access only for pipeline service account

### Compliance
- Data retention: 2 years
- Audit trail: Raw layer preserved
- Terms documented in data contract

---

## Cost Optimization

### Storage
- Partitioning by date
- Compression (JSONB in Postgres)
- Archive old data after 2 years

### Compute
- Incremental models (only process new data)
- Efficient SQL (avoid scans)
- Materialized views for common queries

### API Calls
- Single API call per location per day
- Retry logic with exponential backoff
- No unnecessary requests

---

## Disaster Recovery

### Backup Strategy
- Daily database backups
- Raw layer provides replay capability
- Version controlled code (Git)

### Recovery Procedures
1. Restore database from backup
2. Re-run dbt from raw layer
3. Verify data quality tests
4. Notify consumers of incident

### RTO/RPO
- **RTO** (Recovery Time): 4 hours
- **RPO** (Recovery Point): 24 hours (daily backups)

---

## Future Enhancements

### Short Term
- [ ] Add more locations (10-20 cities)
- [ ] Historical data backfill
- [ ] API response caching
- [ ] Consumer analytics dashboard

### Medium Term
- [ ] Hourly data updates
- [ ] Weather forecasts (not just current)
- [ ] ML model for anomaly detection
- [ ] Integration with other data products

### Long Term
- [ ] Real-time streaming
- [ ] Global coverage (500+ locations)
- [ ] Advanced weather analytics
- [ ] Predictive models

---

## References

- [Data Mesh Architecture](https://www.datamesh-architecture.com/)
- [Data Product Canvas](https://www.datamesh-architecture.com/data-product-canvas)
- [dbt Documentation](https://docs.getdbt.com/)
- [Open-Meteo API](https://open-meteo.com/en/docs)
