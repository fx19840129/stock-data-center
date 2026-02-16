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
    print(f"Fetching trade calendar ({start_date} - {end_date})...")
    try:
        # Default exchange='SSE' covers A-share market holidays
        df = pro.trade_cal(
            exchange='SSE', 
            start_date=start_date, 
            end_date=end_date
        )
        print(f"Fetched {len(df)} records.")
        return df
    except Exception as e:
        print(f"Error fetching calendar: {e}")
        return pd.DataFrame()

def save_to_db(engine, df):
    """Upsert calendar data."""
    if df.empty: return

    # Ensure exchange column exists (API returns it usually as 'SSE')
    if 'exchange' not in df.columns:
        df['exchange'] = 'SSE'

    records = df.to_dict(orient='records')
    
    # SQLAlchemy Core Upsert
    from sqlalchemy import Table, MetaData
    metadata = MetaData()
    table = Table('trade_cal', metadata, autoload_with=engine)
    
    with engine.begin() as conn:
        stmt = insert(table).values(records)
        # Update is_open/pretrade_date on conflict
        do_update_stmt = stmt.on_conflict_do_update(
            index_elements=['exchange', 'cal_date'],
            set_={c.name: c for c in stmt.excluded if c.name not in ['exchange', 'cal_date']}
        )
        conn.execute(do_update_stmt)
        
    print(f"Successfully saved {len(records)} calendar entries.")

def run():
    # Init
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    engine = get_postgres_engine(config)
    create_table_if_not_exists(engine, 'trade_cal', TRADE_CAL_SCHEMA)
    
    # Range: 1990-12-19 (A-share start) to Today + 1 Year
    start_date = '19901219'
    end_date = (datetime.now() + timedelta(days=365)).strftime('%Y%m%d')
    
    df = fetch_calendar(pro, start_date, end_date)
    save_to_db(engine, df)

if __name__ == '__main__':
    run()
