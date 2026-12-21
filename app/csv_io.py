"""CSV 读写。原始订单表可以导回系统，消费分析表用于阅读和答辩。"""

import csv
import io
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from pymysql.err import IntegrityError

from app import database
from app.config import report_file
from app.orders import STATES, Order, validate

# 导出和导入共用同一份表头，不包含计算出来的金额。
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
    """记录一次导入的结果。每次导入创建一个新实例，错误列表不会在两次导入间共享。"""

    def __init__(self, before: int) -> None:
        """记录非空数据行数量，不计表头。"""
        self.before = before
        self.errors: list[dict] = []  # 每条异常记录的原始行号和第一个错误原因
        self.time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def reject(self, line: int, reason: str) -> None:
        """遇到坏行时保留线索，方便打开原始 CSV 对照检查。"""
        self.errors.append({"line": line, "reason": reason})

    def accepted_count(self) -> int:
        """每条异常只记录一次，所以保留数等于原始数减去剔除数。"""
        return self.before - len(self.errors)

    def reason_counts(self) -> dict:
        """同一种错误可能影响多行，按原因统计出现次数。"""
        counts = {}
        for error in self.errors:
            reason = error["reason"]
            counts[reason] = counts.get(reason, 0) + 1
        return counts

    def to_dict(self) -> dict:
        """让网页显示的数字和下载的报告来自同一份数据。"""
        return {
            "time": self.time,
            "before": self.before,
            "after": self.accepted_count(),
            "rejected": len(self.errors),
            "reasons": self.reason_counts(),
            "errors": self.errors,
        }

    def save(self, path: Path) -> None:
        """先完整写入临时文件，再替换旧报告，避免网页刷新时读到半份 JSON。"""
        content = json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as file:
                temp_path = Path(file.name)
                file.write(content)
            temp_path.replace(path)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)


def export_csv(orders: list[Order]) -> str:
    """导出九个原始字段，文件开头加 BOM，方便 Excel 识别中文。"""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDS)
    writer.writeheader()
    for order in orders:
        writer.writerow(order.to_dict())
    return "\ufeff" + output.getvalue()


def analysis_row(group: str, name: str, item: dict, note: str = "") -> list:
    """所有汇总行使用相同的列顺序和金额格式，避免商家、餐品和时段的数据错位。"""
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
    """导出消费合计、商家金额排行、餐品销量排行和全天时段明细。"""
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
    """文件级错误在连接数据库前发现。文件格式正确才开始逐行校验。"""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("文件编码错误，请另存为 UTF-8 CSV") from None

    rows = []
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("表头不正确，请按示例 CSV 的列名和顺序填写")

        for row in reader:
            # 读取器会跳过空行，因此不能用列表下标加二作为原始行号。
            rows.append((reader.line_num, row))
    except csv.Error:
        raise ValueError("CSV 格式错误，请检查引号和分隔符") from None

    if not rows:
        raise ValueError("文件没有订单数据")
    return rows


def check_time(text: str) -> datetime:
    """解析 CSV 中的历史时间，拒绝无法存入 MySQL 的日期和未来时间。"""
    try:
        time = datetime.strptime(text.strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("时间格式应为 年-月-日 时:分:秒") from None

    if time.year < 1000 or time > datetime.now():
        raise ValueError("日期超出范围或晚于当前时间")
    return time


def clean_row(row: dict) -> dict:
    """沿用网页的六项校验，再检查历史订单特有的编号、状态和时间。"""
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
    """文件检查、逐行清洗、写入订单、保存报告。原有订单不会被覆盖。"""
    rows = read_csv(content)
    report = CleaningReport(len(rows))

    with database.connect() as conn, conn.cursor() as cursor:
        conn.begin()
        try:
            for line, row in rows:
                try:
                    fields = clean_row(row)
                    cursor.execute(database.INSERT, fields)
                except ValueError as exc:
                    report.reject(line, str(exc))
                except IntegrityError as exc:
                    # 1062 表示重复主键，既可能与旧订单重复，也可能是文件内重复。
                    if exc.args[0] != 1062:
                        raise
                    report.reject(line, "订单号重复")

            # 文件中的坏行允许跳过，数据库本身出错时要撤销本批写入。
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    logging.info("清洗 %d 条，导入 %d 条", report.before, report.accepted_count())
    if report.errors:
        logging.warning("剔除 %d 条，详见 %s", len(report.errors), report_file)

    # 订单此时已经提交。报告写入失败时要明确告知，避免误以为订单未导入。
    result = report.to_dict()
    try:
        report.save(report_file)
    except OSError as exc:
        logging.error("导入成功但报告无法保存 %s", exc)
        result["warning"] = "本次导入已完成，但报告文件保存失败，请检查目录权限。"
    return result
