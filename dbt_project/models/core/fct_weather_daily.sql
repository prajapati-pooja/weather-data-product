{{
    config(
        materialized='incremental',
        unique_key='weather_daily_key',
        on_schema_change='append_new_columns'
    )
}}

/*
Fact: Daily Weather Observations
Incremental model partitioned by date
Core fact table for all weather metrics
*/

with weather_enriched as (
    
    select * from {{ ref('int_weather_with_conditions') }}
    
    {% if is_incremental() %}
    -- Only process new data
    where recorded_date > (select max(recorded_date) from {{ this }})
    {% endif %}

),

locations as (
    
    select * from {{ ref('dim_location') }}
    where is_current = true

),

joined as (
    
    select
        w.location_name,
        l.location_key,
        w.recorded_date,
        w.recorded_at,
        w.temperature_c,
        w.humidity_pct,
        w.precipitation_mm,
        w.weather_code,
        w.weather_condition,
        w.weather_intensity,
        w.wind_speed_kmh,
        w.max_temperature_c,
        w.min_temperature_c,
        w.daily_precipitation_mm,
        w.has_precipitation
        
    from weather_enriched w
    left join locations l
        on w.location_name = l.location_name
        and w.latitude = l.latitude
        and w.longitude = l.longitude

),

with_metrics as (
    
    select
        {{ dbt_utils.generate_surrogate_key(['location_key', 'recorded_date']) }} as weather_daily_key,
        location_key,
        location_name,
        recorded_date,
        recorded_at,
        
        -- Temperature metrics
        temperature_c as avg_temperature_c,
        min_temperature_c,
        max_temperature_c,
        (max_temperature_c - min_temperature_c) as temperature_range_c,
        
        -- Precipitation
        coalesce(precipitation_mm, 0) as precipitation_mm,
        coalesce(daily_precipitation_mm, 0) as daily_precipitation_mm,
        
        -- Wind
        wind_speed_kmh,
        
        -- Conditions
        weather_code,
        weather_condition,
        weather_intensity,
        has_precipitation,
        
        -- Extreme weather flags
        case
            when min_temperature_c < {{ var('extreme_temp_cold') }} 
                or max_temperature_c > {{ var('extreme_temp_hot') }}
                or daily_precipitation_mm > {{ var('extreme_precipitation') }}
                or wind_speed_kmh > {{ var('extreme_wind_speed') }}
            then true
            else false
        end as is_extreme_weather,
        
        case
            when min_temperature_c < {{ var('extreme_temp_cold') }} then true
            else false
        end as is_extreme_cold,
        
        case
            when max_temperature_c > {{ var('extreme_temp_hot') }} then true
            else false
        end as is_extreme_heat,
        
        case
            when daily_precipitation_mm > {{ var('extreme_precipitation') }} then true
            else false
        end as is_heavy_precipitation,
        
        current_timestamp as dbt_updated_at

    from joined

)

select * from with_metrics
