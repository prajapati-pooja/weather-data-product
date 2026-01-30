-- Test to ensure we have consistent number of locations
-- Should have 5 configured locations

with location_count as (
    select count(distinct location_name) as num_locations
    from {{ ref('weather_daily_summary') }}
)

select *
from location_count
where num_locations < 5  -- Should have at least 5 locations
