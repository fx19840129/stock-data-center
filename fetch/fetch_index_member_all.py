import argparse
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import time

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres, query_df_from_postgres, create_table_if_not_exists, count_table_records
from utils.log_utils import get_logger

logger = get_logger(__name__)

TABLE_NAME = "tushare_index_member_all"
PRIMARY_KEYS = ["ts_code", "l3_code", "in_date"]
TABLE_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    ts_code VARCHAR(20) NOT NULL,
    name VARCHAR(255),
    l3_code VARCHAR(20) NOT NULL,
    in_date VARCHAR(10) NOT NULL,
    out_date VARCHAR(10),
    is_new INT,
    PRIMARY KEY (ts_code, l3_code, in_date)
);
"""

def fetch_and_print_all_index_member_all(limit_l3_codes: int = None):
    """
    获取所有申万三级行业的成分股并保存到PostgreSQL。
    :param limit_l3_codes: 如果指定，只处理前 N 个L3行业代码。
    """
    logger.info("========== fetch_index_member_all 开始 ==========")
    if not config.tushare_token:
        logger.error("Tushare token 未设置或无效")
        logger.info("========== fetch_index_member_all 结束 ==========")
        return

    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    if pro is None:
        logger.error("Tushare API 初始化失败")
        logger.info("========== fetch_index_member_all 结束 ==========")
        return

    engine = get_postgres_engine(config)
    create_table_if_not_exists(engine, TABLE_NAME, TABLE_SCHEMA)
    logger.info("表 %s 已检查/创建", TABLE_NAME)

    try:
        query = "SELECT index_code FROM tushare_index_classify WHERE level = 'L3' AND src = 'SW2021';"
        ths_classify_df = query_df_from_postgres(query, engine)
        if ths_classify_df is None or ths_classify_df.empty:
            logger.error("未获取到申万三级行业分类数据，无法获取成分股")
            logger.info("========== fetch_index_member_all 结束 ==========")
            return

        l3_codes = ths_classify_df['index_code'].tolist()
        if limit_l3_codes is not None and limit_l3_codes > 0:
            original_l3_codes_count = len(l3_codes)
            l3_codes = l3_codes[:limit_l3_codes]
            logger.info("调试模式：只处理前 %d 个行业代码 (总计 %d 个)", len(l3_codes), original_l3_codes_count)

        logger.info("共 %d 个申万三级行业代码待拉取", len(l3_codes))
        total_members_saved = 0

        for i, l3_code in enumerate(l3_codes):
            logger.debug("(%d/%d) 获取 %s 成分股", i + 1, len(l3_codes), l3_code)
            try:
                time.sleep(0.5)
                member_df = pro.index_member_all(l3_code=l3_code)
                if member_df is not None and not member_df.empty:
                    upsert_df_to_postgres(member_df, engine, TABLE_NAME, PRIMARY_KEYS)
                    total_members_saved += len(member_df)
                    if (i + 1) % 50 == 0 or i == 0:
                        logger.info("进度 %d/%d，已保存合计 %d 条成分股", i + 1, len(l3_codes), total_members_saved)
                else:
                    logger.debug("行业 %s 无成分股数据", l3_code)
            except Exception as e:
                logger.error("获取或保存 %s 成分股失败: %s", l3_code, e, exc_info=True)

        logger.info("成分股数据拉取完成，合计 %d 条", total_members_saved)
    except Exception as e:
        logger.error("获取申万三级行业成分股失败: %s", e, exc_info=True)
    logger.info("========== fetch_index_member_all 结束 ==========")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch Tushare index member data and save to PostgreSQL.")
    parser.add_argument('--limit_l3_codes', type=int, default=None,
                        help='Limit the number of L3 industry codes to process for debugging.')
    args = parser.parse_args()

    fetch_and_print_all_index_member_all(limit_l3_codes=args.limit_l3_codes)
    time.sleep(1)
    engine = get_postgres_engine(config)
    total_records = count_table_records(TABLE_NAME, engine)
    if total_records != -1:
        print(f"\n数据库表 {TABLE_NAME} 中当前共有 {total_records} 条记录。")