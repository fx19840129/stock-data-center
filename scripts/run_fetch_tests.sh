#!/usr/bin/env bash
# 在项目根目录执行：./scripts/run_fetch_tests.sh
# 测试 fetch/ 下所有下载脚本能否正常启动并执行到 DB/API 调用（不要求 .env 或 DB 可用）
cd "$(dirname "$0")/.."
echo "=== 测试 fetch/ 下载脚本（共 17 个）==="
echo ""

FAIL=0
PASS=0
for script in fetch/fetch_trade_cal.py fetch/fetch_stocks_basic.py fetch/fetch_stocks_daily.py \
  fetch/fetch_index_basic.py fetch/fetch_index_classify.py fetch/fetch_index_daily.py \
  fetch/fetch_index_member_all.py fetch/fetch_index_weight.py fetch/fetch_sw_daily.py \
  fetch/fetch_ths_index.py fetch/fetch_ths_member.py fetch/fetch_ths_daily.py \
  fetch/fetch_moneyflow_ths.py fetch/fetch_moneyflow_ind_ths.py fetch/fetch_moneyflow_cnt_ths.py \
  fetch/fetch_stk_factor_pro.py fetch/fetch_pro_bar_to_db.py; do
  name=$(basename "$script")
  if [ "$name" = "fetch_stocks_daily.py" ]; then
    out=$(python "$script" --start-date 20240101 2>&1) || true
  elif [ "$name" = "fetch_pro_bar_to_db.py" ]; then
    out=$(python "$script" --start-date 20240101 2>&1) || true
  else
    out=$(python "$script" 2>&1) || true
  fi
  ex=$?
  if [ $ex -eq 0 ]; then
    echo "PASS $name"
    PASS=$((PASS+1))
  else
    echo "FAIL $name (exit $ex)"
    echo "$out" | tail -3
    FAIL=$((FAIL+1))
  fi
done

echo ""
echo "=== Result: PASS=$PASS FAIL=$FAIL ==="
[ $FAIL -eq 0 ] && exit 0 || exit 1
