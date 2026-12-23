import pymysql
from pymysql.constants import CLIENT

from app.config import db
from app.orders import CANCELLED, PENDING, Order

INSERT = """
         INSERT INTO orders (order_id, student, merchant, dish, category, price, quantity, status, order_time)
         VALUES (%(order_id)s, %(student)s, %(merchant)s, %(dish)s, %(category)s,
                 %(price)s, %(quantity)s, %(status)s, %(order_time)s) \
         """


def connect() -> pymysql.Connection:
    return pymysql.connect(
        **db,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        client_flag=CLIENT.FOUND_ROWS,
        connect_timeout=4,
        autocommit=True,
    )


def login(name: str, password: str) -> dict | None:
    sql = "SELECT name FROM users WHERE name=%s AND password=%s"
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute(sql, (name, password))
        return cursor.fetchone()


def register(name: str, password: str) -> None:
    sql = "INSERT INTO users (name, password) VALUES (%s, %s)"
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute(sql, (name, password))


def all_orders() -> list[Order]:
    sql = "SELECT * FROM orders ORDER BY order_time DESC, order_id DESC"
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute(sql)
        return [Order(row) for row in cursor.fetchall()]


def get_order(order_id: str) -> Order:
    with connect() as conn, conn.cursor() as cursor:
        cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
        row = cursor.fetchone()
    if row is None:
        raise ValueError("找不到这笔订单，请刷新列表")
    return Order(row)


def change(sql: str, params: dict | tuple) -> None:
    with connect() as conn, conn.cursor() as cursor:
        count = cursor.execute(sql, params)
        if count == 0:
            raise ValueError("订单已被删除或状态已变化，请刷新后重试")


def insert(order: Order) -> None:
    change(INSERT, order.to_dict())


def edit(order: Order) -> None:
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
    sql = "UPDATE orders SET status=%s WHERE order_id=%s AND status=%s"
    change(sql, (order.status, order.order_id, PENDING))


def delete(order: Order) -> None:
    sql = "DELETE FROM orders WHERE order_id=%s AND status=%s"
    change(sql, (order.order_id, CANCELLED))
