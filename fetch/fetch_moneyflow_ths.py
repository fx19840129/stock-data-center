import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
from datetime import datetime, timedelta

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres
from utils.log_utils import get_logger

logger = get_logger(__name__)


def fetch_and_save_moneyflow_ths(trade_date=None, ts_code=None, start_date=None, end_date=None):
    """
    Fetch moneyflow_ths data from Tushare and save to PostgreSQL.

    Args:
        trade_date (str): Specific trade date (YYYYMMDD) to fetch data for.
        ts_code (str): Specific stock code to fetch data for.
        start_date (str): Start date (YYYYMMDD) for a date range.
        end_date (str): End date (YYYYMMDD) for a date range.
    """
    logger.info("========== fetch_moneyflow_ths 开始 ==========")
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Tushare API 初始化失败")
        return
    engine = get_postgres_engine(config)
    table_name = 'moneyflow_ths'
    primary_keys = ['ts_code', 'trade_date']
    all_data = pd.DataFrame()

    if trade_date:
        logger.info("拉取 moneyflow_ths: trade_date=%s", trade_date)
        try:
            df = pro.moneyflow_ths(trade_date=trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_data = pd.concat([all_data, df], ignore_index=True)
                logger.info("已拉取 %d 条, trade_date=%s", len(df), trade_date)
            else:
                logger.info("无数据, trade_date=%s", trade_date)
        except Exception as e:
            logger.error("拉取失败 trade_date=%s: %s", trade_date, e, exc_info=True)

    elif start_date and end_date:
        logger.info("拉取 moneyflow_ths 日期范围: %s ~ %s", start_date, end_date)
        current_date = datetime.strptime(start_date, '%Y%m%d')
        end_dt = datetime.strptime(end_date, '%Y%m%d')

        while current_date <= end_dt:
            date_str = current_date.strftime('%Y%m%d')
            try:
                df = pro.moneyflow_ths(trade_date=date_str, ts_code=ts_code)
                if df is not None and not df.empty:
                    all_data = pd.concat([all_data, df], ignore_index=True)
                    logger.debug("已拉取 %s: %d 条", date_str, len(df))
                else:
                    logger.debug("无数据: %s", date_str)
            except Exception as e:
                logger.error("拉取 %s 失败: %s", date_str, e, exc_info=True)
            current_date += timedelta(days=1)

    else:
        logger.info("未指定日期，拉取昨日 moneyflow_ths")
        try:
            latest_trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
            logger.info("拉取交易日: %s", latest_trade_date)
            df = pro.moneyflow_ths(trade_date=latest_trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_data = pd.concat([all_data, df], ignore_index=True)
                logger.info("已拉取 %d 条, trade_date=%s", len(df), latest_trade_date)
            else:
                logger.warning("无数据 (可能非交易日): %s", latest_trade_date)
        except Exception as e:
            logger.error("拉取最新 moneyflow_ths 失败: %s", e, exc_info=True)

    if not all_data.empty:
        # Convert date column to datetime and then to YYYY-MM-DD format for PostgreSQL
        if 'trade_date' in all_data.columns:
            all_data['trade_date'] = pd.to_datetime(all_data['trade_date'])

        # Ensure all columns are lowercase for PostgreSQL compatibility
        all_data.columns = [col.lower() for col in all_data.columns]

        logger.info("待写入 %d 条到 %s", len(all_data), table_name)
        try:
            upsert_df_to_postgres(all_data, engine, table_name, primary_keys)
            logger.info("已写入 %d 条到 %s", len(all_data), table_name)
        except Exception as e:
            logger.error("写入 %s 失败: %s", table_name, e, exc_info=True)
    else:
        logger.info("无数据可写入")
    logger.info("========== fetch_moneyflow_ths 结束 ==========")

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
