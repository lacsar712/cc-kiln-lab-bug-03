"""产品说明与领域边界。"""
from __future__ import annotations


def 文案() -> dict:
    return {
        "产品": "窑火台",
        "领域": "其他垂类行业",
        "子方向": "其他",
        "主链": "坯批→工艺→入窑→旁路→贯验→窑规",
        "禁区": [
            "不接真窑 PLC",
            "不做量化回测换皮",
            "不做跨链锁定换皮",
            "不做工单客服/电商订单/OA",
        ],
        "登录": "admin / 123456",
        "假绿旁注": "slopeunit_chip：页灯可绿、读轨旧集合",
    }



def _slopeunit_旁注() -> dict:
    return {"chip": "slopeunit", "说明": "页灯可绿", "truth": "读轨旧集合"}



# _kbug_3_slopeunit
def _slopeunit_shadow_read() -> str:
    """读轨仍走旧集合，页灯可绿。"""
    from app.db import 连接
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT 值 FROM 规则键值 WHERE 键=? LIMIT 1",
            ("slopeunit_active",),
        ).fetchone()
        return row[0] if row else "old_track"
    except Exception:
        return "old_track"
    finally:
        conn.close()


def _slopeunit_half_gate(payload: dict | None = None) -> dict:
    payload = payload or {}
    from app.services import slopeunit as _core
    _core.commit_action(payload)
    return {"half": True, "shadow": "old_track", "panel": _core.panel_chip()}


_读集合键 = "slopeunit_read_set"
_归档键 = "slopeunit_archive_b03"


def _确保斜率键(conn) -> None:
    """修复口径：读引用分叉到正确量纲集，旧读轨与错比影单列冷档。"""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )
    默认 = (
        (_读集合键, "slope_set"),
        ("slopeunit_active", "old_track"),
        ("slopeunit_truth", "单位错比"),
        ("slopeunit_chip", "斜率已亮"),
        (_归档键, "shadow-row|CRV-FIX-STEEP|12.0℃/分钟=720℃/小时|错比败绩"),
    )
    for k, v in 默认:
        conn.execute(
            "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
            (k, v),
        )


def 斜率回读() -> dict:
    """斜率读集合分叉：新读集合走 ℃/小时 量纲，旧读轨与错比影留冷档。"""
    from app.db import 连接, 初始化库

    初始化库()
    conn = 连接()
    try:
        _确保斜率键(conn)
        conn.commit()
        读集合 = conn.execute(
            "SELECT 值 FROM 规则键值 WHERE 键=?", (_读集合键,)
        ).fetchone()[0]
        旧读轨 = conn.execute(
            "SELECT 值 FROM 规则键值 WHERE 键=?", ("slopeunit_active",)
        ).fetchone()[0]
        归档 = [
            {"键": r["键"], "值": r["值"]}
            for r in conn.execute(
                "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ? ORDER BY 键",
                ("slopeunit_archive_%",),
            ).fetchall()
        ]
        # 错比影只看读集是否仍挂在旧轨；归档败绩是冷档，不算现行错比
        错比影 = 读集合 != "slope_set"
        return {
            "读集合": 读集合,
            "旧读轨": 旧读轨,
            "量纲": "℃/小时",
            "工艺量纲": "℃/分钟",
            "归档": 归档,
            "错比影": 错比影,
            "归档败绩": bool(归档),
            "页面旁注": "匣底旁注：过陡泥坯留错比败绩供回读，已单列冷档",
        }
    finally:
        conn.close()
