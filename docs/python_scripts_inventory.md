# Python 脚本清单

本文档列出 `stock-data-center` 子项目下所有 Python 脚本的路径与用途，便于查阅和维护。

---

## 1. 配置与工具（utils/）

| 路径 | 用途 |
|------|------|
| `utils/config.py` | 从项目根目录 `.env` 加载配置（Tushare Token/URL、PostgreSQL 连接），供全项目引用。 |
| `utils/__init__.py` | utils 包初始化。 |
| `utils/ts_utils.py` | Tushare Pro 客户端封装：`get_pro_api(token, http_url)`。 |
| `utils/db_utils.py` | PostgreSQL 工具：`get_postgres_engine`、`create_table_if_not_exists`、`alter_table_add_columns_if_not_exists`、`upsert_df_to_postgres`、`query_df_from_postgres`、`count_table_records`。 |

---

## 2. fetch/ — 所有下载脚本（统一目录）

**推荐执行顺序**：先 `fetch_trade_cal.py` → `fetch_stocks_basic.py` → `fetch_stocks_daily.py`，再按需运行其他脚本。

| 路径 | 用途 | 主要 Tushare 接口 | 入库表 |
|------|------|-------------------|--------|
| `fetch/fetch_trade_cal.py` | 抓取交易日历（1990 年至未来一年，沪/深） | `pro.trade_cal()` | `trade_cal` |
| `fetch/fetch_stocks_basic.py` | 抓取股票基础信息（上市/退市/暂停上市） | `pro.stock_basic()` | `stock_basic` |
| `fetch/fetch_stocks_daily.py` | 抓取个股日线 + 前复权 + 技术指标（MA/MACD/RSI/KDJ/布林带等） | `pro.daily()`, `pro.adj_factor()`, `pro.daily_basic()` 等 | `stocks_daily` |
| `fetch/fetch_index_basic.py` | 指数基本信息 | `pro.index_basic()` | 指数基础表 |
| `fetch/fetch_index_classify.py` | 申万行业分类（L1/L2，SW2021） | `pro.index_classify(level=, src='SW2021')` | 指数分类表 |
| `fetch/fetch_index_daily.py` | 指数日线行情 | `pro.index_daily()` | 指数日线表 |
| `fetch/fetch_index_member_all.py` | 申万三级行业成分股 | `pro.index_member_all(l3_code=)` | 成分股相关表 |
| `fetch/fetch_index_weight.py` | 指数成分股权重（从 DB 读指数列表） | `pro.index_weight()` | `index_weight` 等 |
| `fetch/fetch_sw_daily.py` | 申万行业日线 | `pro.sw_daily()` | `sw_daily` |
| `fetch/fetch_ths_index.py` | 同花顺概念/行业指数列表 | `pro.ths_index()` | `tushare_ths_index` 等 |
| `fetch/fetch_ths_member.py` | 同花顺概念成分股 | `pro.ths_member()` | 同花顺成分表 |
| `fetch/fetch_ths_daily.py` | 同花顺指数日线 | `pro.ths_daily()` | 同花顺日线表 |
| `fetch/fetch_moneyflow_ths.py` | 个股资金流向（同花顺） | `pro.moneyflow_ths()` | 资金流向表 |
| `fetch/fetch_moneyflow_ind_ths.py` | 同花顺行业资金流向 | `pro.moneyflow_ind_ths()` | 行业资金流向表 |
| `fetch/fetch_moneyflow_cnt_ths.py` | 同花顺概念板块资金流向 | `pro.moneyflow_cnt_ths()` | 概念资金流向表 |
| `fetch/fetch_stk_factor_pro.py` | 股票因子（Pro） | `pro.stk_factor_pro()` 等 | `tushare_stk_factor_pro` |
| `fetch/fetch_pro_bar_to_db.py` | 按 `stock_basic` 列表拉取 pro_bar 日线（含换手率、量比），支持续传 | `pro.pro_bar()` | `stocks_pro_bar_daily` |

---

## 3. scripts/ — 辅助脚本

| 路径 | 用途 |
|------|------|
| `scripts/check_db_tables.py` | 检查指定表是否存在并输出记录数（如 `trade_cal`、`stock_basic`、`stocks_daily` 等）。 |

---

## 统计汇总

| 类别 | 脚本数量 |
|------|----------|
| 配置与工具（utils/） | 4（config + __init__ + ts_utils + db_utils） |
| 下载脚本（fetch/） | 17 |
| 辅助脚本（scripts/） | 1 |
| **合计** | **22 个 .py 文件** |

---

## 运行与依赖说明

- **运行方式**：在**项目根目录**执行，例如：`python fetch/fetch_trade_cal.py`、`python fetch/fetch_index_basic.py`。各脚本内部已将项目根加入 `sys.path`，无需额外设置。
- **配置**：所有配置来自项目根目录的 `.env`，由 `utils/config.py` 加载，见 README「设置与配置」。
- **工具类用法**：见 README「[工具类 (utils) 使用说明](../README.md#工具类-utils-使用说明)」。
