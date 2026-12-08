#!/bin/bash

set -euo pipefail

cd "$(dirname "$0")/.."

PY=".venv/bin/python"

run() {
    echo
    echo "========== 开始任务: $1 =========="
    "$PY" -X utf8 ios/runner.py run "$1"
    echo "========== 任务结束: $1 =========="
}

echo "========== 冷启动 PVZ2 =========="
"$PY" -X utf8 ios/runner.py start
sleep 10

run "开始登录"
run home
run sign
run like
run video_card
run penny
run explore
run fragment_daily
run wood

echo
echo "========== 全部日常任务执行完毕 =========="
