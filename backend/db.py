"""本地 SQLite 快照：按存档文件区分，可切换 / 删除。"""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from backend.paths import DB_PATH

DEFAULT_DB = DB_PATH

# Study 13b 位置组：列名后缀（小写）用于 score_* / can_* 物化列
POS_COLS = ("gk", "cb", "fb", "dm", "am", "st")
POS_UPPER = ("GK", "CB", "FB", "DM", "AM", "ST")


def connect(db_path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else DEFAULT_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA temp_store=MEMORY")
    _migrate(conn)
    return conn


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def _migrate(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS snapshots (
            id TEXT PRIMARY KEY,
            created_at REAL NOT NULL,
            file_name TEXT NOT NULL,
            source_path TEXT,
            game TEXT,
            build TEXT,
            build_number INTEGER,
            known_build INTEGER,
            verified INTEGER,
            game_date TEXT,
            player_count INTEGER,
            warning TEXT,
            is_demo INTEGER DEFAULT 0,
            active INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS players (
            snapshot_id TEXT NOT NULL,
            unique_id INTEGER,
            name TEXT,
            age INTEGER,
            club_name TEXT,
            club_uid INTEGER,
            club_nation_id INTEGER,
            best_pos TEXT,
            best_score REAL,
            wage INTEGER,
            value INTEGER,
            contract_end TEXT,
            ca INTEGER,
            pa INTEGER,
            playable_groups TEXT,
            data_json TEXT NOT NULL,
            PRIMARY KEY (snapshot_id, unique_id)
        );
        CREATE INDEX IF NOT EXISTS idx_players_snap_best
            ON players(snapshot_id, best_score DESC);
        CREATE INDEX IF NOT EXISTS idx_players_snap_pos
            ON players(snapshot_id, best_pos);
        CREATE INDEX IF NOT EXISTS idx_players_name
            ON players(snapshot_id, name);
        CREATE INDEX IF NOT EXISTS idx_players_club
            ON players(snapshot_id, club_name);
        """
    )
    # 物化各位置分数与能踢标记，避免按位置排名时把数万行 data_json 读进 Python
    cols = _columns(conn, "players")
    for p in POS_COLS:
        if f"score_{p}" not in cols:
            conn.execute(f"ALTER TABLE players ADD COLUMN score_{p} REAL")
        if f"can_{p}" not in cols:
            conn.execute(f"ALTER TABLE players ADD COLUMN can_{p} INTEGER DEFAULT 0")
    conn.commit()

    # 一次性回填旧快照；之后按列索引查询
    need = conn.execute(
        "SELECT COUNT(*) AS c FROM players WHERE score_gk IS NULL AND data_json IS NOT NULL"
    ).fetchone()["c"]
    if need:
        _backfill_score_columns(conn)

    for p in POS_COLS:
        conn.execute(
            f"""
            CREATE INDEX IF NOT EXISTS idx_players_can_{p}
            ON players(snapshot_id, score_{p} DESC)
            WHERE can_{p}=1
            """
        )
    conn.commit()


def _backfill_score_columns(conn: sqlite3.Connection) -> None:
    """从已有 data_json 抽出 scores / playable_groups 写入物化列。"""
    rows = conn.execute(
        "SELECT snapshot_id, unique_id, data_json FROM players WHERE score_gk IS NULL"
    ).fetchall()
    batch: list[tuple] = []
    for r in rows:
        try:
            p = json.loads(r["data_json"])
        except (TypeError, json.JSONDecodeError):
            continue
        scores = p.get("scores") or {}
        groups = set(p.get("playable_groups") or [])
        batch.append(
            (
                *(float(scores.get(u) or 0) for u in POS_UPPER),
                *(1 if u in groups else 0 for u in POS_UPPER),
                r["snapshot_id"],
                r["unique_id"],
            )
        )
    if not batch:
        return
    conn.executemany(
        """
        UPDATE players SET
            score_gk=?, score_cb=?, score_fb=?, score_dm=?, score_am=?, score_st=?,
            can_gk=?, can_cb=?, can_fb=?, can_dm=?, can_am=?, can_st=?
        WHERE snapshot_id=? AND unique_id=?
        """,
        batch,
    )
    conn.commit()


def list_snapshots(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM snapshots ORDER BY created_at DESC"
    ).fetchall()
    return [_snap_row(r) for r in rows]


def get_active(conn: sqlite3.Connection) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM snapshots WHERE active=1 LIMIT 1").fetchone()
    return _snap_row(row) if row else None


def get_snapshot(conn: sqlite3.Connection, snap_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM snapshots WHERE id=?", (snap_id,)).fetchone()
    return _snap_row(row) if row else None


def set_active(conn: sqlite3.Connection, snap_id: str) -> dict[str, Any]:
    snap = get_snapshot(conn, snap_id)
    if not snap:
        raise KeyError(snap_id)
    conn.execute("UPDATE snapshots SET active=0")
    conn.execute("UPDATE snapshots SET active=1 WHERE id=?", (snap_id,))
    conn.commit()
    return get_snapshot(conn, snap_id)  # type: ignore[return-value]


def delete_snapshot(conn: sqlite3.Connection, snap_id: str) -> None:
    conn.execute("DELETE FROM players WHERE snapshot_id=?", (snap_id,))
    conn.execute("DELETE FROM snapshots WHERE id=?", (snap_id,))
    conn.commit()
    # 若删的是当前，激活最近一个
    if not get_active(conn):
        row = conn.execute(
            "SELECT id FROM snapshots ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        if row:
            set_active(conn, row["id"])


def save_snapshot(
    conn: sqlite3.Connection,
    *,
    meta: dict[str, Any],
    players: list[dict[str, Any]],
    source_path: str | None = None,
    is_demo: bool = False,
    make_active: bool = True,
) -> dict[str, Any]:
    snap_id = uuid.uuid4().hex
    now = time.time()
    if make_active:
        conn.execute("UPDATE snapshots SET active=0")
    conn.execute(
        """
        INSERT INTO snapshots(
            id, created_at, file_name, source_path, game, build, build_number,
            known_build, verified, game_date, player_count, warning, is_demo, active
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            snap_id,
            now,
            meta.get("file_name") or "unknown.fm",
            source_path,
            meta.get("game"),
            meta.get("build"),
            meta.get("build_number"),
            1 if meta.get("known_build") else 0,
            1 if meta.get("verified") else 0,
            meta.get("game_date"),
            len(players),
            meta.get("warning"),
            1 if is_demo else 0,
            1 if make_active else 0,
        ),
    )
    rows = []
    for i, p in enumerate(players):
        uid = p.get("unique_id")
        if uid is None:
            uid = -(i + 1)  # demo / 缺失 Unique ID
        scores = p.get("scores") or {}
        groups = set(p.get("playable_groups") or [])
        rows.append(
            (
                snap_id,
                int(uid),
                p.get("name"),
                p.get("age"),
                p.get("club_name"),
                p.get("club_uid"),
                p.get("club_nation_id"),
                p.get("best_pos"),
                float(p.get("best_score") or 0),
                p.get("wage"),
                p.get("value"),
                p.get("contract_end"),
                p.get("ca"),
                p.get("pa"),
                json.dumps(p.get("playable_groups") or [], ensure_ascii=False),
                json.dumps(p, ensure_ascii=False),
                *(float(scores.get(u) or 0) for u in POS_UPPER),
                *(1 if u in groups else 0 for u in POS_UPPER),
            )
        )
    conn.executemany(
        """
        INSERT OR REPLACE INTO players(
            snapshot_id, unique_id, name, age, club_name, club_uid, club_nation_id,
            best_pos, best_score, wage, value, contract_end, ca, pa,
            playable_groups, data_json,
            score_gk, score_cb, score_fb, score_dm, score_am, score_st,
            can_gk, can_cb, can_fb, can_dm, can_am, can_st
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        rows,
    )
    conn.commit()
    return get_snapshot(conn, snap_id)  # type: ignore[return-value]


def display_warning(row: sqlite3.Row) -> str | None:
    """读取快照元信息时生成展示用版本提示，不改写数据库。

    旧快照的 snapshots.warning 可能存着旧版中英混合长文（含 fmsave 英文原文），
    展示时统一换成与新解析相同的简短中文。
    """
    from backend.parse_save import VERIFIED_BUILD, unverified_warning

    verified = bool(row["verified"]) or (row["build"] or "") == VERIFIED_BUILD
    if row["is_demo"]:
        # 示例数据保留自带的短中文提示
        return row["warning"]
    if verified:
        return None
    return unverified_warning(
        row["game"] or "", row["build"] or "", int(row["player_count"] or 0)
    )


def _snap_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "file_name": row["file_name"],
        "source_path": row["source_path"],
        "game": row["game"],
        "build": row["build"],
        "build_number": row["build_number"],
        "known_build": bool(row["known_build"]),
        "verified": bool(row["verified"]),
        "game_date": row["game_date"],
        "player_count": row["player_count"],
        "warning": display_warning(row),
        "is_demo": bool(row["is_demo"]),
        "active": bool(row["active"]),
    }


def get_player(conn: sqlite3.Connection, snap_id: str, unique_id: int) -> dict | None:
    row = conn.execute(
        "SELECT data_json FROM players WHERE snapshot_id=? AND unique_id=?",
        (snap_id, unique_id),
    ).fetchone()
    if not row:
        return None
    return json.loads(row["data_json"])


def query_players(
    conn: sqlite3.Connection,
    snap_id: str,
    *,
    position: str | None = None,
    q: str = "",
    age_min: int | None = None,
    age_max: int | None = None,
    wage_max: int | None = None,
    value_max: int | None = None,
    contract_before: str | None = None,
    club: str = "",
    club_nation_id: int | None = None,
    sort_key: str = "score",
    sort_dir: str = "desc",
    offset: int = 0,
    limit: int = 50,
    outfield_only_for_all: bool = True,
    include_total: bool = True,
) -> tuple[list[dict], int]:
    """筛选 + 排序 + 分页。

    position:
      - None / '' / 'ALL'：全部位置；默认排除门将（outfield_only_for_all），避免与场上球员混排。
      - 'GK'|'CB'|...：只列能踢该分组的球员，按该位置分数排序（走物化列 + SQL LIMIT）。
    """
    where = ["snapshot_id=?"]
    params: list[Any] = [snap_id]

    pos = (position or "ALL").upper()
    score_col = "best_score"
    display_pos_fixed: str | None = None

    if pos == "ALL":
        if outfield_only_for_all:
            where.append("(best_pos IS NULL OR best_pos != 'GK')")
        score_col = "best_score"
    elif pos in POS_UPPER:
        can_col = f"can_{pos.lower()}"
        score_col = f"score_{pos.lower()}"
        where.append(f"{can_col}=1")
        display_pos_fixed = pos
    else:
        where.append("1=0")

    if q:
        where.append("(name LIKE ? OR club_name LIKE ?)")
        like = f"%{q}%"
        params.extend([like, like])
    if age_min is not None:
        where.append("age IS NOT NULL AND age>=?")
        params.append(age_min)
    if age_max is not None:
        where.append("age IS NOT NULL AND age<=?")
        params.append(age_max)
    if wage_max is not None:
        where.append("(wage IS NULL OR wage<=?)")
        params.append(wage_max)
    if value_max is not None:
        where.append("(value IS NULL OR value<=?)")
        params.append(value_max)
    if contract_before:
        where.append("contract_end IS NOT NULL AND contract_end<?")
        params.append(contract_before)
    if club:
        where.append("club_name LIKE ?")
        params.append(f"%{club}%")
    if club_nation_id is not None:
        where.append("club_nation_id=?")
        params.append(club_nation_id)

    where_sql = " AND ".join(where)

    sort_cols = {
        "score": score_col,
        "age": "age",
        "wage": "wage",
        "value": "value",
        "name": "name",
        "club": "club_name",
        "ca": "ca",
    }
    col = sort_cols.get(sort_key, score_col)
    direction = "ASC" if sort_dir == "asc" else "DESC"
    # SQLite：DESC 默认 NULL 在后；ASC 用 NULLS LAST，才能走 score/can 部分索引，避免 TEMP B-TREE
    if direction == "DESC":
        order_sql = f"ORDER BY {col} DESC"
    else:
        order_sql = f"ORDER BY {col} ASC NULLS LAST"

    if include_total:
        total = conn.execute(
            f"SELECT COUNT(*) AS c FROM players WHERE {where_sql}", params
        ).fetchone()["c"]
    else:
        total = -1

    rows = conn.execute(
        f"""
        SELECT data_json, {score_col} AS _disp_score
        FROM players
        WHERE {where_sql}
        {order_sql}
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()
    page = []
    for r in rows:
        p = json.loads(r["data_json"])
        if display_pos_fixed:
            p["display_score"] = float(r["_disp_score"] or 0)
            p["display_pos"] = display_pos_fixed
        else:
            p["display_score"] = p.get("best_score")
            p["display_pos"] = p.get("best_pos")
        page.append(p)
    return page, int(total)


def list_clubs(conn: sqlite3.Connection, snap_id: str, limit: int = 500) -> list[str]:
    rows = conn.execute(
        """
        SELECT club_name, COUNT(*) AS c FROM players
        WHERE snapshot_id=? AND club_name IS NOT NULL AND club_name != ''
        GROUP BY club_name ORDER BY c DESC LIMIT ?
        """,
        (snap_id, limit),
    ).fetchall()
    return [r["club_name"] for r in rows]


def list_club_nation_ids(conn: sqlite3.Connection, snap_id: str) -> list[int]:
    """存档不存国家名，只暴露 club_nation_id 供筛选。"""
    rows = conn.execute(
        """
        SELECT DISTINCT club_nation_id FROM players
        WHERE snapshot_id=? AND club_nation_id IS NOT NULL
        ORDER BY club_nation_id
        """,
        (snap_id,),
    ).fetchall()
    return [int(r["club_nation_id"]) for r in rows]
