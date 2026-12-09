"""虚构示例球员（与 UI 原型一致），用于无存档时的演示模式。"""

from __future__ import annotations

from typing import Any

from backend.parse_save import VERIFIED_BUILD
from backend.scoring import all_scores, best_position

# 与原型 RAW 一致；属性键用内部名
_RAW: list[dict[str, Any]] = [
    # 门将 attrs: acceleration,pace,jumping,stamina,anticipation,balance,dribbling,concentration,vision,strength,finishing + gk
    {
        "name": "示例·奥利弗·格兰特",
        "age": 29,
        "club_name": "示例·北岸竞技",
        "pos": ["GK"],
        "wage": 165000,
        "value": 38000000,
        "contract_end": "2029-06-30",
        "ca": 145,
        "pa": 150,
        "attrs": {
            "acceleration": 12, "pace": 11, "jumping": 13, "stamina": 10, "anticipation": 13,
            "balance": 10, "dribbling": 5, "concentration": 15, "vision": 10, "strength": 14,
            "finishing": 3, "agility": 17, "reflexes": 18, "aerial": 15, "determination": 16,
        },
    },
    {
        "name": "示例·卢卡斯·梅耶",
        "age": 24,
        "club_name": "示例·莱茵之星",
        "pos": ["GK"],
        "wage": 72000,
        "value": 26000000,
        "contract_end": "2028-06-30",
        "ca": 135,
        "pa": 150,
        "attrs": {
            "acceleration": 13, "pace": 12, "jumping": 12, "stamina": 11, "anticipation": 12,
            "balance": 11, "dribbling": 6, "concentration": 14, "vision": 11, "strength": 13,
            "finishing": 3, "agility": 16, "reflexes": 16, "aerial": 14, "determination": 15,
        },
    },
    {
        "name": "示例·马特奥·里瓦斯",
        "age": 21,
        "club_name": "示例·海岸联",
        "pos": ["GK"],
        "wage": 18000,
        "value": 12000000,
        "contract_end": "2027-06-30",
        "ca": 120,
        "pa": 145,
        "attrs": {
            "acceleration": 14, "pace": 12, "jumping": 11, "stamina": 10, "anticipation": 11,
            "balance": 12, "dribbling": 7, "concentration": 12, "vision": 12, "strength": 11,
            "finishing": 2, "agility": 15, "reflexes": 15, "aerial": 13, "determination": 14,
        },
    },
    {
        "name": "示例·彼得·诺瓦克",
        "age": 33,
        "club_name": "示例·布拉格勇士",
        "pos": ["GK"],
        "wage": 30000,
        "value": 2500000,
        "contract_end": "2027-06-30",
        "ca": 125,
        "pa": 130,
        "attrs": {
            "acceleration": 9, "pace": 8, "jumping": 14, "stamina": 9, "anticipation": 14,
            "balance": 9, "dribbling": 4, "concentration": 16, "vision": 9, "strength": 15,
            "finishing": 2, "agility": 14, "reflexes": 15, "aerial": 16, "determination": 17,
        },
    },
    # 中后卫
    {
        "name": "示例·维克托·阿德巴约",
        "age": 26,
        "club_name": "示例·北岸竞技",
        "pos": ["CB"],
        "wage": 140000,
        "value": 55000000,
        "contract_end": "2029-06-30",
        "ca": 155,
        "pa": 160,
        # 中后卫验证用例：弹跳19、加速16、速度15、平衡15、强壮18、预判16、体力14、专注16 → 18.05
        "attrs": {
            "acceleration": 16, "pace": 15, "jumping": 19, "stamina": 14, "anticipation": 16,
            "balance": 15, "dribbling": 9, "concentration": 16, "vision": 11, "strength": 18,
            "finishing": 6, "agility": None, "reflexes": None, "aerial": None, "determination": 14,
        },
    },
    {
        "name": "示例·恩佐·贝尔纳迪",
        "age": 23,
        "club_name": "示例·米兰星辰",
        "pos": ["CB"],
        "wage": 60000,
        "value": 42000000,
        "contract_end": "2028-06-30",
        "ca": 145,
        "pa": 160,
        "attrs": {
            "acceleration": 15, "pace": 14, "jumping": 17, "stamina": 14, "anticipation": 15,
            "balance": 14, "dribbling": 10, "concentration": 14, "vision": 13, "strength": 15,
            "finishing": 5, "determination": 13,
        },
    },
    {
        "name": "示例·扬·科瓦奇",
        "age": 31,
        "club_name": "示例·多瑙河联",
        "pos": ["CB", "DM"],
        "wage": 25000,
        "value": 4000000,
        "contract_end": "2027-06-30",
        "ca": 130,
        "pa": 135,
        "attrs": {
            "acceleration": 11, "pace": 10, "jumping": 18, "stamina": 12, "anticipation": 16,
            "balance": 12, "dribbling": 8, "concentration": 17, "vision": 12, "strength": 17,
            "finishing": 5, "determination": 15,
        },
    },
    {
        "name": "示例·蒂博·勒克莱尔",
        "age": 19,
        "club_name": "示例·里昂蓝",
        "pos": ["CB"],
        "wage": 9000,
        "value": 15000000,
        "contract_end": "2030-06-30",
        "ca": 115,
        "pa": 150,
        "attrs": {
            "acceleration": 14, "pace": 13, "jumping": 15, "stamina": 13, "anticipation": 12,
            "balance": 13, "dribbling": 9, "concentration": 12, "vision": 10, "strength": 13,
            "finishing": 4, "determination": 12,
        },
    },
    {
        "name": "示例·哈维尔·莫拉莱斯",
        "age": 27,
        "club_name": "示例·海岸联",
        "pos": ["CB", "FB"],
        "wage": 95000,
        "value": 30000000,
        "contract_end": "2028-06-30",
        "ca": 140,
        "pa": 145,
        "attrs": {
            "acceleration": 14, "pace": 13, "jumping": 16, "stamina": 15, "anticipation": 15,
            "balance": 14, "dribbling": 11, "concentration": 15, "vision": 13, "strength": 16,
            "finishing": 6, "determination": 14,
        },
    },
    # 边后卫
    {
        "name": "示例·丹尼尔·奥孔科沃",
        "age": 22,
        "club_name": "示例·红杉联",
        "pos": ["FB", "AM"],
        "wage": 55000,
        "value": 35000000,
        "contract_end": "2029-06-30",
        "ca": 140,
        "pa": 155,
        "attrs": {
            "acceleration": 17, "pace": 18, "jumping": 12, "stamina": 17, "anticipation": 13,
            "balance": 14, "dribbling": 15, "concentration": 13, "vision": 12, "strength": 12,
            "finishing": 9, "determination": 13,
        },
    },
    {
        "name": "示例·拉斐尔·桑托斯",
        "age": 25,
        "club_name": "示例·里斯本航海",
        "pos": ["FB"],
        "wage": 48000,
        "value": 22000000,
        "contract_end": "2028-06-30",
        "ca": 135,
        "pa": 145,
        "attrs": {
            "acceleration": 16, "pace": 16, "jumping": 11, "stamina": 16, "anticipation": 13,
            "balance": 15, "dribbling": 16, "concentration": 12, "vision": 13, "strength": 11,
            "finishing": 8, "determination": 12,
        },
    },
    {
        "name": "示例·托马斯·贝克",
        "age": 28,
        "club_name": "示例·莱茵之星",
        "pos": ["FB", "CB"],
        "wage": 85000,
        "value": 18000000,
        "contract_end": "2027-06-30",
        "ca": 138,
        "pa": 140,
        "attrs": {
            "acceleration": 14, "pace": 14, "jumping": 14, "stamina": 15, "anticipation": 14,
            "balance": 13, "dribbling": 12, "concentration": 14, "vision": 12, "strength": 14,
            "finishing": 7, "determination": 14,
        },
    },
    {
        "name": "示例·阿尤·门萨",
        "age": 18,
        "club_name": "示例·北岸竞技",
        "pos": ["FB"],
        "wage": 4000,
        "value": 6000000,
        "contract_end": "2029-06-30",
        "ca": 100,
        "pa": 145,
        "attrs": {
            "acceleration": 15, "pace": 16, "jumping": 9, "stamina": 14, "anticipation": 10,
            "balance": 13, "dribbling": 13, "concentration": 10, "vision": 10, "strength": 9,
            "finishing": 6, "determination": 11,
        },
    },
    # 防守型中场
    {
        "name": "示例·马科·佩特洛维奇",
        "age": 26,
        "club_name": "示例·多瑙河联",
        "pos": ["DM", "CB"],
        "wage": 38000,
        "value": 20000000,
        "contract_end": "2028-06-30",
        "ca": 140,
        "pa": 150,
        "attrs": {
            "acceleration": 14, "pace": 13, "jumping": 14, "stamina": 17, "anticipation": 16,
            "balance": 13, "dribbling": 12, "concentration": 15, "vision": 15, "strength": 16,
            "finishing": 8, "determination": 15,
        },
    },
    {
        "name": "示例·朱利安·霍夫曼",
        "age": 24,
        "club_name": "示例·黑森林",
        "pos": ["DM"],
        "wage": 65000,
        "value": 28000000,
        "contract_end": "2029-06-30",
        "ca": 142,
        "pa": 155,
        "attrs": {
            "acceleration": 13, "pace": 12, "jumping": 12, "stamina": 16, "anticipation": 15,
            "balance": 12, "dribbling": 13, "concentration": 14, "vision": 16, "strength": 14,
            "finishing": 9, "determination": 14,
        },
    },
    {
        "name": "示例·卡里姆·本萨利",
        "age": 21,
        "club_name": "示例·里昂蓝",
        "pos": ["DM", "AM"],
        "wage": 22000,
        "value": 18000000,
        "contract_end": "2028-06-30",
        "ca": 125,
        "pa": 150,
        "attrs": {
            "acceleration": 15, "pace": 14, "jumping": 10, "stamina": 15, "anticipation": 13,
            "balance": 14, "dribbling": 15, "concentration": 12, "vision": 14, "strength": 12,
            "finishing": 9, "determination": 13,
        },
    },
    {
        "name": "示例·安德烈·席尔瓦",
        "age": 30,
        "club_name": "示例·里斯本航海",
        "pos": ["DM"],
        "wage": 70000,
        "value": 9000000,
        "contract_end": "2027-06-30",
        "ca": 138,
        "pa": 140,
        "attrs": {
            "acceleration": 11, "pace": 10, "jumping": 13, "stamina": 14, "anticipation": 16,
            "balance": 11, "dribbling": 12, "concentration": 16, "vision": 17, "strength": 15,
            "finishing": 10, "determination": 15,
        },
    },
    # AM
    {
        "name": "示例·莱昂·杜阿尔特",
        "age": 23,
        "club_name": "示例·海岸联",
        "pos": ["AM", "ST"],
        "wage": 110000,
        "value": 70000000,
        "contract_end": "2030-06-30",
        "ca": 155,
        "pa": 170,
        "attrs": {
            "acceleration": 17, "pace": 18, "jumping": 11, "stamina": 15, "anticipation": 15,
            "balance": 16, "dribbling": 18, "concentration": 13, "vision": 17, "strength": 11,
            "finishing": 15, "determination": 14,
        },
    },
    {
        "name": "示例·诺亚·威廉姆斯",
        "age": 20,
        "club_name": "示例·红杉联",
        "pos": ["AM"],
        "wage": 35000,
        "value": 45000000,
        "contract_end": "2029-06-30",
        "ca": 135,
        "pa": 165,
        "attrs": {
            "acceleration": 16, "pace": 17, "jumping": 10, "stamina": 14, "anticipation": 13,
            "balance": 15, "dribbling": 16, "concentration": 12, "vision": 14, "strength": 10,
            "finishing": 12, "determination": 12,
        },
    },
    {
        "name": "示例·费德里科·罗马诺",
        "age": 27,
        "club_name": "示例·米兰星辰",
        "pos": ["AM", "DM"],
        "wage": 120000,
        "value": 32000000,
        "contract_end": "2028-06-30",
        "ca": 150,
        "pa": 155,
        "attrs": {
            "acceleration": 13, "pace": 13, "jumping": 12, "stamina": 15, "anticipation": 15,
            "balance": 13, "dribbling": 15, "concentration": 14, "vision": 18, "strength": 13,
            "finishing": 13, "determination": 14,
        },
    },
    {
        "name": "示例·伊萨克·林德",
        "age": 25,
        "club_name": "示例·北方之光",
        "pos": ["AM"],
        "wage": 15000,
        "value": 7000000,
        "contract_end": "2027-06-30",
        "ca": 125,
        "pa": 135,
        "attrs": {
            "acceleration": 15, "pace": 15, "jumping": 13, "stamina": 16, "anticipation": 13,
            "balance": 13, "dribbling": 14, "concentration": 13, "vision": 13, "strength": 13,
            "finishing": 11, "determination": 13,
        },
    },
    {
        "name": "示例·萨米尔·哈达德",
        "age": 19,
        "club_name": "示例·里昂蓝",
        "pos": ["AM", "ST"],
        "wage": 7000,
        "value": 10000000,
        "contract_end": "2029-06-30",
        "ca": 110,
        "pa": 150,
        "attrs": {
            "acceleration": 16, "pace": 16, "jumping": 9, "stamina": 13, "anticipation": 12,
            "balance": 14, "dribbling": 15, "concentration": 11, "vision": 13, "strength": 9,
            "finishing": 12, "determination": 12,
        },
    },
    # ST
    {
        "name": "示例·埃米利奥·卡斯特罗",
        "age": 24,
        "club_name": "示例·北岸竞技",
        "pos": ["ST"],
        "wage": 180000,
        "value": 85000000,
        "contract_end": "2030-06-30",
        "ca": 160,
        "pa": 170,
        "attrs": {
            "acceleration": 17, "pace": 17, "jumping": 16, "stamina": 15, "anticipation": 17,
            "balance": 15, "dribbling": 15, "concentration": 15, "vision": 12, "strength": 17,
            "finishing": 18, "determination": 15,
        },
    },
    {
        "name": "示例·凯文·范戴克",
        "age": 28,
        "club_name": "示例·郁金香城",
        "pos": ["ST"],
        "wage": 90000,
        "value": 25000000,
        "contract_end": "2027-06-30",
        "ca": 145,
        "pa": 148,
        "attrs": {
            "acceleration": 14, "pace": 14, "jumping": 18, "stamina": 14, "anticipation": 16,
            "balance": 13, "dribbling": 12, "concentration": 15, "vision": 11, "strength": 18,
            "finishing": 17, "determination": 14,
        },
    },
    {
        "name": "示例·穆罕默德·图雷",
        "age": 21,
        "club_name": "示例·里昂蓝",
        "pos": ["ST", "AM"],
        "wage": 28000,
        "value": 30000000,
        "contract_end": "2029-06-30",
        "ca": 130,
        "pa": 155,
        "attrs": {
            "acceleration": 18, "pace": 18, "jumping": 14, "stamina": 14, "anticipation": 13,
            "balance": 14, "dribbling": 14, "concentration": 12, "vision": 11, "strength": 15,
            "finishing": 14, "determination": 13,
        },
    },
    {
        "name": "示例·卢卡斯·费尔南德斯",
        "age": 32,
        "club_name": "示例·海岸联",
        "pos": ["ST"],
        "wage": 150000,
        "value": 6000000,
        "contract_end": "2027-06-30",
        "ca": 145,
        "pa": 145,
        "attrs": {
            "acceleration": 12, "pace": 11, "jumping": 15, "stamina": 12, "anticipation": 17,
            "balance": 12, "dribbling": 13, "concentration": 16, "vision": 14, "strength": 14,
            "finishing": 18, "determination": 16,
        },
    },
    {
        "name": "示例·奥斯卡·尼尔森",
        "age": 17,
        "club_name": "示例·北方之光",
        "pos": ["ST"],
        "wage": 2000,
        "value": 3000000,
        "contract_end": "2028-06-30",
        "ca": 95,
        "pa": 150,
        "attrs": {
            "acceleration": 14, "pace": 14, "jumping": 12, "stamina": 12, "anticipation": 11,
            "balance": 12, "dribbling": 12, "concentration": 10, "vision": 10, "strength": 11,
            "finishing": 13, "determination": 11,
        },
    },
    {
        "name": "示例·加布里埃尔·奥利维拉",
        "age": 26,
        "club_name": "示例·红杉联",
        "pos": ["ST", "AM"],
        "wage": 130000,
        "value": 48000000,
        "contract_end": "2028-06-30",
        "ca": 150,
        "pa": 155,
        "attrs": {
            "acceleration": 16, "pace": 16, "jumping": 13, "stamina": 16, "anticipation": 15,
            "balance": 15, "dribbling": 17, "concentration": 14, "vision": 14, "strength": 13,
            "finishing": 16, "determination": 14,
        },
    },
]


def build_demo_players() -> list[dict[str, Any]]:
    players: list[dict[str, Any]] = []
    for i, raw in enumerate(_RAW):
        attrs = dict(raw["attrs"])
        # 补全缺失键
        for k in (
            "acceleration", "pace", "jumping", "stamina", "anticipation", "balance",
            "dribbling", "concentration", "vision", "strength", "finishing",
            "agility", "reflexes", "aerial", "determination",
        ):
            attrs.setdefault(k, None)
        groups = list(raw["pos"])
        scores = all_scores(attrs)
        best_pos, best_sc = best_position(attrs, groups)
        players.append(
            {
                "unique_id": i + 1,
                "name": raw["name"],
                "age": raw["age"],
                "birth_date": None,
                "club_name": raw["club_name"],
                "club_uid": None,
                "club_nation_id": None,
                "nation_id": None,
                "natural_positions": [
                    {"GK": "GK", "CB": "DC", "FB": "DL", "DM": "DM", "AM": "AML", "ST": "STC"}[g]
                    for g in groups
                ],
                "accomplished_positions": [],
                "playable_groups": groups,
                "position_details": [
                    {"code": g, "group": g, "covered": True, "note": None, "tier": "natural"}
                    for g in groups
                ],
                "borrowed_notes": [],
                "attrs": attrs,
                "scores": scores,
                "group_scores": {g: scores[g] for g in groups},
                "best_pos": best_pos,
                "best_score": best_sc,
                "ca": raw.get("ca"),
                "pa": raw.get("pa"),
                "wage": raw["wage"],
                "value": raw["value"],
                "contract_end": raw["contract_end"],
                "height_cm": None,
                "demo": True,
            }
        )
    return players


def demo_meta(*, verified: bool = True) -> dict[str, Any]:
    build = VERIFIED_BUILD if verified else "27.1.0+2501234"
    return {
        "file_name": "示例存档_演示.fm" if verified else "示例存档_未验证.fm",
        "game": "FM27",
        "build": build,
        "build_number": int(build.split("+")[-1]) if "+" in build else 0,
        "known_build": verified,
        "verified": verified,
        "game_date": "2027-08-15",
        "player_count": len(_RAW),
        "warning": None
        if verified
        else (
            f"该存档版本（{build}）不在已验证列表中"
            f"（目前仅验证 FM27 {VERIFIED_BUILD}）。这是演示数据。"
        ),
    }
