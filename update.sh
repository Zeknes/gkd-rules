#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

: "${1:?请指定已授权设备 serial}"
: "${GKD_BIND_HOST:?请指定仅供本机通道使用的绑定地址}"
: "${GKD_SERVER_HOST:?请指定设备反向映射后访问的服务地址}"

port="${GKD_PORT:-49731}"
[[ "$port" =~ ^[0-9]+$ ]]
[[ "$GKD_BIND_HOST" =~ ^[A-Za-z0-9.:-]+$ ]]
[[ "$GKD_SERVER_HOST" =~ ^[A-Za-z0-9.:-]+$ ]]

dev=(adb -s "$1")
[[ $("${dev[@]}" get-state) == device ]]

python3 -B serve.py &
pid=$!
linked=0
cleanup() {
  if ((linked)); then
    "${dev[@]}" reverse --remove "tcp:${port}" || echo '请核查映射' >&2
  fi
  kill "$pid" 2>/dev/null || :
}
trap cleanup EXIT
trap 'exit 130' INT TERM

url="http://${GKD_SERVER_HOST}:${port}/gkd.json5"
curl --noproxy '*' --retry 2 --retry-connrefused -fsS "$url" | cmp - gkd.json5
kill -0 "$pid"
"${dev[@]}" reverse --no-rebind "tcp:${port}" "tcp:${port}"
linked=1
echo "GKD 添加或单独刷新 ${url}，完成后 Ctrl-C。"
wait "$pid"
