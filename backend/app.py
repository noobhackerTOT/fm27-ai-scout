"""FM27 AI 球探 · 本地 Web 服务（仅监听 127.0.0.1）。"""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend import db as dbmod
from backend.demo_data import build_demo_players, demo_meta
from backend.find_saves import find_saves
from backend.parse_save import VERIFIED_BUILD, ParseError, open_and_parse
from backend.positions import GROUP_NAMES, GROUP_ORDER, POSITION_MAP
from backend.scoring import ATTR_NAMES, COEF, POS_ORDER, breakdown

from backend.paths import APP_DIR, DATA_DIR, DATA_DIR_IS_FALLBACK, UPLOAD_DIR

ROOT = APP_DIR
FRONTEND = ROOT / "frontend"

app = FastAPI(title="FM27 AI 球探", docs_url=None, redoc_url=None)
_conn = dbmod.connect()


def _active_or_404() -> dict[str, Any]:
    snap = dbmod.get_active(_conn)
    if not snap:
        raise HTTPException(
            status_code=404,
            detail="尚未加载存档。请先导入 .fm，或点击「查看示例数据」。",
        )
    return snap


class PathImportBody(BaseModel):
    path: str = Field(..., description="本机 .fm 存档绝对路径")


class DemoBody(BaseModel):
    verified: bool = True


# ---------- 元信息 / 快照 ----------


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "app": "fm27-ai-scout",
        "verified_build": VERIFIED_BUILD,
        "data_dir": str(DATA_DIR),
        "data_dir_fallback": DATA_DIR_IS_FALLBACK,
    }


@app.get("/api/saves/find")
def saves_find() -> dict[str, Any]:
    """在本机常见位置（文档 / OneDrive 文档下的 FM games、下载文件夹）查找 .fm。"""
    try:
        return find_saves()
    except Exception as e:  # 查找失败不应影响手动导入
        return {"platform": "", "supported": False, "items": [], "searched": [], "error": str(e)}


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    snap = dbmod.get_active(_conn)
    return {
        "verified_build": VERIFIED_BUILD,
        "coef": COEF,
        "attr_names": ATTR_NAMES,
        "group_names": GROUP_NAMES,
        "group_order": list(GROUP_ORDER),
        "position_map": {
            code: {
                "group": g,
                "covered": covered,
                "note": note,
            }
            for code, (g, covered, note) in POSITION_MAP.items()
        },
        "active": snap,
        "snapshots": dbmod.list_snapshots(_conn),
    }


@app.get("/api/snapshots")
def snapshots() -> list[dict[str, Any]]:
    return dbmod.list_snapshots(_conn)


@app.post("/api/snapshots/{snap_id}/activate")
def activate(snap_id: str) -> dict[str, Any]:
    try:
        return dbmod.set_active(_conn, snap_id)
    except KeyError:
        raise HTTPException(404, "找不到该快照") from None


@app.delete("/api/snapshots/{snap_id}")
def delete_snap(snap_id: str) -> dict[str, str]:
    dbmod.delete_snapshot(_conn, snap_id)
    return {"status": "ok"}


# ---------- 导入 ----------


@app.post("/api/import/upload")
async def import_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    name = file.filename or "upload.fm"
    if not name.lower().endswith(".fm"):
        raise HTTPException(400, "请上传扩展名为 .fm 的 Football Manager 存档。")
    # 只用文件名本身，防止路径穿越；流式写入磁盘，避免把几百 MB 的存档整个读进内存
    safe_name = Path(name.replace("\\", "/")).name or "upload.fm"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOAD_DIR / safe_name
    written = 0
    try:
        with dest.open("wb") as out:
            while True:
                chunk = await file.read(4 * 1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                written += len(chunk)
    except OSError as e:
        raise HTTPException(500, f"保存上传文件失败：{e}") from e
    finally:
        await file.close()
    if written < 64:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, "文件过小，不像有效的 .fm 存档。")
    return _parse_into_db(dest, source_path=str(dest))


@app.post("/api/import/path")
def import_path(body: PathImportBody) -> dict[str, Any]:
    path = Path(body.path).expanduser()
    if not path.is_file():
        raise HTTPException(400, f"找不到文件：{path}")
    return _parse_into_db(path, source_path=str(path))


@app.post("/api/import/demo")
def import_demo(body: DemoBody | None = None) -> dict[str, Any]:
    verified = True if body is None else body.verified
    meta = demo_meta(verified=verified)
    players = build_demo_players()
    snap = dbmod.save_snapshot(
        _conn, meta=meta, players=players, source_path=None, is_demo=True
    )
    return {"snapshot": snap, "player_count": len(players)}


def _parse_into_db(path: Path, *, source_path: str) -> dict[str, Any]:
    try:
        meta_obj, players = open_and_parse(path)
    except ParseError as e:
        raise HTTPException(400, str(e)) from e
    meta = {
        "file_name": meta_obj.file_name,
        "game": meta_obj.game,
        "build": meta_obj.build,
        "build_number": meta_obj.build_number,
        "known_build": meta_obj.known_build,
        "verified": meta_obj.verified,
        "game_date": meta_obj.game_date,
        "player_count": meta_obj.player_count,
        "warning": meta_obj.warning,
    }
    snap = dbmod.save_snapshot(
        _conn, meta=meta, players=players, source_path=source_path, is_demo=False
    )
    return {"snapshot": snap, "player_count": len(players)}


# ---------- 球员查询 ----------


@app.get("/api/players")
def players(
    position: str = Query("CB"),
    q: str = "",
    age_min: int | None = None,
    age_max: int | None = None,
    wage_max: int | None = None,
    value_max: int | None = None,
    contract_before: str | None = None,
    club: str = "",
    club_nation_id: int | None = None,
    sort: str = "score",
    dir: str = Query("desc", alias="dir"),
    offset: int = 0,
    limit: int = Query(50, ge=1, le=200),
    include_total: bool = Query(True),
) -> dict[str, Any]:
    snap = _active_or_404()
    items, total = dbmod.query_players(
        _conn,
        snap["id"],
        position=position,
        q=q,
        age_min=age_min,
        age_max=age_max,
        wage_max=wage_max,
        value_max=value_max,
        contract_before=contract_before,
        club=club,
        club_nation_id=club_nation_id,
        sort_key=sort,
        sort_dir=dir,
        offset=offset,
        limit=limit,
        include_total=include_total,
    )
    # 列表视图精简字段
    slim = [
        {
            "unique_id": p.get("unique_id"),
            "name": p.get("name"),
            "age": p.get("age"),
            "club_name": p.get("club_name"),
            "playable_groups": p.get("playable_groups"),
            "best_pos": p.get("best_pos"),
            "best_score": p.get("best_score"),
            "display_pos": p.get("display_pos"),
            "display_score": p.get("display_score"),
            "scores": p.get("scores"),
            "wage": p.get("wage"),
            "value": p.get("value"),
            "contract_end": p.get("contract_end"),
            "ca": p.get("ca"),
            "pa": p.get("pa"),
            "demo": p.get("demo", False),
            "borrowed_notes": p.get("borrowed_notes") or [],
        }
        for p in items
    ]
    return {
        "snapshot_id": snap["id"],
        "is_demo": snap["is_demo"],
        "total": total,
        "offset": offset,
        "limit": limit,
        "items": slim,
        "note": (
            "「全部位置」仅显示场上球员（不含门将）。门将系数口径不同，请切换到「门将」标签。"
            if (position or "").upper() in ("", "ALL")
            else None
        ),
    }


@app.get("/api/players/{unique_id}")
def player_detail(unique_id: int) -> dict[str, Any]:
    snap = _active_or_404()
    p = dbmod.get_player(_conn, snap["id"], unique_id)
    if not p:
        raise HTTPException(404, "找不到该球员")
    # 附上每个位置的拆解
    attrs = p.get("attrs") or {}
    pos_breakdowns = {pos: breakdown(attrs, pos) for pos in POS_ORDER}
    return {
        "player": p,
        "breakdowns": pos_breakdowns,
        "is_demo": snap["is_demo"],
    }


@app.get("/api/compare")
def compare(ids: str = Query(..., description="逗号分隔的 unique_id，2–3 个")) -> dict[str, Any]:
    snap = _active_or_404()
    try:
        id_list = [int(x) for x in ids.split(",") if x.strip()]
    except ValueError as e:
        raise HTTPException(400, "ids 必须是整数") from e
    if not 2 <= len(id_list) <= 3:
        raise HTTPException(400, "请选择 2–3 名球员进行对比")
    players_out = []
    for uid in id_list:
        p = dbmod.get_player(_conn, snap["id"], uid)
        if not p:
            raise HTTPException(404, f"找不到球员 {uid}")
        players_out.append(p)
    return {"players": players_out, "is_demo": snap["is_demo"]}


@app.get("/api/filters/clubs")
def filter_clubs() -> dict[str, Any]:
    snap = _active_or_404()
    return {"clubs": dbmod.list_clubs(_conn, snap["id"])}


@app.get("/api/filters/club-nations")
def filter_nations() -> dict[str, Any]:
    """存档不存国家/联赛名称，只返回 club_nation_id 列表。"""
    snap = _active_or_404()
    return {
        "club_nation_ids": dbmod.list_club_nation_ids(_conn, snap["id"]),
        "note": "存档不包含国家或联赛名称，仅提供俱乐部所在国家的内部 ID（club_nation_id）。",
    }


@app.get("/api/export.csv")
def export_csv(
    position: str = Query("CB"),
    q: str = "",
    age_min: int | None = None,
    age_max: int | None = None,
    wage_max: int | None = None,
    value_max: int | None = None,
    contract_before: str | None = None,
    club: str = "",
    club_nation_id: int | None = None,
    sort: str = "score",
    dir: str = Query("desc", alias="dir"),
) -> StreamingResponse:
    snap = _active_or_404()
    items, _total = dbmod.query_players(
        _conn,
        snap["id"],
        position=position,
        q=q,
        age_min=age_min,
        age_max=age_max,
        wage_max=wage_max,
        value_max=value_max,
        contract_before=contract_before,
        club=club,
        club_nation_id=club_nation_id,
        sort_key=sort,
        sort_dir=dir,
        offset=0,
        limit=200_000,
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Unique ID",
            "姓名",
            "年龄",
            "俱乐部",
            "能踢位置",
            "展示位置",
            "贡献分",
            "最佳位置",
            "最佳贡献分",
            "CA",
            "PA",
            "周薪",
            "身价",
            "合同到期",
        ]
    )
    for p in items:
        writer.writerow(
            [
                p.get("unique_id"),
                p.get("name"),
                p.get("age"),
                p.get("club_name"),
                "/".join(p.get("playable_groups") or []),
                p.get("display_pos"),
                p.get("display_score"),
                p.get("best_pos"),
                p.get("best_score"),
                p.get("ca"),
                p.get("pa"),
                p.get("wage"),
                p.get("value"),
                p.get("contract_end"),
            ]
        )
    raw_csv = buf.getvalue().encode("utf-8-sig")
    return StreamingResponse(
        iter([raw_csv]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="fm27-scout-export.csv"'
        },
    )


@app.get("/api/weights")
def weights() -> dict[str, Any]:
    return {
        "coef": COEF,
        "attr_names": ATTR_NAMES,
        "source_url": (
            "https://github.com/caiograco289/Fm-Match-Lab/blob/main/docs/studies/"
            "13b-value-by-position-random.md"
        ),
        "verified_build": VERIFIED_BUILD,
        "position_map": {
            code: {"group": g, "covered": covered, "note": note}
            for code, (g, covered, note) in POSITION_MAP.items()
        },
        "limitations": [
            "线性近似：属性每提高 1 级的贡献被假设为固定。弹跳在 9 以下几乎无效，低弹跳球员分数可能偏高。",
            "战术覆盖有限：研究只测试了 Gegenpress 与 Catenaccio 两套战术。",
            "只保留已确认项：传球、技术、抢断等 30 多项属性影响在 ±0.04 以内，未纳入。",
            "强壮、射门系数由净胜球影响 × 0.6 换算为期望积分。",
            "门将口径不同：基于实际积分，与场上球员的期望积分略有差别。",
            "MC / AMC / ML / MR / SW 未被研究单独测试，系数借用最近组（见 position_map.note）。",
            "存档不包含国家名或联赛名；俱乐部只有 nation_id。",
        ],
    }


# ---------- 前端静态文件 ----------


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


if FRONTEND.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND)), name="static")


def main() -> None:
    import uvicorn

    uvicorn.run(
        "backend.app:app",
        host="127.0.0.1",
        port=8765,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
