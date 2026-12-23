"""用 python -m pytest -q 运行，无需打开 MySQL。"""

import csv
import io
import json
from datetime import datetime
from pathlib import Path
from decimal import Decimal

import pytest
from pymysql.err import IntegrityError

from app import csv_io
from app.analysis import OrderStatistics, average_price
from app.csv_io import CleaningReport, clean_row, export_analysis, import_csv, read_csv
from app.orders import Order, validate

ORDER = {
    "order_id": "A1",
    "student": "小林",
    "merchant": "一食堂",
    "dish": "炒饭",
    "category": "主食",
    "price": "12.50",
    "quantity": "2",
    "status": "已完成",
    "order_time": "2025-05-10 12:00:00",
}


@pytest.mark.parametrize(
    "field,value",
    [
        ("student", " "),
        ("quantity", "0"),
        ("quantity", "1.5"),
        ("price", "-1"),
        ("price", "0.001"),
        ("price", "NaN"),
        ("category", "未知"),
        ("status", "未知"),
        ("order_time", "2099-01-01 12:00:00"),
        ("order_id", ""),
    ],
)
def test_invalid_field(field: str, value: str) -> None:
    """每次只改一个字段，确认坏数据会被拒绝。"""
    with pytest.raises(ValueError):
        clean_row({**ORDER, field: value})


def test_statistics() -> None:
    """三笔订单只有一笔已完成，应只累计两份炒饭。"""
    done = clean_row(ORDER)
    pending = {**done, "status": "待处理"}
    cancelled = {**done, "status": "已取消", "order_time": datetime(2025, 5, 8)}
    stats = OrderStatistics([Order(cancelled), Order(done), Order(pending)]).dashboard()
    assert stats["total"] == stats["average"] == Decimal("25.00")
    assert stats["sales"]["主食"] == 2
    assert stats["daily"]["2025-05-09"] == 0
    assert stats["daily"]["2025-05-10"] == 2
    assert OrderStatistics([]).dashboard()["average"] == 0


def test_form() -> None:
    """表单的份数会变成整数，金额计算保留小数精度。"""
    row = validate({**ORDER, "price": "0.10", "quantity": "3"})
    assert row["price"] * row["quantity"] == Decimal("0.30")


def test_bad_file() -> None:
    """编码和表头错误应当在写库之前发现。"""
    with pytest.raises(ValueError, match="编码"):
        import_csv(b"\xff")
    with pytest.raises(ValueError, match="表头"):
        import_csv(b"id,name\n1,test")


def test_new_and_edit() -> None:
    """网页新增时忽略伪造的历史字段，编辑时订单号和时间保持不变。"""
    order = Order.create(ORDER)
    assert order.status == "待处理"
    assert order.order_id != ORDER["order_id"]
    original = order.to_dict()
    with pytest.raises(ValueError):
        order.edit({**ORDER, "dish": "面条", "price": "0"})
    assert order.to_dict() == original
    order.edit({**ORDER, "quantity": "3"})
    assert order.amount() == Decimal("37.50")
    assert order.order_time == original["order_time"]
    assert order.order_id == original["order_id"]


@pytest.mark.parametrize("status", ["已完成", "已取消"])
def test_finish(status: str) -> None:
    """只有待处理可以结束，已取消才能删除。"""
    order = Order.create(ORDER)
    with pytest.raises(ValueError):
        order.finish("配送中")
    with pytest.raises(ValueError):
        order.require_cancelled()
    order.finish(status)
    with pytest.raises(ValueError):
        order.finish("已完成")
    with pytest.raises(ValueError):
        order.edit(ORDER)
    if status == "已取消":
        order.require_cancelled()
    else:
        with pytest.raises(ValueError):
            order.require_cancelled()


def test_ranking_and_peaks() -> None:
    """同名餐品按店区分，金额和份数排序可以不同，跨日相同小时要合并。"""
    rows = [
        Order(clean_row(ORDER)),
        Order(
            clean_row(
                {**ORDER, "merchant": "二食堂", "quantity": "3", "price": "2", "order_time": "2025-05-09 23:59:59"}
            )
        ),
    ]
    stats = OrderStatistics(rows)
    result = stats.analysis()
    assert result["merchants"][0]["merchant"] == "一食堂"
    assert result["dishes"][0]["merchant"] == "二食堂"
    assert len(result["dishes"]) == 2
    assert result["peaks"] == ["12:00–12:59", "23:00–23:59"]
    assert len(stats.preview(1)["merchants"]) == 1
    assert len(result["hours"]) == 24

    more = Order(clean_row({**ORDER, "order_time": "2025-05-01 12:59:59"}))
    preview = OrderStatistics(rows + [more]).preview(3)
    assert preview["peaks"] == ["12:00–12:59"]
    assert preview["peak_count"] == 2


def test_empty_and_rounding() -> None:
    """没有已完成订单时不显示虚假的高峰，客单价按分四舍五入。"""
    stats = OrderStatistics([Order.create(ORDER)])
    assert stats.analysis()["peaks"] == []
    assert stats.preview(3)["merchants"] == []
    assert stats.preview(3)["peak_count"] == 0
    assert average_price(Decimal("2.01"), 2) == Decimal("1.01")


def test_csv_matches_dashboard() -> None:
    """核对分析文件的总额和小时合计，取消订单不计消费。"""
    stats = OrderStatistics([Order(clean_row(ORDER)), Order(clean_row({**ORDER, "status": "已取消"}))])
    text = export_analysis(stats.analysis())
    records = list(csv.reader(io.StringIO(text)))
    assert Decimal(records[1][4]) == stats.dashboard()["total"]
    assert sum(int(row[2]) for row in records if row[0] == "下单时段") == 1


def test_report(tmp_path: Path) -> None:
    """写入并读取报告，验证第二批的错误与第一批相互独立。"""
    report = CleaningReport(3)
    report.reject(2, "订单号重复")
    report.reject(3, "订单号重复")
    path = tmp_path / "report.json"
    report.save(path)
    result = json.loads(path.read_text(encoding="utf-8"))
    assert result["reasons"] == {"订单号重复": 2}
    assert result["after"] == 1
    assert CleaningReport(2).errors == []


def test_csv_line_numbers() -> None:
    """跳过空白行时不丢失真实行号。"""
    text = "order_id,student,merchant,dish,category,price,quantity,status,order_time\n\nA1,小林"
    line, row = read_csv(text.encode())[0]
    assert line == 3
    with pytest.raises(ValueError, match="列数"):
        clean_row(row)


class FakeCursor:
    """只模拟 INSERT：订单号已存在时抛出与 MySQL 相同的 1062 错误。"""

    def __init__(self, ids: set[str]) -> None:
        self.ids = ids

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, *args) -> None:
        pass

    def execute(self, sql: str, fields: dict) -> None:
        if fields["order_id"] in self.ids:
            raise IntegrityError(1062, "Duplicate entry")
        self.ids.add(fields["order_id"])


class FakeConnection:
    def __init__(self) -> None:
        self.ids: set[str] = set()

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, *args) -> None:
        pass

    def cursor(self) -> FakeCursor:
        return FakeCursor(self.ids)

    def begin(self) -> None:
        pass

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        raise AssertionError("正常跳过坏行时不应回滚")


def test_import_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """合格行写入数据库，重复和不合法的行写进报告，保存的报告与返回值一致。"""
    row = "A1,小林,一食堂,炒饭,主食,12.50,2,已完成,2025-05-10 12:00:00"
    lines = [
        ",".join(csv_io.FIELDS),
        row,
        row,
        "A2,小林,一食堂,炒饭,主食,-1,2,已完成,2025-05-10 12:00:00",
        "A3,小林,二食堂,炒饭,主食,10,1,已完成,2025-05-11 12:00:00",
    ]
    connection = FakeConnection()
    monkeypatch.setattr(csv_io.database, "connect", lambda: connection)
    monkeypatch.setattr(csv_io, "report_file", tmp_path / "report.json")

    result = import_csv("\n".join(lines).encode())

    assert connection.ids == {"A1", "A3"}
    assert (result["before"], result["after"]) == (4, 2)
    assert result["reasons"] == {"订单号重复": 1, "单价必须是正数，最多两位小数": 1}
    assert [error["line"] for error in result["errors"]] == [3, 4]
    saved = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert saved == result
