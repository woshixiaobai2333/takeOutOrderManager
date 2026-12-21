"""读取项目配置，检查业务阈值和文件路径，初始化日志。"""

import json
import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_config(path: Path) -> dict:
    """把文件读取错误和 JSON 语法错误分开提示，方便同学自行定位。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ValueError(f"找不到配置文件 {path.name}") from None
    except UnicodeDecodeError:
        raise ValueError("配置文件需要使用 UTF-8 编码") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"配置文件第 {exc.lineno} 行第 {exc.colno} 列附近有语法错误") from None
    except OSError:
        raise ValueError("无法读取配置文件，请检查文件权限") from None

    if not isinstance(data, dict):
        raise ValueError("config.json 最外层需要用花括号包住配置项")
    return data


def check_database(settings: dict) -> None:
    """检查连接参数，不把密码写入日志或报错信息。"""
    if not isinstance(settings, dict):
        raise ValueError("缺少 database 配置")
    for key in ("host", "user", "database"):
        value = settings.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"database.{key} 不能为空")

    if not isinstance(settings.get("password"), str):
        raise ValueError("database.password 需要是字符串")
    port = settings.get("port")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("database.port 必须是 1～65535 的整数")


def check_business(settings: dict) -> None:
    """前后端共用同一份分类和上限，避免表单允许的值无法写入数据库。"""
    names = settings.get("categories")
    if not isinstance(names, list) or not names:
        raise ValueError("categories 至少需要一个餐品分类")

    for name in names:
        if not isinstance(name, str) or not 1 <= len(name) <= 20 or name != name.strip():
            raise ValueError("分类名需要 1～20 个字，首尾不能有空格")
    if len(set(names)) != len(names):
        raise ValueError("categories 中有重复的分类")

    # 兼容旧版配置，没填榜单长度时展示前三名。
    limit = settings.setdefault("ranking_limit", 3)
    if type(limit) is not int or limit < 1:
        raise ValueError("ranking_limit 必须是正整数")

    quantity = settings.get("max_quantity")
    if type(quantity) is not int or not 1 <= quantity <= 999999999:
        raise ValueError("max_quantity 应为不超过九位的正整数")

    price = settings.get("max_price")
    if type(price) not in (int, float) or not 0 < price <= 999999.99:
        raise ValueError("max_price 需要大于 0 且不超过 999999.99")


def file_path(settings: dict, key: str) -> Path:
    """以项目目录为起点解析相对路径，从 PyCharm 和命令行启动时位置一致。"""
    value = settings.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"请在 config.json 中填写 {key} 文件路径")
    path = ROOT / value
    if path.is_dir():
        raise ValueError(f"{key} 应包含文件名，不能只填目录")
    return path


def setup_logging(path: Path) -> None:
    """控制台和日志文件使用相同的时间、级别和消息格式。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(path, encoding="utf-8"), logging.StreamHandler()],
    )


try:
    config = read_config(ROOT / "config.json")
    check_database(config.get("database"))
    check_business(config)
    db = config["database"]
    categories = config["categories"]
    report_file = file_path(config, "report_file")
    sample_file = file_path(config, "sample_file")
    log_file = file_path(config, "log_file")
    if len({report_file.resolve(), sample_file.resolve(), log_file.resolve()}) != 3:
        raise ValueError("示例、报告和日志需要使用三个不同的文件")
    setup_logging(log_file)
except ValueError as exc:
    raise SystemExit(f"配置错误，{exc}") from None
except OSError:
    raise SystemExit("无法创建日志文件，请检查 log_file 路径和目录权限") from None
