# Tushare 接口文档 ID 与项目脚本映射关系

## 文档目的

本文档记录 Tushare 官方文档中 `doc_id` 与接口名称的对应关系，以及 **`fetch/`** 目录下调用该接口的脚本。**每开发或修改一个 Tushare 接口脚本，都必须同步更新本文档及 README 中的「Tushare 接口与脚本映射」一节。**

## 映射关系

### 1. `doc_id=94`
*   **Tushare 接口名称**: `index_basic` (指数基本信息)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=94](https://tushare.pro/document/2?doc_id=94)
*   **项目调用脚本**:
    *   `fetch/fetch_index_basic.py` (主要功能：获取并入库指数基本信息)
    *   `fetch/fetch_index_weight.py` (用途：从数据库读指数列表，再遍历获取成分和权重)

### 2. `doc_id=96`
*   **Tushare 接口名称**: `index_weight` (指数成分和权重)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=96](https://tushare.pro/document/2?doc_id=96)
*   **项目调用脚本**:
    *   `fetch/fetch_index_weight.py` (主要功能：获取并入库指数成分和权重)

### 3. `doc_id=95`
*   **Tushare 接口名称**: `index_daily` (指数日线行情)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=95](https://tushare.pro/document/2?doc_id=95)
*   **项目调用脚本**:
    *   `fetch/fetch_index_daily.py` (主要功能：获取并入库指数日线行情)

### 4. `doc_id=335`
*   **Tushare 接口名称**: `index_member_all` (申万行业成分构成(分级))
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=335](https://tushare.pro/document/2?doc_id=335)
*   **项目调用脚本**:
    *   `fetch/fetch_index_member_all.py` (主要功能：获取并入库申万三级行业成分股)

### 5. `doc_id=181`
*   **Tushare 接口名称**: `index_classify` (申万行业分类)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=181](https://tushare.pro/document/2?doc_id=181)
*   **项目调用脚本**:
    *   `fetch/fetch_index_classify.py` (主要功能：获取并入库申万一级、二级、三级行业分类)

### 6. `doc_id=327`
*   **Tushare 接口名称**: `sw_daily` (申万行业日线行情)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=327](https://tushare.pro/document/2?doc_id=327)
*   **项目调用脚本**:
    *   `fetch/fetch_sw_daily.py` (主要功能：获取并入库申万行业日线行情)

### 7. `doc_id=348`
*   **Tushare 接口名称**: `moneyflow_ths` (个股资金流向（THS）)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=348](https://tushare.pro/document/2?doc_id=348)
*   **项目调用脚本**:
    *   `fetch/fetch_moneyflow_ths.py` (主要功能：获取并入库个股资金流向（同花顺）)

### 8. `doc_id=371`
*   **Tushare 接口名称**: `moneyflow_cnt_ths` (同花顺概念板块资金流向（THS）)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=371](https://tushare.pro/document/2?doc_id=371)
*   **项目调用脚本**:
    *   `fetch/fetch_moneyflow_cnt_ths.py` (主要功能：获取并入库同花顺概念板块资金流向)

### 9. `doc_id=343`
*   **Tushare 接口名称**: `moneyflow_ind_ths` (同花顺行业资金流向（THS）)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=343](https://tushare.pro/document/2?doc_id=343)
*   **项目调用脚本**:
    *   `fetch/fetch_moneyflow_ind_ths.py` (主要功能：获取并入库同花顺行业资金流向)

### 10. `doc_id=259`
*   **Tushare 接口名称**: `ths_index` (同花顺概念和行业指数)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=259](https://tushare.pro/document/2?doc_id=259)
*   **项目调用脚本**:
    *   `fetch/fetch_ths_index.py` (主要功能：获取并入库同花顺概念和行业指数)

### 11. `doc_id=260`
*   **Tushare 接口名称**: `ths_daily` (同花顺板块指数行情)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=260](https://tushare.pro/document/2?doc_id=260)
*   **项目调用脚本**:
    *   `fetch/fetch_ths_daily.py` (主要功能：获取并入库同花顺板块指数行情)

### 12. `doc_id=261`
*   **Tushare 接口名称**: `ths_member` (同花顺概念板块成分)
*   **Tushare 官方链接**: [https://tushare.pro/document/2?doc_id=261](https://tushare.pro/document/2?doc_id=261)
*   **项目调用脚本**:
    *   `fetch/fetch_ths_member.py` (主要功能：获取并入库同花顺概念板块成分)

## 注意事项

*   脚本路径均相对于项目根目录，统一在 **`fetch/`** 下。
*   **每新增或修改一个 Tushare 接口脚本，必须同步更新本文档及 README「Tushare 接口与脚本映射」**。
*   `fetch_index_weight.py` 在获取指数列表时从数据库读取，不直接调用 Tushare `index_basic`。
