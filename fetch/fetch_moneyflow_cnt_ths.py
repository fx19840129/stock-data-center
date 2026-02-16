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
    logger.info("========== fetch_moneyflow_cnt_ths 开始 ==========")
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Tushare API 初始化失败")
        return

    all_df = pd.DataFrame()

    try:
        if trade_date:
            logger.info("拉取 moneyflow_cnt_ths: trade_date=%s", trade_date)
            df = pro.moneyflow_cnt_ths(trade_date=trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_df = pd.concat([all_df, df], ignore_index=True)
        elif start_date and end_date:
            logger.info("拉取 moneyflow_cnt_ths 日期范围: %s ~ %s", start_date, end_date)
            current_date = datetime.strptime(start_date, "%Y%m%d")
            end_dt = datetime.strptime(end_date, "%Y%m%d")
            while current_date <= end_dt:
                date_str = current_date.strftime("%Y%m%d")
                df = pro.moneyflow_cnt_ths(trade_date=date_str, ts_code=ts_code)
                if df is not None and not df.empty:
                    all_df = pd.concat([all_df, df], ignore_index=True)
                current_date += timedelta(days=1)
        else:
            latest_trade_date = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
            logger.info("拉取昨日 moneyflow_cnt_ths: %s", latest_trade_date)
            df = pro.moneyflow_cnt_ths(trade_date=latest_trade_date, ts_code=ts_code)
            if df is not None and not df.empty:
                all_df = pd.concat([all_df, df], ignore_index=True)

        if all_df.empty:
            logger.warning("未拉取到 moneyflow_cnt_ths 数据")
            logger.info("========== fetch_moneyflow_cnt_ths 结束 ==========")
            return

        all_df['trade_date'] = pd.to_datetime(all_df['trade_date'])
        logger.info("共拉取 %d 条", len(all_df))

        engine = get_postgres_engine(config)
        upsert_df_to_postgres(all_df, engine, TABLE_NAME, PRIMARY_KEYS)
        logger.info("已写入表 %s，共 %d 条", TABLE_NAME, len(all_df))
    except Exception as e:
        logger.error("拉取或写入 moneyflow_cnt_ths 失败: %s", e, exc_info=True)
    logger.info("========== fetch_moneyflow_cnt_ths 结束 ==========")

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
