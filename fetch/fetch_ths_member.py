import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import time
from sqlalchemy import text

from utils.config import config
from utils.log_utils import get_logger
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, create_table_if_not_exists, upsert_df_to_postgres

logger = get_logger(__name__)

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
    engine = get_postgres_engine(config)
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
    logger.info("========== fetch_ths_member 开始 ==========")
    if not config.tushare_token or config.tushare_token == 'YOUR_TUSHARE_TOKEN':
        logger.error("Tushare token is not set or is invalid. Please set it in .env or config.py.")
        logger.info("========== fetch_ths_member 结束 ==========")
        return

    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Tushare API initialization failed. Exiting.")
        logger.info("========== fetch_ths_member 结束 ==========")
        return

    engine = init_db()
    ths_index_codes = get_ths_index_codes(engine)

    if not ths_index_codes:
        logger.error("No THS index codes found in '%s'. Cannot fetch THS member data. Exiting.", THS_INDEX_TABLE_NAME)
        logger.info("========== fetch_ths_member 结束 ==========")
        sys.exit(1)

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
        
        time.sleep(1)
    logger.info("========== fetch_ths_member 结束 ==========")


if __name__ == "__main__":
    fetch_and_store_ths_member()
