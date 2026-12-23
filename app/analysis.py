from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.config import categories
from app.orders import COMPLETED, STATES, Order


def average_price(total: Decimal, count: int) -> Decimal:
    if count == 0:
        return Decimal("0.00")
    return (total / count).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def summarize(orders: list[Order]) -> dict:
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
    def __init__(self, orders: list[Order]) -> None:
        self.orders = orders
        self.completed: list[Order] = []
        for order in orders:
            if order.status == COMPLETED:
                self.completed.append(order)

        self.summary = summarize(self.completed)

    def status_counts(self) -> dict:
        counts = dict.fromkeys(STATES, 0)
        for order in self.orders:
            counts[order.status] += 1
        return counts

    def daily_counts(self) -> dict:
        if not self.orders:
            return {}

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
        sales = dict.fromkeys(categories, 0)
        for order in self.completed:
            name = order.category
            sales[name] = sales.get(name, 0) + order.quantity
        return sales

    def merchant_ranking(self) -> list[dict]:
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

        ranking.sort(key=lambda item: (-item["total"], item["merchant"]))
        return ranking

    def dish_ranking(self) -> list[dict]:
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

        ranking.sort(key=lambda item: (-item["quantity"], item["merchant"], item["dish"]))
        return ranking

    def hourly_summary(self) -> list[dict]:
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
        if not self.completed:
            return []

        highest = max(item["count"] for item in hours)
        periods = []
        for item in hours:
            if item["count"] == highest:
                periods.append(item["period"])
        return periods

    def dashboard(self) -> dict:
        return {
            "counts": self.status_counts(),
            "sales": self.category_sales(),
            "daily": self.daily_counts(),
            "total": self.summary["total"],
            "average": self.summary["average"],
        }

    def analysis(self) -> dict:
        hours = self.hourly_summary()
        return {
            "summary": self.summary,
            "merchants": self.merchant_ranking(),
            "dishes": self.dish_ranking(),
            "hours": hours,
            "peaks": self.peak_hours(hours),
        }

    def preview(self, limit: int) -> dict:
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
