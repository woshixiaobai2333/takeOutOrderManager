"""订单业务。一个 Order 对象代表一笔订单，知道自己的金额和允许的操作。"""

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
    """学生、商家和餐品共用文字校验，label 用来提示具体哪一项填错了。"""
    if not isinstance(value, str):
        raise ValueError(f"{label}需要填写 1～30 个字")

    text = value.strip()
    if not 1 <= len(text) <= 30:
        raise ValueError(f"{label}需要填写 1～30 个字")
    if text.startswith(("=", "+", "-", "@")):
        raise ValueError(f"{label}不能以电子表格公式符号开头")
    return text


def check_quantity(value: str | int) -> int:
    """网页和 CSV 都可能传来字符串，检查后才能转成整数。"""
    text = str(value).strip()
    maximum = config["max_quantity"]
    # 直接 int(1.5) 会把一份半截断为一份，所以先检查是否全是数字。
    if not re.fullmatch(r"[0-9]{1,9}", text) or not 1 <= int(text) <= maximum:
        raise ValueError(f"份数必须是 1～{maximum} 的整数")
    return int(text)


def check_price(value: str | int | float) -> Decimal:
    """用 Decimal 表示金额，避免用浮点数计算 0.1 元乘 3 份时产生误差。"""
    text = str(value).strip()
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", text):
        raise ValueError("单价必须是正数，最多两位小数")

    price = Decimal(text)
    maximum = Decimal(str(config["max_price"]))
    if not 0 < price <= maximum:
        raise ValueError(f"单价需大于 0 且不超过 {maximum} 元")
    return price


def validate(row: dict) -> dict:
    """只接受表单中的六个可编辑字段，忽略调用者自行传入的金额和状态。"""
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
    """一笔订单。数据库中的九个字段对应实例的九个属性。"""

    def __init__(self, row: dict) -> None:
        """从已校验的记录或数据库行还原订单，保留历史价格、时间和状态。"""
        self.order_id: str = row["order_id"]  # 唯一的订单号
        self.student: str = row["student"]  # 下单学生
        self.merchant: str = row["merchant"]  # 商家名称
        self.dish: str = row["dish"]  # 一笔订单只买一种餐品
        self.category: str = row["category"]  # 统计销量的分类
        self.price: Decimal = row["price"]  # 单价，单位为元
        self.quantity: int = row["quantity"]  # 购买份数
        self.status: str = row["status"]  # 当前订单状态
        self.order_time: datetime = row["order_time"]  # 下单时间

    @classmethod
    def create(cls, data: dict) -> "Order":
        """网页下单时由系统分配编号和时间。cls 代表 Order 这个类。"""
        row = validate(data)
        row["order_id"] = uuid4().hex[:12]
        row["order_time"] = datetime.now().replace(microsecond=0)
        row["status"] = PENDING
        return cls(row)

    def amount(self) -> Decimal:
        """按当前单价和份数计算金额，改价后不用再维护一个金额字段。"""
        return self.price * self.quantity

    def require_pending(self) -> None:
        """编辑、完成和取消都要求订单尚未结束。"""
        if self.status != PENDING:
            raise ValueError(f"订单{self.status}，不能再修改或变更状态")

    def edit(self, data: dict) -> None:
        """先校验全部字段，再一次性修改，避免校验中途失败时只改了一半。"""
        self.require_pending()
        fields = validate(data)
        self.student = fields["student"]
        self.merchant = fields["merchant"]
        self.dish = fields["dish"]
        self.category = fields["category"]
        self.price = fields["price"]
        self.quantity = fields["quantity"]

    def finish(self, status: str) -> None:
        """只有待处理订单可转为已完成或已取消，终态不能相互切换。"""
        self.require_pending()
        if status not in (COMPLETED, CANCELLED):
            raise ValueError("请选择完成或取消")
        self.status = status

    def require_cancelled(self) -> None:
        """删除前检查状态，保留已完成订单用于统计。"""
        if self.status != CANCELLED:
            raise ValueError("只能删除已取消的订单")

    def to_dict(self) -> dict:
        """把实例的属性整理成数据库和 CSV 共用的九个字段。"""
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
        """网页还需要显示金额，这一项只在返回页面时添加。"""
        row = self.to_dict()
        row["amount"] = self.amount()
        return row
