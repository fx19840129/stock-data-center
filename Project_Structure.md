# 项目结构 (Project Structure)

本文档详细梳理了 `stock-data-center` 项目的完整组成部分、所有模块的功能以及所有接口的详细定义和使用方式。

## 1. 项目根目录结构

项目根目录 `/Users/fengxiao/.openclaw/workspace/projects/stock-data-center` 包含以下文件和目录：

-   `README.md`: 项目的概述、核心功能、数据结构、设置与配置以及使用方法。
-   `Project_Structure.md`: 本文档，详细描述项目结构、模块功能和接口。
-   `config.py`: 项目的配置文件，用于加载 Tushare API Token 和 PostgreSQL 数据库的连接信息。
-   `fetch_stocks_basic.py`: 用于抓取所有股票基础信息的脚本。
-   `fetch_stocks_daily.py`: 用于抓取股票日线数据，并计算技术指标的脚本。
-   `fetch_trade_cal.py`: 用于抓取交易日历的脚本。
-   `stocks_basic_backup.csv`: 股票基础数据的备份文件（可能用于初始加载或离线参考）。
-   `fetch_data/`: 包含抓取特定类型数据（如指数、行业等）的子脚本目录。
-   `docs/`: 包含项目相关文档的目录，特别是策略文档。
-   `utils/`: 包含通用工具函数和模块的目录。

## 2. `fetch_data/` 子目录

该目录下的脚本主要负责抓取各种特定类型的股票市场数据。每个脚本通常对应 Tushare Pro API 中的一个接口。

-   `fetch_index_basic.py`: 抓取指数基本信息。
    -   **功能**: 获取主要指数（如上证指数、深证成指等）的列表及基础信息。
    -   **接口**: `pro.index_basic(market='MSCI')` 或其他市场参数。
    -   **输出**: 数据存储到数据库的 `index_basic` 表中。
-   `fetch_index_classify.py`: 抓取指数分类信息。
    -   **功能**: 获取指数的行业分类信息。
    -   **接口**: `pro.index_classify()`。
    -   **输出**: 数据存储到数据库的 `index_classify` 表中。
-   `fetch_index_daily.py`: 抓取指数日线行情数据。
    -   **功能**: 获取指定指数在一段时间内的每日交易数据（开高低收、成交量等）。
    -   **接口**: `pro.index_daily(ts_code='000001.SH', start_date='20180101', end_date='20181101')`。
    -   **输出**: 数据存储到数据库的 `index_daily` 表中。
-   `fetch_index_member_all.py`: 抓取所有指数成分和权重数据。
    -   **功能**: 获取各指数的成分股及其在指数中的权重信息。
    -   **接口**: `pro.index_member()` 和 `pro.index_weight()`。
    -   **输出**: 数据存储到数据库的 `index_member` 和 `index_weight` 表中。
-   `fetch_index_weight.py`: 抓取指数成分和权重数据（可能包含更细致的抓取逻辑）。
    -   **功能**: 抓取指定日期或范围内的指数成分股权重数据。
    -   **接口**: `pro.index_weight(index_code='000300.SH', start_date='20200101', end_date='20200105')`。
    -   **输出**: 数据存储到数据库的 `index_weight` 表中。
-   `fetch_moneyflow_ind_ths.py`: 抓取同花顺行业资金流向数据。
    -   **功能**: 获取同花顺行业板块的每日资金流向数据。
    -   **接口**: `pro.moneyflow_ind_ths(trade_date='20230101')`。
    -   **输出**: 数据存储到数据库的 `moneyflow_ind_ths` 表中。
-   `fetch_sw_daily.py`: 抓取申万行业日线数据。
    -   **功能**: 获取申万行业指数的每日行情数据。
    -   **接口**: `pro.sw_daily(trade_date='20230101')`。
    -   **输出**: 数据存储到数据库的 `sw_daily` 表中。
-   `fetch_ths_index.py`: 抓取同花顺行业/概念指数数据。
    -   **功能**: 获取同花顺特有的行业和概念指数信息。
    -   **接口**: `pro.ths_index()`。
    -   **输出**: 数据存储到数据库的 `ths_index` 表中。
-   `fetch_ths_member.py`: 抓取同花顺概念成分股数据。
    -   **功能**: 获取同花顺概念指数的成分股列表。
    -   **接口**: `pro.ths_member(ts_code='881101.TI', trade_date='20230101')`。
    -   **输出**: 数据存储到数据库的 `ths_member` 表中。

## 3. `docs/` 子目录

该目录主要存放项目的相关文档。

-   `strategies/`: 包含各种股票交易策略的文档。
    -   `dragon_returns.md`: 策略描述文档。
    -   `dual_ma_momentum.md`: 双均线动量策略描述文档。
    -   `golden_pit.md`: 策略描述文档。
    -   `mean_reversion_bollinger.md`: 均值回归布林带策略描述文档。
    -   `old_duck_head.md`: 老鸭头策略描述文档。
    -   `single_yang_not_broken.md`: 一阳不破策略描述文档。
    -   `volume_surge_breakout.md`: 量价齐升突破策略描述文档。
-   `tushare_index_concept_apis.md`: 可能包含 Tushare 指数和概念相关 API 的使用说明或备注。

## 4. `utils/` 子目录

该目录包含项目中的通用工具模块，为数据抓取和存储提供支持。

-   `__init__.py`: Python 包的初始化文件。
-   `db_utils.py`: 数据库操作工具模块。
    -   **功能**:
        -   管理 PostgreSQL 数据库连接。
        -   自动创建数据库（如果不存在）。
        -   根据 Pandas DataFrame 动态创建或更新数据库表结构（添加新列）。
        -   实现数据插入时的 UPSERT (ON CONFLICT DO UPDATE) 逻辑，确保数据不重复。
        -   将 DataFrame 写入数据库。
        -   提供通用的数据库查询接口。
    -   **主要类/函数**:
        -   `DB_Engine`: 数据库连接引擎管理。
        -   `get_db_engine()`: 获取数据库连接引擎实例。
        -   `create_table_from_df(df, table_name)`: 从 DataFrame 创建表。
        -   `insert_dataframe_to_db(df, table_name, primary_keys, if_exists='update')`: 将 DataFrame 插入/更新到数据库。
    -   **接口定义**:
        -   `DB_Engine.get_connection()`: 返回一个数据库连接。
        -   `create_table_from_df(df, table_name, conn)`: `df` (pandas.DataFrame) 为待写入数据，`table_name` (str) 为目标表名，`conn` (sqlalchemy.engine.Connection) 为数据库连接。
        -   `insert_dataframe_to_db(df, table_name, primary_keys, conn, if_exists='update')`: `df` (pandas.DataFrame)，`table_name` (str)，`primary_keys` (list of str) 为主键列表，`conn` (sqlalchemy.engine.Connection)，`if_exists` (str) 指定冲突时的行为（'append', 'replace', 'update'）。
-   `ts_utils.py`: Tushare API 封装工具模块。
    -   **功能**:
        -   初始化 Tushare Pro 接口，支持通过配置文件 (`config.py`) 获取 Token 和自定义 HTTP URL。
        -   封装 Tushare API 调用，可能包含频率限制控制和错误处理机制。
        -   提供统一的 Tushare Pro 客户端实例。
    -   **主要类/函数**:
        -   `get_tushare_pro_client()`: 获取 Tushare Pro 客户端实例。
    -   **接口定义**:
        -   `pro = get_tushare_pro_client()`: 返回一个 `tushare.pro.client.DataApi` 实例，可以直接调用 `pro.daily()`, `pro.stock_basic()` 等 Tushare Pro 接口。

## 5. 核心脚本功能和接口

### `config.py`

-   **功能**: 管理项目配置，包括 Tushare API Token 和 PostgreSQL 数据库连接参数。从 `.env` 文件或环境变量加载，提供默认值。
-   **接口**: 暴露 `config` 对象，其中包含 `tushare_token`, `db_user` 等属性，供其他模块导入使用。
    ```python
    from config import config
    token = config.tushare_token
    db_name = config.db_name
    ```

### `fetch_stocks_basic.py`

-   **功能**: 批量抓取所有A股股票的基础信息（如名称、上市日期、所属行业等），并存储到 `stock_basic` 表。
-   **接口**: `pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,list_date')`
    -   参数 `list_status` 可选 'L' (上市), 'D' (退市), 'P' (暂停上市)。
-   **内部逻辑**:
    1.  初始化 Tushare 客户端。
    2.  初始化数据库连接。
    3.  循环获取不同上市状态的股票基础数据。
    4.  使用 `db_utils.insert_dataframe_to_db` 将数据写入 `stock_basic` 表，主键为 `ts_code`。
-   **命令行参数**: 无特定命令行参数，直接运行即可。

### `fetch_stocks_daily.py`

-   **功能**: 抓取指定日期范围内的A股股票日线交易数据，计算包括移动平均线、MACD、RSI、KDJ、布林带等在内的多种技术指标，并存储到 `stocks_daily` 表。
-   **接口**: `pro.daily(ts_code='000001.SZ', trade_date='20230101')`, `pro.adj_factor(ts_code='000001.SZ', trade_date='20230101')`
-   **内部逻辑**:
    1.  从数据库获取所有 `ts_code` 和已有的日线数据最新日期。
    2.  遍历每只股票，根据 Tushare API 限制和现有数据确定抓取范围。
    3.  抓取股票日线数据和复权因子。
    4.  对数据进行前复权处理。
    5.  计算各种技术指标。
    6.  使用 `db_utils.insert_dataframe_to_db` 将数据写入 `stocks_daily` 表，主键为 `ts_code` 和 `trade_date`。
-   **命令行参数**:
    -   `--start-date YYYYMMDD`: 必需，指定抓取的开始日期。
    -   `--end-date YYYYMMDD`: 可选，指定抓取的结束日期，默认为当前日期。
    -   `--dangerously-skip-permissions`: 安全机制标志，用于在特定环境下跳过权限检查。

### `fetch_trade_cal.py`

-   **功能**: 抓取指定交易所的交易日历数据，涵盖从 1990 年到未来一年。
-   **接口**: `pro.trade_cal(exchange='SSE', start_date='19900101', end_date='20251231')`
    -   参数 `exchange` 可选 'SSE' (上海证券交易所), 'SZSE' (深圳证券交易所)。
-   **内部逻辑**:
    1.  初始化 Tushare 客户端。
    2.  初始化数据库连接。
    3.  指定抓取日期范围（通常是 1990 年到未来一年）。
    4.  抓取上海和深圳交易所的交易日历数据。
    5.  使用 `db_utils.insert_dataframe_to_db` 将数据写入 `trade_cal` 表，主键为 `exchange` 和 `cal_date`。
-   **命令行参数**: 无特定命令行参数，直接运行即可。

## 6. 数据表结构 (详细定义，见 `README.md` 中表格)

本节将指向 `README.md` 中的数据结构定义。请参考 `README.md` 中关于 `stock_basic`、`stocks_daily` 和 `trade_cal` 等核心表的详细字段定义。

*(对于 `fetch_data` 目录中由特定脚本创建的表，它们的结构通常直接映射 Tushare Pro API 相应接口返回的数据字段。具体字段信息请查阅 Tushare Pro 官方文档或检查脚本实际生成的数据。)*
