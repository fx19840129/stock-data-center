# 需求文档：剩余数据获取脚本入库功能及同花顺概念依赖优化

## 需求背景
目前 `projects/stock-data-center/fetch_data` 目录下仍有部分数据获取脚本尚未实现数据入库功能，仅将数据打印到控制台。为了确保数据的完整性和可用性，需要为这些脚本增加入库功能。此外，同花顺概念板块成分股 (`fetch_ths_member.py`) 目前硬编码了概念代码，未能利用已获取的同花顺概念指数 (`fetch_ths_index.py`) 数据，导致系统灵活性不足。

## 需求目标
1.  **实现剩余脚本的数据入库**：为 `fetch_index_daily.py`, `fetch_moneyflow_ind_ths.py`, `fetch_ths_index.py`, `fetch_ths_member.py` 增加入库功能，将获取到的数据保存到 PostgreSQL 数据库。
2.  **优化同花顺概念依赖**：`fetch_ths_member.py` 脚本应依赖 `fetch_ths_index.py` 获取的同花顺概念指数列表，动态获取每个概念的成分股，不再进行硬编码。
3.  **数据入库方式**：除 `fetch_ths_member.py` 需要逐个概念入库其成分股外，其他脚本入库方式应采用**批量入库**。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。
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
    -   **入库方式默认为批量入库**。
    -   在 Tushare API 调用之间添加 `time.sleep()` 延时以避免频率限制。

### 各脚本具体修改

1.  **`fetch_data/fetch_index_daily.py`**
    *   **Tushare 接口**: `pro.index_daily()` (获取指数日线行情)
    *   **目标表**: `tushare_index_daily`
    *   **主键**: `(ts_code, trade_date)`
    *   **入库方式**: 批量入库。需要获取所有指数的日线数据，可以先获取指数列表，然后循环获取每个指数的日线数据，并进行批量入库。这里需要注意 Tushare 的 `index_daily` 接口限制，如果一次性获取所有指数的所有日期数据量太大，可能需要分批次处理。

2.  **`fetch_data/fetch_moneyflow_ind_ths.py`**
    *   **Tushare 接口**: `pro.moneyflow_ind_ths()` (获取同花顺行业资金流向)
    *   **目标表**: `tushare_moneyflow_ind_ths`
    *   **主键**: `(trade_date, ts_code)`
    *   **入库方式**: 批量入库。

3.  **`fetch_data/fetch_ths_index.py`**
    *   **Tushare 接口**: `pro.ths_index()` (获取同花顺概念指数)
    *   **目标表**: `tushare_ths_index`
    *   **主键**: `ts_code`
    *   **入库方式**: 批量入库。

4.  **`fetch_data/fetch_ths_member.py`**
    *   **Tushare 接口**: `pro.ths_member()` (获取同花顺概念板块成分股)
    *   **依赖关系**: 该脚本不再硬编码概念板块代码。
    *   **修改逻辑**:
        *   首先，调用 `pro.ths_index(type='N')` 获取所有同花顺概念指数的列表。
        *   遍历获取到的每个概念指数的 `ts_code`。
        *   对于每个概念指数，调用 `pro.ths_member(ts_code=概念指数代码)` 获取其成分股。
        *   **入库方式**: **逐个概念指数入库**其成分股，而不是获取所有概念的成分股后再批量入库。
    *   **目标表**: `tushare_ths_member`
    *   **主键**: `(ts_code, member_code, in_date)` (其中 `ts_code` 是概念指数代码，`member_code` 是成分股代码)

### 数据库表结构定义
为每个新创建的表提供 `CREATE TABLE` 语句，包含所有预期字段和主键定义。

## 影响范围
-   `fetch_data/fetch_index_daily.py`
-   `fetch_data/fetch_moneyflow_ind_ths.py`
-   `fetch_data/fetch_ths_index.py`
-   `fetch_data/fetch_ths_member.py`
-   可能会新增 `tushare_index_daily`, `tushare_moneyflow_ind_ths`, `tushare_ths_index`, `tushare_ths_member` 四个数据库表。
-   `utils/db_utils.py` (确保 `upsert_df_to_postgres` 等函数可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   上述四个脚本执行成功，并能将数据正确入库到相应的 PostgreSQL 表中。
-   `fetch_ths_member.py` 能够动态获取所有同花顺概念的成分股，不再硬编码。
-   所有入库操作均符合批量/逐个入库的要求。
-   日志输出清晰，能反映数据获取和入库过程。
-   数据库表结构正确，主键定义无误。

## 期望输出
-   修改后的 `fetch_data/fetch_index_daily.py`, `fetch_moneyflow_ind_ths.py`, `fetch_ths_index.py`, `fetch_ths_member.py` 脚本。
-   执行脚本后，数据库中包含所有相应的数据。
