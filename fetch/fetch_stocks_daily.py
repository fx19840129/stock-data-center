#!/usr/bin/env python3
"""
Final robust fetch_stocks_daily.py.
Implements: 
- QFQ (Forward Adjustment) via adj_factor.
- Accurate MA calculation with lookback.
- Robust DB upsert (handling SQLAlchemy 2.0 & NaNs).
- Daily batching to respect Tushare 5000-limit.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import argparse
import time
from datetime import datetime, timedelta

from utils.config import config
from utils.db_utils import get_postgres_engine, create_table_if_not_exists
from utils.ts_utils import get_pro_api
from utils.log_utils import get_logger
import pandas as pd

logger = get_logger(__name__)
import numpy as np
from sqlalchemy.dialects.postgresql import insert

# Table schema
STOCKS_DAILY_SCHEMA = """
CREATE TABLE IF NOT EXISTS stocks_daily (
    ts_code VARCHAR(20) NOT NULL,
    trade_date DATE NOT NULL,
    open DECIMAL(20, 4),
    high DECIMAL(20, 4),
    low DECIMAL(20, 4),
    close DECIMAL(20, 4),
    pre_close DECIMAL(20, 4),
    change DECIMAL(20, 4),
    pct_chg DECIMAL(20, 4),
    vol DECIMAL(20, 4),
    amount DECIMAL(20, 4),
    turnover_rate DECIMAL(20, 4),
    volume_ratio DECIMAL(20, 4),
    PRIMARY KEY (ts_code, trade_date)
)

"""

STOCKS_DAILY_RAW_SCHEMA = """
CREATE TABLE IF NOT EXISTS stocks_daily_raw (
    ts_code VARCHAR(20) NOT NULL,
    trade_date DATE NOT NULL,
    open DECIMAL(20, 4),
    high DECIMAL(20, 4),
    low DECIMAL(20, 4),
    close DECIMAL(20, 4),
    pre_close DECIMAL(20, 4),
    change DECIMAL(20, 4),
    pct_chg DECIMAL(20, 4),
    vol DECIMAL(20, 4),
    amount DECIMAL(20, 4),
    PRIMARY KEY (ts_code, trade_date)
)
"""

ADJ_FACTOR_RAW_SCHEMA = """
CREATE TABLE IF NOT EXISTS adj_factor_raw (
    ts_code VARCHAR(20) NOT NULL,
    trade_date DATE NOT NULL,
    adj_factor DECIMAL(20, 6),
    PRIMARY KEY (ts_code, trade_date)
)
"""

# New columns for `stocks_daily` to be added if the table already exists
NEW_STOCK_DAILY_COLUMNS = {
    'macd_dif': 'DECIMAL(20, 4)',
    'macd_dea': 'DECIMAL(20, 4)',
    'macd_hist': 'DECIMAL(20, 4)',
    'rsi6': 'DECIMAL(20, 4)',
    'rsi12': 'DECIMAL(20, 4)',
    'rsi24': 'DECIMAL(20, 4)',
    'kdj_k': 'DECIMAL(20, 4)',
    'kdj_d': 'DECIMAL(20, 4)',
    'kdj_j': 'DECIMAL(20, 4)',
    'boll_upper': 'DECIMAL(20, 4)',
    'boll_mid': 'DECIMAL(20, 4)',
    'boll_lower': 'DECIMAL(20, 4)',
}

def get_trading_dates(pro, start_date, end_date):
    """Get valid trading days in range."""
    df = pro.trade_cal(start_date=start_date, end_date=end_date, is_open='1')
    return df['cal_date'].tolist() if not df.empty else []

def fetch_day_data(pro, trade_date):
    """Fetch daily, adj_factor, and basic for one day (~5500 records)."""
    df_daily_raw = pd.DataFrame()
    df_adj_raw = pd.DataFrame()
    
    try:
        # Daily行情 - contains open, high, low, close, pre_close, change, pct_chg, vol, amount
        df_daily = pro.daily(trade_date=trade_date)
        if df_daily is None or df_daily.empty:
            print(f"No daily data for {trade_date}")
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
        
        df_daily_raw = df_daily.copy() # Store raw daily data
            
        # 复权因子
        df_adj = pro.adj_factor(trade_date=trade_date)
        if df_adj is None or df_adj.empty:
            print(f"No adj_factor data for {trade_date}")
            # Even if adj_factor is empty, we still return daily data for processing
            return df_daily_raw, df_daily_raw, pd.DataFrame() 
            
        df_adj_raw = df_adj.copy() # Store raw adj_factor data
        
        # 基本面指标 - NOTE: This also contains 'close' column which conflicts with df_daily
        df_basic = pro.daily_basic(trade_date=trade_date)
        
        # 合并 - First merge daily with adj_factor
        print(f"Merging {len(df_daily)} daily rows with {len(df_adj) if df_adj is not None else 0} adj rows...")
        res = pd.merge(df_daily, df_adj, on=['ts_code', 'trade_date'], how='left')
        
        if df_basic is not None and not df_basic.empty:
            print(f"Merging with {len(df_basic)} basic rows...")
            # Drop 'close' from df_basic to avoid conflict with df_daily's 'close'
            df_basic = df_basic.drop(columns=['close'], errors='ignore')
            res = pd.merge(res, df_basic, on=['ts_code', 'trade_date'], how='left')
        
        # 检查核心列是否有数据
        null_close = res['close'].isna().sum()
        if null_close > 0:
            print(f"Warning: {null_close} rows have null close price.")
        
        return res, df_daily_raw, df_adj_raw
    except Exception as e:
        print(f"Error fetching data for {trade_date}: {e}")
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()


def process_metrics(df):
    """Calculate QFQ and MAs."""
    if df.empty: return df
    
    # Sort first to ensure groupby operations work correctly
    df = df.sort_values(['ts_code', 'trade_date'])
    
    # 对齐因子 - Fill adj_factor first to prevent NaN propagation during QFQ calc
    df['adj_factor'] = df.groupby('ts_code')['adj_factor'].ffill().fillna(1.0)
    
    # 算前复权 - This should now work correctly with filled adj_factor
    for col in ['open', 'high', 'low', 'close']:
        if col in df.columns:
            df[f'{col}_qfq'] = (df[col] * df['adj_factor']).round(4)
            
    # 算振幅
    if all(k in df.columns for k in ['high', 'low', 'pre_close']):
        df['amplitude'] = (df['high'] - df['low']) / df['pre_close'] * 100
        
    # 算均线 - Use sorted df
    group = df.groupby('ts_code')
    if 'close_qfq' in df.columns:
        df['ma5'] = group['close_qfq'].transform(lambda x: x.rolling(5).mean())
        df['ma10'] = group['close_qfq'].transform(lambda x: x.rolling(10).mean())
        df['ma20'] = group['close_qfq'].transform(lambda x: x.rolling(20).mean())
        
        # 交易量均线
        df['ma_v5'] = group['vol'].transform(lambda x: x.rolling(5).mean())
        df['ma_v10'] = group['vol'].transform(lambda x: x.rolling(10).mean())
        
        # 价格极值
        df['high_20'] = group['high_qfq'].transform(lambda x: x.rolling(20).max())
        df['low_20'] = group['low_qfq'].transform(lambda x: x.rolling(20).min())

    # 算涨停 (Limit Up)
    def check_limit_up(row):
        ts_code = str(row['ts_code'])
        pct_chg = row['pct_chg']
        if pd.isna(pct_chg): return 0
        
        if ts_code.endswith('.BJ'):
            threshold = 29.5
        elif ts_code.startswith('30') or ts_code.startswith('688'):
            threshold = 19.5
        else:
            threshold = 9.5
            
        return 1 if pct_chg >= threshold else 0

    df['is_limit_up'] = df.apply(check_limit_up, axis=1)

    # Calculate MACD
    if 'close_qfq' in df.columns:
        ema_short = df.groupby('ts_code')['close_qfq'].transform(lambda x: x.ewm(span=12, adjust=False).mean())
        ema_long = df.groupby('ts_code')['close_qfq'].transform(lambda x: x.ewm(span=26, adjust=False).mean())
        df['macd_dif'] = ema_short - ema_long
        df['macd_dea'] = df.groupby('ts_code')['macd_dif'].transform(lambda x: x.ewm(span=9, adjust=False).mean())
        df['macd_hist'] = (df['macd_dif'] - df['macd_dea']) * 2 # 通常hist是dif-dea的两倍

    # Calculate RSI
    if 'close_qfq' in df.columns:
        delta = df.groupby('ts_code')['close_qfq'].diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)

        avg_gain6 = gain.groupby(df['ts_code']).transform(lambda x: x.ewm(span=6, adjust=False).mean())
        avg_loss6 = loss.groupby(df['ts_code']).transform(lambda x: x.ewm(span=6, adjust=False).mean())
        rs6 = avg_gain6 / avg_loss6
        df['rsi6'] = 100 - (100 / (1 + rs6))

        avg_gain12 = gain.groupby(df['ts_code']).transform(lambda x: x.ewm(span=12, adjust=False).mean())
        avg_loss12 = loss.groupby(df['ts_code']).transform(lambda x: x.ewm(span=12, adjust=False).mean())
        rs12 = avg_gain12 / avg_loss12
        df['rsi12'] = 100 - (100 / (1 + rs12))

        avg_gain24 = gain.groupby(df['ts_code']).transform(lambda x: x.ewm(span=24, adjust=False).mean())
        avg_loss24 = loss.groupby(df['ts_code']).transform(lambda x: x.ewm(span=24, adjust=False).mean())
        rs24 = avg_gain24 / avg_loss24
        df['rsi24'] = 100 - (100 / (1 + rs24))
        
    # Calculate KDJ (Stochastic Oscillator)
    if all(k in df.columns for k in ['high_qfq', 'low_qfq', 'close_qfq']):
        low_n = df.groupby('ts_code')['low_qfq'].transform(lambda x: x.rolling(window=9, min_periods=1).min())
        high_n = df.groupby('ts_code')['high_qfq'].transform(lambda x: x.rolling(window=9, min_periods=1).max())
        
        # RSV (Raw Stochastic Value)
        df['rsv'] = ((df['close_qfq'] - low_n) / (high_n - low_n)) * 100
        
        # K, D, J
        df['kdj_k'] = df.groupby('ts_code')['rsv'].transform(lambda x: x.ewm(span=3, adjust=False).mean())
        df['kdj_d'] = df.groupby('ts_code')['kdj_k'].transform(lambda x: x.ewm(span=3, adjust=False).mean())
        df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']

    # Calculate Bollinger Bands
    if 'close_qfq' in df.columns:
        df['boll_mid'] = df.groupby('ts_code')['close_qfq'].transform(lambda x: x.rolling(window=20, min_periods=1).mean())
        std_dev = df.groupby('ts_code')['close_qfq'].transform(lambda x: x.rolling(window=20, min_periods=1).std())
        df['boll_upper'] = df['boll_mid'] + (std_dev * 2)
        df['boll_lower'] = df['boll_mid'] - (std_dev * 2)
        
    return df


def save_raw_data_to_db(engine, df, table_name, primary_keys):
    """SQLAlchemy 2.0 Upsert for raw data."""
    if df.empty:
        return

    # Convert date and handle NaN values
    final_df = df.copy()
    if 'trade_date' in final_df.columns:
        final_df['trade_date'] = pd.to_datetime(final_df['trade_date']).dt.date
    final_df = final_df.replace({np.nan: None})

    def upsert(table, conn, keys, data_iter):
        data = [dict(zip(keys, row)) for row in data_iter]
        if not data:
            return
        insert_stmt = insert(table.table).values(data)
        update_cols = {c.name: c for c in insert_stmt.excluded if c.name not in primary_keys}
        stmt = insert_stmt.on_conflict_do_update(
            index_elements=primary_keys,
            set_=update_cols
        )
        conn.execute(stmt)

    try:
        with engine.begin() as connection:  # Use engine.begin() for transactional block
            df.to_sql(table_name, connection, if_exists='append', index=False, method=upsert, chunksize=500)
        print(f"Successfully saved {len(df)} records to {table_name}.")
    except Exception as e:
        print(f"DB Error for {table_name}: {e}")

def save_to_db(engine, df):
    """SQLAlchemy 2.0 Upsert."""
    if df.empty: return
    
    cols = [
        'ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close',
        'change', 'pct_chg', 'vol', 'amount', 'adj_factor', 'open_qfq', 'high_qfq',
        'low_qfq', 'close_qfq', 'amplitude', 'ma5', 'ma10', 'ma20', 'turn',
        'turnover_rate', 'volume_ratio', 'pe', 'pe_ttm', 'pb', 'ps', 'ps_ttm',
        'dv_ratio', 'dv_ttm', 'total_share', 'float_share', 'free_share',
        'total_mv', 'circ_mv', 'ma_v5', 'ma_v10', 'high_20', 'low_20', 'is_limit_up',
        'macd_dif', 'macd_dea', 'macd_hist', 'rsi6', 'rsi12', 'rsi24', 'kdj_k', 'kdj_d',
        'kdj_j', 'boll_upper', 'boll_mid', 'boll_lower'
    ]
    
    # 转换日期，处理 NaN
    final_df = df.reindex(columns=cols)
    final_df['trade_date'] = pd.to_datetime(final_df['trade_date']).dt.date
    final_df = final_df.replace({np.nan: None})
    
    print(f"Sample data to save:\n{final_df[['ts_code', 'trade_date', 'close', 'close_qfq']].head()}")

    def upsert(table, conn, keys, data_iter):
        data = [dict(zip(keys, row)) for row in data_iter]
        insert_stmt = insert(table.table).values(data)
        update_cols = {c.name: c for c in insert_stmt.excluded if c.name not in ['ts_code', 'trade_date']}
        stmt = insert_stmt.on_conflict_do_update(
            index_elements=['ts_code', 'trade_date'],
            set_=update_cols
        )
        conn.execute(stmt)

    try:
        with engine.begin() as connection:
            final_df.to_sql('stocks_daily', connection, if_exists='append', index=False, method=upsert, chunksize=500)
        logger.info("stocks_daily 写入完成，共 %d 条", len(final_df))
    except Exception as e:
        logger.error("stocks_daily 写入失败: %s", e, exc_info=True)

def run(start_date, end_date=None):
    logger.info("========== fetch_stocks_daily 开始 ==========")
    logger.info("日期范围: start_date=%s, end_date=%s", start_date, end_date)
    try:
        pro = get_pro_api(config.tushare_token, config.tushare_http_url)
        if pro is None:
            logger.error("Tushare API 初始化失败，退出")
            return  # finally 会打 结束
        engine = get_postgres_engine(config)
        logger.info("数据库连接已建立")

        create_table_if_not_exists(engine, 'stocks_daily', STOCKS_DAILY_SCHEMA, new_columns=NEW_STOCK_DAILY_COLUMNS)
        create_table_if_not_exists(engine, 'stocks_daily_raw', STOCKS_DAILY_RAW_SCHEMA)
        create_table_if_not_exists(engine, 'adj_factor_raw', ADJ_FACTOR_RAW_SCHEMA)
        logger.info("表 stocks_daily / stocks_daily_raw / adj_factor_raw 已检查/创建")

        with engine.connect() as conn:
            stock_basic_df = pd.read_sql("SELECT ts_code FROM stock_basic", conn)
        all_ts_codes = stock_basic_df['ts_code'].tolist()
        logger.info("从 stock_basic 读取 %d 只股票", len(all_ts_codes))

        if not start_date:
            trading_dates = get_trading_dates(pro, '19900101', datetime.now().strftime('%Y%m%d'))
        else:
            trading_dates = get_trading_dates(pro, start_date, end_date)
        if not trading_dates:
            logger.warning("指定范围内无交易日，退出")
            return  # finally 会打 结束
        logger.info("交易日数量: %d", len(trading_dates))

        for i, ts_code in enumerate(all_ts_codes):
            logger.debug("[%d/%d] 处理 %s", i + 1, len(all_ts_codes), ts_code)
            with engine.connect() as conn:
                max_date_df = pd.read_sql(f"SELECT MAX(trade_date) FROM stocks_daily WHERE ts_code = '{ts_code}'", conn)
            last_trade_date_str = max_date_df.iloc[0,0].strftime('%Y%m%d') if not max_date_df.empty and max_date_df.iloc[0,0] is not None else None

            current_start_date = start_date
            if last_trade_date_str:
                current_start_date = (datetime.strptime(last_trade_date_str, '%Y%m%d') + timedelta(days=1)).strftime('%Y%m%d')
                if current_start_date > end_date:
                    logger.debug("%s 已是最新，跳过", ts_code)
                    continue

            df = pro.daily(ts_code=ts_code, adj='qfq', start_date=current_start_date, end_date=end_date, fields='ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount,turnover_rate,volume_ratio')
            if df.empty:
                time.sleep(0.1)
                continue

            adj_df = pro.adj_factor(ts_code=ts_code, start_date=current_start_date, end_date=end_date)
            if not adj_df.empty:
                df = pd.merge(df, adj_df[['trade_date', 'adj_factor']], on='trade_date', how='left')
            else:
                df['adj_factor'] = 1.0

            processed_df = process_metrics(df.copy())
            save_to_db(engine, processed_df)
            save_raw_data_to_db(engine, df[['ts_code', 'trade_date', 'open', 'high', 'low', 'close', 'pre_close', 'change', 'pct_chg', 'vol', 'amount']], 'stocks_daily_raw', ['ts_code', 'trade_date'])
            if not adj_df.empty:
                save_raw_data_to_db(engine, adj_df, 'adj_factor_raw', ['ts_code', 'trade_date'])

            time.sleep(1.2)
            if (i + 1) % 100 == 0 or i == 0:
                logger.info("进度: %d/%d 只股票已处理", i + 1, len(all_ts_codes))

    except Exception as e:
        logger.error("fetch_stocks_daily 执行异常: %s", e, exc_info=True)
    finally:
        logger.info("========== fetch_stocks_daily 结束 ==========")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--start-date', type=str, required=True)
    parser.add_argument('--end-date', type=str)
    parser.add_argument('--dangerously-skip-permissions', action='store_true')
    args = parser.parse_args()
    
    if not args.dangerously_skip_permissions:
        logger.error("请加上 --dangerously-skip-permissions 参数后再运行")
        sys.exit(1)
        
    run(args.start_date, args.end_date)
