"""骨签 kiln-bug-03 / B：硬度尺达标灯与窑规门槛不得粉饰错比影。

缺陷：达标灯恒绿、预检不看斜率；窑规门槛键无量纲说明。
"""
from __future__ import annotations

from app.db import 连接, 初始化库
from app.seed import 确保种子
from app.services import 硬度尺 as 硬度尺服
from app.services import 窑规 as 窑规服

_陡坡 = {
    "编号": "CRV-LEGACY-STEEP",
    "名称": "旧档过陡",
    "峰值温度": 1260,
    "保温分钟": 20,
    "升温斜率": 12.0,  # 720℃/小时
    "最低硬度": 6.8,
    "状态": "启用",
    "备注": "legacy 错比",
}


def _直插旧档() -> None:
    """模拟修复前已落库的错比旧档，预检须把它判红。"""
    初始化库()
    conn = 连接()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO 工艺曲线"
            "(编号,名称,峰值温度,保温分钟,升温斜率,最低硬度,状态,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            tuple(_陡坡[k] for k in ("编号", "名称", "峰值温度", "保温分钟", "升温斜率", "最低硬度", "状态", "备注")),
        )
        conn.commit()
    finally:
        conn.close()


def test_预检对旧档过陡判红():
    确保种子()
    _直插旧档()
    判 = 硬度尺服.预检("CRV-LEGACY-STEEP", 7.0, 1.0)
    assert 判["斜率过"] is False
    assert 判["达标灯"] == "红"
    assert any("斜率" in 因 for 因 in 判["拒因"])
    assert 判["建议"] == "应旁路", "过陡泥坯不得粉饰达标"
    assert "小时" in 判["斜率量纲"] or "℃" in 判["斜率量纲"]


def test_斜率粉饰不再恒绿():
    确保种子()
    assert 硬度尺服.斜率粉饰(2.2)["达标灯"] == "绿"
    陡 = 硬度尺服.斜率粉饰(12.0)
    assert 陡["达标灯"] == "红"
    assert 陡["量纲"] == "℃/分钟"
    assert 陡["折合小时"] == 720.0
    assert 陡["错比通过"] is False


def test_窑规门槛列表写明色差与斜率比较():
    确保种子()
    行 = {r["键"]: r for r in 窑规服.列表()}
    assert "最高色差" in 行 and "2.5" in str(行["最高色差"]["值"])
    assert 行["最高色差"]["说明"].strip(), "色差门槛须带比较说明供旁路回读"
    assert "最高升温斜率" in 行
    assert "小时" in 行["最高升温斜率"]["说明"]
    assert 行["最高升温斜率"]["值"] == "240"


def test_旧档过陡不得贯验成合格():
    """修复前已装成在窑的过陡旧账，走到出窑口也不得粉饰成合格。"""
    import pytest

    from app.db import 连接
    from app.services import 坯批 as 坯批服
    from app.services import 贯验 as 贯验服

    确保种子()
    _直插旧档()
    坯批服.新建({"编号": "BP-LEGACY", "釉系": "钧红", "泥料": "紫金土", "件数": 4})
    conn = 连接()
    try:
        conn.execute(
            "INSERT INTO 入窑批(编号,坯批编号,工艺编号,窑位,装载于,状态,实测峰值,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            ("IN-LEGACY", "BP-LEGACY", "CRV-LEGACY-STEEP", "窑位-旧档二", "2026-01-01T00:00:00", "在窑", 1260, "legacy"),
        )
        conn.commit()
    finally:
        conn.close()
    with pytest.raises(ValueError, match="斜率"):
        贯验服.提交(
            {"编号": "CK-LEGACY", "入窑编号": "IN-LEGACY", "硬度": 7.5, "色差": 0.8}
        )
    assert 贯验服.详情("CK-LEGACY") is None
