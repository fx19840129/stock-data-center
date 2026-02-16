import os
import sys
import pandas as pd
import time
import logging
from sqlalchemy import text

# Configure logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

# Add parent directories to sys.path to import config and db_utils
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from ts_utils import get_pro_api
from config import config, PostgresConfig
from db_utils import ensure_database_exists, create_table_if_not_exists, get_postgres_engine, upsert_df_to_postgres

# --- Configuration ---
TABLE_NAME = 'tushare_ths_member'
PRIMARY_KEYS = ['ts_code', 'member_code', 'in_date']
THS_INDEX_TABLE_NAME = 'tushare_ths_index' # Dependency table

# Table schema definition as per requirements
TABLE_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    ts_code VARCHAR(20) NOT NULL,
    member_code VARCHAR(20) NOT NULL,
    in_date VARCHAR(8) NOT NULL,
    out_date VARCHAR(8),
    PRIMARY KEY (ts_code, member_code, in_date)
);
"""

def init_db():
    """Initializes the database and returns the SQLAlchemy engine."""
    pg_config = PostgresConfig()
    if not ensure_database_exists(pg_config):
        logger.error("Failed to ensure database exists. Exiting.")
        sys.exit(1)
    
    engine = get_postgres_engine(pg_config)
    create_table_if_not_exists(engine, TABLE_NAME, TABLE_SCHEMA)
    return engine

def get_ths_index_codes(engine):
    """
    Retrieves a list of THS concept index ts_codes from the database.
    """
    logger.info(f"Attempting to retrieve THS index codes from {THS_INDEX_TABLE_NAME}...")
    try:
        with engine.connect() as conn:
            # Check if the table exists
            result = conn.execute(
                text("SELECT 1 FROM information_schema.tables WHERE table_name = :table_name"),
                {'table_name': THS_INDEX_TABLE_NAME}
            )
            if result.fetchone() is None:
                logger.warning(f"Dependency table '{THS_INDEX_TABLE_NAME}' does not exist.")
                return []

            # Query the ts_code from the table
            query = f"SELECT ts_code FROM {THS_INDEX_TABLE_NAME};"
            df = pd.read_sql(query, conn)
            
            if df.empty:
                logger.warning(f"Table '{THS_INDEX_TABLE_NAME}' is empty. No THS index codes to process.")
                return []
            
            index_codes = df['ts_code'].tolist()
            logger.info(f"Successfully retrieved {len(index_codes)} THS index codes.")
            return index_codes
    except Exception as e:
        logger.error(f"Error retrieving THS index codes from '{THS_INDEX_TABLE_NAME}': {e}", exc_info=True)
        return []

def fetch_and_store_ths_member():
    """
    Fetches THS concept member data based on existing THS index codes
    and stores them into PostgreSQL.
    """
    token = config.tushare_token
    http_url = config.tushare_http_url

    if not token or token == 'YOUR_TUSHARE_TOKEN':
        logger.error("Tushare token is not set or is invalid. Please set it in .env or config.py.")
        return

    pro = get_pro_api(token, http_url)
    if pro is None:
        logger.error("Tushare API initialization failed. Exiting.")
        return

    engine = init_db()
    ths_index_codes = get_ths_index_codes(engine)

    if not ths_index_codes:
        logger.error(f"No THS index codes found in '{THS_INDEX_TABLE_NAME}'. Cannot fetch THS member data. Exiting.")
        sys.exit(1) # Terminate as per requirement

    logger.info(f"Starting to fetch THS member data for {len(ths_index_codes)} concept indices.")

    for i, index_code in enumerate(ths_index_codes):
        logger.info(f"({i+1}/{len(ths_index_codes)}) Fetching members for THS concept: {index_code}")
        try:
            df = pro.ths_member(ts_code=index_code)
            
            if df is not None and not df.empty:
                # Fill NaN in 'out_date' with None (or suitable for VARCHAR)
                # Tushare returns empty string for None, which pandas reads as NaN
                # Ensure 'out_date' is string type or can be null
                if 'out_date' in df.columns:
                    df['out_date'] = df['out_date'].replace({0: None, '': None}).astype(str).replace({'None': None})

                upsert_df_to_postgres(df, engine, TABLE_NAME, PRIMARY_KEYS)
                logger.info(f"Successfully stored {len(df)} records for THS concept {index_code}.")
            else:
                logger.info(f"No member data fetched for THS concept: {index_code}.")
        except Exception as e:
            logger.error(f"Error fetching or storing THS member data for {index_code}: {e}", exc_info=True)
        
        # Apply rate limiting
        time.sleep(1) # Sleep for 1 second to respect API limits

if __name__ == "__main__":
    fetch_and_store_ths_member()
