"""订单统计。看板和下载的分析表共用同一组计算方法。"""

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.config import categories
from app.orders import COMPLETED, STATES, Order


def average_price(total: Decimal, count: int) -> Decimal:
    """每笔平均消费，保留到分。没有已完成订单时不能除以零。"""
    if count == 0:
        return Decimal("0.00")
    return (total / count).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def summarize(orders: list[Order]) -> dict:
    """计算一组订单的总笔数、总份数、总金额和客单价。"""
    quantity = 0
    total = Decimal("0.00")
    for order in orders:
        quantity += order.quantity
        total += order.amount()

    count = len(orders)
    return {
        "count": count,
        "quantity": quantity,
        "total": total,
        "average": average_price(total, count),
    }


class OrderStatistics:
    """对一批订单做分析。每次重新查询都会创建新对象，避免把上次的数字累加进来。"""

    def __init__(self, orders: list[Order]) -> None:
        """把所有下单记录和已完成订单分开，便于区分下单量与实际消费。"""
        self.orders = orders  # 用于状态分布、每日下单量
        self.completed: list[Order] = []  # 用于消费金额、销量、排行和高峰
        for order in orders:
            if order.status == COMPLETED:
                self.completed.append(order)

        self.summary = summarize(self.completed)  # 已完成订单的合计

    def status_counts(self) -> dict:
        """即使某种状态没有订单，也保留这一项，让图表顺序固定。"""
        counts = dict.fromkeys(STATES, 0)
        for order in self.orders:
            counts[order.status] += 1
        return counts

    def daily_counts(self) -> dict:
        """以最新一笔订单为截止日，向前统计七天，没下单的日子记零。"""
        if not self.orders:
            return {}

        # 不依赖传入列表的顺序，导入的历史订单也可以参与统计。
        last_day = max(order.order_time.date() for order in self.orders)
        daily = {}
        for offset in range(6, -1, -1):
            day = last_day - timedelta(days=offset)
            daily[str(day)] = 0

        for order in self.orders:
            day = str(order.order_time.date())
            if day in daily:
                daily[day] += 1
        return daily

    def category_sales(self) -> dict:
        """买两份炒饭是一个订单、两份销量，所以这里累加 quantity。"""
        sales = dict.fromkeys(categories, 0)
        for order in self.completed:
            name = order.category
            # 如果后来修改过配置，仍要统计历史分类。
            sales[name] = sales.get(name, 0) + order.quantity
        return sales

    def merchant_ranking(self) -> list[dict]:
        """同名商家归为一组，按消费金额从高到低排列，同额按名称排序。"""
        groups = {}
        for order in self.completed:
            name = order.merchant
            if name not in groups:
                groups[name] = []
            groups[name].append(order)

        ranking = []
        for name, orders in groups.items():
            item = summarize(orders)
            item["merchant"] = name
            ranking.append(item)

        # 排序键的第一项取负数，用升序排列就能让金额最大的商家排在最前面。
        ranking.sort(key=lambda item: (-item["total"], item["merchant"]))
        return ranking

    def dish_ranking(self) -> list[dict]:
        """用商家和餐品共同分组，避免把不同店铺的同名餐品混在一起。"""
        groups = {}
        for order in self.completed:
            key = (order.merchant, order.dish)
            if key not in groups:
                groups[key] = []
            groups[key].append(order)

        ranking = []
        for (merchant, dish), orders in groups.items():
            item = summarize(orders)
            item["merchant"] = merchant
            item["dish"] = dish
            ranking.append(item)

        # 热销看份数。一笔买三份的订单要计入三份销量。
        ranking.sort(key=lambda item: (-item["quantity"], item["merchant"], item["dish"]))
        return ranking

    def hourly_summary(self) -> list[dict]:
        """把不同日期的同一小时合并，例如每天下午两点的订单都归入 14 时。"""
        groups = {}
        for hour in range(24):
            groups[hour] = []

        for order in self.completed:
            hour = order.order_time.hour
            groups[hour].append(order)

        hours = []
        for hour, orders in groups.items():
            item = summarize(orders)
            item["period"] = f"{hour:02d}:00–{hour:02d}:59"
            hours.append(item)
        return hours

    def peak_hours(self, hours: list[dict]) -> list[str]:
        """按订单笔数找高峰，并列的时段全部保留。没有消费时没有高峰。"""
        if not self.completed:
            return []

        highest = max(item["count"] for item in hours)
        periods = []
        for item in hours:
            if item["count"] == highest:
                periods.append(item["period"])
        return periods

    def dashboard(self) -> dict:
        """原有三张图和四个数字所需的数据，保持字段名不变。"""
        return {
            "counts": self.status_counts(),
            "sales": self.category_sales(),
            "daily": self.daily_counts(),
            "total": self.summary["total"],
            "average": self.summary["average"],
        }

    def analysis(self) -> dict:
        """组合消费分析所需的各个分组，供网页和 CSV 共同使用。"""
        hours = self.hourly_summary()
        return {
            "summary": self.summary,
            "merchants": self.merchant_ranking(),
            "dishes": self.dish_ranking(),
            "hours": hours,
            "peaks": self.peak_hours(hours),
        }

    def preview(self, limit: int) -> dict:
        """网页只需要排行前几名和高峰，不必传输全部时段与餐品。"""
        data = self.analysis()
        peaks = data["peaks"]
        peak_count = 0
        for hour in data["hours"]:
            if hour["period"] in peaks:
                peak_count = hour["count"]
                break

        return {
            "summary": self.summary,
            "merchants": data["merchants"][:limit],
            "dishes": data["dishes"][:limit],
            "peaks": peaks,
            "peak_count": peak_count,
            "limit": limit,
        }
