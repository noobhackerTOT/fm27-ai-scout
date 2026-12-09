"""API 与示例模式端到端（无真实存档）。"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# 使用临时库，避免污染开发库
os.environ.setdefault("FM27_SCOUT_TEST", "1")

from backend import db as dbmod
from backend.app import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.sqlite3"
    conn = dbmod.connect(db_path)
    monkeypatch.setattr("backend.app._conn", conn)
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_demo_import_and_ranking(client):
    r = client.post("/api/import/demo", json={"verified": True})
    assert r.status_code == 200
    body = r.json()
    assert body["player_count"] > 0
    assert body["snapshot"]["is_demo"] is True
    assert body["snapshot"]["verified"] is True

    r2 = client.get("/api/players", params={"position": "CB", "limit": 10})
    assert r2.status_code == 200
    data = r2.json()
    assert data["total"] >= 1
    # 阿德巴约应排在 CB 前列
    names = [p["name"] for p in data["items"]]
    assert any("阿德巴约" in n for n in names)
    top = data["items"][0]
    assert abs(top["display_score"] - 18.05) < 1e-6 or any(
        abs((p.get("display_score") or 0) - 18.05) < 1e-6 for p in data["items"]
    )


def test_gk_not_mixed_in_all(client):
    client.post("/api/import/demo", json={"verified": True})
    r = client.get("/api/players", params={"position": "ALL", "limit": 100})
    assert r.status_code == 200
    for p in r.json()["items"]:
        assert p.get("best_pos") != "GK"
    r2 = client.get("/api/players", params={"position": "GK", "limit": 10})
    assert r2.json()["total"] >= 1
    assert abs(r2.json()["items"][0]["display_score"] - 25.10) < 1e-6


def test_player_detail(client):
    client.post("/api/import/demo", json={"verified": True})
    listing = client.get("/api/players", params={"position": "CB", "limit": 5}).json()
    uid = listing["items"][0]["unique_id"]
    r = client.get(f"/api/players/{uid}")
    assert r.status_code == 200
    assert "breakdowns" in r.json()
    assert "CB" in r.json()["breakdowns"]


def test_upload_non_save_rejected(client):
    files = {"file": ("not-a-save.txt", b"hello world not a save", "application/octet-stream")}
    r = client.post("/api/import/upload", files=files)
    assert r.status_code == 400


def test_upload_fake_fm_rejected(client):
    files = {"file": ("fake.fm", b"x" * 128, "application/octet-stream")}
    r = client.post("/api/import/upload", files=files)
    assert r.status_code == 400
    assert "存档" in r.json()["detail"] or "有效" in r.json()["detail"] or "解析" in r.json()["detail"] or "不是" in r.json()["detail"]


def test_export_csv_bom(client):
    client.post("/api/import/demo", json={"verified": True})
    r = client.get("/api/export.csv", params={"position": "CB"})
    assert r.status_code == 200
    raw = r.content
    assert raw.startswith(bytes([0xEF, 0xBB, 0xBF]))
    assert "阿德巴约" in raw.decode("utf-8-sig")


def test_weights(client):
    r = client.get("/api/weights")
    assert r.status_code == 200
    assert r.json()["coef"]["CB"]["jumping"] == 0.32


def test_compare(client):
    client.post("/api/import/demo", json={"verified": True})
    items = client.get("/api/players", params={"position": "ST", "limit": 3}).json()["items"]
    ids = ",".join(str(p["unique_id"]) for p in items[:2])
    r = client.get("/api/compare", params={"ids": ids})
    assert r.status_code == 200
    assert len(r.json()["players"]) == 2


def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "AI 球探" in r.text
