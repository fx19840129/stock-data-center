#!/usr/bin/env python3
"""
完整集成测试：按依赖顺序执行 fetch/ 下所有下载脚本，验证数据入库并写入日志。
在项目根目录执行: python scripts/run_fetch_integration_test.py
"""
import os
import sys
import subprocess
from datetime import datetime

# 项目根目录
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

# 执行顺序与对应入库表（用于验证）
# 日线类脚本使用短日期范围以控制测试时间
RUN_ORDER = [
    ("fetch/fetch_trade_cal.py", [], "trade_cal"),
    ("fetch/fetch_stocks_basic.py", [], "stock_basic"),
    ("fetch/fetch_stocks_daily.py", ["--start-date", "20240101", "--end-date", "20240103", "--dangerously-skip-permissions"], "stocks_daily"),
    ("fetch/fetch_index_basic.py", [], "tushare_index_basic"),
    ("fetch/fetch_index_classify.py", [], "tushare_index_classify"),
    ("fetch/fetch_index_daily.py", [], "tushare_index_daily"),
    ("fetch/fetch_index_member_all.py", [], "tushare_index_member_all"),
    ("fetch/fetch_index_weight.py", [], "tushare_index_weight"),
    ("fetch/fetch_sw_daily.py", [], "tushare_sw_daily"),
    ("fetch/fetch_ths_index.py", [], "tushare_ths_index"),
    ("fetch/fetch_ths_member.py", [], "tushare_ths_member"),
    ("fetch/fetch_ths_daily.py", [], "ths_daily"),
    ("fetch/fetch_moneyflow_ths.py", [], "moneyflow_ths"),
    ("fetch/fetch_moneyflow_ind_ths.py", [], "tushare_moneyflow_ind_ths"),
    ("fetch/fetch_moneyflow_cnt_ths.py", [], "moneyflow_cnt_ths"),
    ("fetch/fetch_stk_factor_pro.py", [], "tushare_stk_factor_pro"),
    ("fetch/fetch_pro_bar_to_db.py", ["--start-date", "20240101", "--end-date", "20240103"], "stocks_pro_bar_daily"),
]


def main():
    from utils.config import config
    from utils.db_utils import get_postgres_engine, count_table_records

    log_dir = os.path.join(ROOT, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"fetch_integration_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
    log_lines = []

    def log(msg: str):
        line = f"[{datetime.now().isoformat()}] {msg}"
        log_lines.append(line)
        print(line)

    log("========== stock-data-center 完整集成测试 ==========")
    log(f"工作目录: {ROOT}")
    log("")

    # 1. 配置与数据库检查（仅 token 也可跑脚本，无法验证入库）
    log("--- 1. 配置与数据库检查 ---")
    if not getattr(config, "tushare_token", None):
        log("FAIL: .env 缺少 TUSHARE_TOKEN，无法执行下载脚本")
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("\n".join(log_lines))
        sys.exit(1)
    log("OK: TUSHARE_TOKEN 已配置")

    engine = None
    db_ok = all(getattr(config, k, None) for k in ["db_host", "db_user", "db_password", "db_name"])
    if db_ok:
        try:
            from sqlalchemy import text
            engine = get_postgres_engine(config)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            log("OK: 数据库连接成功，将验证各表入库记录数")
        except Exception as e:
            log(f"WARN: 数据库连接失败 ({e})，仅执行脚本并记录 exit_code，不校验表")
            engine = None
    else:
        missing = [k for k in ["db_host", "db_user", "db_password", "db_name"] if not getattr(config, k, None)]
        log(f"WARN: .env 未配置数据库 ({missing})，仅执行脚本并记录 exit_code，不校验表")
    log("")

    # 2. 按顺序执行脚本并验证表
    log("--- 2. 执行下载脚本并验证入库 ---")
    failed_scripts = []
    table_counts_before = {}
    table_counts_after = {}

    for script_path, args, table_name in RUN_ORDER:
        name = os.path.basename(script_path)
        cmd = [sys.executable, script_path] + args
        log(f">>> 执行: {' '.join(cmd)}")

        # 执行前表记录数（仅当数据库可用时）
        if engine:
            try:
                table_counts_before[table_name] = count_table_records(table_name, engine)
            except Exception:
                table_counts_before[table_name] = -1
            if table_counts_before[table_name] >= 0:
                log(f"    执行前 {table_name}: {table_counts_before[table_name]} 条")
            else:
                log(f"    执行前 {table_name}: (表不存在或无法查询)")

        try:
            result = subprocess.run(
                cmd,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=600,
                encoding="utf-8",
                errors="replace",
            )
            out = (result.stdout or "") + (result.stderr or "")
            if result.returncode != 0:
                log(f"    FAIL exit_code={result.returncode}")
                failed_scripts.append(name)
                # 输出最后若干行便于排查
                for line in out.strip().split("\n")[-15:]:
                    log(f"    | {line}")
            else:
                log(f"    OK exit_code=0")
        except subprocess.TimeoutExpired:
            log(f"    FAIL 超时(600s)")
            failed_scripts.append(name)
        except Exception as e:
            log(f"    FAIL 执行异常: {e}")
            failed_scripts.append(name)

        # 执行后表记录数（仅当数据库可用时）
        if engine:
            try:
                table_counts_after[table_name] = count_table_records(table_name, engine)
            except Exception:
                table_counts_after[table_name] = -1
            if table_counts_after[table_name] >= 0:
                delta = table_counts_after[table_name] - table_counts_before.get(table_name, 0)
                if delta < 0:
                    delta = table_counts_after[table_name]
                log(f"    执行后 {table_name}: {table_counts_after[table_name]} 条 (本次+{delta})")
            else:
                log(f"    执行后 {table_name}: (表不存在或无法查询)")
        log("")

    # 3. 汇总
    log("--- 3. 测试汇总 ---")
    if failed_scripts:
        log(f"失败脚本 ({len(failed_scripts)}): {', '.join(failed_scripts)}")
    else:
        log("所有脚本执行成功 (exit_code=0)")
    log("")
    if engine:
        log("表记录数汇总:")
        for _, _, table_name in RUN_ORDER:
            c = table_counts_after.get(table_name, -1)
            log(f"  {table_name}: {c if c >= 0 else 'N/A'}")
    else:
        log("(未连接数据库，无表记录数汇总)")
    log("")
    log(f"日志已写入: {log_file}")

    with open(log_file, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines))

    sys.exit(1 if failed_scripts else 0)


if __name__ == "__main__":
    main()
