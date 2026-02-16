import os
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))

class Config:
    # Tushare 配置
    tushare_token = os.getenv('TUSHARE_TOKEN', '3216528804128833158') # 请替换为你的Tushare Token
    tushare_http_url = os.getenv('TS_HTTP_URL', 'http://1w1a.xiximiao.com/dataapi')

    # PostgreSQL 数据库配置 (从 .env 或环境变量加载)
    db_user = os.getenv('DB_USER', 'english_user')
    db_password = os.getenv('DB_PASSWORD', 'L0fL9XWd7SA4igGN')
    db_host = os.getenv('DB_HOST', '8.155.160.8')
    db_port = os.getenv('DB_PORT', '5432') # PostgreSQL默认端口
    db_name = os.getenv('DB_NAME', 'stock_db')

config = Config()
