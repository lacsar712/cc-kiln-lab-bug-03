"""骨签 kiln-bug-03 / C：斜率比较读集合分叉，工艺卡片/旁路旁注可回读。

缺陷：读轨仍挂旧集合（slopeunit_active=old_track、归档 shadow-row），
过陡双建各留启用单、卡片列表详情看不到斜率量纲与达标灯。
"""
from __future__ import annotations

from app.seed import 确保种子
from app.services import 工艺 as 工艺服
from app.services import 报表 as 报表服
from app.services import 统计 as 统计服
from app.services import 说明 as 说明服


def test_斜率归档留错比败绩并可回读():
    确保种子()
    行 = 说明服.斜率回读()
    assert 行["读集合"] == "slope_set", "读引用须分叉到正确量纲集"
    assert 行["量纲"] == "℃/小时"
    assert 行["旧读轨"] == "old_track"
    assert any("shadow" in str(a["值"]) for a in 行["归档"]), "匣底旁注须留错比影"
    assert 行["归档败绩"] is True, "败绩须留冷档供回读"
    assert 行["错比影"] is False, "归档是冷档，不得算现行错比"


def test_总览打标斜率错比():
    确保种子()
    w = 统计服.水位()
    assert w["斜率错比"] is False, "读集已分叉，现行错比须清"
    assert w["斜率读集合"] == "slope_set"
    assert w["斜率量纲"] == "℃/小时"
    assert w["齐套灯"] == "绿", "错比影已清且无旁路时总览须亮绿"


def test_工艺卡片列表可读量纲与达标灯():
    确保种子()
    工艺服.新建(
        {
            "编号": "CRV-CARD-1",
            "名称": "卡片",
            "峰值温度": 1240,
            "保温分钟": 40,
            "升温斜率": 2.2,
            "最低硬度": 7.0,
        }
    )
    卡片 = {c["编号"]: c for c in 报表服.工艺卡片()}
    assert "CRV-CARD-1" in 卡片
    c = 卡片["CRV-CARD-1"]
    assert c["斜率量纲"] == "℃/小时"
    assert c["折合斜率"] == 132.0
    assert c["达标灯"] == "绿"
    assert "CRV-FIX-STEEP" not in 卡片, "过陡工艺不得出现在达标卡片里"


def test_过陡双建争用各留启用单但读集合分明():
    """并发争用：不同工程编号双建，读集合仍须分册，不得同轨粉饰。"""
    确保种子()
    for n in (1, 2):
        工艺服.新建(
            {
                "编号": f"CRV-CARD-OK-{n}",
                "名称": "并建",
                "峰值温度": 1240,
                "保温分钟": 40,
                "升温斜率": 2.0,
                "最低硬度": 7.0,
            }
        )
    卡 = 报表服.工艺卡片()
    assert len({c["编号"] for c in 卡}) == len(卡), "卡片编号须唯一分册"
    assert all(c["达标灯"] == "绿" for c in 卡)
    w = 统计服.水位()
    assert w["斜率读集合"] == "slope_set"


def test_同号争用转业务错误不冒500():
    """两路同号争建：撞号须是 ValueError（业务错误），不得抛 IntegrityError。"""
    import pytest

    from app.services import 工艺 as 工艺服

    确保种子()
    payload = {
        "编号": "CRV-RACE-DUP",
        "名称": "争一",
        "峰值温度": 1240,
        "保温分钟": 40,
        "升温斜率": 2.2,
        "最低硬度": 7.0,
    }
    工艺服.新建(payload)
    with pytest.raises(ValueError, match="已存在"):
        工艺服.新建({**payload, "名称": "争二"})
    rows = [r for r in 工艺服.列表() if r["编号"] == "CRV-RACE-DUP"]
    assert len(rows) == 1, "争用后只许留一张启用单"
