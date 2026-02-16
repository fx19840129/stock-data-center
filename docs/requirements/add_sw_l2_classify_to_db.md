# 需求文档：为指数行业分类脚本增添申万二级行业获取及入库功能

## 需求背景
目前 `projects/stock-data-center/fetch_data/fetch_index_classify.py` 脚本仅获取申万2021版本的一级行业分类 (`level='L1'`)。为了提供更细致的行业分类数据，需要修改该脚本，使其能够同时获取申万2021版本的二级行业分类 (`level='L2'`)，并将这些数据保存到数据库。

## 需求目标
1.  **增添二级行业获取功能**：修改 `fetch_data/fetch_index_classify.py` 脚本，使其能够调用 Tushare 接口获取申万2021版本的二级行业分类数据。
2.  **数据入库**：将获取到的二级行业数据保存到 PostgreSQL 数据库中。
3.  **统一入库**：考虑到 `fetch_index_classify.py` 已经支持一级行业分类的入库，修改后的脚本应将一级和二级行业分类数据都入库到**同一个 `tushare_index_classify` 表中**。这意味着需要确保表结构能够兼容两种数据，并使用合适的主键进行 Upsert。
4.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
5.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。
6.  **复用现有工具**：尽可能复用 `db_utils.py` 中已实现的通用数据库操作函数，特别是 `upsert_df_to_postgres`。

## 详细功能描述
1.  **修改 `fetch_index_classify.py`**：
    *   在原有的获取一级行业分类逻辑之后，添加获取二级行业分类的逻辑。
    *   调用 `pro.index_classify(level='L2', src='SW2021')` 接口获取二级行业数据。
    *   **数据合并处理**：获取到的一级和二级行业数据可以分别处理，然后都通过 `upsert_df_to_postgres` 存入 `tushare_index_classify` 表。
    *   **入库方式**: 批量入库。
    *   在 Tushare API 调用之间添加 `time.sleep()` 延时以避免频率限制。
2.  **数据库表结构和主键**：
    *   `tushare_index_classify` 表的主键应该能够唯一标识不同级别（L1, L2, L3）的行业分类。目前脚本中主键为 `["index_code", "src", "level"]`，这个主键是合适的，可以确保一级、二级、三级行业分类都能正确存储和更新。
    *   确保表结构能够容纳所有必要的字段，特别是针对二级行业可能新增的字段。

## 影响范围
-   `fetch_data/fetch_index_classify.py` (主要修改)
-   `tushare_index_classify` 表 (结构兼容性检查，现有入库逻辑调整)
-   `utils/db_utils.py` (确保 `upsert_df_to_postgres` 等函数可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   `fetch_data/fetch_index_classify.py` 脚本执行成功。
-   脚本能够同时获取申万2021版本的一级和二级行业分类数据。
-   一级和二级行业数据都成功保存到 PostgreSQL 数据库的 `tushare_index_classify` 表，并支持 Upsert。
-   日志输出清晰，能反映数据获取和入库过程。
-   数据库表结构兼容，主键定义无误。

## 期望输出
-   修改后的 `fetch_data/fetch_index_classify.py` 脚本。
-   执行脚本后，数据库中 `tushare_index_classify` 表包含申万一级和二级行业分类数据。
