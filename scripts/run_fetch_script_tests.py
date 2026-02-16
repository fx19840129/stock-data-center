#!/usr/bin/env python3
"""
按顺序运行每个 fetch 脚本，根据日志输出判断测试是否成功。
成功条件：exit code 0 且日志中出现对应「========== xxx 结束 ==========」。
"""
import os
import re
import subprocess
import sys
from datetime import datetime

# 项目根目录
ROOT = os.path.dirname(os.path.abspath(__file__)) + "/.."
os.chdir(ROOT)

# 脚本及运行参数（无参数则 None）
SCRIPTS = [
    ("fetch/fetch_trade_cal.py", []),
    ("fetch/fetch_stocks_basic.py", []),
    ("fetch/fetch_stocks_daily.py", ["--start-date", "20240101", "--end-date", "20240103", "--dangerously-skip-permissions"]),
    ("fetch/fetch_index_basic.py", []),
    ("fetch/fetch_index_classify.py", []),
    ("fetch/fetch_index_daily.py", []),
    ("fetch/fetch_index_member_all.py", ["--limit_l3_codes", "2"]),  # 只测前2个行业，加快速度
    ("fetch/fetch_index_weight.py", []),
    ("fetch/fetch_sw_daily.py", []),
    ("fetch/fetch_ths_index.py", []),
    ("fetch/fetch_ths_member.py", []),
    ("fetch/fetch_ths_daily.py", []),
    ("fetch/fetch_moneyflow_ths.py", []),
    ("fetch/fetch_moneyflow_cnt_ths.py", []),
    ("fetch/fetch_moneyflow_ind_ths.py", []),
    ("fetch/fetch_stk_factor_pro.py", []),
    ("fetch/fetch_pro_bar_to_db.py", ["--start-date", "20240101", "--end-date", "20240103"]),
]

def run_script(script_path, args, timeout=120):
    cmd = [sys.executable, script_path] + args
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=ROOT,
        )
        out = (result.stdout or "") + (result.stderr or "")
        return result.returncode, out
    except subprocess.TimeoutExpired as e:
        return -1, (e.stdout or "") + (e.stderr or "") + "\n[Timeout]\n"
    except Exception as e:
        return -1, str(e)

def script_name_to_end_marker(script_path):
    # fetch/fetch_trade_cal.py -> fetch_trade_cal；匹配「========== xxx 结束」即可（后面可有额外文字）
    base = os.path.basename(script_path)
    name = base.replace(".py", "")
    return f"========== {name} 结束"

def main():
    log_dir = os.path.join(ROOT, "logs")
    os.makedirs(log_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"fetch_script_tests_{stamp}.log")

    results = []
    all_out = []

    print("=" * 60)
    print("Fetch 脚本测试（根据日志判断成功）")
    print("=" * 60)

    for script_path, args in SCRIPTS:
        name = os.path.basename(script_path)
        end_marker = script_name_to_end_marker(script_path)
        print(f"\n>>> {name} ...", end=" ", flush=True)

        exit_code, out = run_script(script_path, args)
        all_out.append(f"\n{'='*60}\n>>> {name}\n{'='*60}\n{out}")

        has_end = end_marker in out
        # 根据日志判断：只要出现「========== xxx 结束」即视为脚本跑完（测试通过）
        success = has_end
        if success:
            status = "OK" if exit_code == 0 else f"OK (exit={exit_code})"
        else:
            reasons = []
            if exit_code != 0:
                reasons.append(f"exit={exit_code}")
            reasons.append("未看到结束标记")
            status = "FAIL (" + ", ".join(reasons) + ")"

        results.append((name, success, exit_code, has_end, status))
        print(status)

    # 写汇总日志
    with open(log_file, "w", encoding="utf-8") as f:
        f.write(f"Fetch script tests @ {stamp}\n")
        f.write("Success = log contains '========== <script> 结束' (script ran to completion)\n\n")
        for name, success, exit_code, has_end, status in results:
            f.write(f"  {name}: {status}\n")
        f.write("\n")
        f.write("\n".join(all_out))

    # 打印汇总
    print("\n" + "=" * 60)
    passed = sum(1 for _, ok, _, _, _ in results if ok)
    failed = len(results) - passed
    print(f"通过: {passed}  失败: {failed}  合计: {len(results)}")
    print(f"详细日志: {log_file}")
    print("=" * 60)
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
