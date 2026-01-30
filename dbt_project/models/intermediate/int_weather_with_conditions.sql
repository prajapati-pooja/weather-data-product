{{
    config(
        materialized='view'
    )
}}

/*
Intermediate model: Enrich weather data with human-readable conditions
Maps WMO weather codes to readable categories
*/

with weather_data as (
    
    select * from {{ ref('stg_weather') }}

),

with_conditions as (
    
    select
        *,
        
        -- Map weather codes to readable conditions
        -- Based on WMO Weather interpretation codes
        case
            when weather_code in (0, 1) then 'Clear'
            when weather_code in (2, 3) then 'Cloudy'
            when weather_code in (45, 48) then 'Foggy'
            when weather_code between 51 and 57 then 'Drizzle'
            when weather_code between 61 and 69 then 'Rain'
            when weather_code between 71 and 79 then 'Snow'
            when weather_code between 80 and 82 then 'Rain Showers'
            when weather_code between 85 and 86 then 'Snow Showers'
            when weather_code = 95 then 'Thunderstorm'
            when weather_code in (96, 99) then 'Thunderstorm with Hail'
            else 'Other'
        end as weather_condition,
        
        -- Weather intensity
        case
            when weather_code in (0, 1) then 'None'
            when weather_code in (51, 61, 71, 80, 85) then 'Light'
            when weather_code in (53, 63, 73, 81) then 'Moderate'
            when weather_code in (55, 65, 75, 82, 86) then 'Heavy'
            when weather_code in (95, 96, 99) then 'Severe'
            else 'Unknown'
        end as weather_intensity,
        
        -- Precipitation flag
        case
            when weather_code between 51 and 99 then true
            else false
        end as has_precipitation

    from weather_data

)

select * from with_conditions
