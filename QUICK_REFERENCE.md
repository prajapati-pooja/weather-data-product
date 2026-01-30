# Quick Reference Guide

## 📋 What Is This?

A **weather analytics data product** that demonstrates Data Mesh Architecture principles by:
- Reading from Open-Meteo API (free, no auth)
- Transforming with dbt (SQL transformations)
- Publishing 3 analytical datasets with quality guarantees

## 🎯 Start Here

1. **New to the project?** → Read `README.md`
2. **Want to understand design?** → Read `data-product-canvas.md`
3. **Ready to set up?** → Follow `docs/SETUP.md`
4. **Want to query data?** → Use `docs/USAGE_GUIDE.md`
5. **Need technical details?** → See `ARCHITECTURE.md`

## 📊 The 3 Data Products (Output Ports)

```sql
-- 1. Daily Summary (Primary)
SELECT * FROM marts.weather_daily_summary;
-- Use for: Daily operations, marketing, sales

-- 2. Weekly Trends
SELECT * FROM marts.weather_weekly_trends;
-- Use for: Pattern analysis, planning

-- 3. Extreme Events
SELECT * FROM marts.temperature_extremes;
-- Use for: Alerts, risk management
```

## 🏗️ Architecture at a Glance

```
Open-Meteo API (5 cities)
        ↓
Python Extraction (ingestion/extract_weather.py)
        ↓
Raw Layer (immutable JSON)
        ↓
┌─────────────────────────────────┐
│   dbt Transformation Pipeline    │
│                                  │
│  Staging → Intermediate →        │
│  Core (Facts & Dims) → Marts     │
│                                  │
│  5 layers, 9 models, 26+ tests   │
└─────────────────────────────────┘
        ↓
3 Output Datasets (data products)
```

## 📁 Project Structure

```
data-product/
│
├── 📄 Key Documents
│   ├── README.md                    ← Start here
│   ├── PROJECT_SUMMARY.md           ← This project explained
│   ├── data-product-canvas.md       ← Product design
│   ├── data-contract.yml            ← Technical contract
│   └── ARCHITECTURE.md              ← Deep technical docs
│
├── 🔧 Ingestion (Python)
│   ├── ingestion/
│   │   ├── extract_weather.py       ← Fetch from API
│   │   ├── requirements.txt
│   │   └── config.yml.example       ← Copy to config.yml
│
├── 🔄 Transformation (dbt)
│   ├── dbt_project/
│   │   ├── models/
│   │   │   ├── staging/             ← Clean raw data
│   │   │   ├── intermediate/        ← Enrich
│   │   │   ├── core/                ← Facts & dimensions
│   │   │   └── marts/               ← Output ports ★
│   │   ├── tests/                   ← Custom tests
│   │   └── macros/                  ← SQL helpers
│
├── ⚙️ Orchestration
│   └── orchestration/
│       └── airflow_dag.py           ← Daily pipeline
│
└── 📚 Documentation
    └── docs/
        ├── SETUP.md                 ← Installation guide
        └── USAGE_GUIDE.md           ← How to use data
```

## 🚀 Quick Commands

```bash
# Setup
cd ingestion
cp config.yml.example config.yml
pip install -r requirements.txt

# Extract data
python extract_weather.py

# Transform with dbt
cd ../dbt_project
dbt deps
dbt run
dbt test

# View docs
dbt docs generate
dbt docs serve  # Opens localhost:8080
```

## ✅ Data Mesh Principles Checklist

- ✅ **Domain Ownership**: Weather Analytics team owns end-to-end
- ✅ **Data as Product**: 3 output datasets with SLAs and contracts
- ✅ **Self-serve Platform**: Automated with dbt + Airflow
- ✅ **Federated Governance**: Standard contracts, tests, docs

## 📐 Data Product Canvas (8 Blocks)

1. ✅ Domain: Weather Analytics
2. ✅ Name: weather-insights-daily
3. ✅ Consumers: Marketing, Ops, Sales, Analytics
4. ✅ Contract: 3 tables with schemas + SLAs
5. ✅ Sources: Open-Meteo API
6. ✅ Architecture: 5-layer dbt pipeline
7. ✅ Language: 20+ terms defined
8. ✅ Classification: Source-aligned

## 🔍 Sample Queries

```sql
-- Today's weather
SELECT location_name, avg_temperature_c, weather_condition
FROM marts.weather_daily_summary
WHERE date = CURRENT_DATE;

-- Last week's extremes
SELECT date, location_name, extreme_type, severity_score
FROM marts.temperature_extremes
WHERE date >= CURRENT_DATE - 7
ORDER BY severity_score DESC;

-- Monthly trends
SELECT 
    location_name,
    DATE_TRUNC('month', week_start) as month,
    AVG(weekly_avg_temperature_c) as avg_temp,
    SUM(extreme_weather_days) as extreme_days
FROM marts.weather_weekly_trends
GROUP BY 1, 2
ORDER BY 1, 2 DESC;

-- Data freshness check
SELECT 
    location_name,
    MAX(date) as latest_date,
    MAX(last_updated_at) as last_update,
    CURRENT_TIMESTAMP - MAX(last_updated_at) as age
FROM marts.weather_daily_summary
GROUP BY location_name;
```

## 🧪 Testing

```bash
# Run all tests
dbt test

# Test specific model
dbt test --models weather_daily_summary

# Test with failures stored
dbt test --store-failures

# Check source freshness
dbt source freshness
```

## 📊 Data Quality Guarantees

| Guarantee | Target | How Verified |
|-----------|--------|--------------|
| Freshness | < 24h | dbt source freshness |
| Completeness | 100% | Not null tests |
| Accuracy | ±0.1°C | Source API quality |
| Consistency | No dups | Unique key tests |
| Availability | 99.5% | Airflow monitoring |

## 🔐 Data Contract Summary

**Version**: 1.0.0  
**SLA**: 99.5% availability, daily by 8 AM UTC  
**Retention**: 2 years  
**Usage**: Internal only  
**Support**: 2-hour response time

## 🎨 dbt Model Naming

- `stg_*` = Staging (cleaned raw)
- `int_*` = Intermediate (enriched)
- `dim_*` = Dimension (SCD Type 2)
- `fct_*` = Fact (incremental)
- No prefix = Mart (output port)

## 🗓️ Daily Schedule

```
6:00 AM → Start
6:05 AM → Extract complete
6:30 AM → Transform complete
6:40 AM → Tests complete
8:00 AM → Data available ✅
```

## 🆘 Troubleshooting

| Issue | Solution |
|-------|----------|
| Can't connect to DB | Check config.yml and profiles.yml |
| API fails | Check internet, verify Open-Meteo is up |
| dbt test fails | Run `dbt debug`, check logs |
| No data in marts | Run `dbt run` first |
| Duplicate records | Check deduplication in stg_weather |

## 🔗 External Resources

- [Data Mesh Architecture](https://www.datamesh-architecture.com/)
- [Data Product Canvas](https://www.datamesh-architecture.com/data-product-canvas)
- [Open-Meteo API](https://open-meteo.com/en/docs)
- [dbt Docs](https://docs.getdbt.com/)

## 📞 Get Help

- **Slack**: #weather-analytics
- **Email**: weather-oncall@company.com
- **Product Owner**: sarah.chen@company.com
- **Docs**: All markdown files in this repo

## 💡 Key Files to Know

| File | Purpose | When to Read |
|------|---------|--------------|
| `README.md` | Overview | First |
| `data-product-canvas.md` | Product design | Before building |
| `data-contract.yml` | Technical spec | Before consuming |
| `docs/SETUP.md` | Installation | When setting up |
| `docs/USAGE_GUIDE.md` | Query examples | When using data |
| `ARCHITECTURE.md` | Deep dive | When customizing |

## ✨ What Makes This Special?

This isn't just "some weather data in a database." It's:

1. **A Product** - Not just data, but a supported product with SLAs
2. **Domain-Owned** - Not central team, but domain experts
3. **Contracted** - Formal agreement between producer/consumer
4. **Quality-Tested** - 26+ automated tests
5. **Well-Documented** - 8 markdown files, dbt docs
6. **Production-Ready** - Error handling, monitoring, alerts

## 🎓 Learning Resources in This Repo

- See full Data Product Canvas implementation
- Study layered dbt architecture (5 layers)
- Review data quality testing patterns
- Examine data contract structure
- Learn incremental processing
- Understand dimensional modeling

## 🚦 Status Indicators

```bash
# Check pipeline health
dbt source freshness  # Source freshness
dbt test             # Data quality
dbt run              # Transformation success

# Check data availability
SELECT COUNT(*) FROM marts.weather_daily_summary;
```

## 📈 Next Steps

1. ✅ Read this guide
2. ✅ Follow `docs/SETUP.md`
3. ✅ Run the pipeline
4. ✅ Query the data
5. ✅ Read `data-product-canvas.md`
6. ✅ Customize for your needs

---

**Remember**: This is a data **product**, not just data!
