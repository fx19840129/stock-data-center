import os
import sys
import pandas as pd
from sqlalchemy import create_engine, text, inspect
# Add parent directory to sys.path to import config
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import config
from utils.db_utils import get_postgres_engine

def check_table_data(table_name):
    """
    检查指定表是否存在，并返回其记录数。
    """
    try:
        engine = get_postgres_engine(config)
        with engine.connect() as connection:
            # 检查表是否存在
            inspector = inspect(engine)
            if not inspector.has_table(table_name):
                print(f"👻 表 '{table_name}' 不存在于数据库中！")
                return 0
            
            # 查询记录数
            result = connection.execute(text(f"SELECT COUNT(*) FROM {table_name};"))
            count = result.scalar_one()
            print(f"🥳 表 '{table_name}' 存在，并且有 {count} 条记录！")
            return count
    except Exception as e:
        print(f"❌ 检查表 '{table_name}' 时发生错误: {e}")
        return -1

def run():
    print("--- 开始检查数据库表数据 ---")
    
    # 检查 trade_cal 表
    check_table_data('trade_cal')
    
    # 检查 stock_basic 表
    check_table_data('stock_basic')
    
    # 检查 stocks_daily 表
    check_table_data('stocks_daily')
    
    # 检查 stocks_daily_raw 表
    check_table_data('stocks_daily_raw')

    # 检查 adj_factor_raw 表
    check_table_data('adj_factor_raw')

    print("--- 数据库表数据检查完毕 ---")

if __name__ == '__main__':
    # 这里的路径调整是为了在独立运行脚本时能够正确导入模块
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    # 重新导入 config 和 db_utils，确保路径正确
    from config import config
    from utils.db_utils import get_postgres_engine
    
    run()