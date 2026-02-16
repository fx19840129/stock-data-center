# 需求文档：新增同花顺概念板块资金流向数据获取脚本

## 需求背景
目前我们尚未在 `projects/stock-data-center/fetch_data` 目录下拥有针对 Tushare `moneyflow_cnt_ths` 接口（同花顺概念板块资金流向）的数据获取脚本。为了完善金融数据中心的数据覆盖，我们需要开发一个新的脚本来获取并存储这部分数据。

## 需求目标
1.  **新增脚本文件**：在 `fetch_data` 目录下创建 `fetch_moneyflow_cnt_ths.py` 脚本。
2.  **获取数据**：通过 Tushare `moneyflow_cnt_ths` 接口获取同花顺概念板块资金流向数据。
3.  **数据入库**：将获取到的数据存储到 PostgreSQL 数据库的 `tushare_moneyflow_cnt_ths` 表中。
4.  **增量更新**：脚本应支持增量更新，即每次运行时，只获取最新缺失的数据并入库。
5.  **批量 Upsert**：数据入库应采用批量 upsert (更新或插入) 的方式，以提高效率。
6.  **错误处理与日志**：具备良好的错误处理机制和日志记录。

## 详细功能描述
1.  **脚本结构**：
    *   `fetch_moneyflow_cnt_ths.py` 应包含一个主函数 `fetch_moneyflow_cnt_ths_data`。
    *   主函数需要处理 Tushare API 的调用、数据清洗、数据入库等逻辑。
2.  **Tushare API 调用**：
    *   使用 `pro.moneyflow_cnt_ths` 接口。
    *   **关键参数**：
        *   `ts_code`: 用于指定概念板块代码。需要从数据库中获取所有概念板块代码进行遍历。可以考虑从 `tushare_ths_daily` 或其他申万概念分类表中获取 `ts_code`。需要确保能获取到同花顺的概念板块代码。如果当前没有合适的表，可以先考虑获取所有数据不带 `ts_code` 参数，或者提示用户先运行相关概念板块获取脚本。
        *   `start_date` 和 `end_date`: 用于控制数据获取的时间范围。脚本应能根据数据库中现有数据的最新日期，自动计算 `start_date`，实现增量更新。
    *   **数据量限制**：`moneyflow_cnt_ths` 接口单次最大可获取 5000 条数据。需要注意循环获取。
3.  **数据清洗与准备**：
    *   将 Tushare 返回的 DataFrame 转换为适合 PostgreSQL 存储的格式（例如，日期列转换为 `datetime` 类型）。
    *   将 Tushare 接口返回的 `trade_date`、`ts_code` 作为联合主键，确保 `upsert` 的正确性。
4.  **数据库操作**：
    *   使用 `utils/db_utils.py` 中的 `upsert_df_to_postgres` 函数进行批量 upsert。
    *   目标表名为 `tushare_moneyflow_cnt_ths`。
    *   联合主键为 `['trade_date', 'ts_code']`。
    *   在获取 `start_date` 时，从 `tushare_moneyflow_cnt_ths` 表中查询已有数据的最新 `trade_date`，然后从该日期的下一天开始获取。
5.  **日志记录**：
    *   详细记录脚本的运行过程，包括数据获取、清洗、入库状态、错误信息等。
    *   可以使用 Python 的 `logging` 模块。
6.  **可配置性**：Tushare Token 和数据库连接信息应从 `config.py` 中加载。

## 影响范围
-   新增 `fetch_data/fetch_moneyflow_cnt_ths.py`。
-   可能需要依赖其他概念板块数据表获取 `ts_code`。

## 验收标准
-   成功运行 `fetch_moneyflow_cnt_ths.py` 脚本，并将数据入库到 `tushare_moneyflow_cnt_ths` 表。
-   `tushare_moneyflow_cnt_ths` 表包含 `moneyflow_cnt_ths` 接口的所有字段。
-   脚本能够实现增量更新，避免重复获取已有数据。
-   批量 upsert 功能正常，确保数据一致性。
-   在没有概念板块代码或 Tushare `moneyflow_cnt_ths` 数据时，脚本能给出合理的提示或错误信息。
-   日志输出清晰，方便问题排查。

## 期望输出
-   新文件：`projects/stock-data-center/fetch_data/fetch_moneyflow_cnt_ths.py`
