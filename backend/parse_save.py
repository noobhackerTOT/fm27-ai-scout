"""用 fmsave 解析 .fm 存档，规范化为内部球员记录。"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterator

from backend.positions import borrowed_notes_for_groups, playable_groups
from backend.scoring import all_scores, best_position, extract_attrs, score

# 用户确认的已验证 build；其余 build fmsave 会发 UnknownBuildWarning
VERIFIED_BUILD = "27.0.0+2486695"


@dataclass
class ParseError(Exception):
    """中文可读的解析失败。"""

    message: str

    def __str__(self) -> str:
        return self.message


@dataclass
class SaveMeta:
    file_name: str
    game: str
    build: str
    build_number: int
    known_build: bool
    verified: bool  # build 是否等于 VERIFIED_BUILD
    game_date: str | None
    player_count: int
    warning: str | None = None


def _fmt_date(d: date | None) -> str | None:
    if d is None:
        return None
    return d.isoformat()


def _contract_fields(player: Any) -> tuple[int | None, str | None]:
    """返回 (周薪, 合同到期日 ISO)。"""
    c = getattr(player, "contract", None)
    if c is None:
        return None, None
    wage = getattr(c, "wage", None)
    end = _fmt_date(getattr(c, "end", None))
    return wage, end


def normalize_player(player: Any) -> dict[str, Any]:
    """把 fmsave Player（或测试替身）转成可入库 / 可 JSON 的字典。"""
    attrs_obj = getattr(player, "attributes", None)
    attrs = extract_attrs(attrs_obj)

    natural = list(getattr(player, "natural_positions", ()) or ())
    accomplished = list(getattr(player, "accomplished_positions", ()) or ())
    groups, details = playable_groups(natural, accomplished)
    notes = borrowed_notes_for_groups(groups, details)

    scores = all_scores(attrs)
    # 对能踢分组也保证有分；不能踢的位置仍计算但标记
    best_pos, best_sc = best_position(attrs, groups)

    ability = getattr(player, "ability", None)
    ca = getattr(ability, "current", None) if ability is not None else None
    pa = getattr(ability, "potential", None) if ability is not None else None

    wage, contract_end = _contract_fields(player)
    uid = getattr(player, "unique_id", None)
    if uid is None:
        uid = getattr(player, "uid", None)

    name = (
        getattr(player, "name", None)
        or getattr(player, "full_name", None)
        or getattr(player, "common_name", None)
        or "（无名球员）"
    )

    # 存档不存国家名；club_nation_id 是俱乐部所在联赛国家的 save-local id
    club_nation_id = getattr(player, "club_nation_id", None)

    group_scores = {g: scores[g] for g in groups if g in scores}

    return {
        "unique_id": uid,
        "name": name,
        "age": getattr(player, "age", None),
        "birth_date": _fmt_date(getattr(player, "birth_date", None)),
        "club_name": getattr(player, "club_name", None) or "自由球员",
        "club_uid": getattr(player, "club_uid", None),
        "club_nation_id": club_nation_id,
        "nation_id": getattr(player, "nation_id", None),
        "natural_positions": natural,
        "accomplished_positions": accomplished,
        "playable_groups": groups,
        "position_details": details,
        "borrowed_notes": notes,
        "attrs": attrs,
        "scores": scores,
        "group_scores": group_scores,
        "best_pos": best_pos,
        "best_score": best_sc,
        "ca": ca,
        "pa": pa,
        "wage": wage,
        "value": getattr(player, "transfer_value", None),
        "contract_end": contract_end,
        "height_cm": getattr(player, "height_cm", None),
        "demo": False,
    }


def iter_normalized_players(save: Any) -> Iterator[dict[str, Any]]:
    for p in save.players():
        yield normalize_player(p)


def unverified_warning(game: str, build: str, player_count: int) -> str:
    """未完整验证版本的简短中文提示（不拼接读取库的英文提示）。"""
    game_label = (game or "").strip() or "Football Manager"
    build_label = (build or "").strip() or "未知"
    return (
        f"该存档由 {game_label} 版本 {build_label} 保存。"
        f"读取库完整验证过的是 {VERIFIED_BUILD}，这个版本未完整验证，"
        f"但已成功读出 {player_count:,} 名球员。"
    )


def open_and_parse(path: str | Path) -> tuple[SaveMeta, list[dict[str, Any]]]:
    """打开存档并返回 (元信息, 规范化球员列表)。

    错误转换为中文 ParseError。
    """
    path = Path(path)
    if not path.exists():
        raise ParseError(f"找不到文件：{path}")
    if path.suffix.lower() != ".fm":
        raise ParseError("请选择 Football Manager 存档文件（扩展名为 .fm）。")

    try:
        import fmsave
        from fmsave import (
            CorruptSaveError,
            NotAFmSaveError,
            UnknownBuildWarning,
            UnsupportedGameError,
        )
    except ImportError as e:
        raise ParseError("程序内置的存档读取组件（fmsave）缺失或损坏，请重新完整解压本程序。") from e

    warn_msgs: list[str] = []

    def _warn_catcher(message, category, filename, lineno, file=None, line=None):
        if issubclass(category, UnknownBuildWarning):
            warn_msgs.append(str(message))
        else:
            warnings.showwarning(message, category, filename, lineno, file, line)

    old = warnings.showwarning
    warnings.showwarning = _warn_catcher  # type: ignore[assignment]
    try:
        try:
            save = fmsave.open(str(path))
        except NotAFmSaveError as e:
            raise ParseError("这不是有效的 Football Manager 存档文件（.fm）。") from e
        except UnsupportedGameError as e:
            raise ParseError(
                "不支持的游戏版本。目前仅支持 Football Manager 26 / 27 的部分 build。"
            ) from e
        except CorruptSaveError as e:
            raise ParseError("存档已损坏或无法读取，请换一份完整存档再试。") from e
        except Exception as e:
            raise ParseError(f"解析存档失败：{e}") from e

        try:
            info = save.info() if callable(save.info) else save.info
        except Exception as e:
            raise ParseError(f"无法读取存档信息：{e}") from e

        build = getattr(info, "build", "") or ""
        known = bool(getattr(info, "known_build", False))
        verified = build == VERIFIED_BUILD
        game = getattr(info, "game", "") or ""

        players: list[dict[str, Any]] = []
        try:
            for rec in iter_normalized_players(save):
                players.append(rec)
        except Exception as e:
            raise ParseError(f"读取球员数据失败：{e}") from e
        finally:
            try:
                save.close()
            except Exception:
                pass

        warning = None
        if not verified:
            warning = unverified_warning(game, build, len(players))

        meta = SaveMeta(
            file_name=path.name,
            game=game,
            build=build,
            build_number=int(getattr(info, "build_number", 0) or 0),
            known_build=known,
            verified=verified,
            game_date=_fmt_date(getattr(info, "game_date", None)),
            player_count=len(players),
            warning=warning,
        )
        return meta, players
    finally:
        warnings.showwarning = old
