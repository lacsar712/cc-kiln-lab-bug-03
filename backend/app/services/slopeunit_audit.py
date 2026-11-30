"""升温斜率单位错比审计汇总。"""
from __future__ import annotations

from app.services import slopeunit as core
from app.services import slopeunit_cutover as cut
from app.services import slopeunit_dualwrite as dual


def audit_summary():
    return {
        "core": core.dashboard(),
        "cutover": cut.board(),
        "dual": dual.dual_board(),
        "half": core.half_fix_display(),
    }
