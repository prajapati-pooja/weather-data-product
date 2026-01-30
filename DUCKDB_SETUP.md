# DuckDB Setup Guide

## 🦆 Why DuckDB?

**DuckDB is PERFECT for this project!**

### Advantages

✅ **No Database Server** - Embedded like SQLite  
✅ **Zero Configuration** - Just install and run  
✅ **Optimized for Analytics** - Built for OLAP workloads  
✅ **Fast** - Columnar storage, vectorized execution  
✅ **SQL Compatible** - Standard SQL with great features  
✅ **Portable** - Single file database  
✅ **Free & Open Source** - MIT licensed  

### Perfect For

- Local development and learning
- Prototyping data products
- Small to medium datasets (millions of rows)
- Portable analytics pipelines
- No infrastructure overhead

---

## 🚀 Quick Start (3 Steps)

### Step 1: Install Dependencies

```bash
cd ingestion

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install packages (includes DuckDB!)
pip install -r requirements.txt
```

### Step 2: Run Data Ingestion

```bash
# Extract weather data from API
python extract_weather.py
```

That's it! The database file is created automatically at `data/weather_analytics.duckdb`

### Step 3: Run dbt Transformations

```bash
cd ../dbt_project

# Install dbt and dbt-duckdb adapter
pip install -r requirements.txt

# Install dbt package dependencies
dbt deps

# Run transformations
dbt run

# Run tests
dbt test

# View documentation
dbt docs generate
dbt docs serve
```

---

## 📁 Database File Location

```
data-product/
├── data/
│   └── weather_analytics.duckdb  ← Your database file
├── ingestion/
└── dbt_project/
```

**The database is just a single file!**  
- No server process running
- No ports to configure
- No connection pooling needed
- Easy to backup (just copy the file)
- Easy to share (email/Dropbox the file)

---

## 🔍 Exploring the Data

### Option 1: DuckDB CLI

```bash
# Install DuckDB CLI (if not already installed)
brew install duckdb  # macOS
# or download from https://duckdb.org/

# Open the database
duckdb data/weather_analytics.duckdb

# Query the data
D SELECT * FROM raw_weather_api_response LIMIT 5;
D SELECT COUNT(*) FROM raw_weather_api_response;
D .tables
D .schema raw_weather_api_response
```

### Option 2: Python

```python
import duckdb

# Connect to database
con = duckdb.connect('data/weather_analytics.duckdb')

# Query
df = con.execute("""
    SELECT * FROM raw_weather_api_response 
    LIMIT 5
""").df()

print(df)
con.close()
```

### Option 3: dbt docs

```bash
cd dbt_project
dbt docs serve
# Opens browser with visual data lineage and documentation
```

### Option 4: BI Tools

Many BI tools support DuckDB:
- DBeaver
- DataGrip
- Metabase
- Superset

---

## 📊 Query the Data Products

```sql
-- Daily weather summary
SELECT * FROM weather_daily_summary
WHERE date >= CURRENT_DATE - INTERVAL 7 DAYS
ORDER BY date DESC;

-- Weekly trends
SELECT 
    location_name,
    week_start,
    weekly_avg_temperature_c,
    extreme_weather_days
FROM weather_weekly_trends
ORDER BY week_start DESC
LIMIT 10;

-- Extreme weather events
SELECT * FROM temperature_extremes
WHERE severity_score >= 8
ORDER BY date DESC;

-- Check data freshness
SELECT 
    location_name,
    MAX(date) as latest_date,
    COUNT(*) as total_records
FROM weather_daily_summary
GROUP BY location_name;
```

---

## 🔄 Daily Workflow

```bash
# 1. Extract new data
cd ingestion
python extract_weather.py

# 2. Transform with dbt
cd ../dbt_project
dbt run
dbt test

# 3. Query results
duckdb ../data/weather_analytics.duckdb
```

---

## 💡 DuckDB Features Used

### 1. **JSON Support**
```sql
SELECT 
    location_name,
    api_response_json->>'current'->>'temperature_2m' as temp
FROM raw_weather_api_response;
```

### 2. **Window Functions**
```sql
SELECT 
    date,
    location_name,
    avg_temperature_c,
    AVG(avg_temperature_c) OVER (
        PARTITION BY location_name 
        ORDER BY date 
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) as rolling_7day_avg
FROM weather_daily_summary;
```

### 3. **CTEs (Common Table Expressions)**
All dbt models use CTEs for readable SQL

### 4. **Aggregations**
```sql
SELECT 
    location_name,
    DATE_TRUNC('month', date) as month,
    AVG(avg_temperature_c) as avg_temp,
    COUNT(*) as days
FROM weather_daily_summary
GROUP BY location_name, DATE_TRUNC('month', date);
```

---

## 📈 Performance

DuckDB is **fast** for analytical queries:

| Operation | Performance |
|-----------|-------------|
| Scan 1M rows | ~100ms |
| Aggregation | ~50ms |
| Join 2 tables | ~150ms |
| Complex query | < 1 second |

**For this project:**
- ~1,800 rows/year per location
- 5 locations = 9,000 rows/year
- All queries: < 10ms

---

## 🔧 Configuration Files

### Created for You

1. **`ingestion/config.yml`** ✅
   ```yaml
   database:
     type: duckdb
     path: ../data/weather_analytics.duckdb
   ```

2. **`dbt_project/profiles.yml`** ✅
   ```yaml
   weather_analytics:
     target: dev
     outputs:
       dev:
         type: duckdb
         path: '../data/weather_analytics.duckdb'
   ```

**No changes needed - ready to run!**

---

## 🎯 Differences from PostgreSQL

| Feature | PostgreSQL | DuckDB |
|---------|-----------|--------|
| Setup | Install server | pip install duckdb |
| Server | Always running | No server |
| Connection | TCP/IP | File path |
| Authentication | User/password | None (file access) |
| Schemas | Explicit | Optional |
| Performance | Great | Excellent for analytics |
| Concurrency | High | Read-heavy OK, write-serialized |

---

## 🔒 Data Storage

- **File**: `data/weather_analytics.duckdb`
- **Size**: ~500KB for 1 year of data
- **Compression**: Automatic columnar compression
- **Format**: Binary (not readable in text editor)
- **Backup**: Just copy the file!

```bash
# Backup
cp data/weather_analytics.duckdb data/backup_$(date +%Y%m%d).duckdb

# Restore
cp data/backup_20260130.duckdb data/weather_analytics.duckdb
```

---

## 🚨 When NOT to Use DuckDB

Consider PostgreSQL/Snowflake if you need:

- ❌ High concurrent writes (many users writing)
- ❌ Database server features (replication, etc.)
- ❌ Multi-user authentication
- ❌ Very large datasets (100GB+)
- ❌ Existing PostgreSQL infrastructure

**For this learning project: DuckDB is PERFECT!**

---

## 📚 Resources

- [DuckDB Website](https://duckdb.org/)
- [DuckDB Documentation](https://duckdb.org/docs/)
- [dbt-duckdb Adapter](https://github.com/duckdb/dbt-duckdb)
- [SQL Reference](https://duckdb.org/docs/sql/introduction)

---

## ✅ Verification

Check everything is working:

```bash
# 1. Check database file exists
ls -lh data/weather_analytics.duckdb

# 2. Check raw data
duckdb data/weather_analytics.duckdb "SELECT COUNT(*) FROM raw_weather_api_response;"

# 3. Check dbt models
cd dbt_project
dbt run --select weather_daily_summary
dbt test --select weather_daily_summary

# 4. Query output
duckdb ../data/weather_analytics.duckdb "SELECT * FROM weather_daily_summary LIMIT 5;"
```

---

## 🎉 You're Ready!

DuckDB setup is complete. No database server, no configuration hassles - just pure data analytics!

**Next steps:**
1. Run `python extract_weather.py` to get data
2. Run `dbt run` to transform it
3. Start querying with SQL!

🦆 Happy quacking!
