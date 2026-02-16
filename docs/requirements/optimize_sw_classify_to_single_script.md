# 需求文档：优化申万行业分类获取为统一脚本

## 需求背景
目前 `projects/stock-data-center` 项目中，申万行业分类数据（L1, L2, L3）的获取分散在 `fetch_index_classify.py`（获取 L1 和 L2）和 `fetch_index_member_all.py`（获取 L3，但主要用于获取成分股，间接获取 L3）两个脚本中。虽然 Tushare 的 `pro.index_classify()` 接口可以通过 `level` 参数来区分不同级别的行业分类，但目前的代码实现未能充分利用这一特性进行统一管理和复用。为了提高代码的内聚性、可维护性和复用性，需要对这两个脚本进行优化和整合。

## 需求目标
1.  **整合为统一脚本**：创建一个或修改现有脚本，使其能够通过参数（例如 `level`）控制，获取申万2021版本的一级 (L1)、二级 (L2) 和三级 (L3) 行业分类数据。
2.  **统一入库**：所有级别的行业分类数据都入库到同一个 `tushare_index_classify` 表中。
3.  **淘汰冗余脚本**：在完成整合后，如果 `fetch_index_member_all.py` 脚本不再需要独立获取 L3 行业分类，或者可以更好地重构以利用统一脚本，则应进行相应的调整或删除。
4.  **数据持久化**：确保所有获取到的行业分类数据都保存到 PostgreSQL 数据库中，并支持 Upsert。
5.  **适配 `config.py`**：所有 Tushare API 的调用和数据库连接都应继续通过 `config.py` 中的配置进行。
6.  **日志和错误处理**：确保脚本在执行过程中有良好的日志输出，并能妥善处理各种异常情况。
7.  **复用现有工具**：尽可能复用 `db_utils.py` 中已实现的通用数据库操作函数，特别是 `upsert_df_to_postgres`。

## 详细功能描述

### 整合策略
-   **方案一（推荐）：修改 `fetch_index_classify.py`**
    *   将 `fetch_index_classify.py` 改造为一个更通用的脚本，支持通过命令行参数（或函数参数）指定 `level` (L1, L2, L3) 来获取不同级别的申万行业分类。
    *   在脚本内部，循环遍历需要的 `level` (L1, L2, L3)，或者根据命令行参数执行特定 `level` 的获取。
    *   调用 `pro.index_classify(level='Lx', src='SW2021')` 接口获取数据。
    *   将获取到的数据都通过 `upsert_df_to_postgres` 存入 `tushare_index_classify` 表。
    *   `fetch_index_member_all.py` 中获取 L3 行业分类的逻辑，应改为从 `tushare_index_classify` 表中读取 L3 数据，而不是再次调用 `pro.index_classify()` 接口。如果 `fetch_index_member_all.py` 主要功能是获取成分股，且不包含 L3 行业分类的入库逻辑，则可考虑删除其重复的 L3 获取逻辑。

### 各脚本具体修改

1.  **`fetch_data/fetch_index_classify.py`**
    *   **改造功能**：使其成为获取申万 L1, L2, L3 行业分类的通用入口。
    *   **新增参数**：支持通过命令行参数（例如 `--levels L1 L2 L3`）或默认内部参数，决定获取哪些级别的行业分类。
    *   **循环获取**：在 `fetch_and_save_index_classify` 函数内部，可以循环遍历 `'L1'`, `'L2'`, `'L3'`，为每个 `level` 调用 `pro.index_classify()`。
    *   **入库方式**: 批量入库。
    *   在 Tushare API 调用之间添加 `time.sleep()` 延时。
    *   确保 `tushare_index_classify` 表的 `PRIMARY_KEYS = ["index_code", "src", "level"]` 仍然适用。
    *   **表结构定义**: `tushare_index_classify` 表结构应该包含 `index_code`, `index_name`, `level`, `category`, `src`, `parent_code` 等字段。

2.  **`fetch_data/fetch_index_member_all.py`**
    *   **依赖调整**：修改脚本中获取 L3 行业代码的逻辑。它应该改为从 PostgreSQL 数据库的 `tushare_index_classify` 表中查询 `level='L3'` 的记录，而不是再次调用 Tushare API。
    *   **代码清理**：删除任何与重复获取 L3 行业分类相关的代码。

### 数据库表结构
-   `tushare_index_classify` 表的结构需要支持 L1, L2, L3 的所有字段，例如：
    ```sql
    CREATE TABLE IF NOT EXISTS tushare_index_classify (
        index_code VARCHAR(20) NOT NULL,
        src VARCHAR(20) NOT NULL,
        level VARCHAR(5) NOT NULL,
        index_name VARCHAR(255),
        parent_code VARCHAR(20), -- 用于存储父级代码
        PRIMARY KEY (index_code, src, level)
    );
    ```

## 影响范围
-   `fetch_data/fetch_index_classify.py` (主要修改)
-   `fetch_data/fetch_index_member_all.py` (修改 L3 获取逻辑)
-   `tushare_index_classify` 表 (结构兼容性检查，现有入库逻辑调整)
-   `utils/db_utils.py` (确保 `upsert_df_to_postgres` 等函数可用)
-   `config.py` (Tushare Token 和数据库配置)

## 验收标准
-   `fetch_data/fetch_index_classify.py` 脚本能够成功获取并入库申万 L1, L2, L3 所有级别的行业分类数据。
-   `fetch_data/fetch_index_member_all.py` 不再直接调用 Tushare API 获取 L3 行业分类，而是从数据库中读取。
-   日志输出清晰，能反映数据获取和入库过程。
-   数据库表结构正确，主键定义无误。

## 期望输出
-   修改后的 `fetch_data/fetch_index_classify.py` 脚本。
-   修改后的 `fetch_data/fetch_index_member_all.py` 脚本。
-   执行脚本后，数据库中 `tushare_index_classify` 表包含申万 L1, L2, L3 所有级别的行业分类数据。
