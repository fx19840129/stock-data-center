import argparse
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
from datetime import datetime
import time

from utils.config import config
from utils.log_utils import get_logger

logger = get_logger(__name__)
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres, create_table_if_not_exists

# Define database table name
TABLE_NAME = "tushare_index_classify"
# Define primary keys for Upsert
PRIMARY_KEYS = ["index_code", "src", "level"]

def fetch_and_save_index_classify(levels_to_fetch=['L1', 'L2', 'L3']):
    """
    获取申万2021版本的一级和二级行业分类列表，并保存到PostgreSQL。
    """
    logger.info("========== fetch_index_classify 开始 ==========")
    logger.info("拉取级别: %s", levels_to_fetch)
    if not config.tushare_token:
        logger.error("错误：Tushare token 未设置或无效。")
        return

    pro = get_pro_api(config.tushare_token, config.tushare_http_url)

    if pro is None:
        logger.error("错误：Tushare API 初始化失败。")
        return

    # Initialize PostgreSQL engine
    engine = get_postgres_engine(config)

    # Define the schema for the tushare_index_classify table
    table_schema = f"""
    CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
        index_code VARCHAR(20) NOT NULL,
        src VARCHAR(20) NOT NULL,
        level VARCHAR(5) NOT NULL,
        index_name VARCHAR(255),
        parent_code VARCHAR(20), -- 用于存储父级代码
        PRIMARY KEY (index_code, src, level)
    );
    """
    create_table_if_not_exists(engine, TABLE_NAME, table_schema)

    for level in levels_to_fetch:
        logger.info(f"正在获取申万2021版本 {level} 级行业分类列表...")
        try:
            df = pro.index_classify(level=level, src='SW2021')
            if df is not None and not df.empty:
                logger.info(f"成功获取 {len(df)} 条申万 {level} 级行业分类数据。")
                upsert_df_to_postgres(df, engine, TABLE_NAME, PRIMARY_KEYS)
            else:
                logger.warning(f"未获取到申万 {level} 级行业分类数据。")
        except Exception as e:
            logger.error(f"获取或保存申万 {level} 级行业分类数据失败：{e}", exc_info=True)

        if level != levels_to_fetch[-1]:
            logger.info("等待1秒以避免 Tushare API 频率限制")
            time.sleep(1)

    logger.info("========== fetch_index_classify 结束 ==========")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch Shenwan index classifications (L1, L2, L3) and save to PostgreSQL.")
    parser.add_argument('--levels', nargs='*', default=['L1', 'L2', 'L3'],
                        help='Specify which levels to fetch (e.g., L1 L2 L3). Defaults to all.')
    args = parser.parse_args()
    fetch_and_save_index_classify(args.levels)
