{{
    config(
        materialized='table',
        tags=['data_product_output', 'alerts']
    )
}}

/*
DATA PRODUCT OUTPUT PORT: temperature_extremes
Historical extreme weather events for alerting and analysis
*/

with daily_data as (
    
    select * from {{ ref('weather_daily_summary') }}

),

historical_averages as (
    
    select
        location_name,
        avg(avg_temperature_c) as location_avg_temp,
        stddev(avg_temperature_c) as location_temp_stddev,
        avg(precipitation_mm) as location_avg_precip
    from daily_data
    group by location_name

),

extremes_identified as (
    
    select
        d.date,
        d.location_name,
        d.location_key,
        
        -- Extreme type classification
        case
            when d.is_extreme_heat then 'HEAT'
            when d.is_extreme_cold then 'COLD'
            when d.is_heavy_precipitation then 'HEAVY_RAIN'
            when d.avg_wind_speed_kmh > {{ var('extreme_wind_speed') }} then 'HIGH_WIND'
        end as extreme_type,
        
        -- Metrics
        d.avg_temperature_c as temperature_c,
        d.min_temperature_c,
        d.max_temperature_c,
        d.precipitation_mm,
        d.avg_wind_speed_kmh,
        
        -- Deviation from historical average
        round(
            cast((d.avg_temperature_c - h.location_avg_temp) / nullif(h.location_temp_stddev, 0) as numeric),
            2
        ) as temp_deviation_std,
        
        round(
            cast((d.precipitation_mm - h.location_avg_precip) as numeric),
            2
        ) as precip_deviation_mm,
        
        d.weather_condition,
        d.region,
        d.climate_zone
        
    from daily_data d
    left join historical_averages h
        on d.location_name = h.location_name
    
    where d.is_extreme_weather = true

)

select
    date,
    location_name,
    location_key,
    extreme_type,
    temperature_c,
    min_temperature_c,
    max_temperature_c,
    precipitation_mm,
    avg_wind_speed_kmh,
    temp_deviation_std as deviation_from_avg,
    precip_deviation_mm,
    weather_condition,
    region,
    climate_zone,
    
    -- Severity score (0-10)
    case
        when abs(temp_deviation_std) > 3 or precipitation_mm > 100 then 10
        when abs(temp_deviation_std) > 2 or precipitation_mm > 75 then 8
        when abs(temp_deviation_std) > 1.5 or precipitation_mm > 60 then 6
        else 4
    end as severity_score,
    
    current_timestamp as last_updated_at

from extremes_identified
order by date desc, severity_score desc
