# 需求文档：为指数基本信息脚本增加入库功能（批量入库）

## 需求背景
在 `projects/stock-data-center` 项目中，目前 `fetch_data/fetch_index_basic.py` 脚本用于获取所有指数的基本信息。该脚本当前只负责将获取到的数据打印到控制台，没有将数据持久化到数据库。为了能够对指数基本信息进行后续分析和利用，需要为其增加入库功能。

## 需求目标
1.  **增加入库功能**：修改 `fetch_data/fetch_index_basic.py` 脚本，使其能够将获取到的指数基本信息保存到 PostgreSQL 数据库。
2.  **批量入库**：**强调**：在获取所有指数数据后，脚本应将所有数据**一次性批量入库**到数据库，而不是逐个指数进行入库。
3.  **数据持久化**：将指数基本信息保存到 PostgreSQL 数据库中的新表 `tushare_index_basic`。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。
6.  **复用现有工具**：尽可能复用 `db_utils.py` 中已实现的通用数据库操作函数，特别是 `upsert_df_to_postgres`。

## 详细功能描述
1.  **获取所有指数列表**：
    *   脚本保持调用 Tushare 的 `pro.index_basic()` 接口获取所有指数的基本信息，将数据获取到一个 Pandas DataFrame 中。
2.  **批量入库**：
    *   获取到所有指数的 DataFrame 后，脚本应直接调用数据保存函数（例如 `upsert_df_to_postgres`），将整个 DataFrame **一次性批量入库**到 PostgreSQL 数据库。
    *   **不应**在获取所有数据之后再进行逐行遍历和逐个入库的操作。
    *   为了避免触发 Tushare API 的频率限制，可以在调用 `pro.index_basic()` 之前或之后添加适当的 `time.sleep()` 延时。
3.  **数据保存到 PostgreSQL**：
    *   将获取到的指数基本信息数据保存到 PostgreSQL 数据库中的新表 `tushare_index_basic`。
    *   保存时应使用 Upsert 机制（`ON CONFLICT DO UPDATE`），以处理重复数据并进行更新。
    *   定义合适的主键，例如 `ts_code`。
    *   复用 `db_utils.py` 中 `upsert_df_to_postgres` 函数或类似功能。
4.  **表结构定义**：
    *   定义 `tushare_index_basic` 表的结构，包含 `ts_code`, `name`, `market`, `publisher`, `category`, `base_date`, `base_point`, `list_date` 等字段，并指定 `ts_code` 为主键。

## 影响范围
-   `fetch_data/fetch_index_basic.py` (主要修改)
-   可能会新增一个数据库表 `tushare_index_basic`
-   `utils/db_utils.py` (确保 `upsert_df_to_postgres` 等函数可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   `fetch_data/fetch_index_basic.py` 脚本执行成功。
-   脚本能够获取所有指数基本信息。
-   数据成功保存到 PostgreSQL 数据库的 `tushare_index_basic` 表，并支持 Upsert。
-   日志输出清晰，能反映数据获取和**批量入库**过程。

## 期望输出
-   修改后的 `fetch_data/fetch_index_basic.py` 脚本。
-   执行脚本后，数据库中 `tushare_index_basic` 表包含指数基本信息数据。
