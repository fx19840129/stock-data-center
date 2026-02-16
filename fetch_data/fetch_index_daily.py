import os
import sys
import pandas as pd
from datetime import datetime, timedelta
import time
import logging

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
TABLE_NAME = 'tushare_index_daily'
PRIMARY_KEYS = ['ts_code', 'trade_date']

# Table schema definition as per requirements
TABLE_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    ts_code VARCHAR(20) NOT NULL,
    trade_date VARCHAR(8) NOT NULL,
    close NUMERIC(20, 4),
    open NUMERIC(20, 4),
    high NUMERIC(20, 4),
    low NUMERIC(20, 4),
    pre_close NUMERIC(20, 4),
    change NUMERIC(20, 4),
    pct_chg NUMERIC(20, 4),
    vol NUMERIC(20, 4),
    amount NUMERIC(20, 4),
    PRIMARY KEY (ts_code, trade_date)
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

def fetch_and_store_index_daily():
    """
    Fetches daily index data for various indices and stores them into PostgreSQL.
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

    logger.info("Fetching basic index list from Tushare...")
    try:
        # Get a list of major stock market indices (e.g., CSI, SSE, SZSE)
        # Tushare index_basic has 'market' (SSE, SZSE, CSI) and 'market_type' (E/L/S/G/C for Exchange/Local/Share/Global/Concept)
        # Using market_type='C' for concept indices is wrong here, it's for `fetch_ths_index.py`.
        # For general market indices, we can fetch all and then filter, or specifically query by 'market'
        # Let's query all indices first and then filter for relevant ones.
        # However, the requirement for fetch_index_daily.py is just "获取所有指数的 `ts_code` 列表"
        # pro.index_basic() without parameters will fetch all kinds of indices.
        # It's better to filter to only include major market indices if not explicitly stated otherwise.
        # Let's assume we want major stock market indices, not commodities, etc.
        # Common choices: market='CSI' (中证), market='SSE' (上交所), market='SZSE' (深交所)
        index_list_df = pro.index_basic(market='CSI') # 中证指数
        index_list_df = pd.concat([index_list_df, pro.index_basic(market='SSE')]) # 上交所指数
        index_list_df = pd.concat([index_list_df, pro.index_basic(market='SZSE')]) # 深交所指数
        index_list_df.drop_duplicates(subset=['ts_code'], inplace=True)
        
        if index_list_df.empty:
            logger.warning("No index basic information fetched. Skipping daily index data fetching.")
            return

        index_codes = index_list_df['ts_code'].tolist()
        logger.info(f"Successfully fetched {len(index_codes)} index codes.")

        for i, index_code in enumerate(index_codes):
            logger.info(f"({i+1}/{len(index_codes)}) Fetching daily data for index: {index_code}")
            try:
                # Fetch all historical data for each index. upsert_df_to_postgres will handle updates.
                # '20000101' is a safe start date for most Tushare data.
                df = pro.index_daily(ts_code=index_code, start_date='20000101') 
                
                if df is not None and not df.empty:
                    # Ensure all required columns are present and data types are correct
                    numeric_cols = ['close', 'open', 'high', 'low', 'pre_close', 'change', 'pct_chg', 'vol', 'amount']
                    for col in numeric_cols:
                        if col in df.columns:
                            df[col] = pd.to_numeric(df[col], errors='coerce')
                    
                    df.fillna(0, inplace=True) # Fill NaN with 0 for numeric columns before upsert
                    
                    upsert_df_to_postgres(df, engine, TABLE_NAME, PRIMARY_KEYS)
                    logger.info(f"Successfully stored {len(df)} records for {index_code}.")
                else:
                    logger.info(f"No daily data fetched for index: {index_code}.")
            except Exception as e:
                logger.error(f"Error fetching or storing daily data for {index_code}: {e}", exc_info=True)
            
            # Apply rate limiting
            time.sleep(1) # Sleep for 1 second to respect API limits

    except Exception as e:
        logger.error(f"Error fetching index basic list: {e}", exc_info=True)

if __name__ == "__main__":
    fetch_and_store_index_daily()
