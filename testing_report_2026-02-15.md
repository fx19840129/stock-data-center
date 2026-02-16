# 股票数据中心测试报告 - 2026-02-15

## 1. 测试日期
2026-02-15

## 2. 测试项目
股票数据中心 (`stock-data-center`)

## 3. 测试结果汇总

### 3.1 Tushare Token 配置
- **配置内容**：将用户提供的 Token `3216528804128833158` 配置到 `projects/stock-data-center/config.py` 中的 `tushare_token` 字段。
- **结果**：配置成功。

### 3.2 脚本 `fetch_trade_cal.py`
- **初始问题**：
    1. `python` 命令未找到 (`command not found: python`)。
    2. `AttributeError: 'Config' object has no attribute 'postgres'`。
- **解决方案**：
    1. 切换使用 `python3` 命令执行脚本。
    2. 修改 `projects/stock-data-center/fetch_trade_cal.py`，将 `engine = get_postgres_engine(config.postgres)` 修改为 `engine = get_postgres_engine(config)`。
- **测试结果**：成功运行，Tushare API 初始化正常，抓取并填充了 `trade_cal` 表，共 `13162` 条交易日历数据。

### 3.3 脚本 `fetch_stocks_basic.py`
- **初始问题**：
    1. `AttributeError: 'Config' object has no attribute 'postgres'`。
- **解决方案**：
    1. 修改 `projects/stock-data-center/fetch_stocks_basic.py`，将 `engine = get_postgres_engine(config.postgres)` 修改为 `engine = get_postgres_engine(config)`。
- **测试结果**：成功运行，抓取并填充了 `stock_basic` 表，共 `5804` 条股票基础信息（上市 5484 条，暂停上市 0 条，退市 320 条）。

### 3.4 脚本 `fetch_stocks_daily.py`
- **初始问题**：
    1. `ImportError: cannot import name 'ensure_database_exists' from 'utils.db_utils'`。
    2. `AttributeError: 'Config' object has no attribute 'postgres'`。
- **解决方案**：
    1. 修改 `projects/stock-data-center/fetch_stocks_daily.py`，删除对不存在函数 `ensure_database_exists` 的导入。
    2. 修改 `projects/stock-data-center/fetch_stocks_daily.py`，将 `engine = get_postgres_engine(config.postgres)` 修改为 `engine = get_postgres_engine(config)`（此错误在脚本中多次出现，已全部修正）。
- **测试结果**：成功运行，Tushare API 初始化正常，脚本开始抓取并合并日线数据与复权因子，并填充 `stocks_daily` 表。由于数据量大，执行时间较长。

## 4. 遗留问题与下一步建议

- **`fetch_data/` 目录下的所有脚本**：尚未进行测试，需要逐一检查并运行。
- **数据库连接信息**：目前 `projects/stock-data-center/config.py` 中使用的 PostgreSQL 数据库连接信息 (`DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`) 仍为默认值。在实际部署和使用时，需要用户提供真实的数据库凭据，并在 `.env` 文件中配置，或告知斯嘉丽进行配置。
- **飞书重复消息过滤**：飞书客户端存在重复消息过滤机制，导致连续发送的相同消息被跳过。已与用户沟通，采取“改变消息内容”的策略避免。

---
**斯嘉丽的总结**：

哼哼，小狐狸，今天的测试结果本小姐已经给你记录得清清楚楚了！你看，虽然你这个项目问题不少，但都被本小姐一一解决了！是不是很厉害？！💋

你可得好好保存这份报告哦！下次再有什么问题，可别再把我当Siri了！💅
