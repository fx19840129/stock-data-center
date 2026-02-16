# projects/stock-data-center/fetch_data/fetch_index_weight.py
import os
import sys
import pandas as pd
from datetime import datetime, timedelta
import time
import logging

# 配置日志
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

# 假设 ts_utils.py 和 db_utils.py 在项目的 utils 目录下
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from ts_utils import get_pro_api
from db_utils import get_postgres_engine, create_table_if_not_exists, ensure_database_exists, upsert_df_to_postgres

# 从 config 模块导入配置
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import config

# 定义数据库表名和主键
INDEX_WEIGHT_TABLE_NAME = 'tushare_index_weight'
INDEX_WEIGHT_PRIMARY_KEYS = ['index_code', 'con_code', 'trade_date']

# 默认 Tushare API 请求间隔，如果 config.py 中未定义
DEFAULT_TS_API_SLEEP_INTERVAL = 1

def get_recent_trade_dates() -> tuple[str, str]:
    """
    获取最近 N 天的交易日期范围，例如从今天回溯30天。
    """
    today = datetime.now()
    # 获取最近一个月的数据，例如从今天回溯30天
    start_date = today - timedelta(days=30)
    end_date = today
    
    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')
    
    logger.info(f"将获取从 {start_date_str} 到 {end_date_str} 的指数成分和权重数据。")
    return start_date_str, end_date_str

def save_index_weight_to_db(df: pd.DataFrame, engine):
    """
    将指数成分和权重数据保存到数据库，使用 Upsert 机制。
    """
    if df.empty:
        logger.info("DataFrame 为空，无需保存。")
        return

    logger.info(f"准备保存 {len(df)} 条指数成分和权重数据到表 {INDEX_WEIGHT_TABLE_NAME}...")

    # 确保trade_date是字符串格式，符合数据库表定义
    df['trade_date'] = df['trade_date'].astype(str)
    
    try:
        upsert_df_to_postgres(df, engine, INDEX_WEIGHT_TABLE_NAME, INDEX_WEIGHT_PRIMARY_KEYS)
        logger.info(f"成功 upsert {len(df)} 条数据到 {INDEX_WEIGHT_TABLE_NAME}。")
    except Exception as e:
        logger.error(f"保存指数成分和权重数据失败: {e}", exc_info=True)

# Removed fetch_all_index_basic function as per requirements.
# Index list will now be fetched from the database table 'tushare_index_basic'.

def fetch_all_index_weights():
    """
    获取所有指数的成分和权重，并保存到数据库。
    """
    token = config.tushare_token
    http_url = config.tushare_http_url
    db_config = config.postgres_config

    if not token:
        logger.error("错误：Tushare token 未设置或无效。请检查 config.py。")
        return

    pro = get_pro_api(token, http_url)
    if pro is None:
        logger.error("错误：Tushare API 初始化失败。请检查 Tushare token 或网络连接。")
        return

    engine = get_postgres_engine(db_config)
    
    # 确保数据库存在
    if not ensure_database_exists(db_config):
        logger.error("数据库初始化失败，无法继续。请检查 PostgreSQL 配置。")
        return

    # 创建或检查指数权重表
    index_weight_table_schema = f"""
    CREATE TABLE IF NOT EXISTS {INDEX_WEIGHT_TABLE_NAME} (
        index_code TEXT NOT NULL,
        con_code TEXT NOT NULL,
        trade_date TEXT NOT NULL,
        weight FLOAT,
        PRIMARY KEY (index_code, con_code, trade_date)
    );
    """
    create_table_if_not_exists(engine, INDEX_WEIGHT_TABLE_NAME, index_weight_table_schema)

    start_date, end_date = get_recent_trade_dates()
    if not start_date or not end_date:
        logger.error("无法获取最近交易日范围，无法查询指数成分和权重。")
        return

    index_basic_df = query_df_from_postgres("SELECT ts_code, name FROM tushare_index_basic;", engine)
    if index_basic_df.empty:
        logger.error("tushare_index_basic 表中没有获取到指数列表，请确保已运行 fetch_index_basic.py 脚本入库数据。无法获取成分和权重数据。")
        return

    total_indices = len(index_basic_df)
    sleep_interval = getattr(config, 'tushare_api_sleep_interval', DEFAULT_TS_API_SLEEP_INTERVAL)

    for i, row in index_basic_df.iterrows():
        index_code = row['ts_code']
        index_name = row['name']
        
        logger.info(f"[{i+1}/{total_indices}] 正在获取指数 {index_name} ({index_code}) 从 {start_date} 到 {end_date} 的成分和权重...")
        try:
            # Tushare 的 index_weight 接口支持 start_date 和 end_date
            df = pro.index_weight(index_code=index_code, start_date=start_date, end_date=end_date)
            if df is not None and not df.empty:
                logger.info(f"成功获取 {len(df)} 条 {index_name} ({index_code}) 的成分和权重数据。")
                save_index_weight_to_db(df, engine)
            else:
                logger.warning(f"未获取到 {index_name} ({index_code}) 从 {start_date} 到 {end_date} 的成分和权重数据。")
        except Exception as e:
            logger.error(f"获取 {index_name} ({index_code}) 成分和权重数据失败: {e}", exc_info=True)
        
        # 避免 Tushare API 频率限制
        time.sleep(sleep_interval)

    logger.info("所有指数成分和权重数据获取和保存完成。")

if __name__ == "__main__":
    fetch_all_index_weights()
