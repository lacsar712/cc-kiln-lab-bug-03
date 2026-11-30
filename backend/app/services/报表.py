"""窑次日报与釉系汇总。"""
from __future__ import annotations

from collections import defaultdict

from app.db import 连接, 初始化库
from app.services import 硬度尺 as 硬度尺服
from app.services import 工艺 as 工艺服


def 釉系汇总() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 釉系, 状态, COUNT(*) AS 数 FROM 坯批 GROUP BY 釉系, 状态"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 出窑合格率() -> dict:
    conn = 连接()
    try:
        出 = conn.execute("SELECT COUNT(*) FROM 出窑检").fetchone()[0]
        旁 = conn.execute("SELECT COUNT(*) FROM 旁路匣").fetchone()[0]
        总 = 出 + 旁
        return {
            "出窑检": 出,
            "旁路": 旁,
            "分母": 总,
            "合格率": (round(出 / 总, 4) if 总 else None),
        }
    finally:
        conn.close()


def 窑位热度() -> list[dict]:
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 窑位, COUNT(*) AS 次数 FROM 入窑批 GROUP BY 窑位 ORDER BY 次数 DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 工艺卡片() -> list[dict]:
    """工艺卡片列表：量纲、折合斜率与达标灯同票可读。"""
    卡 = []
    for r in 工艺服.列表():
        判 = 硬度尺服.判达标(float(r["升温斜率"]))
        卡.append(
            {
                "编号": r["编号"],
                "名称": r["名称"],
                "峰值温度": r["峰值温度"],
                "保温分钟": r["保温分钟"],
                "升温斜率": float(r["升温斜率"]),
                "最低硬度": float(r["最低硬度"]),
                "状态": r["状态"],
                "斜率量纲": 判["斜率量纲"],
                "工艺量纲": 判["工艺量纲"],
                "折合斜率": 判["折合斜率"],
                "斜率门槛": 判["斜率门槛"],
                "达标灯": 判["达标灯"],
                "比较函数": 判["比较函数"],
            }
        )
    return 卡


def 日报() -> dict:
    return {
        "釉系汇总": 釉系汇总(),
        "合格率": 出窑合格率(),
        "窑位热度": 窑位热度(),
        "工艺卡片": 工艺卡片(),
    }
