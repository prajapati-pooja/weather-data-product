-- Test to ensure no future dates in weather data
-- Future dates indicate data quality issues

select
    date,
    location_name,
    last_updated_at
from {{ ref('weather_daily_summary') }}
where date > current_date
