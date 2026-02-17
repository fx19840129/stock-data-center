import os
import sys
from sqlalchemy import create_engine, text, inspect
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv(dotenv_path=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '.env')))

class Config:
    db_user = os.getenv('DB_USER') or os.getenv('PGUSER')
    db_password = os.getenv('DB_PASSWORD') or os.getenv('PGPASSWORD')
    db_host = os.getenv('DB_HOST') or os.getenv('PGHOST')
    db_port = os.getenv('DB_PORT') or os.getenv('PGPORT')
    db_name = os.getenv('DB_NAME') or os.getenv('PGDB')

config = Config()

def get_postgres_engine(cfg: Config):
    port = cfg.db_port if cfg.db_port is not None and str(cfg.db_port).strip() else "5432"
    connection_string = f"postgresql://{cfg.db_user}:{cfg.db_password}@{cfg.db_host}:{port}/{cfg.db_name}"
    print(f"DEBUG: Attempting to connect to: {connection_string}")
    return create_engine(connection_string)

def list_tables():
    engine = None
    try:
        engine = get_postgres_engine(config)
        with engine.connect() as connection:
            inspector = inspect(engine)
            table_names = inspector.get_table_names()
            
            print("\nDEBUG: Successfully connected to the database.")
            if table_names:
                print(f"DEBUG: Tables in database '{config.db_name}':")
                for table_name in table_names:
                    print(f"- {table_name}")
            else:
                print(f"DEBUG: No tables found in database '{config.db_name}'.")
    except Exception as e:
        print(f"ERROR: Failed to connect to database or list tables: {e}", file=sys.stderr)
    finally:
        if engine:
            engine.dispose()

if __name__ == "__main__":
    list_tables()
