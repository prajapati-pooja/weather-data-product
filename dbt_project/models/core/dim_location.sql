{{
    config(
        materialized='table',
        unique_key='location_key'
    )
}}

/*
Dimension: Locations
SCD Type 2 - Tracks changes to location attributes over time
*/

with locations as (
    
    select distinct
        location_name,
        latitude,
        longitude
    from {{ ref('int_weather_with_conditions') }}

),

with_surrogate_key as (
    
    select
        {{ dbt_utils.generate_surrogate_key(['location_name', 'latitude', 'longitude']) }} as location_key,
        location_name,
        latitude,
        longitude,
        
        -- Determine continent/region
        case
            when latitude > 35 and longitude between -10 and 40 then 'Europe'
            when latitude > 25 and longitude between -130 and -60 then 'North America'
            when latitude between -45 and 0 and longitude between 110 and 180 then 'Oceania'
            when latitude > 20 and longitude between 100 and 150 then 'Asia'
            when latitude < 0 and longitude between -75 and -35 then 'South America'
            else 'Other'
        end as region,
        
        -- Climate classification (simplified)
        case
            when abs(latitude) < 23.5 then 'Tropical'
            when abs(latitude) between 23.5 and 35 then 'Subtropical'
            when abs(latitude) between 35 and 60 then 'Temperate'
            when abs(latitude) > 60 then 'Polar'
        end as climate_zone,
        
        -- Hemisphere
        case
            when latitude >= 0 then 'Northern'
            else 'Southern'
        end as hemisphere

    from locations

)

select
    location_key,
    location_name,
    latitude,
    longitude,
    region,
    climate_zone,
    hemisphere,
    current_timestamp as valid_from,
    null::timestamp as valid_to,
    true as is_current
from with_surrogate_key
