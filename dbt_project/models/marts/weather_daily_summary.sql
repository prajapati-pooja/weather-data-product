{{
    config(
        materialized='table',
        tags=['data_product_output', 'daily']
    )
}}

/*
DATA PRODUCT OUTPUT PORT: weather_daily_summary
Consumer-facing daily weather summary
Implements the published data contract
*/

with daily_weather as (
    
    select
        f.recorded_date as date,
        l.location_name,
        l.location_key,
        f.avg_temperature_c,
        f.min_temperature_c,
        f.max_temperature_c,
        f.temperature_range_c,
        f.daily_precipitation_mm as precipitation_mm,
        f.wind_speed_kmh as avg_wind_speed_kmh,
        f.weather_condition,
        f.weather_intensity,
        f.is_extreme_weather,
        f.is_extreme_cold,
        f.is_extreme_heat,
        f.is_heavy_precipitation,
        l.region,
        l.climate_zone
        
    from {{ ref('fct_weather_daily') }} f
    inner join {{ ref('dim_location') }} l
        on f.location_key = l.location_key
        and l.is_current = true

)

select
    date,
    location_name,
    location_key,
    avg_temperature_c,
    min_temperature_c,
    max_temperature_c,
    temperature_range_c,
    precipitation_mm,
    avg_wind_speed_kmh,
    weather_condition,
    weather_intensity,
    is_extreme_weather,
    is_extreme_cold,
    is_extreme_heat,
    is_heavy_precipitation,
    region,
    climate_zone,
    current_timestamp as last_updated_at

from daily_weather

-- Data contract guarantees: no null keys
where date is not null
  and location_name is not null
