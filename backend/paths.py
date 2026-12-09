r"""数据目录：优先程序目录下的 data\；不可写时退回 %LOCALAPPDATA%\FM27AI球探。"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
FALLBACK_DIR_NAME = "FM27AI球探"


def _writable(directory: Path) -> bool:
    """目录存在（或可创建）且能写入文件。"""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / f".write_test_{uuid.uuid4().hex}"
        probe.write_bytes(b"ok")
        probe.unlink()
        return True
    except OSError:
        return False


def _fallback_base() -> Path:
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            return Path(local) / FALLBACK_DIR_NAME
        return Path.home() / "AppData" / "Local" / FALLBACK_DIR_NAME
    return Path.home() / ".local" / "share" / FALLBACK_DIR_NAME


def resolve_data_dir() -> tuple[Path, bool]:
    """返回 (数据目录, 是否为退回目录)。

    可用环境变量 FM27_DATA_DIR 覆盖（主要用于测试）。
    """
    override = os.environ.get("FM27_DATA_DIR")
    if override:
        p = Path(override)
        p.mkdir(parents=True, exist_ok=True)
        return p, False
    preferred = APP_DIR / "data"
    if _writable(preferred):
        return preferred, False
    fb = _fallback_base()
    fb.mkdir(parents=True, exist_ok=True)
    return fb, True


DATA_DIR, DATA_DIR_IS_FALLBACK = resolve_data_dir()
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "snapshots.sqlite3"
