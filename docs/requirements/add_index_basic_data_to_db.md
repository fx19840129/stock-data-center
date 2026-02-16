# 需求文档：为指数基本信息脚本增加入库功能

## 需求背景
在 `projects/stock-data-center` 项目中，目前 `fetch_data/fetch_index_basic.py` 脚本用于获取所有指数的基本信息。该脚本当前只负责将获取到的数据打印到控制台，没有将数据持久化到数据库。为了能够对指数基本信息进行后续分析和利用，需要为其增加入库功能。

## 需求目标
1.  **增加入库功能**：修改 `fetch_data/fetch_index_basic.py` 脚本，使其能够将获取到的指数基本信息保存到 PostgreSQL 数据库。
2.  **单个指数入库**：**强调**：在获取所有指数列表后，脚本应遍历每个指数，并针对**每个指数单独执行入库操作**，而不是等待所有指数数据获取完毕后再进行批量入库。
3.  **数据持久化**：将指数基本信息保存到 PostgreSQL 数据库中的新表（例如 `tushare_index_basic`）。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。
6.  **复用现有工具**：尽可能复用 `db_utils.py` 中已实现的通用数据库操作函数，特别是 `upsert_df_to_postgres`。

## 详细功能描述
1.  **获取所有指数列表**：
    *   脚本保持调用 Tushare 的 `pro.index_basic()` 接口获取所有指数的基本信息。
2.  **遍历指数并逐个入库**：
    *   获取到所有指数的 DataFrame 后，脚本不应直接将整个 DataFrame 批量入库。
    *   脚本应遍历 DataFrame 中的每一行（代表一个指数），将其转换为适合入库的数据格式（例如单行 DataFrame 或字典）。
    *   对每个指数单独调用数据保存函数（例如 `upsert_df_to_postgres` 或类似的单条记录保存函数）。
    *   在每次调用 Tushare API 获取数据之后，以及每次入库操作之间，应添加适当的 `time.sleep()` 延时，以避免触发 Tushare API 的频率限制和数据库操作过于频繁。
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
-   **每个指数**获取后都能被**单独**尝试入库。
-   数据成功保存到 PostgreSQL 数据库的 `tushare_index_basic` 表，并支持 Upsert。
-   日志输出清晰，能反映数据获取和**逐个入库**过程。

## 期望输出
-   修改后的 `fetch_data/fetch_index_basic.py` 脚本。
-   执行脚本后，数据库中 `tushare_index_basic` 表包含指数基本信息数据。
