import os
import sys
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
import time
from psycopg2.extras import execute_values

# 假设 ts_utils.py 在项目的 utils 目录下
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from ts_utils import get_pro_api

# 从 config 模块导入配置
sys.path.append(os.path.join(os.path.dirname(__file__), '..')) # 添加上一级目录到path
from config import config

# 定义数据库表名
TABLE_NAME = "tushare_sw_daily"
# 定义主键，用于Upsert (申万行业代码 + 交易日期)
PRIMARY_KEYS = ["ts_code", "trade_date"]

def save_to_postgresql(df: pd.DataFrame, table_name: str, primary_keys: list):
    """
    将DataFrame数据保存到PostgreSQL，支持Upsert（存在则更新，不存在则插入）。
    """
    if df.empty:
        print(f"DataFrame为空，不保存到 {table_name}。")
        return

    # 构造数据库连接字符串
    db_connection_str = (
        f"postgresql+psycopg2://{config.db_user}:{config.db_password}@"
        f"{config.db_host}:{config.db_port}/{config.db_name}"
    )
    engine = create_engine(db_connection_str)

    # 使用 to_sql 创建表结构（如果不存在），或者确保列存在
    try:
        df.head(0).to_sql(table_name, engine, if_exists='append', index=False)
        print(f"数据库表 {table_name} 结构已确认。")
    except Exception as e:
        print(f"确认表结构时发生错误: {e}")
        if "already exists" in str(e):
            pass # 忽略表已存在的错误，继续
        else:
            raise

    conn = None
    try:
        conn = engine.raw_connection()
        cur = conn.cursor()

        # 准备数据，处理可能存在的 None 值
        df = df.where(pd.notnull(df), None)
        
        # 获取列名
        columns = df.columns.tolist()
        columns_str = ', '.join(f'"{col}"' for col in columns)
        
        # 修改这里：VALUES 后面不再有占位符
        upsert_sql = f"""
            INSERT INTO {table_name} ({columns_str})
            VALUES %s
            ON CONFLICT ({', '.join(f'"{key}"' for key in primary_keys)}) {on_conflict_action};
        """
        
        list_of_tuples = df.values.tolist()

        # 修改这里：直接传入 list_of_tuples 作为 execute_values 的第三个参数
        execute_values(cur, upsert_sql, list_of_tuples)
        conn.commit()
        print(f"成功将 {len(df)} 条数据保存到 {table_name} (Upsert)。")

        execute_values(cur, upsert_sql, list_of_tuples)
        conn.commit()
        print(f"成功将 {len(df)} 条数据保存到 {table_name} (Upsert)。")

    except Exception as e:
        print(f"保存数据到PostgreSQL时发生错误: {e}")
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            cur.close()
            conn.close()

def get_latest_trade_date(pro):
    """
    获取最近一个交易日期。
    """
    try:
        # 往前找足够长的时间，确保能覆盖到num_days个交易日
        # 例如，查询最近2倍的num_days，因为中间可能有周末或节假日
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d') # 额外加7天防止不足
        df = pro.trade_cal(exchange='SSE', is_open='1', start_date=start_date, end_date=datetime.now().strftime('%Y%m%d'))
        if not df.empty:
            # 确保按日期倒序排列，取第一个就是最新的交易日
            df_sorted = df.sort_values(by='cal_date', ascending=False)
            return df_sorted.iloc[0]['cal_date']
    except Exception as e:
        print(f"获取最新交易日失败: {e}")
    return None

def fetch_and_print_sw_daily():
    """
    获取指定日期（最近交易日）的所有申万行业日线行情并保存到PostgreSQL。
    """
    token = config.tushare_token
    http_url = config.tushare_http_url

    if not token:
        print("错误：Tushare token 未设置或无效。")
        return

    pro = get_pro_api(token, http_url)

    if pro is None:
        print("错误：Tushare API 初始化失败。")
        return

    latest_trade_date = get_latest_trade_date(pro)
    if not latest_trade_date:
        print("无法获取最新交易日，无法查询申万行业日线行情。")
        return

    print(f"正在获取 {latest_trade_date} 的申万行业日线行情...")
    try:
        df = pro.sw_daily(trade_date=latest_trade_date)
        if df is not None and not df.empty:
            print(f"成功获取 {len(df)} 条 {latest_trade_date} 的申万行业日线行情数据。")
            save_to_postgresql(df, TABLE_NAME, PRIMARY_KEYS)
        else:
            print(f"未获取到 {latest_trade_date} 的申万行业日线行情数据。")
    except Exception as e:
        print(f"获取或保存申万行业日线行情数据失败：{e}")

if __name__ == "__main__":
    fetch_and_print_sw_daily()