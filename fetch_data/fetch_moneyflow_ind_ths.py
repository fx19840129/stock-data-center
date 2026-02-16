# projects/stock-data-center/fetch_data/fetch_moneyflow_ind_ths.py
import os
import sys
import pandas as pd
from datetime import datetime, timedelta
import logging
import time

# 假设 ts_utils.py 和 db_utils.py 在项目的 utils 目录下
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from ts_utils import get_pro_api
from db_utils import get_postgres_engine, create_table_if_not_exists, upsert_df_to_postgres

# 从 config 模块导入配置
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import config, PostgresConfig

# 配置日志
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

# 定义表名和主键
TABLE_NAME = 'tushare_moneyflow_ind_ths'
PRIMARY_KEYS = ['trade_date', 'ts_code']

# 定义表结构
TABLE_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    trade_date VARCHAR(8) NOT NULL,
    ts_code VARCHAR(16) NOT NULL,
    name VARCHAR(128),
    change_rate NUMERIC(20, 4),
    net_mf_amount NUMERIC(20, 4),
    net_mf_vol NUMERIC(20, 4),
    buy_sm_vol NUMERIC(20, 4),
    sell_sm_vol NUMERIC(20, 4),
    buy_md_vol NUMERIC(20, 4),
    sell_md_vol NUMERIC(20, 4),
    buy_lg_vol NUMERIC(20, 4),
    sell_lg_vol NUMERIC(20, 4),
    buy_elg_vol NUMERIC(20, 4),
    sell_elg_vol NUMERIC(20, 4),
    net_amount_sm NUMERIC(20, 4),
    net_amount_md NUMERIC(20, 4),
    net_amount_lg NUMERIC(20, 4),
    net_amount_elg NUMERIC(20, 4),
    PRIMARY KEY (trade_date, ts_code)
);
"""

def get_latest_trade_date(pro):
    """
    获取最近一个交易日期。
    """
    logger.info("正在获取最新交易日期...")
    try:
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d') # 往前找30天确保能找到最近的交易日
        df = pro.trade_cal(exchange='SSE', is_open='1', start_date=start_date, end_date=datetime.now().strftime('%Y%m%d'))
        if not df.empty:
            df_sorted = df.sort_values(by='cal_date', ascending=False)
            latest_date = df_sorted.iloc[0]['cal_date']
            logger.info(f"成功获取最新交易日期: {latest_date}")
            return latest_date
        else:
            logger.warning("未能获取到交易日历数据。")
            return None
    except Exception as e:
        logger.error(f"获取最新交易日失败: {e}", exc_info=True)
    return None


def fetch_and_save_moneyflow_ind_ths():
    """
    获取最近一个交易日所有同花顺行业的资金流向并保存到数据库。
    """
    logger.info("开始执行资金流向数据获取和入库任务。")

    # Tushare API 初始化
    ts_token = config.tushare_token
    ts_http_url = config.tushare_http_url

    if not ts_token:
        logger.error("错误：Tushare token 未设置或无效。")
        return

    pro = get_pro_api(ts_token, ts_http_url)
    if pro is None:
        logger.error("错误：Tushare API 初始化失败。")
        return
    
    # 数据库初始化
    db_config = PostgresConfig(
        host=config.pg_host,
        port=config.pg_port,
        user=config.pg_user,
        password=config.pg_password,
        database=config.pg_database
    )
    engine = get_postgres_engine(db_config)
    
    try:
        # 确保表存在
        logger.info(f"正在检查或创建表: {TABLE_NAME}")
        create_table_if_not_exists(engine, TABLE_NAME, TABLE_SCHEMA)

        latest_trade_date = get_latest_trade_date(pro)
        if not latest_trade_date:
            logger.error("无法获取最新交易日，无法查询同花顺行业资金流向。")
            return

        logger.info(f"正在获取 {latest_trade_date} 所有同花顺行业的资金流向...")
        try:
            df = pro.moneyflow_ind_ths(trade_date=latest_trade_date)
            
            if df is not None and not df.empty:
                logger.info(f"成功获取 {len(df)} 条 {latest_trade_date} 的同花顺行业资金流向数据。")
                
                # 数据清洗和类型转换 (如果需要)
                # Tushare 返回的数字列可能是 object 类型，需要转换为 numeric
                numeric_cols = [
                    'change_rate', 'net_mf_amount', 'net_mf_vol', 'buy_sm_vol', 'sell_sm_vol',
                    'buy_md_vol', 'sell_md_vol', 'buy_lg_vol', 'sell_lg_vol', 'buy_elg_vol',
                    'sell_elg_vol', 'net_amount_sm', 'net_amount_md', 'net_amount_lg',
                    'net_amount_elg'
                ]
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                
                # 批量入库
                logger.info(f"正在批量入库 {len(df)} 条数据到 {TABLE_NAME} 表...")
                upsert_df_to_postgres(df, engine, TABLE_NAME, PRIMARY_KEYS)
                logger.info(f"数据成功批量入库到 {TABLE_NAME}。")
            else:
                logger.warning(f"未获取到 {latest_trade_date} 的同花顺行业资金流向数据。")
        except Exception as e:
            logger.error(f"获取同花顺行业资金流向数据失败：{e}", exc_info=True)
    except Exception as e:
        logger.error(f"数据库操作失败: {e}", exc_info=True)
    finally:
        engine.dispose()
        logger.info("资金流向数据获取和入库任务完成。")

if __name__ == "__main__":
    fetch_and_save_moneyflow_ind_ths()
