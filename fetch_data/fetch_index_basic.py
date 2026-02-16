import os
import sys
import pandas as pd
import logging

# 配置日志
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

# 假设 ts_utils.py 在项目的 utils 目录下
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from ts_utils import get_pro_api
from db_utils import get_postgres_engine, create_table_if_not_exists, upsert_df_to_postgres

# 从 config 模块导入配置
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import config

# 定义表名和主键
TABLE_NAME = "tushare_index_basic"
PRIMARY_KEYS = ["ts_code"]

# 定义表结构
TABLE_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    ts_code TEXT PRIMARY KEY,
    name TEXT,
    market TEXT,
    publisher TEXT,
    category TEXT,
    base_date TEXT,
    base_point FLOAT,
    list_date TEXT
)
"""

def fetch_and_upsert_index_basic_to_db():
    """
    获取所有指数基本信息，并批量入库到 PostgreSQL 数据库。
    """
    token = config.tushare_token
    http_url = config.tushare_http_url
    # pg_config = PostgresConfig() # 获取数据库配置 - This line is removed

    if not token:
        logger.error("错误：Tushare token 未设置或无效。")
        return

    pro = get_pro_api(token, http_url)

    if pro is None:
        logger.error("错误：Tushare API 初始化失败。")
        return

    # 获取数据库引擎
    engine = get_postgres_engine(config) # Changed from pg_config to config
    if engine is None:
        logger.error("错误：无法获取 PostgreSQL 数据库引擎。")
        return

    try:
        # 确保表存在
        create_table_if_not_exists(engine, TABLE_NAME, TABLE_SCHEMA)
        logger.info(f"表 '{TABLE_NAME}' 检查或创建成功。")
    except Exception as e:
        logger.error(f"创建或检查表 '{TABLE_NAME}' 失败: {e}", exc_info=True)
        return

    logger.info("正在从 Tushare 获取所有指数基本信息...")
    try:
        # 不带任何参数调用，获取所有指数
        df = pro.index_basic()
        if df is not None and not df.empty:
            logger.info(f"成功获取 {len(df)} 条指数基本信息数据。")
            # 打印原始数据的前几行，方便调试
            logger.debug(f"原始数据预览:\n{df.head()}")

            # 批量入库
            upsert_df_to_postgres(df, engine, TABLE_NAME, PRIMARY_KEYS)
            logger.info(f"指数基本信息数据已批量入库到表 '{TABLE_NAME}'。")
        else:
            logger.warning("未获取到任何指数基本信息数据。")
    except Exception as e:
        logger.error(f"获取或入库指数基本信息数据失败：{e}", exc_info=True)
    finally:
        if engine:
            engine.dispose()
            logger.info("数据库连接已关闭。")


if __name__ == "__main__":
    fetch_and_upsert_index_basic_to_db()
