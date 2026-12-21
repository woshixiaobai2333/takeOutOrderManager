"""在 PyCharm 中运行本文件，或进入项目目录执行 python run.py。"""

import logging
import socket

import uvicorn

from app.main import app


def port_is_open(host: str, port: int) -> bool:
    """启动前检查端口是否已有服务在监听，避免重复运行时只看到英文绑定错误。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def main() -> None:
    """使用同一个端口提供前端网页和后端接口。"""
    host = "127.0.0.1"
    port = 8000
    if port_is_open(host, port):
        logging.error(
            "端口 %d 已被占用：服务可能已经在运行，请直接打开 http://%s:%d/。"
            "如需重启，请先停止占用该端口的进程。",
            port,
            host,
            port,
        )
        raise SystemExit(1)
    logging.info("校园食刻启动，首页 http://%s:%d/", host, port)
    logging.info("接口说明 http://%s:%d/docs，按 Ctrl+C 停止服务", host, port)
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
