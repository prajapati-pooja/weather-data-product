{{
    config(
        materialized='view',
        tags=['daily']
    )
}}

/*
Staging model: Clean and type-cast raw weather data
- Removes duplicates
- Validates data types
- Basic data quality checks
*/

with source_data as (
    
    select
        id,
        location_name,
        latitude,
        longitude,
        extracted_at,
        current_temp as temperature_c,
        current_humidity as humidity_pct,
        current_precipitation as precipitation_mm,
        weather_code,
        wind_speed as wind_speed_kmh,
        daily_temp_max as max_temperature_c,
        daily_temp_min as min_temperature_c,
        daily_precipitation as daily_precipitation_mm,
        created_at
    from {{ source('raw', 'raw_weather_api_response') }}

),

cleaned as (
    
    select
        id as raw_record_id,
        location_name,
        cast(latitude as decimal(10, 6)) as latitude,
        cast(longitude as decimal(10, 6)) as longitude,
        cast(extracted_at as timestamp) as recorded_at,
        cast(extracted_at as date) as recorded_date,
        
        -- Current weather metrics
        cast(temperature_c as decimal(5, 2)) as temperature_c,
        cast(humidity_pct as integer) as humidity_pct,
        cast(precipitation_mm as decimal(6, 2)) as precipitation_mm,
        cast(weather_code as integer) as weather_code,
        cast(wind_speed_kmh as decimal(5, 2)) as wind_speed_kmh,
        
        -- Daily aggregates
        cast(max_temperature_c as decimal(5, 2)) as max_temperature_c,
        cast(min_temperature_c as decimal(5, 2)) as min_temperature_c,
        cast(daily_precipitation_mm as decimal(6, 2)) as daily_precipitation_mm,
        
        created_at
        
    from source_data
    where temperature_c is not null  -- Must have temperature
      and extracted_at is not null

),

deduplicated as (
    
    select
        *,
        row_number() over (
            partition by location_name, recorded_date 
            order by created_at desc
        ) as row_num
    from cleaned

)

select
    raw_record_id,
    location_name,
    latitude,
    longitude,
    recorded_at,
    recorded_date,
    temperature_c,
    humidity_pct,
    precipitation_mm,
    weather_code,
    wind_speed_kmh,
    max_temperature_c,
    min_temperature_c,
    daily_precipitation_mm,
    created_at

from deduplicated
where row_num = 1  -- Keep only the latest record per location per day
