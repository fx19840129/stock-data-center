# 需求文档：统一 `fetch_moneyflow_ths.py` 脚本的 Tushare Token 使用方式

## 需求背景
目前 `projects/stock-data-center/fetch_data/fetch_moneyflow_ths.py` 脚本直接在脚本内部使用 `ts.set_token(cfg.tushare_token)` 来初始化 Tushare API 对象。然而，在 `utils/ts_utils.py` 中已经定义了 `get_pro_api()` 函数，用于统一获取 Tushare API 对象的逻辑。为了保持整个项目代码风格的一致性、提高模块的复用性及未来的可维护性，需要将 `fetch_moneyflow_ths.py` 脚本中获取 Tushare API 对象的方式，统一为调用 `get_pro_api()` 函数。

## 需求目标
1.  **统一 Token 获取方式**：修改 `fetch_moneyflow_ths.py` 脚本，使其通过调用 `utils.ts_utils.get_pro_api()` 函数来获取 Tushare API 对象。
2.  **移除重复代码**：移除脚本中直接设置 `ts.set_token()` 和初始化 `pro = ts.pro_api()` 的代码。
3.  **保持功能不变**：确保修改后脚本原有的数据获取、处理和入库功能不受影响。

## 详细功能描述
1.  **修改 `fetch_moneyflow_ths.py`**：
    *   **移除导入 `tushare` 模块中的 `ts` 对象**：将 `import tushare as ts` 替换为 `from utils.ts_utils import get_pro_api`。
    *   **移除 Token 设置代码**：删除 `ts.set_token(cfg.tushare_token)` 和 `pro = ts.pro_api()`。
    *   **调用 `get_pro_api`**：在 `fetch_moneyflow_ths_data` 函数内部，通过 `pro = get_pro_api(cfg.tushare_token, cfg.tushare_http_url)` 来获取 Tushare API 对象。
    *   **更新日志**：如果需要，更新相关的日志输出，以反映新的 Token 获取方式。

## 影响范围
-   `fetch_data/fetch_moneyflow_ths.py` (主要修改)
-   `utils/ts_utils.py` (作为工具函数被调用，无需修改)
-   `config.py` (提供 token 和 http_url，无需修改)

## 验收标准
-   `fetch_moneyflow_ths.py` 脚本能够成功运行。
-   脚本不再直接调用 `ts.set_token()`，而是通过 `get_pro_api()` 获取 Tushare API 对象。
-   脚本的数据获取和入库功能正常。
-   代码风格保持一致性。

## 期望输出
-   修改后的 `projects/stock-data-center/fetch_data/fetch_moneyflow_ths.py` 脚本。