{{
    config(
        materialized='table',
        tags=['data_product_output', 'weekly']
    )
}}

/*
DATA PRODUCT OUTPUT PORT: weather_weekly_trends
Weekly aggregated weather patterns for trend analysis
*/

with daily_data as (
    
    select * from {{ ref('weather_daily_summary') }}

),

weekly_aggregates as (
    
    select
        location_name,
        location_key,
        date_trunc('week', date) as week_start,
        
        -- Counts
        count(*) as days_in_week,
        count(*) filter (where is_extreme_weather) as extreme_weather_days,
        count(*) filter (where precipitation_mm > 0) as rainy_days,
        
        -- Temperature metrics
        avg(avg_temperature_c) as weekly_avg_temperature_c,
        min(min_temperature_c) as weekly_min_temperature_c,
        max(max_temperature_c) as weekly_max_temperature_c,
        stddev(avg_temperature_c) as temperature_std_dev,
        
        -- Precipitation
        sum(precipitation_mm) as weekly_total_precipitation_mm,
        avg(precipitation_mm) as weekly_avg_precipitation_mm,
        max(precipitation_mm) as max_daily_precipitation_mm,
        
        -- Wind
        avg(avg_wind_speed_kmh) as weekly_avg_wind_speed_kmh,
        max(avg_wind_speed_kmh) as weekly_max_wind_speed_kmh,
        
        -- Most common condition
        mode() within group (order by weather_condition) as most_common_condition,
        
        -- Region context
        max(region) as region,
        max(climate_zone) as climate_zone
        
    from daily_data
    group by location_name, location_key, date_trunc('week', date)

)

select
    location_name,
    location_key,
    week_start,
    week_start + interval '6 days' as week_end,
    days_in_week,
    extreme_weather_days,
    rainy_days,
    round(cast(weekly_avg_temperature_c as numeric), 2) as weekly_avg_temperature_c,
    round(cast(weekly_min_temperature_c as numeric), 2) as weekly_min_temperature_c,
    round(cast(weekly_max_temperature_c as numeric), 2) as weekly_max_temperature_c,
    round(cast(temperature_std_dev as numeric), 2) as temperature_variability,
    round(cast(weekly_total_precipitation_mm as numeric), 2) as weekly_total_precipitation_mm,
    round(cast(weekly_avg_precipitation_mm as numeric), 2) as weekly_avg_precipitation_mm,
    round(cast(max_daily_precipitation_mm as numeric), 2) as max_daily_precipitation_mm,
    round(cast(weekly_avg_wind_speed_kmh as numeric), 2) as weekly_avg_wind_speed_kmh,
    round(cast(weekly_max_wind_speed_kmh as numeric), 2) as weekly_max_wind_speed_kmh,
    most_common_condition,
    region,
    climate_zone,
    current_timestamp as last_updated_at

from weekly_aggregates
