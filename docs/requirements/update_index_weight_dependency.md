# 需求文档：优化指数成分和权重获取流程

## 需求背景
在 `projects/stock-data-center` 项目中，目前 `fetch_data/fetch_index_weight.py` 脚本用于获取指数成分和权重数据。该脚本当前通过硬编码方式（例如 `ts_code_hs300 = '399300.SZ'`）指定指数代码，这导致其功能受限，无法动态处理多个指数，也未充分利用已有的指数基本信息。

同时，我们已经有了 `fetch_data/fetch_index_basic.py` 脚本可以获取所有指数的基本信息。为了提升数据获取的通用性和自动化程度，需要修改 `fetch_index_weight.py` 脚本，使其能够动态地获取和处理多个指数的成分和权重。

## 需求目标
1.  **实现动态指数代码获取**：修改 `fetch_data/fetch_index_weight.py` 脚本，使其不再硬编码指数代码。
2.  **利用现有数据**：脚本应能够从已获取或可获取的**指数基本信息**中（例如，通过 `fetch_index_basic.py` 或直接通过 Tushare 的 `pro.index_basic()` 接口获取），动态地遍历所有指数代码。
3.  **批量获取并保存**：对于每个指数代码，获取其成分和权重数据，并将其保存到数据库中，需考虑增量更新或 Upsert 机制，以确保数据的完整性和准确性。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。

## 详细功能描述
1.  **获取所有指数列表**：
    *   在 `fetch_data/fetch_index_weight.py` 脚本中，添加逻辑以调用 Tushare 的 `pro.index_basic()` 接口，获取所有指数的基本信息，特别是其 `ts_code`。
    *   可以根据需要添加过滤条件，例如只获取特定市场（如 'SSE', 'SZSE'）或特定类型（如 '全市场指数', '行业指数'）的指数。
2.  **遍历指数并获取权重**：
    *   遍历获取到的指数 `ts_code` 列表。
    *   对于每个 `ts_code`，调用 `pro.index_weight()` 接口获取其成分和权重数据。
    *   在每次调用之间，为了避免触发 Tushare API 的频率限制，应添加适当的 `time.sleep()` 延时。
3.  **数据保存到 PostgreSQL**：
    *   将获取到的指数成分和权重数据保存到 PostgreSQL 数据库中的新表或现有表中（例如 `tushare_index_weight`）。
    *   保存时应使用 Upsert 机制（`ON CONFLICT DO UPDATE`），以处理重复数据并进行更新。
    *   定义合适的主键，例如 `(index_code, con_code, trade_date)` 或 `(index_code, trade_date)`，具体根据数据特性决定。
    *   可以复用 `fetch_index_classify.py` 或 `fetch_index_member_all.py` 中已实现的 `save_to_postgresql` 辅助函数，或者创建新的通用保存函数。
4.  **更新脚本参数**：如果需要，可以添加命令行参数来控制获取的指数范围或调试模式。

## 影响范围
-   `fetch_data/fetch_index_weight.py` (主要修改)
-   可能会新增一个数据库表（例如 `tushare_index_weight`）
-   `utils/ts_utils.py` (可能需要确保 `get_pro_api` 稳定可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   `fetch_data/fetch_index_weight.py` 脚本执行成功，不再硬编码指数代码。
-   脚本能动态获取多个指数的成分和权重数据。
-   数据成功保存到 PostgreSQL 数据库，并支持 Upsert。
-   日志输出清晰，能反映数据获取和保存过程。
-   新生成的 `README.md` 和 `Project_Structure.md` （如果有相关更新）应体现此功能变更。

## 期望输出
-   修改后的 `fetch_data/fetch_index_weight.py` 脚本。
-   （可选）如果需要，`utils/db_utils.py` 或 `utils/ts_utils.py` 中新增或修改的通用函数。
-   执行脚本后，数据库中包含多个指数的成分和权重数据。