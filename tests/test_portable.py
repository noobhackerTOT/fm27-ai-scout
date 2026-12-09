"""成品相关：数据目录、流式上传、查找本机存档、未验证版本中文提示。"""

from __future__ import annotations

import io
import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import db as dbmod
from backend.app import app
from backend.find_saves import find_saves
from backend.parse_save import unverified_warning


REAL_SAVE = Path("/workspace/fmsave-parts/usersave.fm")


EXPECTED_WARNING = (
    "该存档由 FM27 版本 27.1.1+2511875 保存。读取库完整验证过的是 27.0.0+2486695，"
    "这个版本未完整验证，但已成功读出 82,921 名球员。"
)


def test_unverified_warning_chinese():
    w = unverified_warning("FM27", "27.1.1+2511875", 82921)
    assert w == EXPECTED_WARNING
    assert "fmsave" not in w


def test_find_saves_linux_empty_or_list():
    data = find_saves()
    assert isinstance(data["items"], list)
    if os.name != "nt":
        assert data["items"] == []
        assert data["supported"] is False


def test_find_saves_custom_locations(tmp_path):
    games = tmp_path / "Documents" / "Sports Interactive" / "Football Manager 27" / "games"
    games.mkdir(parents=True)
    (games / "a.fm").write_bytes(b"x" * 2048)
    time.sleep(0.01)
    (games / "b.FM").write_bytes(b"y" * 10)
    (games / "note.txt").write_text("no")
    dl = tmp_path / "Downloads"
    (dl / "sub").mkdir(parents=True)
    (dl / "sub" / "c.fm").write_bytes(b"z")
    (dl / "sub" / "deep").mkdir()
    (dl / "sub" / "deep" / "d.fm").write_bytes(b"z")
    res = find_saves([(games, "文档 · Football Manager 27"), (dl, "下载"), (tmp_path / "nope", "下载")])
    names = sorted(i["name"] for i in res["items"])
    assert names == ["a.fm", "b.FM", "c.fm"]
    a = next(i for i in res["items"] if i["name"] == "a.fm")
    assert a["size"] == 2048 and a["size_label"] == "2 KB"
    assert Path(a["path"]).is_absolute()
    assert any(s["exists"] is False for s in res["searched"])


class _CountingReader(io.BytesIO):
    def __init__(self, data: bytes):
        super().__init__(data)
        self.max_read = 0

    def read(self, size=-1):
        chunk = super().read(size)
        self.max_read = max(self.max_read, len(chunk))
        return chunk


def test_upload_is_streamed(tmp_path, monkeypatch):
    import backend.app as appmod
    from starlette.datastructures import UploadFile

    monkeypatch.setattr(appmod, "UPLOAD_DIR", tmp_path / "uploads")
    payload = os.urandom(10 * 1024 * 1024)
    reader = _CountingReader(payload)
    up = UploadFile(file=reader, filename="..\\..\\big.fm")
    # 解析会失败（随机内容），但文件应已流式落盘
    import asyncio
    from fastapi import HTTPException

    with pytest.raises(HTTPException):
        asyncio.run(appmod.import_upload(up))
    dest = tmp_path / "uploads" / "big.fm"
    assert dest.read_bytes() == payload
    assert reader.max_read <= 4 * 1024 * 1024


def test_health_has_app_id():
    with TestClient(app) as c:
        d = c.get("/api/health").json()
    assert d["app"] == "fm27-ai-scout"


def test_data_dir_fallback(tmp_path, monkeypatch):
    import backend.paths as paths

    ro = tmp_path / "ro_app"
    ro.mkdir()
    monkeypatch.setattr(paths, "_writable", lambda p: False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.delenv("FM27_DATA_DIR", raising=False)
    monkeypatch.setattr(paths.sys, "platform", "win32")
    d, fb = paths.resolve_data_dir()
    assert fb is True
    assert d == tmp_path / "local" / "FM27AI球探"


OLD_LONG_WARNING = (
    "该存档版本（27.1.1+2511875）不在已验证列表中（目前仅验证 FM27 27.0.0+2486695）。"
    "存档内部格式可能已变化，读出的属性可能缺失或错误，请谨慎使用评分结果。 "
    "fmsave 提示：usersave.fm was saved by FM27 build 27.1.1+2511875, an unverified build: "
    "fmsave 0.18.1 has no full set of layouts for it."
)


def test_old_snapshot_warning_shown_as_short_chinese(tmp_path):
    """旧快照库里存的长警告，读取元信息时应换成简短中文，且不改写数据库。"""
    conn = dbmod.connect(tmp_path / "old.sqlite3")
    conn.execute(
        """
        INSERT INTO snapshots(id, created_at, file_name, game, build, verified, player_count, warning, is_demo, active)
        VALUES ('old1', 1.0, 'usersave.fm', 'FM27', '27.1.1+2511875', 0, 82921, ?, 0, 1)
        """,
        (OLD_LONG_WARNING,),
    )
    conn.commit()

    snap = dbmod.get_active(conn)
    assert snap["warning"] == EXPECTED_WARNING
    assert dbmod.list_snapshots(conn)[0]["warning"] == EXPECTED_WARNING
    stored = conn.execute("SELECT warning FROM snapshots WHERE id='old1'").fetchone()[0]
    assert stored == OLD_LONG_WARNING


def test_demo_snapshot_warning_kept(tmp_path):
    conn = dbmod.connect(tmp_path / "demo.sqlite3")
    from backend.demo_data import build_demo_players, demo_meta

    snap = dbmod.save_snapshot(conn, meta=demo_meta(verified=True), players=build_demo_players(), is_demo=True)
    assert snap["warning"] is None
    snap2 = dbmod.save_snapshot(conn, meta=demo_meta(verified=False), players=build_demo_players(), is_demo=True)
    assert "演示数据" in (snap2["warning"] or "")
