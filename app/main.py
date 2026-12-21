"""接口层。收到请求后，交给订单对象处理业务，再调用数据库或文件模块。"""

import logging

import pymysql
from fastapi import APIRouter, Body, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import csv_io, database
from app.analysis import OrderStatistics
from app.config import ROOT, categories, config, report_file, sample_file
from app.orders import Order


app = FastAPI(title="校园食刻")
static = ROOT / "app/static"
app.mount("/static", StaticFiles(directory=static))


@app.exception_handler(ValueError)
@app.exception_handler(RequestValidationError)
def input_error(request: Request, exc: Exception) -> JSONResponse:
    """区分订单业务校验与 FastAPI 请求参数错误。"""
    if isinstance(exc, ValueError):
        message = str(exc)
    else:
        message = "请求格式错误，请检查输入。"
    logging.warning("%s %s", request.url.path, message)
    return JSONResponse({"detail": message}, status_code=400)


@app.exception_handler(pymysql.MySQLError)
def database_error(request: Request, exc: pymysql.MySQLError) -> JSONResponse:
    """按 MySQL 错误号给出排查建议，技术细节只写入日志。"""
    logging.error("%s %s", request.url.path, exc)
    code = exc.args[0] if exc.args else None
    tips = {
        1045: "连接失败，请检查 config.json 中的 MySQL 用户名和密码。",
        1049: "数据库不存在，请先执行 sql/takeout_manager.sql。",
        1062: "订单号重复，请重新提交。",
        1146: "找不到订单表，请检查数据库名和建表 SQL。",
        2003: "无法连接 MySQL，请检查服务是否已启动、地址和端口是否正确。",
    }
    message = tips.get(code, "数据库操作失败，请查看日志中的错误信息。")
    status = 409 if code == 1062 else 500
    return JSONResponse({"detail": message}, status_code=status)


@app.exception_handler(OSError)
def file_error(request: Request, exc: OSError) -> JSONResponse:
    """文件读取失败时保留日志，页面只显示中文提示。"""
    logging.error("%s %s", request.url.path, exc)
    return JSONResponse({"detail": "文件不存在或无法读写，请检查配置路径。"}, status_code=500)


@app.get("/")
def home() -> FileResponse:
    """浏览器打开网站时返回首页。"""
    return FileResponse(static / "index.html")


api = APIRouter(prefix="/api")


@api.post("/login", tags=["登录"])
def login(data: dict) -> dict:
    """用输入的用户名和密码查询 users 表，匹配就返回用户。"""
    user = database.login(data.get("name", ""), data.get("password", ""))
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return user


@api.post("/register", tags=["登录"])
def register(data: dict) -> dict:
    """把新的用户名和密码添加进 users 表，用户名不能重复。"""
    name = data.get("name", "").strip()
    password = data.get("password", "")
    if not name or not password:
        raise HTTPException(status_code=400, detail="请输入用户名和密码")
    if len(name) > 30 or len(password) > 30:
        raise HTTPException(status_code=400, detail="用户名和密码不能超过 30 个字符")
    try:
        database.register(name, password)
    except pymysql.err.IntegrityError:
        raise HTTPException(status_code=409, detail="用户名已存在")
    return {"name": name}


@api.get("/orders", tags=["订单管理"])
def list_orders() -> dict:
    """从同一批订单计算列表、看板和消费分析，避免多次查询出现数字不一致。"""
    orders = database.all_orders()
    stats = OrderStatistics(orders)
    return {
        "rows": [order.for_page() for order in orders],
        "stats": stats.dashboard(),
        "analysis": stats.preview(config["ranking_limit"]),
        "categories": categories,
        "max_quantity": config["max_quantity"],
        "max_price": config["max_price"],
    }


@api.post("/orders", tags=["订单管理"])
def create_order(data: dict) -> dict:
    """先由订单类校验输入，再把新对象保存到数据库。"""
    order = Order.create(data)
    database.insert(order)
    logging.info("新增订单 %s，金额 %s 元", order.order_id, order.amount())
    return {"order_id": order.order_id}


@api.put("/orders/{order_id}", tags=["订单管理"])
def edit_order(order_id: str, data: dict) -> None:
    """找到原订单，业务层检查是否允许修改，数据层保存修改结果。"""
    order = database.get_order(order_id)
    old_amount = order.amount()
    order.edit(data)
    database.edit(order)
    logging.info("修改订单 %s，金额由 %s 元变为 %s 元", order_id, old_amount, order.amount())


@api.patch("/orders/{order_id}", tags=["订单管理"])
def finish_order(order_id: str, status: str) -> None:
    """把待处理订单设为已完成或已取消。"""
    order = database.get_order(order_id)
    order.finish(status)
    database.finish(order)
    logging.info("订单 %s %s", order_id, status)


@api.delete("/orders/{order_id}", tags=["订单管理"])
def delete_order(order_id: str) -> None:
    """删除之前，由订单对象确认当前状态为已取消。"""
    order = database.get_order(order_id)
    order.require_cancelled()
    database.delete(order)
    logging.info("删除订单 %s", order_id)


def csv_download(content: str, filename: str) -> Response:
    """设置下载文件名，浏览器收到响应后会把 CSV 保存为文件。"""
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@api.get("/analysis", tags=["消费分析"])
def download_analysis() -> Response:
    """重新查询当前订单，导出商家排行、餐品销量和每小时下单明细。"""
    stats = OrderStatistics(database.all_orders())
    data = stats.analysis()
    content = csv_io.export_analysis(data)
    logging.info("导出消费分析，已完成订单 %d 笔", data["summary"]["count"])
    return csv_download(content, "analysis.csv")


@api.post("/import", tags=["数据清洗"])
def import_orders(content: bytes = Body(media_type="text/csv")) -> dict:
    """接收 CSV 文件内容，返回本次导入的清洗报告。"""
    return csv_io.import_csv(content)


@api.get("/export", tags=["数据清洗"])
def export_orders() -> Response:
    """下载全部订单原始字段，导出的文件可以再次导入。"""
    orders = database.all_orders()
    content = csv_io.export_csv(orders)
    logging.info("导出全部订单 %d 笔", len(orders))
    return csv_download(content, "orders.csv")


@api.get("/sample", tags=["数据清洗"])
def sample() -> FileResponse:
    """下载包含异常行的演示数据。"""
    if not sample_file.is_file():
        raise ValueError("找不到示例 CSV，请检查 sample_file 路径")
    return FileResponse(sample_file, filename="sample.csv")


@api.get("/report", tags=["数据清洗"])
def report() -> Response:
    """下载最近一次保存的清洗报告，初次运行没有报告时返回 null。"""
    if not report_file.is_file():
        return JSONResponse(None)
    return FileResponse(report_file, filename="report.json")


app.include_router(api)
