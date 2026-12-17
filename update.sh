#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${1:?请指定已授权设备 serial}"
dev=(adb -s "$1")
[[ $("${dev[@]}" get-state) == device ]]
port=tcp:49731
python3 -B serve.py &
pid=$!
linked=0
cleanup() {
  if ((linked)); then "${dev[@]}" reverse --remove "$port" || echo '请核查映射' >&2; fi
  kill "$pid" 2>/dev/null || :
}
trap cleanup EXIT
trap 'exit 130' INT TERM
curl --noproxy '*' --retry 2 --retry-connrefused -fsS http://127.0.0.1:49731/gkd.json5 | cmp - gkd.json5
kill -0 "$pid"
"${dev[@]}" reverse --no-rebind "$port" "$port"
linked=1
echo 'GKD 添加或单独刷新 http://127.0.0.1:49731/gkd.json5，完成后 Ctrl-C。'
wait "$pid"
