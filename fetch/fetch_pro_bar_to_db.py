import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import argparse
import datetime
import time

import pandas as pd
from sqlalchemy import create_engine, text, Table, Column, String, Date, Numeric, MetaData
from sqlalchemy.dialects import postgresql
import numpy as np

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, create_table_if_not_exists

from utils.log_utils import get_logger

logger = get_logger(__name__)


TABLE_NAME = "stocks_pro_bar_daily"
PRIMARY_KEYS = ['ts_code', 'trade_date']

# Define the schema for stocks_pro_bar_daily table
PRO_BAR_SCHEMA = [
    Column('ts_code', String(20), primary_key=True, comment='TS股票代码'),
    Column('trade_date', Date, primary_key=True, comment='交易日期'),
    Column('open', Numeric(20, 4), comment='开盘价'),
    Column('high', Numeric(20, 4), comment='最高价'),
    Column('low', Numeric(20, 4), comment='最低价'),
    Column('close', Numeric(20, 4), comment='收盘价'),
    Column('pre_close', Numeric(20, 4), comment='昨收价'),
    Column('change', Numeric(20, 4), comment='涨跌额'),
    Column('pct_chg', Numeric(20, 4), comment='涨跌幅'),
    Column('vol', Numeric(20, 4), comment='成交量'),
    Column('amount', Numeric(20, 4), comment='成交额'),
    Column('turnover_rate', Numeric(20, 4), comment='换手率'),
    Column('volume_ratio', Numeric(20, 4), comment='量比'),
]


def generate_pro_bar_ddl(table_name, schema_columns):
    """
    Generates a SQL DDL 'CREATE TABLE IF NOT EXISTS' statement from a list of SQLAlchemy Column objects.
    """
    column_defs = []
    pk_columns = []
    for col in schema_columns:
        col_name = col.name
        col_type = ""
        if isinstance(col.type, String):
            col_type = f"VARCHAR({col.type.length})"
        elif isinstance(col.type, Date):
            col_type = "DATE"
        elif isinstance(col.type, Numeric):
            precision = col.type.precision if col.type.precision is not None else 20
            scale = col.type.scale if col.type.scale is not None else 4
            col_type = f"NUMERIC({precision}, {scale})"
        else:
            logger.warning(f"Using VARCHAR(255) as fallback for unhandled SQLAlchemy column type: {type(col.type)} for column {col_name}")
            col_type = "VARCHAR(255)"

        column_def = f'"{col_name}" {col_type}'
        if col.primary_key:
            pk_columns.append(f'"{col_name}"')
            column_def += " NOT NULL"

        column_defs.append(column_def)

    pk_constraint_str = ""
    if pk_columns:
        pk_constraint_str = f",\n    PRIMARY KEY ({', '.join(pk_columns)})"

    column_defs_str = ",\n    ".join(column_defs)

    ddl = f"""
CREATE TABLE IF NOT EXISTS {table_name} (
    {column_defs_str}
    {pk_constraint_str}
);
"""
    return ddl

def upsert_df_to_db(df, engine, table_name, primary_keys):
    """
    Performs an upsert operation for a Pandas DataFrame into a PostgreSQL table.
    Uses ON CONFLICT DO UPDATE.
    """
    if df.empty:
        return 0

    # Convert DataFrame to list of dictionaries for easier SQL construction
    records = df.to_dict(orient='records')

    # Get column names
    cols = df.columns.tolist()
    # Exclude primary keys from the update set
    update_cols = [col for col in cols if col not in primary_keys]

    # Build the INSERT ... ON CONFLICT DO UPDATE statement
    insert_cols = ", ".join([f'"{c}"' for c in cols])
    insert_placeholders = ", ".join([f':{c}' for c in cols])
    
    # Construct the ON CONFLICT part
    conflict_target = ", ".join([f'"{pk}"' for pk in primary_keys])
    
    # Construct the DO UPDATE SET part
    if update_cols:
        update_set = ", ".join([f'"{c}" = EXCLUDED."{c}"' for c in update_cols])
        on_conflict_do_update = "ON CONFLICT ({}) DO UPDATE SET {}".format(conflict_target, update_set)
    else:
        # If no non-primary key columns to update, just do nothing
        on_conflict_do_update = f"ON CONFLICT ({conflict_target}) DO NOTHING"
        
    sql_statement = text(f"""
        INSERT INTO {table_name} ({insert_cols})
        VALUES ({insert_placeholders})
        {on_conflict_do_update};
    """)

    with engine.connect() as connection:
        with connection.begin():
            connection.execute(sql_statement, records)
    
    return len(records)


def get_latest_trade_date_from_db(engine, ts_code):
    """
    Retrieves the latest trade_date for a given ts_code from the database.
    """
    with engine.connect() as connection:
        result = connection.execute(text(f"""
            SELECT MAX(trade_date) FROM {TABLE_NAME}
            WHERE ts_code = :ts_code;
        """), {'ts_code': ts_code}).scalar_one_or_none()
    return result


def fetch_and_store_pro_bar(
    pro, 
    engine, 
    ts_code, 
    start_date_overall, 
    end_date_overall, 
    tushare_freq_limit_seconds=1.0
):
    """
    Fetches pro_bar data for a single ts_code and stores it in the database.
    Handles data resumption.
    """
    logger.info(f"Processing ts_code: {ts_code}")

    # Determine the actual start_date for fetching
    latest_db_date = get_latest_trade_date_from_db(engine, ts_code)

    if latest_db_date:
        # Resume from the day after the latest date in DB
        fetch_start_date = (latest_db_date + datetime.timedelta(days=1)).strftime('%Y%m%d')
        logger.info(f"Found existing data for {ts_code}. Resuming from {fetch_start_date}.")
    else:
        # No data in DB, start from the overall provided start_date
        fetch_start_date = start_date_overall
        logger.info(f"No existing data for {ts_code}. Fetching from initial start_date: {fetch_start_date}.")

    if fetch_start_date > end_date_overall:
        logger.info(f"Skipping {ts_code}: fetch_start_date ({fetch_start_date}) is after end_date_overall ({end_date_overall}).")
        return

    try:
        df = pro.pro_bar(
            ts_code=ts_code,
            adj=None,
            freq='D',
            asset='E',
            factors=['tor', 'vr'],
            start_date=fetch_start_date,
            end_date=end_date_overall
        )
        time.sleep(tushare_freq_limit_seconds) # Respect Tushare API rate limit

        if df is None or df.empty:
            logger.info(f"No new data fetched for {ts_code} between {fetch_start_date} and {end_date_overall}.")
            return

        # Data processing
        df['trade_date'] = pd.to_datetime(df['trade_date']).dt.date
        # Replace NaN with None for database compatibility
        df = df.replace({np.nan: None})

        # Ensure all columns from PRO_BAR_SCHEMA are present in df before upsert
        # Add missing columns with None if they are not in the fetched dataframe
        schema_col_names = [col.name for col in PRO_BAR_SCHEMA]
        for col_name in schema_col_names:
            if col_name not in df.columns:
                df[col_name] = None
        
        # Select and reorder columns to match schema
        df = df[schema_col_names]

        upserted_rows = upsert_df_to_db(df, engine, TABLE_NAME, PRIMARY_KEYS)
        logger.info(f"Successfully upserted {upserted_rows} rows for {ts_code} from {fetch_start_date} to {end_date_overall}.")

    except Exception as e:
        logger.error(f"Error fetching or storing pro_bar data for {ts_code}: {e}")


def main():
    parser = argparse.ArgumentParser(description="Fetch Tushare pro_bar daily data and store it to PostgreSQL.")
    parser.add_argument('--start-date', type=str, required=True,
                        help='The earliest date to start fetching data (YYYYMMDD).')
    parser.add_argument('--end-date', type=str, default=datetime.date.today().strftime('%Y%m%d'),
                        help='The latest date up to which to fetch data (YYYYMMDD). Defaults to today.')
    args = parser.parse_args()

    logger.info("========== fetch_pro_bar_to_db 开始 ==========")
    logger.info("日期范围: start_date=%s, end_date=%s", args.start_date, args.end_date)
    try:
        try:
            datetime.datetime.strptime(args.start_date, '%Y%m%d')
            datetime.datetime.strptime(args.end_date, '%Y%m%d')
        except ValueError:
            logger.error("日期格式错误，需为 YYYYMMDD")
            return

        pro = get_pro_api(config.tushare_token, config.tushare_http_url)
        if pro is None:
            logger.error("Tushare API 初始化失败")
            return
        engine = get_postgres_engine(config)
        logger.info("数据库连接已建立")
        
        # Pass the PRO_BAR_SCHEMA (list of Column objects) directly
        create_table_if_not_exists(engine, TABLE_NAME, PRO_BAR_SCHEMA)
        logger.info("表 %s 已检查/创建", TABLE_NAME)

        try:
            with engine.connect() as connection:
                stock_basic_df = pd.read_sql("SELECT ts_code FROM public.stock_basic", connection)
            ts_codes = stock_basic_df['ts_code'].tolist()
            logger.info("从 stock_basic 读取 %d 只股票", len(ts_codes))
        except Exception as e:
            logger.error("读取 stock_basic 失败: %s", e, exc_info=True)
            return

        for i, ts_code in enumerate(ts_codes):
            fetch_and_store_pro_bar(pro, engine, ts_code, args.start_date, args.end_date)
            if (i + 1) % 100 == 0 or i == 0:
                logger.info("进度: %d/%d 只股票已处理", i + 1, len(ts_codes))
    except Exception as e:
        logger.error("fetch_pro_bar_to_db 执行异常: %s", e, exc_info=True)
    finally:
        logger.info("========== fetch_pro_bar_to_db 结束 ==========")


if __name__ == "__main__":
    main()
