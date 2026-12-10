"""工具库自测（不依赖服务端，纯逻辑）

测开岗的一个常识：**造工具的代码本身也要有测试**。这里只测纯函数与格式化，
不连数据库、不发请求，因此可在任何环境跑。
"""
from __future__ import annotations

import json

import pytest

from tools.qa.report import SuiteResult
from tools.qa.wallet import ReconcileReport, UserBalance


def test_suite_result_counts():
    s = SuiteResult("demo")
    s.add("用例A", True)
    s.add("用例B", False, "期望 6007，实际 200")
    assert s.total == 2 and s.passed == 1


def test_suite_markdown_contains_each_case():
    s = SuiteResult("demo")
    s.add("支付幂等", True)
    s.add("退款终态", False, "期望 6008")
    md = s.markdown()
    assert "支付幂等" in md and "退款终态" in md
    assert "1 / 2" in md
    assert "✅" in md and "❌" in md


def test_suite_save_roundtrip(tmp_path):
    s = SuiteResult("demo", meta={"base": "http://x"})
    s.add("用例", True)
    out = s.save(tmp_path / "r.json")
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["passed"] == 1 and data["total"] == 1 and data["ok"] is True
    assert data["meta"]["base"] == "http://x"


def test_reconcile_report_ok():
    rep = ReconcileReport([UserBalance(1, 100.0, 100.0), UserBalance(2, 0.0, 0.0)])
    assert rep.ok
    assert "对账通过" in rep.summary()


def test_reconcile_report_detects_mismatch():
    rep = ReconcileReport([UserBalance(1, 100.0, 90.0)])
    assert not rep.ok
    assert rep.bad[0].diff == 10.0
    assert "差 10.0" in rep.summary()
    assert rep.to_dict()["mismatched"][0]["user_id"] == 1
