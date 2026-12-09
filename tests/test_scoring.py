"""贡献分与位置映射单元测试（替身 Player，无真实存档）。"""

from __future__ import annotations

from types import SimpleNamespace

from backend.parse_save import normalize_player
from backend.positions import playable_groups
from backend.scoring import all_scores, breakdown, extract_attrs, score


def test_cb_adebayo_score():
    """中后卫：弹跳19、加速16、速度15、平衡15、强壮18、预判16、体力14、专注16 → 18.05。"""
    attrs = {
        "acceleration": 16,
        "pace": 15,
        "jumping": 19,
        "stamina": 14,
        "anticipation": 16,
        "balance": 15,
        "dribbling": 9,
        "concentration": 16,
        "vision": 11,
        "strength": 18,
        "finishing": 6,
        "agility": None,
        "reflexes": None,
        "aerial": None,
        "determination": 14,
    }
    assert score(attrs, "CB") == 18.05
    # 手算核对
    expected = (
        16 * 0.20
        + 15 * 0.13
        + 19 * 0.32
        + 14 * 0.08
        + 16 * 0.10
        + 15 * 0.10
        + 16 * 0.05
        + 18 * 0.10
    )
    assert abs(expected - 18.05) < 1e-9


def test_gk_grant_score():
    """门将：敏捷17、反应18、加速12、制空15、决心16 → 25.10。"""
    attrs = {
        "acceleration": 12,
        "pace": 11,
        "jumping": 13,
        "stamina": 10,
        "anticipation": 13,
        "balance": 10,
        "dribbling": 5,
        "concentration": 15,
        "vision": 10,
        "strength": 14,
        "finishing": 3,
        "agility": 17,
        "reflexes": 18,
        "aerial": 15,
        "determination": 16,
    }
    assert score(attrs, "GK") == 25.10
    expected = 17 * 0.58 + 18 * 0.50 + 12 * 0.16 + 15 * 0.16 + 16 * 0.12
    assert abs(expected - 25.10) < 1e-9


def test_missing_attr_counts_as_zero():
    attrs = {"acceleration": 10}  # 其余缺失
    # CB 只用到的项里只有 acceleration 有值
    s = score(extract_attrs(attrs), "CB")
    assert s == round(10 * 0.20, 6)


def test_extract_attrs_from_fmsave_like_object():
    obj = SimpleNamespace(
        acceleration=16,
        pace=15,
        jumping_reach=19,
        stamina=14,
        anticipation=16,
        balance=15,
        dribbling=9,
        concentration=16,
        vision=11,
        strength=18,
        finishing=6,
        agility=1,
        reflexes=1,
        aerial_reach=1,
        determination=14,
    )
    attrs = extract_attrs(obj)
    assert attrs["jumping"] == 19
    assert attrs["aerial"] == 1
    assert score(attrs, "CB") == 18.05


def test_playable_groups_natural_and_accomplished():
    groups, details = playable_groups(["DC", "DL"], ["DM"])
    assert groups == ["CB", "FB", "DM"]
    assert any(d["code"] == "DC" and d["covered"] for d in details)


def test_untested_positions_borrow():
    groups, details = playable_groups(["MC", "SW", "ML"], [])
    assert "DM" in groups  # MC → DM
    assert "CB" in groups  # SW → CB
    assert "AM" in groups  # ML → AM
    notes = [d["note"] for d in details if d["note"]]
    assert any("MC" in n for n in notes)
    assert any("清道夫" in n or "SW" in n for n in notes)


def test_normalize_player_with_stub():
    attrs = SimpleNamespace(
        acceleration=16,
        pace=15,
        jumping_reach=19,
        stamina=14,
        anticipation=16,
        balance=15,
        dribbling=9,
        concentration=16,
        vision=11,
        strength=18,
        finishing=6,
        agility=10,
        reflexes=10,
        aerial_reach=10,
        determination=14,
        crossing=1,
        heading=1,
        long_shots=1,
        marking=1,
        off_the_ball=1,
        passing=1,
        penalty_taking=1,
        tackling=1,
        handling=1,
        command_of_area=1,
        communication=1,
        kicking=1,
        throwing=1,
        decisions=1,
        one_on_ones=1,
        positioning=1,
        first_touch=1,
        technique=1,
        flair=1,
        corners=1,
        teamwork=1,
        work_rate=1,
        long_throws=1,
        eccentricity=1,
        rushing_out=1,
        punching=1,
        free_kick_taking=1,
        leadership=1,
        dirtiness=1,
        bravery=1,
        consistency=1,
        aggression=1,
        important_matches=1,
        injury_proneness=1,
        versatility=1,
        natural_fitness=1,
        composure=1,
    )
    # extract_attrs only needs the mapped fields; SimpleNamespace is fine
    player = SimpleNamespace(
        unique_id=42,
        uid=1,
        name="Stub Adebayo",
        full_name="Stub Adebayo",
        age=26,
        birth_date=None,
        club_name="North Shore",
        club_uid=7,
        club_nation_id=None,
        nation_id=1,
        natural_positions=("DC",),
        accomplished_positions=(),
        attributes=attrs,
        ability=SimpleNamespace(current=155, potential=160),
        transfer_value=55_000_000,
        contract=SimpleNamespace(wage=140000, end=None),
        height_cm=190,
    )
    rec = normalize_player(player)
    assert rec["best_pos"] == "CB"
    assert rec["best_score"] == 18.05
    assert rec["playable_groups"] == ["CB"]


def test_none_fields_do_not_crash():
    player = SimpleNamespace(
        unique_id=None,
        uid=99,
        name=None,
        full_name=None,
        common_name=None,
        age=None,
        birth_date=None,
        club_name=None,
        club_uid=None,
        club_nation_id=None,
        nation_id=None,
        natural_positions=(),
        accomplished_positions=(),
        attributes=None,
        ability=None,
        transfer_value=None,
        contract=None,
        height_cm=180,
    )
    rec = normalize_player(player)
    assert rec["name"] == "（无名球员）"
    assert rec["club_name"] == "自由球员"
    assert rec["best_pos"] is None
    assert rec["scores"]["CB"] == 0.0


def test_breakdown_keys_match_coef():
    attrs = {k: 10 for k in (
        "acceleration", "pace", "jumping", "stamina", "anticipation", "balance",
        "dribbling", "concentration", "vision", "strength", "finishing",
        "agility", "reflexes", "aerial", "determination",
    )}
    for pos in ("ST", "AM", "DM", "FB", "CB", "GK"):
        rows = breakdown(attrs, pos)
        assert abs(sum(r["contrib"] for r in rows) - score(attrs, pos)) < 1e-9
