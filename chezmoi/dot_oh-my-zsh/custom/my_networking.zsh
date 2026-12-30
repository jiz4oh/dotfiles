kport () {
  kill -9 $(lsof -t -i :$1)
}

proxy () {
    export url=${1:=127.0.0.1} && export port=${2:=37890} && export https_proxy=http://$url:$port http_proxy=http://$url:$port all_proxy=socks5://$url:$port
    [ -z "${_PROXY_QUIET:-}" ] && echo "Proxy on"
}

unproxy () {
    unset http_proxy https_proxy all_proxy no_proxy NO_PROXY url port
    echo "Proxy off"
}

ports() {
    # 场景 1: 查找特定端口
    if [ -n "$1" ]; then
        if [ "$(uname)" = "Darwin" ]; then
            # macOS 使用 lsof (netstat 在 mac 上查 pid 很痛苦)
            lsof -i :$1
        else
            if command -v ss > /dev/null; then
                ss -tunlp | grep ":$1 "
            else
                netstat -tunlp | grep ":$1 "
            fi
        fi
        return
    fi

    # 场景 2: 列出所有监听端口
    if [ "$(uname)" = "Darwin" ]; then
        # macOS: 使用 lsof -i -P -n | grep LISTEN
        # -P 不解析端口号(显示 80 而不是 http), -n 不解析主机名
        lsof -i -P -n | grep LISTEN
    else
        if command -v ss > /dev/null; then
            ss -tunlp
        else
            netstat -tunlp
        fi
    fi
}

# ClashX Meta mixed-port。本机 TUN fake-ip(28.0.0.0/16) 与 Tailscale 从
# shellcrash 收下的 28.0.0.0/8 路由冲突时，CLI 直连会走错隧道；有代理端口就自动启用。
if [ -z "${http_proxy:-}${https_proxy:-}${all_proxy:-}" ]; then
  if command -v nc >/dev/null 2>&1 && nc -z -w 1 127.0.0.1 37890 >/dev/null 2>&1; then
    _PROXY_QUIET=1 proxy
    unset _PROXY_QUIET
  fi
fi
