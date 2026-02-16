# 需求文档：最终数据获取脚本入库功能及依赖优化

## 需求背景
目前 `projects/stock-data-center/fetch_data` 目录下仍有 `fetch_index_daily.py` 和 `fetch_ths_member.py` 两个脚本尚未实现完整的数据入库功能。`fetch_ths_member.py` 还需要优化其数据获取逻辑，使其能够动态依赖同花顺概念指数数据。

## 需求目标
1.  **实现 `fetch_index_daily.py` 的数据入库**：为 `fetch_index_daily.py` 增加入库功能，将获取到的指数日线行情数据保存到 PostgreSQL 数据库。
2.  **优化 `fetch_ths_member.py` 及其数据入库**：
    *   `fetch_ths_member.py` 脚本应依赖已入库的同花顺概念指数列表（从 `tushare_ths_index` 表读取），动态获取每个概念的成分股，不再进行硬编码。
    *   为 `fetch_ths_member.py` 增加入库功能，将获取到的概念成分股数据保存到 PostgreSQL 数据库。
3.  **数据入库方式**：
    *   `fetch_index_daily.py` 的入库方式应采用**批量入库**。
    *   `fetch_ths_member.py` 的入库方式应采用**逐个概念指数入库**其成分股。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况，特别是 `fetch_ths_member.py` 在读取 `tushare_ths_index` 表为空时。
6.  **复用现有工具**：尽可能复用 `db_utils.py` 中已实现的通用数据库操作函数，特别是 `upsert_df_to_postgres`。

## 详细功能描述

### 针对所有未入库脚本
-   **共同的入库逻辑**：
    -   所有脚本都应引入 `config` 和 `db_utils` 模块。
    -   获取 Tushare API 实例和 PostgreSQL 数据库引擎。
    -   确保目标数据库和表存在（如果不存在则创建）。
    -   获取数据后，将 Pandas DataFrame 转换为适合 `upsert_df_to_postgres` 函数的格式。
    -   利用 `upsert_df_to_postgres` 函数将数据保存到对应的数据库表中，并定义合适的主键。
    -   增加日志记录，清晰记录数据获取和入库过程。
    -   在 Tushare API 调用之间添加 `time.sleep()` 延时以避免频率限制。

### 各脚本具体修改

1.  **`fetch_data/fetch_index_daily.py`**
    *   **Tushare 接口**: `pro.index_daily()` (获取指数日线行情)
    *   **依赖**: 需要获取所有指数的 `ts_code` 列表。可以先获取指数基本信息 (例如通过 `pro.index_basic()` 或从 `tushare_index_basic` 表读取，如果该表已入库)，然后遍历这些指数 `ts_code`。
    *   **修改逻辑**:
        *   获取所有指数 `ts_code` 列表。
        *   遍历每个 `ts_code`，获取其最近的日线行情数据。
        *   **入库方式**: 每次获取到一个指数的日线数据后，将其**批量入库**到 `tushare_index_daily` 表。
    *   **目标表**: `tushare_index_daily`
    *   **主键**: `(ts_code, trade_date)`
    *   **表结构定义**:
        ```sql
        CREATE TABLE IF NOT EXISTS tushare_index_daily (
            ts_code VARCHAR(20) NOT NULL,
            trade_date VARCHAR(8) NOT NULL,
            close NUMERIC(20, 4),
            open NUMERIC(20, 4),
            high NUMERIC(20, 4),
            low NUMERIC(20, 4),
            pre_close NUMERIC(20, 4),
            change NUMERIC(20, 4),
            pct_chg NUMERIC(20, 4),
            vol NUMERIC(20, 4),
            amount NUMERIC(20, 4),
            PRIMARY KEY (ts_code, trade_date)
        );
        ```

2.  **`fetch_data/fetch_ths_member.py`**
    *   **Tushare 接口**: `pro.ths_member()` (获取同花顺概念板块成分股)
    *   **依赖关系**: 该脚本不再硬编码概念板块代码。它需要从 **PostgreSQL 数据库的 `tushare_ths_index` 表中读取**所有同花顺概念指数的 `ts_code` 列表。
    *   **修改逻辑**:
        *   从数据库中查询 `tushare_ths_index` 表，获取所有同花顺概念指数的 `ts_code` 列表。
        *   **如果 `tushare_ths_index` 表为空或获取失败，则应有明确的错误处理或警告，并终止当前脚本的执行。**
        *   遍历获取到的每个概念指数的 `ts_code`。
        *   对于每个概念指数，调用 `pro.ths_member(ts_code=概念指数代码)` 获取其成分股。
        *   **入库方式**: **每次获取到一个概念指数的成分股后，将其逐个入库**到 `tushare_ths_member` 表。
    *   **目标表**: `tushare_ths_member`
    *   **主键**: `(ts_code, member_code, in_date)` (其中 `ts_code` 是概念指数代码，`member_code` 是成分股代码，`in_date` 是纳入日期)
    *   **表结构定义**:
        ```sql
        CREATE TABLE IF NOT EXISTS tushare_ths_member (
            ts_code VARCHAR(20) NOT NULL,
            member_code VARCHAR(20) NOT NULL,
            in_date VARCHAR(8) NOT NULL,
            out_date VARCHAR(8),
            PRIMARY KEY (ts_code, member_code, in_date)
        );
        ```

## 影响范围
-   `fetch_data/fetch_index_daily.py`
-   `fetch_data/fetch_ths_member.py`
-   可能会新增 `tushare_index_daily`, `tushare_ths_member` 两个数据库表。
-   `utils/db_utils.py` (确保 `upsert_df_to_postgres` 等函数可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   上述两个脚本执行成功，并能将数据正确入库到相应的 PostgreSQL 表中。
-   `fetch_ths_member.py` 能够动态获取所有同花顺概念的成分股，不再硬编码，并能正确处理依赖数据为空的情况。
-   所有入库操作均符合批量/逐个入库的要求。
-   日志输出清晰，能反映数据获取和入库过程。
-   数据库表结构正确，主键定义无误。

## 期望输出
-   修改后的 `fetch_data/fetch_index_daily.py`, `fetch_data/fetch_ths_member.py` 脚本。
-   执行脚本后，数据库中包含所有相应的数据。
