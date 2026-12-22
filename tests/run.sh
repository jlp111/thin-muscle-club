#!/bin/sh
# 薄肌俱乐部 · 一键回归（v5.16 起）
# 用法：
#   sh tests/run.sh                                             # 默认源系统回归（index.html）
#   TM_TARGET=path/to/index.html sh tests/run.sh                # 指定其他单文件构建
#   TM_SKIP_E2E=1 sh tests/run.sh                               # 只跑 Node 零依赖检查
# 说明：
#   1. 逻辑回归 verify-logic.js        —— 零依赖，必须通过。
#   2. 静态与语法 verify-syntax.js     —— 零依赖，必须通过。
#   3. 浏览器端到端 verify-e2e.py      —— 需要 Python Playwright + Chromium；缺失时明确跳过，
#      不会误报通过。可用 TM_CHROMIUM=/path/to/chromium 指定浏览器。
#   4. 脱敏回归 verify-privacy.js      —— 需要可选依赖 jsdom；缺失时明确跳过。
#   5. 历史脚本 verify-dom.js / verify-integration.js / verify-visual.js 的 DOM 契约停留在旧版，
#      不再作为默认门禁执行，等契约更新后再纳入。
#   TZ 固定为 Asia/Shanghai，保证日期口径断言稳定。
set -e
if [ -n "${TM_TARGET:-}" ]; then
  case "$TM_TARGET" in
    /*) ;;
    *)  TM_TARGET="$PWD/$TM_TARGET" ;;
  esac
  export TM_TARGET
fi
cd "$(dirname "$0")"
NODE_BIN="${NODE:-node}"
PY_BIN="${PYTHON:-python3}"
export TZ="${TZ:-Asia/Shanghai}"

echo "==> 1/4 逻辑层回归 (TZ=$TZ)"
"$NODE_BIN" verify-logic.js

echo ""
echo "==> 2/4 静态与语法回归"
"$NODE_BIN" verify-syntax.js

echo ""
if [ "${TM_SKIP_E2E:-0}" = "1" ]; then
  echo "==> 3/4 浏览器端到端回归：已按 TM_SKIP_E2E=1 跳过"
elif [ -n "${TM_TARGET:-}" ]; then
  echo "==> 3/4 浏览器端到端回归：指定 TM_TARGET 时跳过（E2E 面向默认 index.html 的界面契约）"
else
  echo "==> 3/4 浏览器端到端回归（Playwright + Chromium）"
  if ! "$PY_BIN" -c "import playwright" >/dev/null 2>&1; then
    echo "（已跳过：当前 Python 环境未安装 playwright。安装：pip install playwright && playwright install chromium）"
  else
    code=0
    "$PY_BIN" verify-e2e.py || code=$?
    if [ "$code" = "2" ]; then
      echo "（已跳过：无法启动浏览器内核；可用 TM_CHROMIUM 指定 Chromium 路径）"
    elif [ "$code" != "0" ]; then
      exit "$code"
    fi
  fi
fi

echo ""
echo "==> 4/4 开源脱敏回归（可选，需要 jsdom）"
code=0
"$NODE_BIN" verify-privacy.js || code=$?
if [ "$code" = "2" ]; then
  echo "（已跳过：缺少 jsdom；不影响上面的逻辑、语法与端到端结果）"
elif [ "$code" != "0" ]; then
  exit "$code"
fi

echo ""
echo "==> 全部通过"