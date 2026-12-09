"""胜利贡献分引擎（单一来源）。

系数取自 FM Match Lab Study 13b，固定写死，不由模型学习。
单位：该位置一名球员某项属性每 +1 级，每赛季 38 场的期望积分（门将为实际积分）。
来源：https://github.com/caiograco289/Fm-Match-Lab/blob/main/docs/studies/13b-value-by-position-random.md
"""

from __future__ import annotations

from typing import Any

# 内部属性键 → 中文名（与前端 ATTR_NAMES 一致）
ATTR_NAMES: dict[str, str] = {
    "acceleration": "加速",
    "pace": "速度",
    "jumping": "弹跳",
    "stamina": "体力",
    "anticipation": "预判",
    "balance": "平衡",
    "dribbling": "盘带",
    "concentration": "专注",
    "vision": "视野",
    "strength": "强壮",
    "finishing": "射门",
    "agility": "敏捷",
    "reflexes": "反应",
    "aerial": "制空",
    "determination": "决心",
}

# Study 13b 确认系数（只保留已确认项）
# 强壮 / 射门：由净胜球影响 × 0.6 换算为期望积分
COEF: dict[str, dict[str, float]] = {
    "ST": {
        "acceleration": 0.20,
        "pace": 0.21,
        "jumping": 0.19,
        "stamina": 0.07,
        "anticipation": 0.10,
        "balance": 0.09,
        "dribbling": 0.05,
        "concentration": 0.06,
        "strength": 0.10,
        "finishing": 0.13,
    },
    "AM": {
        "acceleration": 0.15,
        "pace": 0.17,
        "jumping": 0.10,
        "stamina": 0.10,
        "anticipation": 0.07,
        "dribbling": 0.07,
        "strength": 0.08,
    },
    "DM": {
        "acceleration": 0.15,
        "pace": 0.12,
        "stamina": 0.09,
        "anticipation": 0.07,
        "vision": 0.05,
        "strength": 0.09,
    },
    "FB": {
        "acceleration": 0.17,
        "pace": 0.17,
        "jumping": 0.08,
        "stamina": 0.10,
        "anticipation": 0.07,
        "balance": 0.06,
        "dribbling": 0.08,
        "concentration": 0.07,
    },
    "CB": {
        "acceleration": 0.20,
        "pace": 0.13,
        "jumping": 0.32,
        "stamina": 0.08,
        "anticipation": 0.10,
        "balance": 0.10,
        "concentration": 0.05,
        "strength": 0.10,
    },
    # 门将：实际积分口径（与场上球员的期望积分略有差别）
    "GK": {
        "agility": 0.58,
        "reflexes": 0.50,
        "acceleration": 0.16,
        "aerial": 0.16,
        "determination": 0.12,
    },
}

POS_ORDER = ("GK", "CB", "FB", "DM", "AM", "ST")

# fmsave Attributes 字段名 → 内部键
FMSAVE_ATTR_MAP: dict[str, str] = {
    "acceleration": "acceleration",
    "pace": "pace",
    "jumping_reach": "jumping",
    "stamina": "stamina",
    "anticipation": "anticipation",
    "balance": "balance",
    "dribbling": "dribbling",
    "concentration": "concentration",
    "vision": "vision",
    "strength": "strength",
    "finishing": "finishing",
    "agility": "agility",
    "reflexes": "reflexes",
    "aerial_reach": "aerial",
    "determination": "determination",
}


def extract_attrs(attributes: Any) -> dict[str, int | None]:
    """从 fmsave Attributes（或 duck-typed 对象 / dict）取出内部属性字典。"""
    out: dict[str, int | None] = {k: None for k in ATTR_NAMES}
    if attributes is None:
        return out
    if isinstance(attributes, dict):
        for src, dst in FMSAVE_ATTR_MAP.items():
            if src in attributes:
                out[dst] = attributes[src]
            elif dst in attributes:
                out[dst] = attributes[dst]
        return out
    for src, dst in FMSAVE_ATTR_MAP.items():
        if hasattr(attributes, src):
            out[dst] = getattr(attributes, src)
    return out


def breakdown(attrs: dict[str, int | None], pos: str) -> list[dict[str, Any]]:
    """逐项属性 × 系数拆解。缺失属性按 0 计贡献，但 value 保留 None。"""
    coef = COEF[pos]
    rows: list[dict[str, Any]] = []
    for key, c in coef.items():
        v = attrs.get(key)
        contrib = 0.0 if v is None else float(v) * c
        rows.append(
            {
                "attr": key,
                "name": ATTR_NAMES[key],
                "value": v,
                "coef": c,
                "contrib": round(contrib, 6),
            }
        )
    return rows


def score(attrs: dict[str, int | None], pos: str) -> float:
    """某位置贡献分。"""
    return round(sum(r["contrib"] for r in breakdown(attrs, pos)), 6)


def all_scores(attrs: dict[str, int | None]) -> dict[str, float]:
    return {p: score(attrs, p) for p in POS_ORDER}


def best_position(
    attrs: dict[str, int | None], playable_groups: list[str]
) -> tuple[str | None, float]:
    """在能踢分组中取贡献分最高者。无能踢则返回 (None, 0)。"""
    best: str | None = None
    best_v = float("-inf")
    for g in playable_groups:
        if g not in COEF:
            continue
        s = score(attrs, g)
        if s > best_v:
            best_v = s
            best = g
    if best is None:
        return None, 0.0
    return best, best_v
