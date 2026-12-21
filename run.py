"""在 PyCharm 中运行本文件，或进入项目目录执行 python run.py。"""

import logging

import uvicorn

from app.main import app


def main() -> None:
    """使用同一个端口提供前端网页和后端接口。"""
    host = "127.0.0.1"
    port = 8000
    logging.info("校园食刻启动，首页 http://%s:%d/", host, port)
    logging.info("接口说明 http://%s:%d/docs，按 Ctrl+C 停止服务", host, port)
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
