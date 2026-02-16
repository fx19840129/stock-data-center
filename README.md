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

*(注意：其他指数相关表可能由 `fetch_data` 中的特定抓取脚本创建。它们的模式通常会反映相应的 Tushare Pro API 提供的数据字段。)*

## 设置与配置

1.  **Tushare Pro 账户**：注册 Tushare Pro 账户并获取您的 API Token。
2.  **PostgreSQL 数据库**：确保您有一个正在运行的 PostgreSQL 实例，并且可以从运行脚本的地方访问。
3.  **环境变量**：在项目根目录（与 `config.py` 同级）创建 `.env` 文件，用于存储您的敏感凭据。
    ```
    TUSHARE_TOKEN=your_tushare_pro_token_here
    DB_USER=your_db_username
    DB_PASSWORD=your_db_password
    DB_HOST=your_db_host (e.g., localhost or IP address)
    DB_PORT=5432
    DB_NAME=your_database_name (e.g., stock_db)
    ```
    `config.py` 模块将自动加载这些变量。
4.  **依赖项**：安装所需的 Python 库。建议在安装必要的包后，使用 `pip freeze > requirements.txt` 创建 `requirements.txt` 文件，然后使用 `pip install -r requirements.txt` 进行安装。主要依赖项包括 `pandas`, `sqlalchemy`, `psycopg2-binary`, `tushare`, `python-dotenv`, `numpy`。

## 使用方法

请确保您的 `.env` 文件配置正确，并且已安装所有依赖项。

1.  **抓取交易日历数据**：
    ```bash
    python fetch_trade_cal.py
    ```
    此脚本将把从 1990 年到未来一年的交易日历信息填充到 `trade_cal` 表中。

2.  **抓取股票基础信息**：
    ```bash
    python fetch_stocks_basic.py
    ```
    此脚本将把所有上市状态的股票基础数据填充到 `stock_basic` 表中。

3.  **抓取股票日线数据**：
    ```bash
    python fetch_stocks_daily.py --start-date YYYYMMDD [--end-date YYYYMMDD] [--dangerously-skip-permissions]
    ```
    将 `YYYYMMDD` 替换为您想要的开始和结束日期（例如，`20230101`）。`--dangerously-skip-permissions` 标志是脚本内部的安全机制，目前在某些上下文中需要执行。此脚本将抓取日线数据，计算各种技术指标，并将其存储在 `stocks_daily` 表中。

4.  **抓取指数及其他数据**：
    `fetch_data/` 目录中的脚本可以类似地运行。例如，抓取基础指数信息：
    ```bash
    python fetch_data/fetch_index_basic.py
    ```
    请查阅各个脚本文件以获取具体的参数和使用详情。

## 项目结构

有关项目目录结构、核心模块、其功能和接口的详细说明，请参阅 `Project_Structure.md` 文档。

## 贡献

欢迎贡献！请提出问题以报告错误或提出功能请求，并提交拉取请求以改进项目。

## 许可证

本项目采用 MIT 许可证开源。详情请参阅 LICENSE 文件。
