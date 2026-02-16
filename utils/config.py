import os
from dotenv import load_dotenv

# .env 在项目根目录（utils 的上一级）
_load_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path=os.path.abspath(_load_path))

# 所有配置均从 .env 读取，不在代码中写默认值，避免敏感信息泄露且便于环境区分


class Config:
    # Tushare 配置
    tushare_token = os.getenv('TUSHARE_TOKEN')
    tushare_http_url = os.getenv('TS_HTTP_URL')  # 可选，不设则使用 Tushare 默认地址

    # PostgreSQL 数据库配置（支持 DB_* 或 PG* 两种 .env 命名）
    db_user = os.getenv('DB_USER') or os.getenv('PGUSER')
    db_password = os.getenv('DB_PASSWORD') or os.getenv('PGPASSWORD')
    db_host = os.getenv('DB_HOST') or os.getenv('PGHOST')
    db_port = os.getenv('DB_PORT') or os.getenv('PGPORT')
    db_name = os.getenv('DB_NAME') or os.getenv('PGDB')

config = Config()
