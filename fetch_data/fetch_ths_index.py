# projects/stock-data-center/fetch_data/fetch_ths_index.py
import os
import sys
import pandas as pd
import logging
import time

# Add parent directory to sys.path to import config and utils
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))

from config import PostgresConfig, config
from ts_utils import get_pro_api
from db_utils import get_postgres_engine, ensure_database_exists, create_table_if_not_exists, upsert_df_to_postgres

# Configure logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

# Define the table name and schema for tushare_ths_index
TABLE_NAME = 'tushare_ths_index'
TABLE_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    ts_code VARCHAR(20) PRIMARY KEY,
    name VARCHAR(255),
    count INTEGER,
    exchange VARCHAR(10),
    list_date VARCHAR(10)
);
"""

def fetch_and_save_ths_index():
    """
    获取所有同花顺概念指数 (`type='N'`) 并保存到数据库。
    """
    logger.info("开始获取并保存同花顺概念指数数据...")

    # 1. 获取 Tushare API
    token = config.tushare_token
    http_url = config.tushare_http_url

    if not token:
        logger.error("错误：Tushare token 未设置或无效，请检查 config.py 或 .env 文件。")
        return

    pro = get_pro_api(token, http_url)
    if pro is None:
        logger.error("错误：Tushare API 初始化失败。")
        return

    # 2. 初始化数据库连接
    pg_config = PostgresConfig()
    if not ensure_database_exists(pg_config):
        logger.error(f"数据库 '{pg_config.database}' 不存在且创建失败。")
        return

    engine = get_postgres_engine(pg_config)
    try:
        # 3. 确保表存在
        create_table_if_not_exists(engine, TABLE_NAME, TABLE_SCHEMA)

        # 4. 获取同花顺概念指数数据
        logger.info("正在从 Tushare 获取所有同花顺概念指数列表...")
        try:
            # 增加延迟以避免触发 Tushare API 频率限制
            time.sleep(1) 
            df = pro.ths_index(type='N') # 筛选概念指数
            
            if df is None or df.empty:
                logger.warning("未从 Tushare 获取到同花顺概念指数数据。")
                return

            logger.info(f"成功获取 {len(df)} 条同花顺概念指数数据。")
            logger.debug(f"获取到的数据预览：\n{df.head()}")

            # 5. 批量入库
            upsert_df_to_postgres(df, engine, TABLE_NAME, primary_keys=['ts_code'])
            logger.info("同花顺概念指数数据已成功批量入库。")

        except Exception as e:
            logger.error(f"获取或保存同花顺概念指数数据失败：{e}", exc_info=True)

    finally:
        if engine:
            engine.dispose()
            logger.info("数据库连接已关闭。")

if __name__ == "__main__":
    fetch_and_save_ths_index()
