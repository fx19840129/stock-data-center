import os
import sys
from sqlalchemy import create_engine, text, Table, MetaData, Column, String, Float, Date, Numeric, Integer, Boolean
from sqlalchemy.engine import Engine
from sqlalchemy.dialects.postgresql import insert

from .config import Config
import pandas as pd
import logging
import sys

# 配置日志
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)


def _generate_ddl_from_columns(table_name: str, columns_list: list) -> str:
    """
    Generates a PostgreSQL CREATE TABLE IF NOT EXISTS DDL string from a list of SQLAlchemy Column objects.
    """
    column_defs = []
    primary_keys = []

    for col in columns_list:
        col_type = col.type
        pg_type = ""

        if isinstance(col_type, String):
            pg_type = f"VARCHAR({col_type.length})" if col_type.length else "TEXT"
        elif isinstance(col_type, Date):
            pg_type = "DATE"
        elif isinstance(col_type, Numeric):
            pg_type = f"NUMERIC({col_type.precision}, {col_type.scale})" if col_type.precision is not None else "NUMERIC"
        elif isinstance(col_type, Integer):
            pg_type = "INTEGER"
        elif isinstance(col_type, Float):
            pg_type = "DOUBLE PRECISION" # PostgreSQL's equivalent for general float
        elif isinstance(col_type, Boolean):
            pg_type = "BOOLEAN"
        else:
            # Fallback for other types or custom types, try to get a string representation
            pg_type = str(col_type).upper()

        column_def = f"{col.name} {pg_type}"
        if not col.nullable:
            column_def += " NOT NULL"
        
        column_defs.append(column_def)

        if col.primary_key:
            primary_keys.append(col.name)
    
    ddl = f"CREATE TABLE IF NOT EXISTS {table_name} (\n    "
    ddl += ",\n    ".join(column_defs)
    if primary_keys:
        ddl += f",\n    PRIMARY KEY ({', '.join(primary_keys)})"
    ddl += "\n);"
    return ddl


def get_postgres_engine(cfg: Config) -> Engine:
    """Create a SQLAlchemy engine from PostgreSQL config."""
    port = cfg.db_port if cfg.db_port is not None and str(cfg.db_port).strip() else "5432"
    connection_string = f"postgresql://{cfg.db_user}:{cfg.db_password}@{cfg.db_host}:{port}/{cfg.db_name}"
    return create_engine(connection_string)


def alter_table_add_columns_if_not_exists(engine: Engine, table_name: str, columns: dict) -> None:
    """Add columns to a table if they don't exist.

    Args:
        engine: SQLAlchemy engine
        table_name: Name of the table to alter
        columns: Dictionary of column names and their SQL definitions (e.g., {'column_name': 'DECIMAL(20, 4)'})
    """
    with engine.connect() as conn:
        for column_name, column_type in columns.items():
            result = conn.execute(
                text(f"SELECT 1 FROM information_schema.columns WHERE table_name = :table AND column_name = :column"),
                {'table': table_name, 'column': column_name}
            )
            if result.fetchone() is None:
                alter_sql = f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
                conn.execute(text(alter_sql))
                logger.info(f"Added column '{column_name}' to table '{table_name}'.")
            else:
                logger.info(f"Column '{column_name}' already exists in table '{table_name}'.")
        conn.commit()


def create_table_if_not_exists(engine: Engine, table_name: str, schema: [str, list], new_columns: dict = None) -> None:
    """Create a table with the given schema if it doesn't exist,
    or add new columns if the table exists and new_columns are provided.

    Args:
        engine: SQLAlchemy engine
        table_name: Name of the table to create
        schema: SQL CREATE TABLE statement (string) or a list of sqlalchemy.Column objects.
        new_columns: Dictionary of column names and their SQL definitions to add if the table exists.
    """
    logger.info(f"DEBUG: create_table_if_not_exists called. type(schema): {type(schema)}")
    if isinstance(schema, list):
        logger.info(f"DEBUG: schema is a list. type(schema[0]): {type(schema[0]) if schema else 'Empty List'}")

    final_ddl = None
    if isinstance(schema, str):
        final_ddl = schema
    elif isinstance(schema, list) and all(isinstance(col, Column) for col in schema):
        logger.info("DEBUG: Schema recognized as a list of Column objects. Generating DDL.")
        final_ddl = _generate_ddl_from_columns(table_name, schema)
    else:
        raise TypeError("Schema must be a SQL DDL string or a list of sqlalchemy.Column objects.")

    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT 1 FROM information_schema.tables WHERE table_name = :table"),
            {'table': table_name}
        )
        if result.fetchone() is None:
            conn.execute(text(final_ddl))
            logger.info(f"Created table '{table_name}'.")
        else:
            logger.info(f"Table '{table_name}' already exists.")
            if new_columns:
                alter_table_add_columns_if_not_exists(engine, table_name, new_columns)
        conn.commit()


def upsert_df_to_postgres(df: pd.DataFrame, engine: Engine, table_name: str, primary_keys: list):
    """
    将 Pandas DataFrame 数据 upsert 到 PostgreSQL 数据库。

    Args:
        df: 要保存的 DataFrame。
        engine: SQLAlchemy 数据库引擎。
        table_name: 目标表名。
        primary_keys: 用于判断冲突的主键列表。
    """
    if df.empty:
        logger.info(f"DataFrame for table {table_name} is empty, skipping upsert.")
        return

    logger.info(f"Starting upsert of {len(df)} records into {table_name}...")
    
    # 将DataFrame转换为字典列表，以便批量插入
    records = df.to_dict(orient='records')

    # 从数据库反射表结构
    metadata = MetaData()
    table = Table(table_name, metadata, autoload_with=engine)

    with engine.connect() as conn:
        # 构建插入语句
        insert_stmt = insert(table).values(records)

        # 定义冲突时的更新操作
        update_cols = {col.name: insert_stmt.excluded[col.name]
                       for col in table.columns if col.name not in primary_keys}

        # 如果没有非主键列需要更新，则 DO NOTHING
        if not update_cols:
            upsert_stmt = insert_stmt.on_conflict_do_nothing(
                index_elements=primary_keys
            )
        else:
            upsert_stmt = insert_stmt.on_conflict_do_update(
                index_elements=primary_keys,
                set_=update_cols
            )

        try:
            conn.execute(upsert_stmt)
            conn.commit()
        except Exception as e:
            conn.rollback() # 出现错误时回滚事务
            logger.error(f"Error executing batch upsert for table {table_name}: {e}", exc_info=True)
            raise # 重新抛出异常，让调用者知道操作失败

    logger.info(f"Successfully upserted {len(df)} records into {table_name}.")

def query_df_from_postgres(query: str, engine: Engine) -> pd.DataFrame:
    """
    Execute a SQL query and return the result as a Pandas DataFrame.

    Args:
        query: The SQL query string.
        engine: SQLAlchemy database engine.

    Returns:
        A Pandas DataFrame containing the query results.
    """
    try:
        with engine.connect() as conn:
            df = pd.read_sql(text(query), conn)
        logger.info(f"Successfully executed query and retrieved {len(df)} records.")
        return df
    except Exception as e:
        logger.error(f"Error executing query from PostgreSQL: {e}", exc_info=True)
        return pd.DataFrame() # Return an empty DataFrame on error

def count_table_records(table_name: str, engine: Engine) -> int:
    """
    Query the number of records in the specified PostgreSQL table.

    Args:
        table_name: The name of the table.
        engine: SQLAlchemy database engine.

    Returns:
        The number of records in the table, or -1 if an error occurs.
    """
    try:
        with engine.connect() as connection:
            result = connection.execute(text(f"SELECT COUNT(*) FROM {table_name};"))
            return result.scalar_one()
    except Exception as e:
        logger.error(f"Failed to query record count for table {table_name}: {e}", exc_info=True)
        return -1
