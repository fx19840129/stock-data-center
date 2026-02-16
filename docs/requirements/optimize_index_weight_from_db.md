# 需求文档：优化指数成分和权重脚本，从数据库获取指数列表

## 需求背景
目前 `projects/stock-data-center/fetch_data/fetch_index_weight.py` 脚本在获取指数成分和权重数据时，其内部逻辑会通过调用 Tushare 接口 `pro.index_basic(market='MS')` 来获取所有指数列表。然而，我们已经有了 `fetch_data/fetch_index_basic.py` 脚本负责获取并入库指数基本信息到 `tushare_index_basic` 表中。为了减少不必要的 Tushare API 调用，提高效率，并充分利用已有的数据，需要优化 `fetch_index_weight.py` 脚本，使其从数据库中读取指数列表。

## 需求目标
1.  **从数据库获取指数列表**：修改 `fetch_data/fetch_index_weight.py` 脚本，使其在获取指数列表时，不再调用 Tushare 的 `pro.index_basic()` 接口，而是从 PostgreSQL 数据库中的 `tushare_index_basic` 表中查询。
2.  **依赖数据处理**：如果 `tushare_index_basic` 表为空或获取失败，脚本应有明确的错误处理或警告。
3.  **保持核心功能不变**：读取指数列表后，后续遍历指数、调用 `pro.index_weight()` 获取成分和权重，以及将数据入库到 `tushare_index_weight` 表的逻辑保持不变。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。
6.  **复用现有工具**：复用 `db_utils.py` 中已实现的通用数据库操作函数，特别是 `query_df_from_postgres`。

## 详细功能描述
1.  **修改 `fetch_index_weight.py`**：
    *   移除或注释掉调用 `pro.index_basic(market='MS')` 获取指数列表的代码。
    *   在 `fetch_all_index_weights` 函数内部，添加逻辑，从 PostgreSQL 数据库的 `tushare_index_basic` 表中查询所有指数的 `ts_code` 列表。
    *   使用的查询语句应类似 `SELECT ts_code FROM tushare_index_basic;`
    *   使用 `db_utils.query_df_from_postgres` 函数来执行数据库查询并获取结果。
    *   **错误处理**：如果从数据库查询到的指数列表为空，则记录警告信息并终止脚本执行，或者提示用户先运行 `fetch_index_basic.py` 脚本入库数据。
    *   获取到 `ts_code` 列表后，后续逻辑（遍历、调用 `pro.index_weight()`、入库）保持不变。

## 影响范围
-   `fetch_data/fetch_index_weight.py` (主要修改)
-   `tushare_index_basic` 表 (作为数据源)
-   `utils/db_utils.py` (确保 `query_df_from_postgres` 等函数可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   `fetch_data/fetch_index_weight.py` 脚本执行成功。
-   脚本不再调用 `pro.index_basic()` 接口来获取指数列表。
-   脚本能从 `tushare_index_basic` 表中读取指数列表。
-   在 `tushare_index_basic` 表为空时，脚本能给出正确的警告或处理。
-   数据成功保存到 `tushare_index_weight` 表，并支持 Upsert。
-   日志输出清晰，能反映数据获取和入库过程。

## 期望输出
-   修改后的 `fetch_data/fetch_index_weight.py` 脚本。
-   执行脚本后，`tushare_index_weight` 表中的数据来源于从 `tushare_index_basic` 表读取的指数列表。
