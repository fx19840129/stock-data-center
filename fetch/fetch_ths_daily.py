import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import argparse
import logging
from datetime import datetime, timedelta

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

TABLE_NAME = 'ths_daily'
PRIMARY_KEYS = ['ts_code', 'trade_date']

def fetch_and_save_ths_daily(trade_date=None, start_date=None, end_date=None, ts_code=None):
    """
    Fetches ths_daily data from Tushare and upserts it into PostgreSQL.

    Args:
        trade_date (str): Specific trade date (YYYYMMDD).
        start_date (str): Start date for a date range (YYYYMMDD).
        end_date (str): End date for a date range (YYYYMMDD).
        ts_code (str): Specific Tushare code for the sector/concept.
    """
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Tushare API init failed.")
        return
    engine = get_postgres_engine(config)
    df = None

    try:
        if trade_date:
            logger.info(f"Fetching ths_daily for trade_date: {trade_date}, ts_code: {ts_code if ts_code else 'all'}")
            df = pro.ths_daily(trade_date=trade_date, ts_code=ts_code)
        elif start_date and end_date:
            logger.info(f"Fetching ths_daily for date range: {start_date} to {end_date}, ts_code: {ts_code if ts_code else 'all'}")
            df = pro.ths_daily(start_date=start_date, end_date=end_date, ts_code=ts_code)
        else:
            logger.info(f"No specific date or date range provided. Fetching for yesterday's data.")
            # Fetch for yesterday if no date is specified
            yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
            df = pro.ths_daily(trade_date=yesterday, ts_code=ts_code)
            logger.info(f"Fetched for yesterday: {yesterday}, ts_code: {ts_code if ts_code else 'all'}")


        if df is not None and not df.empty:
            logger.info(f"Successfully fetched {len(df)} records for ths_daily.")
            # Convert trade_date to datetime if it's not already, before upserting
            if 'trade_date' in df.columns:
                df['trade_date'] = df['trade_date'].apply(lambda x: datetime.strptime(x, '%Y%m%d').date() if isinstance(x, str) else x)
            
            upsert_df_to_postgres(df, engine, TABLE_NAME, PRIMARY_KEYS)
            logger.info(f"Successfully upserted {len(df)} records into {TABLE_NAME}.")
        else:
            logger.info("No data fetched from Tushare for ths_daily with the given parameters.")

    except Exception as e:
        logger.error(f"Error fetching or saving ths_daily data: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Fetch ths_daily data from Tushare and save to PostgreSQL.')
    parser.add_argument('--trade_date', type=str, help='Specify a single trade date (YYYYMMDD).')
    parser.add_argument('--start_date', type=str, help='Specify a start date for a range (YYYYMMDD).')
    parser.add_argument('--end_date', type=str, help='Specify an end date for a range (YYYYMMDD).')
    parser.add_argument('--ts_code', type=str, help='Optional: Specify a Tushare code (e.g., "881101.TI") to fetch data for a specific sector/concept.')

    args = parser.parse_args()

    # Basic validation for date parameters
    if args.trade_date and (args.start_date or args.end_date):
        logger.error("Cannot specify both --trade_date and a date range (--start_date/--end_date). Please choose one.")
        sys.exit(1)
    if (args.start_date and not args.end_date) or (not args.start_date and args.end_date):
        logger.error("If specifying a date range, both --start_date and --end_date must be provided.")
        sys.exit(1)
    
    # If no date parameters are provided, fetch for yesterday by default
    if not args.trade_date and not args.start_date and not args.end_date:
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        logger.info(f"No date parameters provided. Fetching data for yesterday: {yesterday}")
        args.trade_date = yesterday

    fetch_and_save_ths_daily(
        trade_date=args.trade_date,
        start_date=args.start_date,
        end_date=args.end_date,
        ts_code=args.ts_code
    )