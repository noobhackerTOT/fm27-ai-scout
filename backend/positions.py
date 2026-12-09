"""位置码 → Study 13b 分组映射。

Study 13b 单独测试的位置组（见原文第 38–39 行）：
  门将；FB=DL,DR；CB=DCL,DCR；DM=DML,DMR；AM=AML,AMR；ST=STL,STR。
Catenaccio 中 wing-backs 归入 full-back 组，故 WBL/WBR → FB。
Catenaccio 把中央攻击中场放进 AM 组，故 AMC → AM（仍标注：Gegenpress 设计测的是边路）。

未单独测试、借用最近组的位置（必须在界面标注）：
  SW → CB（清道夫，防守中轴）
  MC → DM（中场中路，偏防守属性口径）
  ML, MR → AM（边路中场，借用边路进攻组）
"""

from __future__ import annotations

# fmsave natural_positions / accomplished_positions 使用的大写位置码
# → (Study 分组, 是否为研究直接覆盖, 借用说明或 None)
POSITION_MAP: dict[str, tuple[str, bool, str | None]] = {
    "GK": ("GK", True, None),
    "DL": ("FB", True, None),
    "DR": ("FB", True, None),
    "WBL": ("FB", True, None),  # Catenaccio wing-backs ∈ full-back
    "WBR": ("FB", True, None),
    "DC": ("CB", True, None),
    "SW": ("CB", False, "清道夫未被研究单独测试，系数借用中后卫（CB）组"),
    "DM": ("DM", True, None),
    "MC": ("DM", False, "中场中路（MC）未被研究单独测试，系数借用防守型中场（DM）组"),
    "AML": ("AM", True, None),
    "AMR": ("AM", True, None),
    "AMC": ("AM", False, "攻击型中场中路（AMC）未被 Gegenpress 边路设计单独测试；Catenaccio 曾把中央 AM 归入 AM 组，此处借用 AM"),
    "ML": ("AM", False, "左边中场（ML）未被研究单独测试，系数借用攻击型中场/边锋（AM）组"),
    "MR": ("AM", False, "右边中场（MR）未被研究单独测试，系数借用攻击型中场/边锋（AM）组"),
    "STC": ("ST", True, None),
    "ST": ("ST", True, None),  # 兼容 scouting 别名
}

GROUP_NAMES: dict[str, str] = {
    "GK": "门将",
    "CB": "中后卫",
    "FB": "边后卫/边翼卫",
    "DM": "防守型中场",
    "AM": "攻击型中场/边锋",
    "ST": "前锋",
}

GROUP_ORDER = ("GK", "CB", "FB", "DM", "AM", "ST")


def map_position_code(code: str) -> tuple[str, bool, str | None] | None:
    """单个 fmsave 位置码 → (分组, 是否直接覆盖, 借用说明)。未知码返回 None。"""
    if not code:
        return None
    return POSITION_MAP.get(code.strip().upper())


def playable_groups(
    natural_positions: list[str] | tuple[str, ...] | None,
    accomplished_positions: list[str] | tuple[str, ...] | None,
) -> tuple[list[str], list[dict]]:
    """能踢分组 = natural(≥18) ∪ accomplished(15–17) 映射后的去重分组。

    返回 (groups_in_order, raw_mappings)。
    raw_mappings 每项：{code, group, covered, note, tier}，tier 为 natural/accomplished。
    """
    seen: set[str] = set()
    groups: list[str] = []
    details: list[dict] = []

    def add(codes: list[str] | tuple[str, ...] | None, tier: str) -> None:
        if not codes:
            return
        for code in codes:
            mapped = map_position_code(code)
            if mapped is None:
                details.append(
                    {
                        "code": code,
                        "group": None,
                        "covered": False,
                        "note": f"未知位置码 {code}，已忽略",
                        "tier": tier,
                    }
                )
                continue
            group, covered, note = mapped
            details.append(
                {
                    "code": code.upper(),
                    "group": group,
                    "covered": covered,
                    "note": note,
                    "tier": tier,
                }
            )
            if group not in seen:
                seen.add(group)
                groups.append(group)

    add(natural_positions, "natural")
    add(accomplished_positions, "accomplished")

    # 按标准顺序重排
    order = {g: i for i, g in enumerate(GROUP_ORDER)}
    groups.sort(key=lambda g: order.get(g, 99))
    return groups, details


def borrowed_notes_for_groups(groups: list[str], details: list[dict]) -> list[str]:
    """收集与能踢分组相关的借用说明（去重）。"""
    notes: list[str] = []
    seen: set[str] = set()
    group_set = set(groups)
    for d in details:
        n = d.get("note")
        if n and d.get("group") in group_set and n not in seen:
            seen.add(n)
            notes.append(n)
    return notes
