import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
from datetime import datetime, timedelta
import logging

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler()])

def fetch_and_save_moneyflow_ths(trade_date=None, ts_code=None, start_date=None, end_date=None):
    """
    Fetch moneyflow_ths data from Tushare and save to PostgreSQL.

    Args:
        trade_date (str): Specific trade date (YYYYMMDD) to fetch data for.
        ts_code (str): Specific stock code to fetch data for.
        start_date (str): Start date (YYYYMMDD) for a date range.
        end_date (str): End date (YYYYMMDD) for a date range.
    """
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logging.error("Tushare API init failed.")
        return
    engine = get_postgres_engine(config)
    table_name = 'moneyflow_ths'
    primary_keys = ['ts_code', 'trade_date']
    all_data = pd.DataFrame()

    if trade_date:
        logging.info(f"Fetching moneyflow_ths for trade_date: {trade_date}")
        try:
            df = pro.moneyflow_ths(trade_date=trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_data = pd.concat([all_data, df], ignore_index=True)
                logging.info(f"Successfully fetched {len(df)} records for {trade_date}.")
            else:
                logging.info(f"No data fetched for trade_date: {trade_date}.")
        except Exception as e:
            logging.error(f"Error fetching moneyflow_ths for trade_date {trade_date}: {e}")

    elif start_date and end_date:
        logging.info(f"Fetching moneyflow_ths for date range: {start_date} to {end_date}")
        current_date = datetime.strptime(start_date, '%Y%m%d')
        end_dt = datetime.strptime(end_date, '%Y%m%d')

        while current_date <= end_dt:
            date_str = current_date.strftime('%Y%m%d')
            logging.info(f"Fetching data for {date_str}...")
            try:
                df = pro.moneyflow_ths(trade_date=date_str, ts_code=ts_code)
                if df is not None and not df.empty:
                    all_data = pd.concat([all_data, df], ignore_index=True)
                    logging.info(f"Successfully fetched {len(df)} records for {date_str}.")
                else:
                    logging.info(f"No data fetched for {date_str}.")
            except Exception as e:
                logging.error(f"Error fetching moneyflow_ths for {date_str}: {e}")
            current_date += timedelta(days=1)

    else: # Fetch latest data if no date parameters are provided
        logging.info("No specific date or range provided. Attempting to fetch the latest moneyflow_ths data.")
        try:
            # Tushare 'moneyflow_ths' requires trade_date. Fetch for yesterday.
            latest_trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
            logging.info(f"Fetching for latest trade date (yesterday): {latest_trade_date}")
            df = pro.moneyflow_ths(trade_date=latest_trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_data = pd.concat([all_data, df], ignore_index=True)
                logging.info(f"Successfully fetched {len(df)} records for {latest_trade_date}.")
            else:
                logging.warning(f"No data fetched for latest trade date: {latest_trade_date}. This might be a holiday or weekend.")
        except Exception as e:
            logging.error(f"Error fetching latest moneyflow_ths data: {e}")

    if not all_data.empty:
        # Convert date column to datetime and then to YYYY-MM-DD format for PostgreSQL
        if 'trade_date' in all_data.columns:
            all_data['trade_date'] = pd.to_datetime(all_data['trade_date'])

        # Ensure all columns are lowercase for PostgreSQL compatibility
        all_data.columns = [col.lower() for col in all_data.columns]

        logging.info(f"Total records to upsert: {len(all_data)}")
        try:
            upsert_df_to_postgres(all_data, engine, table_name, primary_keys)
            logging.info(f"Successfully upserted {len(all_data)} records into {table_name}.")
        except Exception as e:
            logging.error(f"Error upserting data into PostgreSQL table {table_name}: {e}")
    else:
        logging.info("No data to upsert.")

if __name__ == '__main__':
    # Example usage (can be modified or controlled via CLI args in a more complex script)
    # Fetch for a specific date
    # fetch_and_save_moneyflow_ths(trade_date='20240105')

    # Fetch for a date range
    # fetch_and_save_moneyflow_ths(start_date='20240101', end_date='20240105')

    # Fetch for a specific stock on a specific date
    # fetch_and_save_moneyflow_ths(trade_date='20240105', ts_code='000001.SZ')

    # Fetch latest (yesterday's) data if no arguments are provided
    fetch_and_save_moneyflow_ths()
