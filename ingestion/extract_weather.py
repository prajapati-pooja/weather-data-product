#!/usr/bin/env python3
"""
Weather Data Extraction Script
Ingests weather data from Open-Meteo API into the raw layer
Following Data Mesh principles: Domain-owned, automated, monitored
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import requests
import pandas as pd
import yaml
from retry import retry
from sqlalchemy import create_engine, text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WeatherDataExtractor:
    """Extracts weather data from Open-Meteo API and loads to raw layer"""
    
    def __init__(self, config_path: str = 'config.yml'):
        """Initialize with configuration"""
        self.config = self._load_config(config_path)
        self.engine = self._create_db_engine()
        self.stats = {
            'locations_processed': 0,
            'records_inserted': 0,
            'errors': 0
        }
    
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except FileNotFoundError:
            logger.error(f"Config file not found: {config_path}")
            logger.error("Please copy config.yml.example to config.yml and configure it")
            sys.exit(1)
    
    def _create_db_engine(self):
        """Create SQLAlchemy database engine"""
        db_config = self.config['database']
        db_type = db_config.get('type', 'duckdb')
        
        if db_type == 'duckdb':
            # DuckDB - embedded database, no server needed!
            db_path = db_config.get('path', '../data/weather_analytics.duckdb')
            
            # Ensure data directory exists
            import os
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            
            conn_string = f"duckdb:///{db_path}"
            logger.info(f"Using DuckDB at: {db_path}")
            
        elif 'connection_string' in db_config:
            conn_string = db_config['connection_string']
        else:
            # Build connection string for PostgreSQL/Snowflake
            host = db_config['host']
            port = db_config['port']
            database = db_config['database']
            username = db_config['username']
            password = db_config['password']
            
            conn_string = f"{db_type}://{username}:{password}@{host}:{port}/{database}"
        
        try:
            engine = create_engine(conn_string)
            # Test connection
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database connection established")
            return engine
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            sys.exit(1)
    
    @retry(tries=3, delay=5, backoff=2, logger=logger)
    def fetch_weather_data(self, location: Dict) -> Dict[str, Any]:
        """
        Fetch weather data from Open-Meteo API for a location
        
        Args:
            location: Dict with name, latitude, longitude
        
        Returns:
            Dict with weather data
        """
        api_config = self.config['api']
        base_url = api_config['base_url']
        timeout = api_config.get('timeout', 30)
        
        params = {
            'latitude': location['latitude'],
            'longitude': location['longitude'],
            'current': [
                'temperature_2m',
                'relative_humidity_2m',
                'precipitation',
                'weather_code',
                'wind_speed_10m'
            ],
            'daily': [
                'temperature_2m_max',
                'temperature_2m_min',
                'precipitation_sum',
                'wind_speed_10m_max'
            ],
            'timezone': 'UTC',
            'forecast_days': 1
        }
        
        try:
            logger.info(f"Fetching weather data for {location['name']}")
            response = requests.get(
                base_url,
                params=params,
                timeout=timeout
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Enrich with metadata
            enriched_data = {
                'location_name': location['name'],
                'latitude': location['latitude'],
                'longitude': location['longitude'],
                'extracted_at': datetime.utcnow().isoformat(),
                'api_response': data,
                'current_weather': data.get('current', {}),
                'daily_forecast': data.get('daily', {})
            }
            
            logger.info(f"Successfully fetched data for {location['name']}")
            return enriched_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch data for {location['name']}: {e}")
            raise
    
    def create_raw_table_if_not_exists(self):
        """Create the raw weather table if it doesn't exist"""
        db_type = self.config['database'].get('type', 'duckdb')
        schema = self.config['database'].get('schema', 'raw')
        
        # DuckDB doesn't require schema prefix for simple cases
        table_name = f"{schema}.raw_weather_api_response" if db_type != 'duckdb' else "raw_weather_api_response"
        
        if db_type == 'duckdb':
            # DuckDB: use INTEGER PRIMARY KEY with rowid (auto-generated)
            create_table_sql = f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                id INTEGER PRIMARY KEY,
                location_name VARCHAR(100) NOT NULL,
                latitude DECIMAL(10, 6) NOT NULL,
                longitude DECIMAL(10, 6) NOT NULL,
                extracted_at TIMESTAMP NOT NULL,
                current_temp DECIMAL(5, 2),
                current_humidity INTEGER,
                current_precipitation DECIMAL(6, 2),
                weather_code INTEGER,
                wind_speed DECIMAL(5, 2),
                daily_temp_max DECIMAL(5, 2),
                daily_temp_min DECIMAL(5, 2),
                daily_precipitation DECIMAL(6, 2),
                api_response_json JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(location_name, extracted_at)
            );
            """
        else:
            create_table_sql = f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                id SERIAL PRIMARY KEY,
                location_name VARCHAR(100) NOT NULL,
                latitude DECIMAL(10, 6) NOT NULL,
                longitude DECIMAL(10, 6) NOT NULL,
                extracted_at TIMESTAMP NOT NULL,
                current_temp DECIMAL(5, 2),
                current_humidity INTEGER,
                current_precipitation DECIMAL(6, 2),
                weather_code INTEGER,
                wind_speed DECIMAL(5, 2),
                daily_temp_max DECIMAL(5, 2),
                daily_temp_min DECIMAL(5, 2),
                daily_precipitation DECIMAL(6, 2),
                api_response_json JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(location_name, extracted_at)
            );
            """
        
        try:
            if db_type == 'duckdb':
                # Use DuckDB directly for table creation
                import duckdb
                db_path = self.config['database']['path']
                conn = duckdb.connect(db_path)
                # Execute table creation
                conn.execute(create_table_sql)
                conn.close()
            else:
                # Use SQLAlchemy for other databases
                with self.engine.connect() as conn:
                    conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
                    conn.execute(text(create_table_sql))
                    conn.execute(text(f"""
                        CREATE INDEX IF NOT EXISTS idx_raw_weather_location_date 
                        ON {table_name}(location_name, extracted_at);
                    """))
                    conn.commit()
            logger.info(f"Raw table ensured")
        except Exception as e:
            logger.error(f"Failed to create raw table: {e}")
            raise
    
    def load_to_raw_table(self, weather_data: Dict[str, Any]):
        """Load weather data to raw table"""
        db_type = self.config['database'].get('type', 'duckdb')
        schema = self.config['database'].get('schema', 'raw')
        table_name = "raw_weather_api_response" if db_type == 'duckdb' else f"{schema}.raw_weather_api_response"
        
        # Extract current weather
        current = weather_data['current_weather']
        daily = weather_data['daily_forecast']
        
        # Prepare record
        record = {
            'location_name': weather_data['location_name'],
            'latitude': weather_data['latitude'],
            'longitude': weather_data['longitude'],
            'extracted_at': weather_data['extracted_at'],
            'current_temp': current.get('temperature_2m'),
            'current_humidity': current.get('relative_humidity_2m'),
            'current_precipitation': current.get('precipitation'),
            'weather_code': current.get('weather_code'),
            'wind_speed': current.get('wind_speed_10m'),
            'daily_temp_max': daily.get('temperature_2m_max', [None])[0] if daily.get('temperature_2m_max') else None,
            'daily_temp_min': daily.get('temperature_2m_min', [None])[0] if daily.get('temperature_2m_min') else None,
            'daily_precipitation': daily.get('precipitation_sum', [None])[0] if daily.get('precipitation_sum') else None,
            'api_response_json': json.dumps(weather_data['api_response'])
        }
        
        # Convert to DataFrame
        logger.info(f"DEBUG: Record data: {record}")
        df = pd.DataFrame([record])
        logger.info(f"DEBUG: Record dataframe: {df}")
        try:
            # Insert data
            logger.info(f"DEBUG: Record dataframe: {db_type}")
            if db_type == 'duckdb':
                # Use DuckDB directly - more reliable than pandas to_sql
                import duckdb
                db_path = self.config['database']['path']
                logger.info(f"DEBUG: Opening DuckDB at: {db_path}")
                logger.info(f"DEBUG: Record data: location={record['location_name']}, temp={record['current_temp']}")
                
                conn = duckdb.connect(db_path)
                # Get next ID value
                next_id = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM raw_weather_api_response").fetchone()[0]
                logger.info(f"DEBUG: Next ID will be: {next_id}")
                
                # Insert with explicit ID
                logger.info("DEBUG: Executing INSERT statement...")
                conn.execute("""
                    INSERT INTO raw_weather_api_response (
                        id, location_name, latitude, longitude, extracted_at,
                        current_temp, current_humidity, current_precipitation,
                        weather_code, wind_speed, daily_temp_max, daily_temp_min,
                        daily_precipitation, api_response_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, [
                    next_id,
                    record['location_name'],
                    record['latitude'],
                    record['longitude'],
                    record['extracted_at'],
                    record['current_temp'],
                    record['current_humidity'],
                    record['current_precipitation'],
                    record['weather_code'],
                    record['wind_speed'],
                    record['daily_temp_max'],
                    record['daily_temp_min'],
                    record['daily_precipitation'],
                    record['api_response_json']
                ])
                logger.info("DEBUG: INSERT completed successfully")
                conn.close()
            else:
                # Use pandas for other databases
                logger.info("DEBUG: INSERT completed with error")
                with self.engine.connect() as conn:
                    df.to_sql(
                        'raw_weather_api_response',
                        conn,
                        schema=schema,
                        if_exists='append',
                        index=False,
                        method='multi'
                    )
                    conn.commit()
            
            self.stats['records_inserted'] += 1
            logger.info(f"Loaded data for {record['location_name']} to {table_name}")
        except Exception as e:
            error_msg = str(e).lower()
            logger.error(f"DEBUG: Exception caught: {type(e).__name__}: {e}")
            logger.error(f"DEBUG: Full traceback:", exc_info=True)
            if 'duplicate' in error_msg or 'unique' in error_msg or 'constraint' in error_msg:
                logger.warning(f"Duplicate record for {record['location_name']} at {record['extracted_at']}")
            else:
                logger.error(f"Failed to load data for {record['location_name']}: {e}")
                self.stats['errors'] += 1
                raise
    
    def extract_and_load(self):
        """Main extraction and loading process"""
        logger.info("Starting weather data extraction")
        logger.info(f"Processing {len(self.config['locations'])} locations")
        
        # Ensure raw table exists
        self.create_raw_table_if_not_exists()
        
        # Process each location
        locations = self.config['locations']
        for location in locations:
            try:
                # Fetch data
                weather_data = self.fetch_weather_data(location)
                
                # Load to database
                self.load_to_raw_table(weather_data)
                
                self.stats['locations_processed'] += 1
                
            except Exception as e:
                logger.error(f"Error processing {location['name']}: {e}")
                self.stats['errors'] += 1
                # Continue with next location
                continue
        
        # Log summary
        logger.info("="*50)
        logger.info("Extraction Summary:")
        logger.info(f"  Locations processed: {self.stats['locations_processed']}/{len(locations)}")
        logger.info(f"  Records inserted: {self.stats['records_inserted']}")
        logger.info(f"  Errors: {self.stats['errors']}")
        logger.info("="*50)
        
        # Return success if at least some data was loaded
        return self.stats['records_inserted'] > 0


def main():
    """Main entry point"""
    try:
        # Initialize extractor
        extractor = WeatherDataExtractor()
        
        # Run extraction
        success = extractor.extract_and_load()
        
        if success:
            logger.info("Weather data extraction completed successfully")
            sys.exit(0)
        else:
            logger.error("Weather data extraction failed - no records inserted")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
