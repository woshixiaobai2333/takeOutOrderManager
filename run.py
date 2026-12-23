import logging
import socket

import uvicorn

from app.main import app


def main() -> None:
    host = "127.0.0.1"
    port = 8000
    logging.info("校园食刻启动，首页 http://%s:%d/", host, port)
    logging.info("接口说明 http://%s:%d/docs，按 Ctrl+C 停止服务", host, port)
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
