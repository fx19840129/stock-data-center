#!/usr/bin/env python3
"""
[Doc ID: 26] Fetch Trade Calendar (trade_cal)
---------------------------------------------
Retrieves trading calendar from Tushare.
Key for backtesting: determines valid trading days.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time
import argparse
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from sqlalchemy.dialects.postgresql import insert

from utils.config import config
from utils.db_utils import get_postgres_engine, create_table_if_not_exists
from utils.ts_utils import get_pro_api
from utils.log_utils import get_logger

logger = get_logger(__name__)

# Table Schema (Matches doc_id=26)
TRADE_CAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS trade_cal (
    exchange VARCHAR(10) NOT NULL,
    cal_date VARCHAR(8) NOT NULL,
    is_open INT,
    pretrade_date VARCHAR(8),
    PRIMARY KEY (exchange, cal_date)
);
"""

def fetch_calendar(pro, start_date, end_date):
    """Fetch calendar for SSE (Standard A-share calendar)."""
    logger.info("请求 Tushare 交易日历: exchange=SSE, start_date=%s, end_date=%s", start_date, end_date)
    try:
        df = pro.trade_cal(
            exchange='SSE',
            start_date=start_date,
            end_date=end_date
        )
        logger.info("Tushare 返回 %d 条交易日历记录", len(df))
        return df
    except Exception as e:
        logger.error("获取交易日历失败: %s", e, exc_info=True)
        return pd.DataFrame()

def save_to_db(engine, df):
    """Upsert calendar data."""
    if df.empty:
        logger.warning("无交易日历数据，跳过写入")
        return

    if 'exchange' not in df.columns:
        df['exchange'] = 'SSE'

    records = df.to_dict(orient='records')
    logger.info("开始写入 trade_cal 表，共 %d 条", len(records))

    from sqlalchemy import Table, MetaData
    metadata = MetaData()
    table = Table('trade_cal', metadata, autoload_with=engine)

    with engine.begin() as conn:
        stmt = insert(table).values(records)
        do_update_stmt = stmt.on_conflict_do_update(
            index_elements=['exchange', 'cal_date'],
            set_={c.name: c for c in stmt.excluded if c.name not in ['exchange', 'cal_date']}
        )
        conn.execute(do_update_stmt)

    logger.info("trade_cal 表写入完成，共 %d 条", len(records))

def run():
    logger.info("========== fetch_trade_cal 开始 ==========")
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Tushare API 初始化失败，退出")
        return
    engine = get_postgres_engine(config)
    logger.info("数据库连接已建立")
    create_table_if_not_exists(engine, 'trade_cal', TRADE_CAL_SCHEMA)
    logger.info("表 trade_cal 已检查/创建")

    start_date = '19901219'
    end_date = (datetime.now() + timedelta(days=365)).strftime('%Y%m%d')
    logger.info("拉取日期范围: %s ~ %s", start_date, end_date)

    df = fetch_calendar(pro, start_date, end_date)
    save_to_db(engine, df)
    logger.info("========== fetch_trade_cal 结束 ==========")


if __name__ == '__main__':
    run()
