# Tushare 板块与概念相关API接口文档

本文档总结了与股票板块、概念板块以及行业分类相关的Tushare API接口，以供后续开发参考。

---

## 1. 申万行业分类 (`index_classify`)

*   **doc_id**: 181
*   **功能描述**: 获取申万行业分类（2014年和2021年版本）的一级、二级、三级分类列表信息。
*   **主要功能**: 提供行业“静态”结构信息，如行业名称、代码、层级关系。
*   **输入参数**:
    *   `level`: 行业分级（L1/L2/L3）
    *   `src`: 指数来源（SW2014/SW2021）
*   **输出参数**: `index_code`, `industry_name`, `level`, `parent_code`
*   **简要示例**:
    ```python
    # 获取申万2021年版本一级行业列表
    df = pro.index_classify(level='L1', src='SW2021')
    ```

---

## 2. 申万行业日线行情 (`sw_daily`)

*   **doc_id**: 327
*   **功能描述**: 获取申万行业日线行情数据。
*   **主要功能**: 提供行业指数的“动态”行情数据，用于分析行业整体走势。
*   **输入参数**:
    *   `ts_code`: 行业代码 (可通过`index_classify`获取)
    *   `trade_date`: 交易日期
    *   `start_date`, `end_date`: 日期范围
*   **输出参数**: `ts_code`, `trade_date`, `name` (指数名称), `open`, `close`, `high`, `low`, `vol`, `amount`, `pe`, `pb`
*   **简要示例**:
    ```python
    # 获取2023年7月5日所有申万行业指数的行情
    df = pro.sw_daily(trade_date='20230705', fields='ts_code,name,open,close,vol,pe,pb')
    ```

---

## 3. 申万行业成分构成(分级) (`index_member_all`)

*   **doc_id**: 335
*   **功能描述**: 获取某个申万行业分类下的所有成分股列表，或者查询某只股票所属的申万行业分类。
*   **主要功能**: 连接“行业”与“个股”，是构建特定行业板块股票池的关键接口。
*   **输入参数**:
    *   `l1_code`, `l2_code`, `l3_code`: 行业代码 (三选一或多选用于筛选)
    *   `ts_code`: 股票代码 (用于反查所属行业)
*   **输出参数**: `l1_code`, `l1_name`, `l2_code`, `l2_name`, `l3_code`, `l3_name`, `ts_code` (成分股票代码), `name` (成分股票名称), `in_date`, `out_date`
*   **简要示例**:
    ```python
    # 获取黄金分类的成分股
    df = pro.index_member_all(l3_code='850531.SI')
    # 获取000001.SZ所属行业
    df = pro.index_member_all(ts_code='000001.SZ')
    ```

---

## 4. 指数基本信息 (`index_basic`)

*   **doc_id**: 94
*   **功能描述**: 获取各类指数（包括申万、中证、主题、概念等）的基础信息。
*   **主要功能**: 查找各种类型的指数元数据，包括指数全称、发布方、类别（`category`字段可能包含“主题指数”或“概念指数”）等。
*   **输入参数**:
    *   `ts_code`: 指数代码
    *   `name`: 指数简称
    *   `market`: 交易所或服务商 (如'SW'表示申万)
    *   `category`: 指数类别 (如'行业指数', '主题指数')
*   **输出参数**: `ts_code`, `name`, `fullname`, `market`, `publisher`, `category`, `base_date`, `list_date`
*   **简要示例**:
    ```python
    # 获取申万指数的基本信息
    df = pro.index_basic(market='SW')
    # 查找主题指数
    df = pro.index_basic(category='主题指数')
    ```

---

## 5. 指数日线行情 (`index_daily`)

*   **doc_id**: 95
*   **功能描述**: 获取各类指数（除了申万行业指数，其有专门的`sw_daily`接口）的每日行情数据。
*   **主要功能**: 获取大盘指数、主题指数、概念指数等非申万行业指数的行情走势。
*   **输入参数**:
    *   `ts_code`: 指数代码 (可通过`index_basic`获取)
    *   `trade_date`: 交易日期
    *   `start_date`, `end_date`: 日期范围
*   **输出参数**: `ts_code`, `trade_date`, `close`, `open`, `high`, `low`, `change`, `pct_chg`, `vol`, `amount`
*   **简要示例**:
    ```python
    # 获取沪深300指数的日线行情
    df = pro.index_daily(ts_code='399300.SZ')
    ```
