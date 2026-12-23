import re
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from app.config import categories, config

PENDING = "待处理"
COMPLETED = "已完成"
CANCELLED = "已取消"
STATES = [PENDING, COMPLETED, CANCELLED]


def check_name(value: str, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label}需要填写 1～30 个字")

    text = value.strip()
    if not 1 <= len(text) <= 30:
        raise ValueError(f"{label}需要填写 1～30 个字")
    if text.startswith(("=", "+", "-", "@")):
        raise ValueError(f"{label}不能以电子表格公式符号开头")
    return text


def check_quantity(value: str | int) -> int:
    text = str(value).strip()
    maximum = config["max_quantity"]
    if not re.fullmatch(r"[0-9]{1,9}", text) or not 1 <= int(text) <= maximum:
        raise ValueError(f"份数必须是 1～{maximum} 的整数")
    return int(text)


def check_price(value: str | int | float) -> Decimal:
    text = str(value).strip()
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", text):
        raise ValueError("单价必须是正数，最多两位小数")

    price = Decimal(text)
    maximum = Decimal(str(config["max_price"]))
    if not 0 < price <= maximum:
        raise ValueError(f"单价需大于 0 且不超过 {maximum} 元")
    return price


def validate(row: dict) -> dict:
    student = check_name(row.get("student"), "学生")
    merchant = check_name(row.get("merchant"), "商家")
    dish = check_name(row.get("dish"), "餐品")
    if row.get("category") not in categories:
        raise ValueError("餐品分类不在配置列表中")

    return {
        "student": student,
        "merchant": merchant,
        "dish": dish,
        "category": row["category"],
        "price": check_price(row.get("price")),
        "quantity": check_quantity(row.get("quantity")),
    }


class Order:
    def __init__(self, row: dict) -> None:
        self.order_id: str = row["order_id"]
        self.student: str = row["student"]
        self.merchant: str = row["merchant"]
        self.dish: str = row["dish"]
        self.category: str = row["category"]
        self.price: Decimal = row["price"]
        self.quantity: int = row["quantity"]
        self.status: str = row["status"]
        self.order_time: datetime = row["order_time"]

    @classmethod
    def create(cls, data: dict) -> "Order":
        row = validate(data)
        row["order_id"] = uuid4().hex[:12]
        row["order_time"] = datetime.now().replace(microsecond=0)
        row["status"] = PENDING
        return cls(row)

    def amount(self) -> Decimal:
        return self.price * self.quantity

    def require_pending(self) -> None:
        if self.status != PENDING:
            raise ValueError(f"订单{self.status}，不能再修改或变更状态")

    def edit(self, data: dict) -> None:
        self.require_pending()
        fields = validate(data)
        self.student = fields["student"]
        self.merchant = fields["merchant"]
        self.dish = fields["dish"]
        self.category = fields["category"]
        self.price = fields["price"]
        self.quantity = fields["quantity"]

    def finish(self, status: str) -> None:
        self.require_pending()
        if status not in (COMPLETED, CANCELLED):
            raise ValueError("请选择完成或取消")
        self.status = status

    def require_cancelled(self) -> None:
        if self.status != CANCELLED:
            raise ValueError("只能删除已取消的订单")

    def to_dict(self) -> dict:
        return {
            "order_id": self.order_id,
            "student": self.student,
            "merchant": self.merchant,
            "dish": self.dish,
            "category": self.category,
            "price": self.price,
            "quantity": self.quantity,
            "status": self.status,
            "order_time": self.order_time,
        }

    def for_page(self) -> dict:
        row = self.to_dict()
        row["amount"] = self.amount()
        return row
