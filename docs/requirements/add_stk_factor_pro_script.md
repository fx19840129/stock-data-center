# 需求文档：新增股票技术面因子数据获取脚本

## 需求背景
Tushare `stk_factor_pro` 接口（doc_id=328）提供了丰富的股票每日技术面因子数据，对于量化分析、策略回测等具有重要价值。为了完善金融数据中心的数据覆盖和提升分析能力，需要开发一个新的脚本来获取并存储这部分数据。

## 需求目标
1.  **新增脚本文件**：在 `fetch_data` 目录下创建 `fetch_stk_factor_pro.py` 脚本。
2.  **获取数据**：通过 Tushare `stk_factor_pro` 接口获取股票每日技术面因子数据。
3.  **数据入库**：将获取到的数据存储到 PostgreSQL 数据库的 `tushare_stk_factor_pro` 表中。
4.  **增量更新**：脚本应支持增量更新，即每次运行时，只获取最新缺失的数据并入库。
5.  **批量 Upsert**：数据入库应采用批量 upsert (更新或插入) 的方式，以提高效率。
6.  **统一 Token 方式**：所有 Tushare API 对象的获取，必须通过调用 `utils.ts_utils.get_pro_api()` 函数。
7.  **错误处理与日志**：具备良好的错误处理机制和日志记录。

## 详细功能描述
1.  **脚本结构**：
    *   `fetch_stk_factor_pro.py` 应包含一个主函数 `fetch_stk_factor_pro_data`。
    *   主函数需要处理 Tushare API 的调用、数据清洗、数据入库等逻辑。
2.  **Tushare API 调用**：
    *   **必须使用 `pro = get_pro_api(cfg.tushare_token, cfg.tushare_http_url)` 来获取 Tushare API 对象 `pro`。**
    *   使用 `pro.stk_factor_pro` 接口。
    *   **关键参数**：
        *   `ts_code`: 用于指定股票代码。需要从数据库中获取所有股票代码进行遍历。考虑从 `tushare_stock_basic` 表中获取所有 A 股的 `ts_code`。
        *   `start_date` 和 `end_date`: 用于控制数据获取的时间范围。脚本应能根据数据库中现有数据的最新日期，自动计算 `start_date`，实现增量更新。
    *   **数据量限制**：`stk_factor_pro` 接口单次调取最多返回10000条数据，需要注意循环获取。对于每个 `ts_code` 历史数据可能很长，需要按日期分批次获取。
    *   **Token 无效时的处理**：**如果 Tushare Token 无效，`coding-agent` 可能无法获取接口的完整字段信息。在这种情况下，请先基于 Tushare 官方文档提供的字段信息构建表结构和数据处理框架，等待 Token 有效后再进行完整的字段验证和数据获取。**
3.  **数据清洗与准备**：
    *   将 Tushare 返回的 DataFrame 转换为适合 PostgreSQL 存储的格式（例如，日期列转换为 `datetime` 类型）。
    *   将 Tushare 接口返回的 `trade_date`、`ts_code` 作为联合主键，确保 `upsert` 的正确性。
    *   Tushare 文档中字段众多，包含各种技术因子，请根据文档仔细定义表结构，确保所有字段都能正确存储。
4.  **数据库操作**：
    *   使用 `utils/db_utils.py` 中的 `upsert_df_to_postgres` 函数进行批量 upsert。
    *   目标表名为 `tushare_stk_factor_pro`。
    *   联合主键为 `['trade_date', 'ts_code']`。
    *   在执行前，需要检查 `tushare_stock_basic` 表中是否有数据，如果为空，应提示用户先运行 `fetch_stock_basic.py`。
    *   在获取 `start_date` 时，从 `tushare_stk_factor_pro` 表中查询已有数据的最新 `trade_date`，然后从该日期的下一天开始获取。
5.  **日志记录**：
    *   详细记录脚本的运行过程，包括数据获取、清洗、入库状态、错误信息等。
    *   可以使用 Python 的 `logging` 模块。
6.  **可配置性**：Tushare Token 和数据库连接信息应从 `config.py` 中加载。

## 影响范围
-   新增 `fetch_data/fetch_stk_factor_pro.py`。
-   需要 `tushare_stock_basic` 表作为 `ts_code` 的来源。

## 验收标准
-   成功运行 `fetch_stk_factor_pro.py` 脚本，并将数据入库到 `tushare_stk_factor_pro` 表。
-   `tushare_stk_factor_pro` 表包含 `stk_factor_pro` 接口的所有字段。
-   脚本能够实现增量更新，避免重复获取已有数据。
-   批量 upsert 功能正常，确保数据一致性。
-   在没有股票代码或 Tushare `stk_factor_pro` 数据时，脚本能给出合理的提示或错误信息。
-   日志输出清晰，方便问题排查。
-   **Token 获取方式统一为 `utils.ts_utils.get_pro_api()`。**

## 期望输出
-   新文件：`projects/stock-data-center/fetch_data/fetch_stk_factor_pro.py`
