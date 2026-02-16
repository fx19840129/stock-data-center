import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import logging
import pandas as pd
from datetime import datetime, timedelta

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

TABLE_NAME = "moneyflow_cnt_ths"
PRIMARY_KEYS = ["ts_code", "trade_date"]

def fetch_and_upsert_moneyflow_cnt_ths(
    ts_code: str = None,
    trade_date: str = None,
    start_date: str = None,
    end_date: str = None
):
    """
    Fetch moneyflow_cnt_ths data from Tushare and upsert into PostgreSQL.

    Args:
        ts_code (str, optional): THS concept code. Defaults to None.
        trade_date (str, optional): Trade date in YYYYMMDD format. Defaults to None.
        start_date (str, optional): Start date in YYYYMMDD format. Defaults to None.
        end_date (str, optional): End date in YYYYMMDD format. Defaults to None.
    """
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logging.error("Failed to get Tushare API. Exiting.")
        return

    all_df = pd.DataFrame()

    try:
        if trade_date:
            logging.info(f"Fetching moneyflow_cnt_ths for trade_date: {trade_date}")
            df = pro.moneyflow_cnt_ths(trade_date=trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_df = pd.concat([all_df, df], ignore_index=True)
        elif start_date and end_date:
            logging.info(f"Fetching moneyflow_cnt_ths from {start_date} to {end_date}")
            current_date = datetime.strptime(start_date, "%Y%m%d")
            end_dt = datetime.strptime(end_date, "%Y%m%d")

            while current_date <= end_dt:
                date_str = current_date.strftime("%Y%m%d")
                logging.info(f"Fetching data for date: {date_str}")
                df = pro.moneyflow_cnt_ths(trade_date=date_str, ts_code=ts_code)
                if df is not None and not df.empty:
                    all_df = pd.concat([all_df, df], ignore_index=True)
                current_date += timedelta(days=1)
        else:
            # Fetch for the latest trade date if no date parameters are provided
            latest_trade_date = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
            logging.info(f"Fetching moneyflow_cnt_ths for latest trade_date: {latest_trade_date}")
            df = pro.moneyflow_cnt_ths(trade_date=latest_trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_df = pd.concat([all_df, df], ignore_index=True)

        if all_df.empty:
            logging.warning("No moneyflow_cnt_ths data fetched.")
            return

        # Ensure 'trade_date' is in datetime format for PostgreSQL
        all_df['trade_date'] = pd.to_datetime(all_df['trade_date'])

        logging.info(f"Successfully fetched {len(all_df)} records.")

        # Upsert data to PostgreSQL
        engine = get_postgres_engine(config)
        upsert_df_to_postgres(all_df, engine, TABLE_NAME, PRIMARY_KEYS)
        logging.info(f"Data successfully upserted into {TABLE_NAME}.")

    except Exception as e:
        logging.error(f"Error fetching or upserting moneyflow_cnt_ths data: {e}")

if __name__ == "__main__":
    # Example usage:
    # Fetch for a specific date
    # fetch_and_upsert_moneyflow_cnt_ths(trade_date="20231120")

    # Fetch for a date range
    # fetch_and_upsert_moneyflow_cnt_ths(start_date="20231101", end_date="20231105")

    # Fetch for a specific ts_code on a specific date
    # fetch_and_upsert_moneyflow_cnt_ths(trade_date="20231120", ts_code="885732.TI")

    # Fetch for the latest trade date (default behavior if no args)
    fetch_and_upsert_moneyflow_cnt_ths()
