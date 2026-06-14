"""本模块作用：记录智能体运行日志与基础评估信息，便于复现、调试和课程验收。"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def ensure_log_dir(output_dir: str | Path) -> Path:
    """确保日志目录存在。

    输入：
        output_dir: 项目输出目录。
    输出：
        日志目录路径。
    异常：
        当目录创建失败时抛出 OSError。
    """

    log_dir = Path(output_dir).expanduser().resolve() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def append_run_log(output_dir: str | Path, event_type: str, payload: dict[str, Any]) -> Path:
    """追加一条 JSONL 运行日志。

    输入：
        output_dir: 项目输出目录。
        event_type: 事件类型，例如 answer 或 workflow。
        payload: 结构化日志内容。
    输出：
        写入的日志文件路径。
    异常：
        当文件写入失败时抛出 OSError。
    """

    log_dir = ensure_log_dir(output_dir)
    log_path = log_dir / "run_log.jsonl"
    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "event_type": event_type,
        **payload,
    }
    with log_path.open("a", encoding="utf-8") as file_obj:
        file_obj.write(json.dumps(record, ensure_ascii=False) + "\n")
    return log_path
