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
    if isinstance(exc, ValueError):
        message = str(exc)
    else:
        message = "请求格式错误，请检查输入。"
    logging.warning("%s %s", request.url.path, message)
    return JSONResponse({"detail": message}, status_code=400)


@app.exception_handler(pymysql.MySQLError)
def database_error(request: Request, exc: pymysql.MySQLError) -> JSONResponse:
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
    logging.error("%s %s", request.url.path, exc)
    return JSONResponse({"detail": "文件不存在或无法读写，请检查配置路径。"}, status_code=500)


@app.get("/")
def home() -> FileResponse:
    return FileResponse(static / "index.html")


api = APIRouter(prefix="/api")


@api.post("/login", tags=["登录"])
def login(data: dict) -> dict:
    user = database.login(data.get("name", ""), data.get("password", ""))
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return user


@api.post("/register", tags=["登录"])
def register(data: dict) -> dict:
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
    order = Order.create(data)
    database.insert(order)
    logging.info("新增订单 %s，金额 %s 元", order.order_id, order.amount())
    return {"order_id": order.order_id}


@api.put("/orders/{order_id}", tags=["订单管理"])
def edit_order(order_id: str, data: dict) -> None:
    order = database.get_order(order_id)
    old_amount = order.amount()
    order.edit(data)
    database.edit(order)
    logging.info("修改订单 %s，金额由 %s 元变为 %s 元", order_id, old_amount, order.amount())


@api.patch("/orders/{order_id}", tags=["订单管理"])
def finish_order(order_id: str, status: str) -> None:
    order = database.get_order(order_id)
    order.finish(status)
    database.finish(order)
    logging.info("订单 %s %s", order_id, status)


@api.delete("/orders/{order_id}", tags=["订单管理"])
def delete_order(order_id: str) -> None:
    order = database.get_order(order_id)
    order.require_cancelled()
    database.delete(order)
    logging.info("删除订单 %s", order_id)


def csv_download(content: str, filename: str) -> Response:
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@api.get("/analysis", tags=["消费分析"])
def download_analysis() -> Response:
    stats = OrderStatistics(database.all_orders())
    data = stats.analysis()
    content = csv_io.export_analysis(data)
    logging.info("导出消费分析，已完成订单 %d 笔", data["summary"]["count"])
    return csv_download(content, "analysis.csv")


@api.post("/import", tags=["数据清洗"])
def import_orders(content: bytes = Body(media_type="text/csv")) -> dict:
    return csv_io.import_csv(content)


@api.get("/export", tags=["数据清洗"])
def export_orders() -> Response:
    orders = database.all_orders()
    content = csv_io.export_csv(orders)
    logging.info("导出全部订单 %d 笔", len(orders))
    return csv_download(content, "orders.csv")


@api.get("/sample", tags=["数据清洗"])
def sample() -> FileResponse:
    if not sample_file.is_file():
        raise ValueError("找不到示例 CSV，请检查 sample_file 路径")
    return FileResponse(sample_file, filename="sample.csv")


@api.get("/report", tags=["数据清洗"])
def report() -> Response:
    if not report_file.is_file():
        return JSONResponse(None)
    return FileResponse(report_file, filename="report.json")


app.include_router(api)
