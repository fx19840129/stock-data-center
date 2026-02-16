# Claude Code Development Requirements for pro_bar Data Fetcher

## 1. Project Goal
Develop a Python script to fetch historical stock market data using Tushare's `pro_bar` interface, process it, and store it into a PostgreSQL database. The script should be robust, handle API rate limits, and support data续传.

## 2. Core Features
-   **Tushare `pro_bar` API Integration**: Call `pro_bar` to retrieve daily data for various asset types (primarily 'E' for stock).
-   **Data Fields**: Must include `turnover_rate` (换手率) and `volume_ratio` (量比) from `factors` parameter, along with all standard `pro_bar` fields (ts_code, trade_date, open, high, low, close, pre_close, change, pct_chg, vol, amount).
-   **Database Storage**: All fetched data must be stored in a PostgreSQL database.
-   **Dynamic `ts_code` Retrieval**: `ts_code` (stock/asset codes) should not be hardcoded or passed as a direct argument. Instead, it must be fetched dynamically from an existing `stock_basic` table within the same PostgreSQL database.
-   **Data Upsert**: Data insertion into the database should use an upsert mechanism (insert if not exists, update if exists) based on `ts_code` and `trade_date` as primary keys, to handle re-runs and updates efficiently.
-   **Rate Limit Handling**: Implement delays (`time.sleep`) to respect Tushare API call limits.
-   **Data Resumption/Continuation**: The script should intelligently determine the `start_date` for data fetching for each `ts_code` by querying the latest `trade_date` already present in the database for that specific `ts_code`. This ensures that only new or missing data is fetched, supporting efficient data updates and avoiding redundant API calls. If no data exists for a `ts_code`, it should start from a predefined earliest date (e.g., '19900101' or a configurable default).
-   **Logging/Error Handling**: Basic logging for fetch progress, successful insertions, and any errors encountered during API calls or database operations.

## 3. Technical Details

### 3.1. Script Name and Location
-   **Name**: `fetch_pro_bar_to_db.py`
-   **Full Path**: `/Users/fengxiao/.openclaw/workspace/projects/stock-data-center/pro_bar_fetcher/fetch_pro_bar_to_db.py`

### 3.2. Database Schema
A new table, `stocks_pro_bar_daily`, will be created in the PostgreSQL database if it does not exist.
The table structure should include, but not be limited to:
-   `ts_code` (VARCHAR(20), PRIMARY KEY)
-   `trade_date` (DATE, PRIMARY KEY)
-   `open` (DECIMAL(20, 4))
-   `high` (DECIMAL(20, 4))
-   `low` (DECIMAL(20, 4))
-   `close` (DECIMAL(20, 4))
-   `pre_close` (DECIMAL(20, 4))
-   `change` (DECIMAL(20, 4))
-   `pct_chg` (DECIMAL(20, 4))
-   `vol` (DECIMAL(20, 4))
-   `amount` (DECIMAL(20, 4))
-   `turnover_rate` (DECIMAL(20, 4))
-   `volume_ratio` (DECIMAL(20, 4))
-   Other relevant fields from `pro_bar` API response (if any are consistently useful and not covered).

The primary key should be `(ts_code, trade_date)`.

### 3.3. Dependencies
-   `tushare` library
-   `pandas`
-   `sqlalchemy` (for database interaction)
-   `psycopg2-binary` (PostgreSQL driver)
-   Configuration values from `config.py` (Tushare token, DB connection string).

### 3.4. Command-line Arguments
The script should accept command-line arguments for `start_date` and `end_date` to define the overall fetching period.
-   `--start-date` (str, required): The earliest date from which to start fetching data, if no existing data for `ts_code` is found. Format: `YYYYMMDD`.
-   `--end-date` (str, optional): The latest date up to which to fetch data. Defaults to today's date if not provided. Format: `YYYYMMDD`.

### 3.5. Internal Logic Considerations
-   Use `get_pro_api` and `get_postgres_engine` from `utils/ts_utils` and `utils/db_utils` respectively.
-   `create_table_if_not_exists` function should be used for the new table.
-   **CRITICAL:** Replace all placeholder/mock configurations (`MockConfig`, `get_pro_api` mock, `get_postgres_engine` mock, `create_table_if_not_exists` mock) with actual imports from:
    -   `/Users/fengxiao/.openclaw/workspace/config.py` for `config`.
    -   `/Users/fengxiao/.openclaw/workspace/utils/ts_utils.py` for `get_pro_api`.
    -   `/Users/fengxiao/.openclaw/workspace/utils/db_utils.py` for `get_postgres_engine` and `create_table_if_not_exists`.
-   Loop through each `ts_code` fetched from `stock_basic`.
-   For each `ts_code`, determine the actual `start_date` for fetching based on the latest `trade_date` in `stocks_pro_bar_daily` table for that `ts_code`.
-   Call `pro.pro_bar()` with `adj=None` (unadjusted, as `daily_basic` might need it), `freq='D'`, `asset='E'`, and `factors=['tor', 'vr']`.
-   Handle potential empty dataframes from Tushare API gracefully.
-   Convert `trade_date` to `DATE` type before saving to DB.
-   Replace `np.nan` with `None` for database compatibility.
-   Implement an `upsert` function (similar to `save_to_db` in `fetch_stocks_daily.py`) for efficient database updates.

## 4. Acceptance Criteria
-   The script `fetch_pro_bar_to_db.py` is created in the specified directory.
-   Running the script successfully fetches `pro_bar` data for all `ts_code`s from `stock_basic` table.
-   Data includes `turnover_rate` and `volume_ratio`.
-   Data is correctly stored in the `stocks_pro_bar_daily` table in the PostgreSQL database.
-   The script correctly resumes fetching from the last available date for each `ts_code`.
-   Tushare API rate limits are respected (e.g., with `time.sleep`).
-   No errors occur during a full run (from scratch or for updates).
-   Basic logging output is provided to indicate progress and any issues.
