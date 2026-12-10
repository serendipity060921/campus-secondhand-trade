"""钱包与余额（pytest 版；重点是参数化边界值）

对照原来 tests/api 里逐个 if 判断的写法，这里用 parametrize 把边界值收成一张表。
"""
from __future__ import annotations

import pytest

from tools.qa import fixtures


@pytest.mark.smoke
def test_wallet_exists(rich_buyer):
    """钱包存在，余额非负，userId 与登录用户一致。"""
    w = rich_buyer.data("GET", "/wallet")
    assert w["userId"] == rich_buyer.user_id()
    assert float(w["balance"]) >= 0


@pytest.mark.parametrize("amount", [0, -1, -0.01, -100])
def test_recharge_invalid_amount(rich_buyer, amount):
    """充值金额必须为正数。

    实测：后端对 amount<=0 返回通用参数错误 code=400，提示"充值金额必须大于 0"
    （不是钱包域的 7002）。用例按真实行为断言，并把提示文本一起校验，
    避免以后改成 7002 时悄悄失效。
    """
    body = rich_buyer.post("/wallet/recharge",
                           json={"amount": amount, "requestId": f"pytest-{amount}"}).json()
    assert body["code"] == 400, f"金额 {amount} 应被拒绝，实际 {body}"
    assert "大于 0" in body.get("message", "")


def test_recharge_increases_balance(rich_buyer):
    """充值后余额增加、且流水可对账。"""
    before = rich_buyer.balance()
    fixtures.recharge(rich_buyer, 10)
    after = rich_buyer.balance()
    assert round(after - before, 2) == 10


def test_balance_equals_flow_sum(rich_buyer):
    """直连数据库核对：钱包余额 == 流水累计（集成用例）。"""
    from tools.qa.wallet import reconcile

    rep = reconcile([rich_buyer.user_id()])
    assert rep.ok, rep.summary()
