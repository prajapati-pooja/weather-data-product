{% macro get_weather_code_description(weather_code_column) %}
/*
Macro to convert weather codes to descriptions
Usage: {{ get_weather_code_description('weather_code') }}
*/
    case
        when {{ weather_code_column }} = 0 then 'Clear sky'
        when {{ weather_code_column }} = 1 then 'Mainly clear'
        when {{ weather_code_column }} = 2 then 'Partly cloudy'
        when {{ weather_code_column }} = 3 then 'Overcast'
        when {{ weather_code_column }} = 45 then 'Fog'
        when {{ weather_code_column }} = 48 then 'Depositing rime fog'
        when {{ weather_code_column }} = 51 then 'Light drizzle'
        when {{ weather_code_column }} = 53 then 'Moderate drizzle'
        when {{ weather_code_column }} = 55 then 'Dense drizzle'
        when {{ weather_code_column }} = 61 then 'Slight rain'
        when {{ weather_code_column }} = 63 then 'Moderate rain'
        when {{ weather_code_column }} = 65 then 'Heavy rain'
        when {{ weather_code_column }} = 71 then 'Slight snow'
        when {{ weather_code_column }} = 73 then 'Moderate snow'
        when {{ weather_code_column }} = 75 then 'Heavy snow'
        when {{ weather_code_column }} = 95 then 'Thunderstorm'
        else 'Unknown'
    end
{% endmacro %}

{% macro celsius_to_fahrenheit(celsius_column) %}
/*
Convert Celsius to Fahrenheit
Usage: {{ celsius_to_fahrenheit('temperature_c') }}
*/
    round(cast(({{ celsius_column }} * 9.0 / 5.0 + 32) as numeric), 1)
{% endmacro %}

{% macro is_extreme_weather_event(temp_col, precip_col, wind_col) %}
/*
Determine if weather event is extreme
Usage: {{ is_extreme_weather_event('temp', 'precip', 'wind') }}
*/
    case
        when {{ temp_col }} < {{ var('extreme_temp_cold') }}
             or {{ temp_col }} > {{ var('extreme_temp_hot') }}
             or {{ precip_col }} > {{ var('extreme_precipitation') }}
             or {{ wind_col }} > {{ var('extreme_wind_speed') }}
        then true
        else false
    end
{% endmacro %}
