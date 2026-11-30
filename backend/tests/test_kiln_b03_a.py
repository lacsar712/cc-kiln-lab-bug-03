"""骨签 kiln-bug-03 / A：升温斜率比较量纲与窑规键同票。

缺陷：工艺新建拿「每分钟」输入直接比「每小时」门槛（240），
过陡泥坯（12℃/分 = 720℃/小时）被当成达标并启用。
"""
from __future__ import annotations

import pytest

from app.seed import 确保种子
from app.services import 夹具 as 夹具服
from app.services import 工艺 as 工艺服
from app.services import 窑规 as 窑规服

窑规键 = "最高升温斜率"


def test_夹具过陡斜率拒建():
    """用夹具键「过陡斜率」复现：每分钟 12 度折合每小时 720 度，必须拒建。"""
    确保种子()
    r = 夹具服.造过陡斜率()
    assert r["结果"] == "已拦住", f"过陡泥坯被放行：{r}"
    assert 工艺服.详情("CRV-FIX-STEEP") is None, "过陡工艺不得落库"


def test_过陡斜率按窑规量纲拒建():
    确保种子()
    with pytest.raises(ValueError, match="斜率"):
        工艺服.新建(
            {
                "编号": "CRV-B03-A1",
                "名称": "过陡",
                "峰值温度": 1260,
                "保温分钟": 20,
                "升温斜率": 12.0,
                "最低硬度": 6.8,
            }
        )
    assert 工艺服.详情("CRV-B03-A1") is None


def test_窑规键写明小时量纲():
    确保种子()
    行 = {r["键"]: r for r in 窑规服.列表()}
    assert 窑规键 in 行, "窑规缺斜率门槛键"
    assert "小时" in 行[窑规键]["说明"], "门槛键须写明 ℃/小时 量纲"
    assert float(行[窑规键]["值"]) > 0


def test_比较函数与窑规键同票():
    """同一门槛键改值后判读随之变化，证明比较读的是窑规量纲键而非死值。"""
    确保种子()
    payload = {
        "编号": "CRV-B03-A2",
        "名称": "五度每分",
        "峰值温度": 1240,
        "保温分钟": 30,
        "升温斜率": 5.0,  # 300℃/小时
        "最低硬度": 7.0,
    }
    # 默认门槛 240℃/小时：拒
    with pytest.raises(ValueError, match="斜率"):
        工艺服.新建(payload)
    assert 工艺服.详情("CRV-B03-A2") is None
    # 同一比较函数读同一窑规键；门槛放宽到 400℃/小时：过
    窑规服.改(窑规键, "400")
    工 = 工艺服.新建(payload)
    assert 工["状态"] == "启用"


def test_缓坡仍照亮():
    """修口径不能误伤正常缓坡。"""
    确保种子()
    工 = 工艺服.新建(
        {
            "编号": "CRV-B03-A3",
            "名称": "缓坡",
            "峰值温度": 1240,
            "保温分钟": 40,
            "升温斜率": 2.2,  # 132℃/小时
            "最低硬度": 7.0,
        }
    )
    assert 工["状态"] == "启用"


def test_旧档过陡拒绝再启用():
    """修复前已落库的错比旧档，不得再被启用。"""
    from app.db import 连接, 初始化库

    确保种子()
    初始化库()
    conn = 连接()
    try:
        conn.execute(
            "INSERT INTO 工艺曲线(编号,名称,峰值温度,保温分钟,升温斜率,最低硬度,状态,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            ("CRV-B03-OLD", "旧档过陡", 1260, 20, 12.0, 6.8, "停用", "legacy"),
        )
        conn.commit()
    finally:
        conn.close()
    with pytest.raises(ValueError, match="斜率"):
        工艺服.改状态("CRV-B03-OLD", "启用")
    assert 工艺服.详情("CRV-B03-OLD")["状态"] == "停用"


def test_旧档过陡已被启用则拒绝装载():
    """修复前残留的「启用」错比旧档，装载口须拦下。"""
    from app.db import 连接, 初始化库
    from app.services import 入窑 as 入窑服
    from app.services import 坯批 as 坯批服

    确保种子()
    初始化库()
    conn = 连接()
    try:
        conn.execute(
            "INSERT INTO 工艺曲线(编号,名称,峰值温度,保温分钟,升温斜率,最低硬度,状态,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            ("CRV-B03-OLD2", "旧档过陡启用", 1260, 20, 12.0, 6.8, "启用", "legacy"),
        )
        conn.commit()
    finally:
        conn.close()
    坯批服.新建({"编号": "BP-B03-OLD", "釉系": "钧红", "泥料": "紫金土", "件数": 5})
    with pytest.raises(ValueError, match="斜率"):
        入窑服.装载(
            {
                "编号": "IN-B03-OLD",
                "坯批编号": "BP-B03-OLD",
                "工艺编号": "CRV-B03-OLD2",
                "窑位": "窑位-旧档",
                "实测峰值": 1260,
            }
        )
    assert 入窑服.详情("IN-B03-OLD") is None
