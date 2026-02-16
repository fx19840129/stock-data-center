# 需求文档：为同花顺行业资金流向脚本增加入库功能

## 需求背景
目前 `projects/stock-data-center/fetch_data/fetch_moneyflow_ind_ths.py` 脚本用于获取最近一个交易日所有同花顺行业的资金流向。该脚本当前只负责将获取到的数据打印到控制台，没有将数据持久化到数据库。为了能够对资金流向数据进行后续分析和利用，需要为其增加入库功能。

## 需求目标
1.  **增加入库功能**：修改 `fetch_data/fetch_moneyflow_ind_ths.py` 脚本，使其能够将获取到的同花顺行业资金流向保存到 PostgreSQL 数据库。
2.  **批量入库**：在获取到所有资金流向数据后，脚本应将所有数据**一次性批量入库**到数据库。
3.  **数据持久化**：将资金流向数据保存到 PostgreSQL 数据库中的新表 `tushare_moneyflow_ind_ths`。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。
6.  **复用现有工具**：尽可能复用 `db_utils.py` 中已实现的通用数据库操作函数，特别是 `upsert_df_to_postgres`。

## 详细功能描述
1.  **获取同花顺行业资金流向**：
    *   脚本保持调用 Tushare 的 `pro.moneyflow_ind_ths()` 接口获取指定交易日的所有同花顺行业的资金流向数据，将数据获取到一个 Pandas DataFrame 中。
2.  **批量入库**：
    *   获取到所有资金流向的 DataFrame 后，脚本应直接调用数据保存函数（例如 `upsert_df_to_postgres`），将整个 DataFrame **一次性批量入库**到 PostgreSQL 数据库。
    *   为了避免触发 Tushare API 的频率限制，可以在调用 `pro.moneyflow_ind_ths()` 之前或之后添加适当的 `time.sleep()` 延时。
3.  **数据保存到 PostgreSQL**：
    *   将获取到的资金流向数据保存到 PostgreSQL 数据库中的新表 `tushare_moneyflow_ind_ths`。
    *   保存时应使用 Upsert 机制（`ON CONFLICT DO UPDATE`），以处理重复数据并进行更新。
    *   定义合适的主键，例如 `(trade_date, ts_code)`。
    *   复用 `db_utils.py` 中 `upsert_df_to_postgres` 函数或类似功能。
4.  **表结构定义**：
    *   定义 `tushare_moneyflow_ind_ths` 表的结构，包含 `trade_date`, `ts_code`, `name`, `change_rate`, `net_mf_amount`, `net_mf_vol`, `buy_sm_vol`, `sell_sm_vol`, `buy_md_vol`, `sell_md_vol`, `buy_lg_vol`, `sell_lg_vol`, `buy_elg_vol`, `sell_elg_vol`, `net_amount_sm`, `net_amount_md`, `net_amount_lg`, `net_amount_elg` 等字段，并指定 `(trade_date, ts_code)` 为主键。

## 影响范围
-   `fetch_data/fetch_moneyflow_ind_ths.py` (主要修改)
-   可能会新增一个数据库表 `tushare_moneyflow_ind_ths`
-   `utils/db_utils.py` (确保 `upsert_df_to_postgres` 等函数可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   `fetch_data/fetch_moneyflow_ind_ths.py` 脚本执行成功。
-   脚本能够获取所有同花顺行业资金流向数据。
-   数据成功保存到 PostgreSQL 数据库的 `tushare_moneyflow_ind_ths` 表，并支持 Upsert。
-   日志输出清晰，能反映数据获取和批量入库过程。

## 期望输出
-   修改后的 `fetch_data/fetch_moneyflow_ind_ths.py` 脚本。
-   执行脚本后，数据库中 `tushare_moneyflow_ind_ths` 表包含资金流向数据。
