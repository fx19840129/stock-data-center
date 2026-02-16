import argparse
import os
import sys
import pandas as pd
import time
from db_utils import get_postgres_engine, upsert_df_to_postgres, query_df_from_postgres, create_table_if_not_exists, count_table_records


# 假设 ts_utils.py 在项目的 utils 目录下
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from ts_utils import get_pro_api

# 从 config 模块导入配置
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import config, PostgresConfig

# 定义数据库表名
TABLE_NAME = "tushare_index_member_all"
# 定义主键，用于Upsert (股票代码 + 三级行业代码 + 进入日期)
PRIMARY_KEYS = ["ts_code", "l3_code", "in_date"]

    # Define the schema for the tushare_index_member_all table
    table_schema = f"""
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
    create_table_if_not_exists(engine, TABLE_NAME, table_schema)
def fetch_and_print_all_index_member_all(limit_l3_codes: int = None):
    """
    获取所有申万三级行业的成分股并保存到PostgreSQL。
    :param limit_l3_codes: 如果指定，只处理前 N 个L3行业代码。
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
    
    db_config = PostgresConfig(
        host=config.db_host,
        port=config.db_port,
        user=config.db_user,
        password=config.db_password,
        database=config.db_name
    )
    engine = get_postgres_engine(db_config)
    
    # 在开始获取和写入数据前，清空表中的所有数据
    # clear_table_records(TABLE_NAME) # This should be handled by upsert, or a separate clear_table script if full refresh is desired
    
    print("正在从数据库获取所有申万2021年版本的三级行业分类...")
    try:
        # 1. 从数据库获取所有申万2021年版本的三级行业代码
        query = "SELECT index_code FROM tushare_index_classify WHERE level = 'L3' AND src = 'SW2021';"
        ths_classify_df = query_df_from_postgres(query, engine)
        if ths_classify_df is None or ths_classify_df.empty:
            print("未获取到申万三级行业分类数据，无法获取成分股。")
            return
        
        l3_codes = ths_classify_df['index_code'].tolist()
        
        if limit_l3_codes is not None and limit_l3_codes > 0:
            original_l3_codes_count = len(l3_codes)
            l3_codes = l3_codes[:limit_l3_codes]
            print(f"已启用调试模式，只处理前 {len(l3_codes)} 个行业代码 (总计 {original_l3_codes_count} 个)。")
        
        print(f"成功获取 {len(l3_codes)} 个申万三级行业代码。")

        total_members_saved = 0
        # 2. 遍历每个三级行业代码，获取成分股并立即保存
        for i, l3_code in enumerate(l3_codes):
            print(f"({i+1}/{len(l3_codes)}) 正在获取三级行业代码 {l3_code} 的成分股...")
            try:
                # 为了避免请求频率过高，每次请求之间暂停一小段时间
                time.sleep(0.5) 
                member_df = pro.index_member_all(l3_code=l3_code)
                if member_df is not None and not member_df.empty:
                    # 立即保存当前行业的数据
                    upsert_df_to_postgres(member_df, engine, TABLE_NAME, PRIMARY_KEYS)
                    total_members_saved += len(member_df)
                    print(f"  - 成功获取并保存 {len(member_df)} 条成分股数据。")
                else:
                    print(f"  - 未获取到行业代码 {l3_code} 的成分股数据。")
            except Exception as e:
                print(f"  - 获取或保存行业代码 {l3_code} 的成分股数据失败：{e}")
        
        if total_members_saved > 0:
            print(f"\n所有处理完成的申万三级行业的成分股数据总计 {total_members_saved} 条已保存。")
        else:
            print("未成功获取或保存任何申万三级行业的成分股数据。")

    except Exception as e:
        print(f"获取所有申万三级行业的成分股数据失败：{e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch Tushare index member data and save to PostgreSQL.")
    parser.add_argument('--limit_l3_codes', type=int, default=None,
                        help='Limit the number of L3 industry codes to process for debugging.')
    args = parser.parse_args()

    fetch_and_print_all_index_member_all(limit_l3_codes=args.limit_l3_codes)
    # 添加验证步骤
    time.sleep(1) # 等待一小会儿确保事务提交
    db_config = PostgresConfig(
        host=config.db_host,
        port=config.db_port,
        user=config.db_user,
        password=config.db_password,
        database=config.db_name
    )
    engine = get_postgres_engine(db_config)
    total_records = count_table_records(TABLE_NAME, engine)
    if total_records != -1:
        print(f"\n数据库表 {TABLE_NAME} 中当前共有 {total_records} 条记录。")