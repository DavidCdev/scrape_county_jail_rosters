"""
Export functionality for CSV and database output.
"""
import pandas as pd
from sqlalchemy import create_engine, Table, Column, String, Integer, Float, DateTime, MetaData
from sqlalchemy.exc import SQLAlchemyError
from typing import List, Dict, Optional
from datetime import datetime
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataExporter:
    """Handles export of booking records to CSV and database."""
    
    def __init__(self, db_url: Optional[str] = None, table_name: str = 'jail_rosters'):
        """
        Initialize exporter with database connection.
        
        Args:
            db_url: SQLAlchemy database URL (e.g., 'sqlite:///jail_data.db')
                   If None, only CSV export will be available
            table_name: Name of the database table
        """
        self.db_url = db_url
        self.table_name = table_name
        self.engine = None
        
        if db_url:
            try:
                self.engine = create_engine(db_url)
                logger.info(f"Database connection established: {db_url}")
            except Exception as e:
                logger.error(f"Failed to connect to database: {e}")
                self.engine = None
    
    def create_table_if_not_exists(self):
        """Create database table if it doesn't exist."""
        if not self.engine:
            return
        
        metadata = MetaData()
        
        # Define table structure
        Table(
            self.table_name,
            metadata,
            Column('id', Integer, primary_key=True, autoincrement=True),
            Column('booking_id', String(100)),
            Column('last_name', String(100)),
            Column('first_name', String(100)),
            Column('middle_name', String(100)),
            Column('date_of_birth', String(50)),
            Column('age', Integer),
            Column('gender', String(10)),
            Column('race', String(50)),
            Column('booking_date', String(50)),
            Column('release_date', String(50)),
            Column('charges', String(500)),
            Column('address', String(200)),
            Column('city', String(100)),
            Column('state', String(50)),
            Column('zip_code', String(20)),
            Column('phone', String(20)),
            Column('address_confidence', Float),
            Column('is_residential', Integer),  # SQLite doesn't have boolean
            Column('overall_confidence', Float),
            Column('scraped_at', DateTime),
            Column('exported_at', DateTime, default=datetime.now)
        )
        
        try:
            metadata.create_all(self.engine)
            logger.info(f"Table '{self.table_name}' created or already exists")
        except SQLAlchemyError as e:
            logger.error(f"Error creating table: {e}")
    
    def export_to_csv(self, records: List[Dict], filepath: str, ranked: bool = True):
        """
        Export records to CSV file.
        
        Args:
            records: List of booking record dictionaries
            filepath: Path to output CSV file
            ranked: If True, sort by overall_confidence descending
        """
        if not records:
            logger.warning("No records to export")
            return
        
        df = pd.DataFrame(records)
        
        # Sort by confidence if ranked
        if ranked and 'overall_confidence' in df.columns:
            df = df.sort_values('overall_confidence', ascending=False)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else '.', exist_ok=True)
        
        # Export to CSV
        df.to_csv(filepath, index=False, encoding='utf-8')
        logger.info(f"Exported {len(records)} records to {filepath}")
    
    def export_to_database(self, records: List[Dict], append: bool = True):
        """
        Export records to database.
        
        Args:
            records: List of booking record dictionaries
            append: If True, append to existing data; if False, replace
        """
        if not self.engine:
            logger.warning("Database connection not available")
            return
        
        if not records:
            logger.warning("No records to export")
            return
        
        # Create table if needed
        self.create_table_if_not_exists()
        
        # Prepare DataFrame
        df = pd.DataFrame(records)
        
        # Convert boolean to int for SQLite compatibility
        if 'is_residential' in df.columns:
            df['is_residential'] = df['is_residential'].astype(int)
        
        # Add export timestamp
        df['exported_at'] = datetime.now()
        
        try:
            if append:
                df.to_sql(self.table_name, self.engine, if_exists='append', index=False)
            else:
                df.to_sql(self.table_name, self.engine, if_exists='replace', index=False)
            
            logger.info(f"Exported {len(records)} records to database table '{self.table_name}'")
        except SQLAlchemyError as e:
            logger.error(f"Error exporting to database: {e}")
    
    def export(self, records: List[Dict], csv_path: Optional[str] = None, 
               ranked: bool = True, db_append: bool = True):
        """
        Export records to both CSV and database.
        
        Args:
            records: List of booking record dictionaries
            csv_path: Path to output CSV file (if None, no CSV export)
            ranked: If True, sort by overall_confidence descending
            db_append: If True, append to database; if False, replace
        """
        if csv_path:
            self.export_to_csv(records, csv_path, ranked)
        
        if self.engine:
            self.export_to_database(records, db_append)



