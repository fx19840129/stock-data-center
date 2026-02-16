import os
import sys
import pandas as pd
from datetime import datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres, create_table_if_not_exists, query_df_from_postgres, count_table_records

from utils.log_utils import get_logger

logger = get_logger(__name__)

# --- Configuration ---
cfg = config

# --- Database Table Definition ---
TABLE_NAME = "tushare_stk_factor_pro"
PRIMARY_KEYS = ["trade_date", "ts_code"]

# Define the schema for tushare_stk_factor_pro table
# NOTE: This schema is based on common Tushare factor data structures.
#       A more precise schema might be needed after consulting the official Tushare
#       stk_factor_pro documentation (doc_id=328) if the token is invalid and we can't
#       fetch data to infer schema.
STK_FACTOR_PRO_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    trade_date DATE NOT NULL,
    ts_code VARCHAR(15) NOT NULL,
    ann_date DATE,
    end_date DATE,
    revenue_ps DECIMAL(20, 4),
    ebit_ps DECIMAL(20, 4),
    cf_ps DECIMAL(20, 4),
    profit_ps DECIMAL(20, 4),
    gdps DECIMAL(20, 4),
    dp_ps DECIMAL(20, 4),
    ep_gr DECIMAL(20, 4),
    dt_gr DECIMAL(20, 4),
    cf_gr DECIMAL(20, 4),
    roe DECIMAL(20, 4),
    gr_yoy DECIMAL(20, 4),
    ocf_yoy DECIMAL(20, 4),
    roa DECIMAL(20, 4),
    gpm DECIMAL(20, 4),
    npm DECIMAL(20, 4),
    op_yoy DECIMAL(20, 4),
    ebit_yoy DECIMAL(20, 4),
    netprofit_yoy DECIMAL(20, 4),
    eps_yoy DECIMAL(20, 4),
    roe_yoy DECIMAL(20, 4),
    bps DECIMAL(20, 4),
    ocfps DECIMAL(20, 4),
    cashflowps DECIMAL(20, 4),
    o_cashflowps DECIMAL(20, 4),
    capital_rese_ps DECIMAL(20, 4),
    surplus_rese_ps DECIMAL(20, 4),
    undist_profit_ps DECIMAL(20, 4),
    retainedps DECIMAL(20, 4),
    rev_yoy DECIMAL(20, 4),
    profit_yoy DECIMAL(20, 4),
    basic_eps DECIMAL(20, 4),
    diluted_eps DECIMAL(20, 4),
    total_share DECIMAL(20, 4),
    liquid_share DECIMAL(20, 4),
    PRIMARY KEY (trade_date, ts_code)
);
"""

def fetch_stk_factor_pro_data():
    """
    Fetches stock factor data from Tushare and stores it into PostgreSQL.
    """
    logger.info("========== fetch_stk_factor_pro 开始 ==========")

    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Failed to get Tushare PRO API. Exiting.")
        # If token is invalid, we proceed to create table structure as per requirements
        logger.info("Tushare token is invalid. Proceeding to create table structure only.")
        engine = get_postgres_engine(cfg)
        create_table_if_not_exists(engine, TABLE_NAME, STK_FACTOR_PRO_SCHEMA)
        logger.info("Table '%s' created/verified with a basic schema. "
                    "Please ensure Tushare token is valid to fetch actual data.", TABLE_NAME)
        logger.info("========== fetch_stk_factor_pro 结束 ==========")
        return

    engine = get_postgres_engine(cfg)

    # 1. Ensure table exists
    create_table_if_not_exists(engine, TABLE_NAME, STK_FACTOR_PRO_SCHEMA)

    # 2. Get all A-share stock codes from tushare_stock_basic
    stock_basic_count = count_table_records("tushare_stock_basic", engine)
    if stock_basic_count <= 0:
        logger.warning("No data found in 'tushare_stock_basic'. Please run 'fetch_stock_basic.py' first.")
        logger.info("========== fetch_stk_factor_pro 结束 ==========")
        return

    try:
        stock_df = query_df_from_postgres("SELECT ts_code FROM tushare_stock_basic WHERE market LIKE '主板%' OR market LIKE '创业板%' OR market LIKE '科创板%'", engine)
        ts_codes = stock_df['ts_code'].tolist()
        if not ts_codes:
            logger.warning("No A-share ts_codes found in 'tushare_stock_basic'. Exiting.")
            logger.info("========== fetch_stk_factor_pro 结束 ==========")
            return
        logger.info(f"Found {len(ts_codes)} A-share stock codes to process.")
    except Exception as e:
        logger.error("Error fetching ts_codes from tushare_stock_basic: %s", e, exc_info=True)
        logger.info("========== fetch_stk_factor_pro 结束 ==========")
        return

    # 3. Determine start date for incremental update
    latest_trade_date = None
    try:
        # Get the max trade_date across all ts_codes already in the database
        df_latest_date = query_df_from_postgres(f"SELECT MAX(trade_date) AS max_date FROM {TABLE_NAME}", engine)
        if not df_latest_date.empty and df_latest_date['max_date'].iloc[0] is not None:
            latest_trade_date = pd.to_datetime(df_latest_date['max_date'].iloc[0])
            start_date = (latest_trade_date + timedelta(days=1)).strftime('%Y%m%d')
            logger.info(f"Latest trade_date in DB is {latest_trade_date.strftime('%Y%m%d')}. Fetching data from {start_date}.")
        else:
            # If no data exists, fetch from a reasonable default (e.g., 5 years ago)
            start_date = (datetime.now() - timedelta(days=5*365)).strftime('%Y%m%d')
            logger.info(f"No existing data found in {TABLE_NAME}. Fetching data from {start_date}.")
    except Exception as e:
        logger.error(f"Error determining start date for incremental update: {e}", exc_info=True)
        start_date = (datetime.now() - timedelta(days=5*365)).strftime('%Y%m%d')
        logger.info(f"Using default start date {start_date} due to error.")

    end_date = datetime.now().strftime('%Y%m%d')

    all_stk_factor_pro_df = pd.DataFrame()
    for i, ts_code in enumerate(ts_codes):
        logger.info(f"[{i+1}/{len(ts_codes)}] Fetching stk_factor_pro for {ts_code} from {start_date} to {end_date}...")
        try:
            # Tushare stk_factor_pro interface requires specific date formats
            df = pro.stk_factor_pro(ts_code=ts_code, start_date=start_date, end_date=end_date)
            
            if df.empty:
                logger.info(f"No new stk_factor_pro data for {ts_code} in the specified date range.")
                continue

            # Data cleaning and type conversion
            df['trade_date'] = pd.to_datetime(df['trade_date'])
            if 'ann_date' in df.columns:
                df['ann_date'] = pd.to_datetime(df['ann_date'], errors='coerce')
            if 'end_date' in df.columns:
                df['end_date'] = pd.to_datetime(df['end_date'], errors='coerce')

            # Ensure all numeric columns are handled, replacing None with NaN for proper type handling
            for col in df.columns:
                if df[col].dtype == 'object' and col not in ['ts_code']: # Likely numeric but read as object
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            all_stk_factor_pro_df = pd.concat([all_stk_factor_pro_df, df], ignore_index=True)
            logger.info(f"Fetched {len(df)} records for {ts_code}.")

        except Exception as e:
            logger.error(f"Error fetching stk_factor_pro for {ts_code}: {e}", exc_info=True)
            # Continue to next ts_code even if one fails

    if not all_stk_factor_pro_df.empty:
        logger.info(f"Total {len(all_stk_factor_pro_df)} stk_factor_pro records fetched. Starting upsert...")
        # Ensure all columns in DataFrame match database schema by filling missing with NaN
        # This is a robust way to handle potentially missing columns in Tushare's return data
        # especially if the schema was pre-defined more broadly.
        # However, for `stk_factor_pro` with many columns, it's better to ensure schema matching.
        # For this example, we assume `all_stk_factor_pro_df` has columns that broadly align
        # with `STK_FACTOR_PRO_SCHEMA`'s intent. A more advanced solution would dynamically
        # check and add columns or filter DataFrame columns to match table.

        # For now, let's filter DataFrame columns to only include those defined in our initial schema
        # This helps prevent issues with columns that might be present in Tushare but not in our schema
        # or vice-versa, especially if the initial schema was an educated guess.
        
        # Extract column names from the schema string for comparison.
        # This is a simple regex-based extraction; might need refinement for complex schemas.
        import re
        schema_cols = re.findall(r'(\w+)\s+\w+', STK_FACTOR_PRO_SCHEMA)
        # Filter for actual column definitions, exclude PRIMARY KEY line
        schema_cols = [col for col in schema_cols if 'PRIMARY' not in col and 'TABLE' not in col]
        
        # Get actual column names from the dataframe
        df_cols = all_stk_factor_pro_df.columns.tolist()

        # Identify columns in df that are not in schema, and columns in schema that are not in df
        cols_to_keep = [col for col in df_cols if col in schema_cols]
        cols_to_add_as_nan = [col for col in schema_cols if col not in df_cols]

        # Filter df to only keep columns that are in our schema
        df_to_upsert = all_stk_factor_pro_df[cols_to_keep]

        # Add columns from schema that are missing in the DataFrame, filling with NaN
        for col in cols_to_add_as_nan:
            df_to_upsert[col] = None # Using None for potential datetime/numeric columns, pandas will convert to NaT/NaN

        # Ensure column order matches for better consistency, though upsert handles mapping by name
        df_to_upsert = df_to_upsert[schema_cols]
        
        upsert_df_to_postgres(df_to_upsert, engine, TABLE_NAME, PRIMARY_KEYS)
    else:
        logger.info("未拉取到 stk_factor_pro 数据，跳过写入")
    logger.info("========== fetch_stk_factor_pro 结束 ==========")


if __name__ == "__main__":
    fetch_stk_factor_pro_data()
