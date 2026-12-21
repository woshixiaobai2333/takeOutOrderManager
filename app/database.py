"""数据层。负责在订单对象与 MySQL 记录之间转换，SQL 集中写在这里。"""

import pymysql
from pymysql.constants import CLIENT

from app.config import db
from app.orders import CANCELLED, PENDING, Order

# %(student)s 这样的占位符由 PyMySQL 用字典中的对应值填充。
INSERT = """
         INSERT INTO orders (order_id, student, merchant, dish, category, price, quantity, status, order_time)
         VALUES (%(order_id)s, %(student)s, %(merchant)s, %(dish)s, %(category)s,
                 %(price)s, %(quantity)s, %(status)s, %(order_time)s) \
         """


def connect() -> pymysql.Connection:
    """每次操作使用独立的连接，with 结束时自动关闭。"""
    return pymysql.connect(
        **db,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        # 返回匹配的行数。原样保存待处理订单时，也算成功匹配了一行。
        client_flag=CLIENT.FOUND_ROWS,
        connect_timeout=4,
        autocommit=True,
    )


def login(name: str, password: str) -> dict | None:
    """在 users 表中查找用户名和密码都匹配的用户，找不到返回 None。"""
    sql = "SELECT name FROM users WHERE name=%s AND password=%s"
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute(sql, (name, password))
        return cursor.fetchone()


def register(name: str, password: str) -> None:
    """向 users 表添加一个新用户；用户名重复时由数据库拒绝插入。"""
    sql = "INSERT INTO users (name, password) VALUES (%s, %s)"
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute(sql, (name, password))


def all_orders() -> list[Order]:
    """课堂项目只有少量记录，按时间倒序读出，每一行创建一个独立的订单对象。"""
    sql = "SELECT * FROM orders ORDER BY order_time DESC, order_id DESC"
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute(sql)
        return [Order(row) for row in cursor.fetchall()]


def get_order(order_id: str) -> Order:
    """修改前读取这笔订单的原始状态，让对象检查当前操作是否合法。"""
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
        row = cursor.fetchone()
    if row is None:
        raise ValueError("找不到这笔订单，请刷新列表")
    return Order(row)


def change(sql: str, params: dict | tuple) -> None:
    """写入时再次检查原状态，防止两个页面同时操作时覆盖已经结束的订单。"""
    with connect() as conn, conn.cursor() as cursor:
        count = cursor.execute(sql, params)
        if count == 0:
            raise ValueError("订单已被删除或状态已变化，请刷新后重试")


def insert(order: Order) -> None:
    """写入网页新建的订单。"""
    change(INSERT, order.to_dict())


def edit(order: Order) -> None:
    """只更新六个可编辑字段，保留订单号、时间和状态。"""
    sql = """
          UPDATE orders
          SET student=%(student)s,
              merchant=%(merchant)s,
              dish=%(dish)s,
              category=%(category)s,
              price=%(price)s,
              quantity=%(quantity)s
          WHERE order_id = %(order_id)s
            AND status = '待处理' \
          """
    change(sql, order.to_dict())


def finish(order: Order) -> None:
    """对象中已经保存了目标状态，数据库中的旧状态仍须是待处理。"""
    sql = "UPDATE orders SET status=%s WHERE order_id=%s AND status=%s"
    change(sql, (order.status, order.order_id, PENDING))


def delete(order: Order) -> None:
    """删除时也要确认数据库里仍然是已取消状态。"""
    sql = "DELETE FROM orders WHERE order_id=%s AND status=%s"
    change(sql, (order.order_id, CANCELLED))
