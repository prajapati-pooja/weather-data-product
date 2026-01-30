# Weather Analytics Data Product - Usage Guide

## For Data Consumers

### Quick Start

1. **Connect to the data warehouse**
   ```sql
   -- Connection details
   Host: analytics-db.company.internal
   Database: weather_analytics
   Schema: marts
   ```

2. **Query the data products**
   ```sql
   -- Daily weather summary
   SELECT * FROM marts.weather_daily_summary
   WHERE date >= CURRENT_DATE - INTERVAL '30 days';
   
   -- Weekly trends
   SELECT * FROM marts.weather_weekly_trends
   WHERE location_name = 'London';
   
   -- Extreme events
   SELECT * FROM marts.temperature_extremes
   WHERE severity_score >= 8;
   ```

### Available Data Products

#### 1. `weather_daily_summary` (Primary Output)

**Purpose**: Daily weather metrics by location

**Common Use Cases**:
```sql
-- Marketing: Find hot days for summer campaign
SELECT date, location_name, max_temperature_c
FROM marts.weather_daily_summary
WHERE max_temperature_c > 30
  AND region = 'Europe'
ORDER BY date DESC;

-- Operations: Identify delivery delays due to weather
SELECT 
    date,
    location_name,
    is_extreme_weather,
    precipitation_mm,
    weather_condition
FROM marts.weather_daily_summary
WHERE is_extreme_weather = true
  AND date BETWEEN '2026-01-01' AND '2026-01-31';

-- Sales: Correlate weather with product sales
SELECT 
    w.date,
    w.location_name,
    w.avg_temperature_c,
    w.precipitation_mm
FROM marts.weather_daily_summary w
ORDER BY w.date DESC
LIMIT 90;  -- Last 90 days
```

#### 2. `weather_weekly_trends`

**Purpose**: Weekly aggregations for trend analysis

**Common Use Cases**:
```sql
-- Identify warmest weeks for planning
SELECT 
    week_start,
    location_name,
    weekly_avg_temperature_c,
    rainy_days,
    extreme_weather_days
FROM marts.weather_weekly_trends
WHERE location_name = 'New York'
ORDER BY week_start DESC
LIMIT 12;  -- Last 12 weeks

-- Compare cities
SELECT 
    location_name,
    AVG(weekly_avg_temperature_c) as avg_temp,
    SUM(extreme_weather_days) as total_extreme_days,
    SUM(rainy_days) as total_rainy_days
FROM marts.weather_weekly_trends
WHERE week_start >= CURRENT_DATE - INTERVAL '6 months'
GROUP BY location_name;
```

#### 3. `temperature_extremes`

**Purpose**: Alert on extreme weather events

**Common Use Cases**:
```sql
-- Recent severe weather
SELECT 
    date,
    location_name,
    extreme_type,
    severity_score,
    temperature_c,
    precipitation_mm
FROM marts.temperature_extremes
WHERE date >= CURRENT_DATE - INTERVAL '7 days'
ORDER BY severity_score DESC;

-- Heat wave analysis
SELECT 
    location_name,
    COUNT(*) as heat_days,
    AVG(temperature_c) as avg_extreme_temp,
    MAX(deviation_from_avg) as max_deviation
FROM marts.temperature_extremes
WHERE extreme_type = 'HEAT'
  AND date >= CURRENT_DATE - INTERVAL '1 year'
GROUP BY location_name;
```

### Data Freshness

- **Update Schedule**: Daily at 6 AM UTC
- **Available By**: 8 AM UTC
- **Freshness Check**: Query `last_updated_at` column

```sql
-- Check data freshness
SELECT 
    location_name,
    MAX(date) as latest_date,
    MAX(last_updated_at) as last_updated
FROM marts.weather_daily_summary
GROUP BY location_name;
```

### Data Quality

All data goes through quality tests:
- No null values in key fields
- Temperature ranges validated (-50°C to 60°C)
- No future dates
- No duplicate records

### Integration Examples

#### Python (pandas)
```python
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine('postgresql://user:pass@host:5432/weather_analytics')

# Load daily summary
df = pd.read_sql("""
    SELECT * FROM marts.weather_daily_summary
    WHERE date >= CURRENT_DATE - INTERVAL '30 days'
""", engine)

# Calculate metrics
extreme_pct = (df['is_extreme_weather'].sum() / len(df)) * 100
print(f"Extreme weather days: {extreme_pct:.1f}%")
```

#### BI Tool (Looker/Tableau)
1. Connect to `analytics-db.company.internal`
2. Use schema: `marts`
3. Start with `weather_daily_summary` table
4. Join with your business metrics

#### Excel/Google Sheets
Export via SQL or use ODBC connection

### Need Help?

- **Documentation**: [Full dbt docs](http://docs.company.internal/weather-data-product)
- **Slack**: #weather-analytics
- **Email**: weather-oncall@company.com
- **Data Contract**: See `data-contract.yml` for full specification

### Requesting Changes

To request new fields, locations, or features:
1. Post in #weather-analytics
2. Create ticket: [Request Form](http://jira.company.internal/create-weather-request)
3. Contact product owner: sarah.chen@company.com

### SLA Guarantees

✓ 99.5% availability  
✓ Daily updates by 8 AM UTC  
✓ 2-hour support response time  
✓ 2 years data retention
