#!/usr/bin/env python3
"""
[Pro Version] Fetch Stock Basic Information (doc_id=26)
-------------------------------------------------------
Features:
1. Fetches ALL stocks (Listed, Delisted, Paused).
2. Retrieves ALL available fields from Tushare.
3. Uses Upsert (On Conflict Update) to maintain data integrity.
4. Auto-creates table with proper schema.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time
import pandas as pd
import numpy as np
from sqlalchemy.dialects.postgresql import insert
from utils.config import config
from utils.db_utils import get_postgres_engine, create_table_if_not_exists
from utils.ts_utils import get_pro_api
from utils.log_utils import get_logger

logger = get_logger(__name__)

# 1. Define Table Schema (Matches Tushare Doc ID 26)
STOCK_BASIC_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_basic (
    ts_code VARCHAR(20) PRIMARY KEY,
    symbol VARCHAR(20),
    name VARCHAR(50),
    area VARCHAR(50),
    industry VARCHAR(50),
    fullname VARCHAR(200),
    enname VARCHAR(200),
    cnspell VARCHAR(50),
    market VARCHAR(20),
    exchange VARCHAR(20),
    curr_type VARCHAR(20),
    list_status VARCHAR(10),
    list_date VARCHAR(20),
    delist_date VARCHAR(20),
    is_hs VARCHAR(10)
);
"""

# 2. Define Fields to Fetch
FIELDS = (
    "ts_code,symbol,name,area,industry,fullname,enname,cnspell,"
    "market,exchange,curr_type,list_status,list_date,delist_date,is_hs"
)

def fetch_by_status(pro, status):
    """Fetch stocks by list_status (L=Listed, D=Delisted, P=Paused)."""
    logger.info("请求 stock_basic: list_status=%s", status)
    try:
        df = pro.stock_basic(exchange='', list_status=status, fields=FIELDS)
        logger.info("list_status=%s 返回 %d 条", status, len(df))
        return df
    except Exception as e:
        logger.error("获取 list_status=%s 失败: %s", status, e, exc_info=True)
        return pd.DataFrame()

def save_to_db(engine, df):
    """Upsert data into PostgreSQL."""
    if df.empty:
        return

    # Handle NaN values (Postgres doesn't like NaN in text fields)
    df = df.replace({np.nan: None})
    
    records = df.to_dict(orient='records')
    
    table_name = 'stock_basic'
    
    # SQLAlchemy Core Upsert
    from sqlalchemy import Table, MetaData
    metadata = MetaData()
    table = Table(table_name, metadata, autoload_with=engine)
    
    batch_size = 2000
    total = len(records)
    logger.info("开始 Upsert stock_basic，共 %d 条，batch_size=%d", total, batch_size)

    with engine.begin() as conn:
        for i in range(0, total, batch_size):
            batch = records[i : i + batch_size]
            stmt = insert(table).values(batch)
            update_dict = {c.name: c for c in stmt.excluded if c.name != 'ts_code'}
            do_update_stmt = stmt.on_conflict_do_update(
                index_elements=['ts_code'],
                set_=update_dict
            )
            conn.execute(do_update_stmt)
            logger.debug("已写入 %d/%d 条", min(i + batch_size, total), total)

    logger.info("stock_basic 表写入完成，共 %d 条", total)

def run():
    logger.info("========== fetch_stocks_basic 开始 ==========")
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Tushare API 初始化失败，退出")
        logger.info("========== fetch_stocks_basic 结束 ==========")
        return
    engine = get_postgres_engine(config)
    logger.info("数据库连接已建立")
    create_table_if_not_exists(engine, 'stock_basic', STOCK_BASIC_SCHEMA)
    logger.info("表 stock_basic 已检查/创建")

    all_dfs = []
    for status in ['L', 'P', 'D']:
        df = fetch_by_status(pro, status)
        if not df.empty:
            all_dfs.append(df)
        time.sleep(0.5)
    if not all_dfs:
        logger.warning("未获取到任何股票基础数据，退出")
        logger.info("========== fetch_stocks_basic 结束 ==========")
        return

    full_df = pd.concat(all_dfs, ignore_index=True)
    logger.info("合并后共 %d 条股票基础数据", len(full_df))
    save_to_db(engine, full_df)
    logger.info("========== fetch_stocks_basic 结束，合计 %d 条 ==========", len(full_df))


if __name__ == '__main__':
    run()
