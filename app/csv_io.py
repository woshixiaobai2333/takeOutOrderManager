import csv
import io
import json
import logging
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from pymysql.err import IntegrityError

from app import database
from app.config import report_file
from app.orders import STATES, Order, validate

FIELDS = [
    "order_id",
    "student",
    "merchant",
    "dish",
    "category",
    "price",
    "quantity",
    "status",
    "order_time",
]


class CleaningReport:
    def __init__(self, before: int) -> None:
        self.before = before
        self.errors: list[dict] = []
        self.time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def reject(self, line: int, reason: str) -> None:
        self.errors.append({"line": line, "reason": reason})

    def to_dict(self) -> dict:
        return {
            "time": self.time,
            "before": self.before,
            "after": self.before - len(self.errors),
            "rejected": len(self.errors),
            "reasons": dict(Counter(error["reason"] for error in self.errors)),
            "errors": self.errors,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
        path.write_text(text, encoding="utf-8")


def export_csv(orders: list[Order]) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(order.to_dict() for order in orders)
    return "\ufeff" + output.getvalue()


def analysis_row(group: str, name: str, item: dict, note: str = "") -> list:
    return [
        group,
        name,
        item["count"],
        item["quantity"],
        f"{item['total']:.2f}",
        f"{item['average']:.2f}",
        note,
    ]


def export_analysis(data: dict) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["统计项目", "名称", "已完成笔数", "售出份数", "消费金额（元）", "客单价（元）", "说明"])
    writer.writerow(analysis_row("合计", "全部已完成订单", data["summary"], "以下各组按不同维度统计，请勿相加"))

    for number, item in enumerate(data["merchants"], start=1):
        writer.writerow(analysis_row("商家排行", item["merchant"], item, f"金额排序 {number}"))

    for number, item in enumerate(data["dishes"], start=1):
        name = f"{item['merchant']} / {item['dish']}"
        writer.writerow(analysis_row("热销餐品", name, item, f"份数排序 {number}"))

    for item in data["hours"]:
        note = "下单高峰" if item["period"] in data["peaks"] else ""
        writer.writerow(analysis_row("下单时段", item["period"], item, note))

    return "\ufeff" + output.getvalue()


def read_csv(content: bytes) -> list[tuple[int, dict]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("文件编码错误，请另存为 UTF-8 CSV") from None

    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("表头不正确，请按示例 CSV 的列名和顺序填写")

        rows = [(reader.line_num, row) for row in reader]
    except csv.Error:
        raise ValueError("CSV 格式错误，请检查引号和分隔符") from None

    if not rows:
        raise ValueError("文件没有订单数据")
    return rows


def check_time(text: str) -> datetime:
    try:
        time = datetime.strptime(text.strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("时间格式应为 年-月-日 时:分:秒") from None

    if time.year < 1000 or time > datetime.now():
        raise ValueError("日期超出范围或晚于当前时间")
    return time


def clean_row(row: dict) -> dict:
    if None in row or None in row.values():
        raise ValueError("列数与表头不一致")

    fields = validate(row)
    number = row["order_id"].strip()
    if not re.fullmatch("[A-Za-z0-9-]{1,20}", number) or number.startswith("-"):
        raise ValueError("订单号需为 1～20 位字母、数字或连字符，不能以连字符开头")

    status = row["status"].strip()
    if status not in STATES:
        raise ValueError("状态只能是待处理、已完成或已取消")

    fields["order_id"] = number
    fields["status"] = status
    fields["order_time"] = check_time(row["order_time"])
    return fields


def import_csv(content: bytes) -> dict:
    rows = read_csv(content)
    report = CleaningReport(len(rows))

    with database.connect() as conn, conn.cursor() as cursor:
        conn.begin()
        try:
            for line, row in rows:
                try:
                    fields = clean_row(row)
                except ValueError as exc:
                    report.reject(line, str(exc))
                    continue

                try:
                    cursor.execute(database.INSERT, fields)
                except IntegrityError as exc:
                    if exc.args[0] != 1062:
                        raise
                    report.reject(line, "订单号重复")

            conn.commit()
        except Exception:
            conn.rollback()
            raise

    logging.info("清洗 %d 条，导入 %d 条", report.before, report.before - len(report.errors))
    if report.errors:
        logging.warning("剔除 %d 条，详见 %s", len(report.errors), report_file)

    result = report.to_dict()
    try:
        report.save(report_file)
    except OSError as exc:
        logging.error("导入成功但报告无法保存 %s", exc)
        result["warning"] = "本次导入已完成，但报告文件保存失败，请检查目录权限。"
    return result
