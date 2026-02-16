# 股票数据中心

## 项目概览

`stock-data-center` 是一个自动化、鲁棒的数据管道，旨在全面收集、处理和存储**股票市场与指数数据**。它利用 Tushare Pro API 收集基础股票信息、个股日交易数据、各类指数数据（基础、日线、分类、成分股、权重、资金流向）以及重要的市场日历。系统通过计算一系列技术指标丰富原始数据，并高效地将所有数据存储到 PostgreSQL 数据库中。这为深入的股票分析、策略回测和量化研究应用提供了基础数据层。

## 核心功能

*   **自动化数据收集**：获取最新信息，包括：
    *   **股票基础信息**：所有股票状态（上市、退市、暂停上市）的基础信息。
    *   **股票日线数据**：个股的全面日交易指标。
    *   **市场指数**：指数基础信息、指数日线数据、指数分类、成分股列表和指数权重。
    *   **行业与概念数据**：申万 (SW) 行业日线数据、同花顺 (THS) 指数及其成分股数据、行业资金流向。
    *   **交易日历**：同步并存储股票市场交易日历数据，准确识别交易日和节假日，这对于时间序列分析至关重要。
*   **高级数据处理**：
    *   **前复权 (QFQ)**：使用 Tushare 的 `adj_factor` 精确调整历史股票价格，反映真实价格变动，确保数据分析的一致性。
    *   **广泛的技术指标计算**：计算日线股票数据的关键技术分析指标，包括移动平均线 (MA)、成交量移动平均线、振幅、价格极值（例如 20 日高点/低点）、MACD（平滑异同移动平均线）、RSI（相对强弱指数）、KDJ（随机指标）和布林带。同时识别涨停事件。
*   **强大的数据库集成**：
    *   使用 PostgreSQL 进行可靠、可扩展和结构化的数据存储。
    *   包含 `db_utils` 模块，用于无缝的数据库交互，处理连接管理、自动数据库创建以及动态表/列模式调整。
*   **高效数据管理**：实现 UPSERT（冲突时更新）逻辑，用于无缝数据更新，防止重复并保持数据完整性。如果表不存在，将自动创建具有预定义、全面的模式的表。
*   **API 频率限制遵守**：内置延迟和重试机制，以在数据抓取期间遵守 Tushare API 的频率限制，确保操作稳定合规。
*   **模块化和可扩展**：采用模块化的 Python 脚本设计，职责分离清晰（例如，不同数据类型的专用脚本），便于维护和未来扩展。
*   **灵活的 Tushare API 客户端**：使用一个工具模块 (`ts_utils`) 初始化 Tushare Pro API，允许自定义 HTTP URL（例如，用于代理或私有部署）和安全的令牌管理。
*   **策略文档**：包含 `docs/strategies` 目录，用于存放各种股票交易策略（例如，“一阳穿多线”、“量价齐升突破”、“均值回归布林带”），这些策略可以利用收集到的数据。

## 工具类 (utils) 使用说明

项目在 `utils/` 下提供两类工具：**Tushare API 客户端**（`ts_utils`）和 **PostgreSQL 数据库操作**（`db_utils`）。所有抓取脚本均依赖这两类工具，开发新脚本时建议统一使用，以保持风格一致并减少重复代码。

### 1. ts_utils — Tushare Pro 客户端

| 方法 | 说明 |
|------|------|
| `get_pro_api(token, http_url=None)` | 初始化并返回 Tushare Pro API 实例；支持自定义 HTTP 地址（代理/私有部署）。 |

**参数**

- `token`：Tushare Pro Token（必填）。可从 `config.tushare_token` 或环境变量 `TUSHARE_TOKEN` 读取。
- `http_url`：可选。自定义 API 请求地址，不传则使用 Tushare 默认地址。

**返回值**：成功返回 `tushare.pro.client.DataApi` 实例，失败返回 `None`。

**使用示例**

```python
from utils.config import config
from utils.ts_utils import get_pro_api

# 使用 config 中的 token 与自定义 URL（推荐）
pro = get_pro_api(config.tushare_token, config.tushare_http_url)
if pro is None:
    raise RuntimeError("Tushare API 初始化失败")

# 调用任意 Tushare 接口
df = pro.trade_cal(exchange='SSE', start_date='20240101', end_date='20241231')
df_basic = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name')
```

**Token 使用规范（所有下载脚本统一遵守）**

- **唯一用法**：在脚本中通过 `get_pro_api(config.tushare_token, config.tushare_http_url)` 获取 Pro API，不要单独调用 `ts.set_token(...)`，也不要先取 `token = config.tushare_token` 再传入。
- **配置来源**：Token 与可选自定义地址由 `utils.config` 从项目根目录 `.env` 加载；对应环境变量为 `TUSHARE_TOKEN`、`TS_HTTP_URL`（可选）。
- **可选校验**：若需提前判断是否已配置，可使用 `if not config.tushare_token: ... return`；调用后若 `pro is None` 表示初始化失败，再做错误处理或退出。

---

### 2. db_utils — PostgreSQL 数据库工具

所有函数均需传入 SQLAlchemy 的 `Engine`，可通过 `get_postgres_engine(config)` 获取。

#### 2.1 连接与引擎

| 方法 | 说明 |
|------|------|
| `get_postgres_engine(cfg)` | 根据配置创建 PostgreSQL 的 SQLAlchemy Engine。 |

**使用示例**

```python
from utils.config import config
from utils.db_utils import get_postgres_engine

engine = get_postgres_engine(config)
# 后续所有 db_utils 函数均传入此 engine
```

#### 2.2 表结构管理

| 方法 | 说明 |
|------|------|
| `create_table_if_not_exists(engine, table_name, schema, new_columns=None)` | 若表不存在则用给定 DDL 建表；若表已存在且提供 `new_columns`，则对表追加新列。 |
| `alter_table_add_columns_if_not_exists(engine, table_name, columns)` | 对已存在的表按需添加列；`columns` 为 `{列名: 类型}`，如 `{'col': 'DECIMAL(20, 4)'}`。 |

**参数说明**

- `schema`：完整的 `CREATE TABLE ...` SQL 字符串。
- `new_columns`：可选，形如 `{'column_name': 'DECIMAL(20, 4)'}`，表已存在时追加这些列。

**使用示例**

```python
from utils.db_utils import get_postgres_engine, create_table_if_not_exists

engine = get_postgres_engine(config)
ddl = """
CREATE TABLE my_table (
    ts_code VARCHAR(20),
    trade_date DATE,
    close DECIMAL(20, 4),
    PRIMARY KEY (ts_code, trade_date)
);
"""
create_table_if_not_exists(engine, "my_table", ddl)
# 若后续 API 返回新字段，可追加列
create_table_if_not_exists(engine, "my_table", ddl, new_columns={"pct_chg": "DECIMAL(20, 4)"})
```

#### 2.3 数据写入与更新 (UPSERT)

| 方法 | 说明 |
|------|------|
| `upsert_df_to_postgres(df, engine, table_name, primary_keys)` | 将 DataFrame 以「主键冲突则更新」方式写入指定表。 |

**参数说明**

- `df`：待写入的 pandas DataFrame，列名需与表结构一致。
- `table_name`：目标表名。
- `primary_keys`：主键列名列表，如 `['ts_code', 'trade_date']`。冲突时按这些列更新其余列。

**注意**：表必须已存在且可被 SQLAlchemy 反射（如通过 `create_table_if_not_exists` 先建表）。空 DataFrame 会直接跳过写入。

**使用示例**

```python
import pandas as pd
from utils.db_utils import get_postgres_engine, upsert_df_to_postgres

engine = get_postgres_engine(config)
df = pd.DataFrame([{"ts_code": "000001.SZ", "trade_date": "2024-01-15", "close": 10.5}])
upsert_df_to_postgres(df, engine, "stocks_daily", primary_keys=["ts_code", "trade_date"])
```

#### 2.4 查询与统计

| 方法 | 说明 |
|------|------|
| `query_df_from_postgres(query, engine)` | 执行任意 SQL 查询，返回 pandas DataFrame；异常时返回空 DataFrame。 |
| `count_table_records(table_name, engine)` | 返回指定表的行数；异常时返回 `-1`。 |

**使用示例**

```python
from utils.db_utils import get_postgres_engine, query_df_from_postgres, count_table_records

engine = get_postgres_engine(config)

# 自定义查询
df = query_df_from_postgres(
    "SELECT ts_code, trade_date, close FROM stocks_daily WHERE trade_date >= '2024-01-01'",
    engine
)

# 表行数
n = count_table_records("stock_basic", engine)
```

---

### 3. 典型流程：从配置到拉数入库

新写一个「拉 Tushare 数据并入库」的脚本时，可按以下步骤使用工具类：

1. **加载配置与客户端**：用 `config` + `get_pro_api` 得到 `pro`。
2. **建库连接**：用 `get_postgres_engine(config)` 得到 `engine`。
3. **建表（若需要）**：用 `create_table_if_not_exists(engine, table_name, schema, new_columns)` 保证表存在。
4. **拉取数据**：用 `pro.xxx()` 得到 DataFrame，必要时做列名、类型、空值处理。
5. **写入/更新**：用 `upsert_df_to_postgres(df, engine, table_name, primary_keys)` 写入。
6. **如需续传或判断范围**：用 `query_df_from_postgres` 查已有数据（如每个 `ts_code` 的最大 `trade_date`），或用 `count_table_records` 做简单统计。

**完整示例（片段）**

```python
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from utils.config import config
from utils.ts_utils import get_pro_api
from utils.db_utils import (
    get_postgres_engine,
    create_table_if_not_exists,
    upsert_df_to_postgres,
    query_df_from_postgres,
)

def main():
    pro = get_pro_api(config.tushare_token, config.tushare_http_url)
    engine = get_postgres_engine(config)

    # 建表
    create_table_if_not_exists(engine, "example_table", "CREATE TABLE example_table (...)")

    # 拉数据
    df = pro.some_api(...)

    # 入库
    upsert_df_to_postgres(df, engine, "example_table", primary_keys=["id"])
```

**导入约定**：在项目根目录或已把项目根加入 `sys.path` 的情况下，使用 `from utils.ts_utils import get_pro_api` 和 `from utils.db_utils import ...`；若在子目录（如 `fetch_data/`）中运行，需先 `sys.path.append` 项目根再导入，或使用相对包路径（若项目以包形式运行）。

---

## 数据结构 (Data Schema)

系统在 PostgreSQL 数据库中填充多个表。关键表包括：

### `stock_basic` (股票基础信息)

| 字段          | 类型          | 描述                                           |
| :------------ | :------------ | :--------------------------------------------- |
| `ts_code`     | `VARCHAR(20)` | **主键**，TS 股票代码                          |
| `symbol`      | `VARCHAR(20)` | 股票代码（例如，000001）                       |
| `name`        | `VARCHAR(50)` | 股票简称                                       |
| `area`        | `VARCHAR(50)` | 公司所在地                                     |
| `industry`    | `VARCHAR(50)` | 所属行业                                       |
| `fullname`    | `VARCHAR(200)`| 公司全称                                       |
| `enname`      | `VARCHAR(200)`| 英文名称                                       |
| `cnspell`     | `VARCHAR(50)` | 拼音缩写                                       |
| `market`      | `VARCHAR(20)` | 市场类型                                       |
| `exchange`    | `VARCHAR(20)` | 交易所（例如，SSE, SZSE）                      |
| `curr_type`   | `VARCHAR(20)` | 货币类型                                       |
| `list_status` | `VARCHAR(10)` | 上市状态（L：上市，D：退市，P：暂停上市）      |
| `list_date`   | `VARCHAR(20)` | 上市日期                                       |
| `delist_date` | `VARCHAR(20)` | 退市日期                                       |
| `is_hs`       | `VARCHAR(10)` | 是否沪深港通标的                               |

### `stocks_daily` (日交易与技术数据)

| 字段           | 类型            | 描述                                           |
| :------------- | :-------------- | :--------------------------------------------- |
| `ts_code`      | `VARCHAR(20)`   | **主键**，TS 股票代码                          |
| `trade_date`   | `DATE`          | **主键**，交易日期                             |
| `open`         | `DECIMAL(20, 4)`| 开盘价                                         |
| `high`         | `DECIMAL(20, 4)`| 最高价                                         |
| `low`          | `DECIMAL(20, 4)`| 最低价                                         |
| `close`        | `DECIMAL(20, 4)`| 收盘价                                         |
| `pre_close`    | `DECIMAL(20, 4)`| 昨日收盘价                                     |
| `change`       | `DECIMAL(20, 4)`| 涨跌额                                         |
| `pct_chg`      | `DECIMAL(20, 4)`| 涨跌幅                                         |
| `vol`          | `DECIMAL(20, 4)`| 成交量（股）                                   |
| `amount`       | `DECIMAL(20, 4)`| 成交额（元）                                   |
| `adj_factor`   | `DECIMAL(20, 6)`| 复权因子（用于前复权）                         |
| `open_qfq`     | `DECIMAL(20, 4)`| 前复权开盘价                                   |
| `high_qfq`     | `DECIMAL(20, 4)`| 前复权最高价                                   |
| `low_qfq`      | `DECIMAL(20, 4)`| 前复权最低价                                   |
| `close_qfq`    | `DECIMAL(20, 4)`| 前复权收盘价                                   |
| `amplitude`    | `DECIMAL(20, 4)`| 振幅（%）                                      |
| `ma5`          | `DECIMAL(20, 4)`| 5 日移动平均线（前复权收盘价）                 |
| `ma10`         | `DECIMAL(20, 4)`| 10 日移动平均线（前复权收盘价）                |
| `ma20`         | `DECIMAL(20, 4)`| 20 日移动平均线（前复权收盘价）                |
| `turn`         | `DECIMAL(20, 4)`| 换手率（%）                                    |
| `turnover_rate`| `DECIMAL(20, 4)`| 调整后换手率（%）                              |
| `volume_ratio` | `DECIMAL(20, 4)`| 量比                                           |
| `pe`           | `DECIMAL(20, 4)`| 市盈率（TTM）                                  |
| `pe_ttm`       | `DECIMAL(20, 4)`| 市盈率（TTM，调整后）                          |
| `pb`           | `DECIMAL(20, 4)`| 市净率                                         |
| `ps`           | `DECIMAL(20, 4)`| 市销率                                         |
| `ps_ttm`       | `DECIMAL(20, 4)`| 市销率（TTM，调整后）                          |
| `dv_ratio`     | `DECIMAL(20, 4)`| 股息率                                         |
| `dv_ttm`       | `DECIMAL(20, 4)`| 股息率（TTM）                                  |
| `total_share`  | `DECIMAL(20, 4)`| 总股本                                         |
| `float_share`  | `DECIMAL(20, 4)`| 流通股本                                       |
| `free_share`   | `DECIMAL(20, 4)`| 自由流通股本                                   |
| `total_mv`     | `DECIMAL(20, 4)`| 总市值                                         |
| `circ_mv`      | `DECIMAL(20, 4)`| 流通市值                                       |
| `ma_v5`        | `DECIMAL(20, 4)`| 5 日成交量移动平均线                           |
| `ma_v10`       | `DECIMAL(20, 4)`| 10 日成交量移动平均线                          |
| `high_20`      | `DECIMAL(20, 4)`| 20 日最高价（前复权）                          |
| `low_20`       | `DECIMAL(20, 4)`| 20 日最低价（前复权）                          |
| `is_limit_up`  | `INTEGER`       | 是否涨停（1：是，0：否）                       |
| `macd_dif`     | `DECIMAL(20, 4)`| MACD DIF 线                                    |
| `macd_dea`     | `DECIMAL(20, 4)`| MACD DEA 线                                    |
| `macd_hist`    | `DECIMAL(20, 4)`| MACD 柱（MACD）                                |
| `rsi6`         | `DECIMAL(20, 4)`| 6 日相对强弱指数                               |
| `rsi12`        | `DECIMAL(20, 4)`| 12 日相对强弱指数                              |
| `rsi24`        | `DECIMAL(20, 4)`| 24 日相对强弱指数                              |
| `kdj_k`        | `DECIMAL(20, 4)`| KDJ K 值                                       |
| `kdj_d`        | `DECIMAL(20, 4)`| KDJ D 值                                       |
| `kdj_j`        | `DECIMAL(20, 4)`| KDJ J 值                                       |
| `boll_upper`   | `DECIMAL(20, 4)`| 布林带上轨                                     |
| `boll_mid`     | `DECIMAL(20, 4)`| 布林带中轨（MA）                               |
| `boll_lower`   | `DECIMAL(20, 4)`| 布林带下轨                                     |

### `trade_cal` (交易日历信息)

| 字段          | 类型          | 描述                                           |
| :------------ | :------------ | :--------------------------------------------- |
| `exchange`    | `VARCHAR(10)` | **主键**，交易所（例如，SSE, SZSE）            |
| `cal_date`    | `DATE`        | **主键**，日历日期（YYYYMMDD）                 |
| `is_open`     | `INT`         | 是否交易日（1：是，0：否）                     |
| `pretrade_date`| `VARCHAR(8)`  | 上一个交易日（YYYYMMDD）                       |

*(注意：其他指数相关表由 `fetch/` 目录下的抓取脚本创建，表结构对应 Tushare Pro API 返回字段。)*

## 设置与配置

1.  **Tushare Pro 账户**：注册 Tushare Pro 账户并获取您的 API Token。
2.  **PostgreSQL 数据库**：确保您有一个正在运行的 PostgreSQL 实例，并且可从运行脚本的环境访问。
3.  **环境变量**：在**项目根目录**创建 `.env` 文件，用于存储敏感凭据。配置由 `utils/config.py` 加载（配置已统一放在 `utils/` 下）。
    ```
    TUSHARE_TOKEN=your_tushare_pro_token_here
    TS_HTTP_URL=          # 可选，自定义 Tushare API 地址
    DB_USER=your_db_username
    DB_PASSWORD=your_db_password
    DB_HOST=your_db_host
    DB_PORT=5432
    DB_NAME=your_database_name
    ```
4.  **依赖项**：安装所需的 Python 库。建议在安装必要的包后，使用 `pip freeze > requirements.txt` 创建 `requirements.txt` 文件，然后使用 `pip install -r requirements.txt` 进行安装。主要依赖项包括 `pandas`, `sqlalchemy`, `psycopg2-binary`, `tushare`, `python-dotenv`, `numpy`。

## 使用方法

请确保您的 `.env` 文件配置正确，并且已安装所有依赖项。

所有**下载脚本**均位于 **`fetch/`** 目录下，请在项目根目录执行：

1.  **抓取交易日历**：
    ```bash
    python fetch/fetch_trade_cal.py
    ```
2.  **抓取股票基础信息**：
    ```bash
    python fetch/fetch_stocks_basic.py
    ```
3.  **抓取股票日线及技术指标**：
    ```bash
    python fetch/fetch_stocks_daily.py --start-date YYYYMMDD [--end-date YYYYMMDD] [--dangerously-skip-permissions]
    ```
4.  **抓取指数、资金流向、pro_bar 等**：在 `fetch/` 下运行对应脚本，例如：
    ```bash
    python fetch/fetch_index_basic.py
    python fetch/fetch_pro_bar_to_db.py --start-date YYYYMMDD
    ```
    更多脚本与用法见 [docs/python_scripts_inventory.md](docs/python_scripts_inventory.md)。

## 测试

- **快速可运行性测试**（不要求数据库或 Token）：在项目根目录执行 `./scripts/run_fetch_tests.sh`，检查 17 个下载脚本是否能正常启动并退出。
- **完整集成测试**（验证数据入库）：在项目根目录执行 `python scripts/run_fetch_integration_test.py`。会按依赖顺序执行所有下载脚本、校验配置与数据库连接，并在执行前后统计各表记录数以确认数据入库。**前提**：`.env` 中已正确配置 `TUSHARE_TOKEN` 及 PostgreSQL（`DB_HOST`、`DB_USER`、`DB_PASSWORD`、`DB_NAME` 等）。日志写入 `logs/fetch_integration_test_YYYYMMDD_HHMMSS.log`。

## 项目结构

- **配置**：`utils/config.py` 从项目根目录的 `.env` 加载配置（Tushare、PostgreSQL），供全项目使用。
- **工具类**：`utils/` 提供 Tushare 客户端（`ts_utils`）与 PostgreSQL 操作（`db_utils`），**使用方式见上文 [工具类 (utils) 使用说明](#工具类-utils-使用说明)**。
- **下载脚本**：所有数据抓取脚本统一放在 **`fetch/`** 目录下（交易日历、股票基础、日线、指数、资金流向、pro_bar 等）。
- **Python 脚本清单**：路径、用途、Tushare 接口与入库表见 **[docs/python_scripts_inventory.md](docs/python_scripts_inventory.md)**。
- 更多目录与接口说明见 `Project_Structure.md`。

## Tushare 接口与脚本映射

下表记录 Tushare 官方文档 `doc_id` 与项目 **`fetch/`** 目录下脚本的对应关系，便于对照官方文档与实现。完整版见 **[docs/interface_mapping/tushare_doc_id_mapping.md](docs/interface_mapping/tushare_doc_id_mapping.md)**。

| doc_id | Tushare 接口 | 官方文档 | 项目脚本（fetch/） |
|--------|--------------|----------|---------------------|
| 94 | `index_basic` 指数基本信息 | [doc_id=94](https://tushare.pro/document/2?doc_id=94) | `fetch_index_basic.py`；`fetch_index_weight.py`（读指数列表） |
| 96 | `index_weight` 指数成分和权重 | [doc_id=96](https://tushare.pro/document/2?doc_id=96) | `fetch_index_weight.py` |
| 95 | `index_daily` 指数日线行情 | [doc_id=95](https://tushare.pro/document/2?doc_id=95) | `fetch_index_daily.py` |
| 335 | `index_member_all` 申万行业成分构成 | [doc_id=335](https://tushare.pro/document/2?doc_id=335) | `fetch_index_member_all.py` |
| 181 | `index_classify` 申万行业分类 | [doc_id=181](https://tushare.pro/document/2?doc_id=181) | `fetch_index_classify.py` |
| 327 | `sw_daily` 申万行业日线 | [doc_id=327](https://tushare.pro/document/2?doc_id=327) | `fetch_sw_daily.py` |
| 348 | `moneyflow_ths` 个股资金流向(THS) | [doc_id=348](https://tushare.pro/document/2?doc_id=348) | `fetch_moneyflow_ths.py` |
| 371 | `moneyflow_cnt_ths` 同花顺概念板块资金流向 | [doc_id=371](https://tushare.pro/document/2?doc_id=371) | `fetch_moneyflow_cnt_ths.py` |
| 343 | `moneyflow_ind_ths` 同花顺行业资金流向 | [doc_id=343](https://tushare.pro/document/2?doc_id=343) | `fetch_moneyflow_ind_ths.py` |
| 259 | `ths_index` 同花顺概念和行业指数 | [doc_id=259](https://tushare.pro/document/2?doc_id=259) | `fetch_ths_index.py` |
| 260 | `ths_daily` 同花顺板块指数行情 | [doc_id=260](https://tushare.pro/document/2?doc_id=260) | `fetch_ths_daily.py` |
| 261 | `ths_member` 同花顺概念板块成分 | [doc_id=261](https://tushare.pro/document/2?doc_id=261) | `fetch_ths_member.py` |

**说明**：`fetch_index_weight.py` 的指数列表从数据库表读取，不直接调 Tushare `index_basic`。新增或变更接口脚本时，须同步更新上表及 **docs/interface_mapping/tushare_doc_id_mapping.md**。

## 文档规范

- **需求文档**：所有需求文档（含功能需求、优化需求、数据入库需求等）必须放在 **`docs/requirements`** 目录下，不得放在其他路径。新增或生成的需求文档请统一置于该目录，便于管理与查阅。
- **Tushare 接口映射**：**每开发或修改一个 Tushare 接口脚本，都必须同步更新** [docs/interface_mapping/tushare_doc_id_mapping.md](docs/interface_mapping/tushare_doc_id_mapping.md) **以及本 README 中的「[Tushare 接口与脚本映射](#tushare-接口与脚本映射)」**，保证 doc_id、接口名与 `fetch/` 下脚本的对应关系准确可查。

## 贡献

欢迎贡献！请提出问题以报告错误或提出功能请求，并提交拉取请求以改进项目。

## 许可证

本项目采用 MIT 许可证开源。详情请参阅 LICENSE 文件。
