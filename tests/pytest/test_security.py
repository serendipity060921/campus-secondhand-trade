"""安全与越权（pytest 版）

原 tests/security 是独立脚本；这里用 parametrize 把"非交易方的各种操作"收成一张表。
"""
from __future__ import annotations

import pytest

from tools.qa import fixtures


def test_third_party_cannot_read_order(third, shared_pending_order):
    """非交易方查看订单详情 → 6004（无权查看）。"""
    assert third.code("GET", f"/order/{shared_pending_order['id']}") == 6004


@pytest.mark.parametrize("status", [1, 2, 3, 4])
def test_third_party_cannot_change_status(third, shared_pending_order, status):
    """非交易方修改订单状态必须被拒绝（2/3/4 → 6004）。

    注意 status=1：参数校验层会先拦（400，见 BUG-44 记录的业务码不一致），
    所以这里按"拒绝"断言，具体码允许两类。
    """
    code = third.code("PUT", "/order/status",
                      json={"orderId": shared_pending_order["id"], "status": status})
    if status == 1:
        assert code in (400, 6005, 6004), f"应被拒绝，实际 code={code}"
    else:
        assert code == 6004, f"应返回 6004，实际 code={code}"


def test_buyer_cannot_set_status_pending_ship(shared_pending_order, rich_buyer):
    """买家不能把订单直接改成"待发货"（1）—— 该状态只能由支付服务写入。

    实测：参数校验层直接返回 400（status 只接受 2/3/4），比状态机的 6005 更早拦住；
    两者都是"拒绝"，断言按"拒绝"写，并记入 BUG-44（业务码与文档不一致）。
    """
    code = rich_buyer.code("PUT", "/order/status",
                           json={"orderId": shared_pending_order["id"], "status": 1})
    assert code in (400, 6005, 6004), f"应被拒绝，实际 code={code}"


def test_seller_cannot_pay(rich_buyer, seller, shared_pending_order):
    """卖家不能替买家支付（非买家 → 6004）。"""
    code = seller.code("POST", "/payment/pay",
                       json={"orderId": shared_pending_order["id"], "requestId": "pytest-seller-pay"})
    assert code == 6004


def test_admin_only_endpoint_requires_admin(rich_buyer):
    """普通用户访问后台接口被拒绝（403/401 或业务码）。"""
    r = rich_buyer.get("/admin/dashboard")
    assert r.status_code in (401, 403) or r.json().get("code") not in (200,)


def test_publish_rejects_banned_word(seller):
    """含违禁词的商品发布被拒（R1）。"""
    from tools.qa import ApiClient
    body = seller.request("POST", "/product/publish", json={
        "title": "代写课程论文代考服务",
        "description": "pytest 用例：命中违禁词应被拒绝",
        "price": 10, "categoryId": 8, "conditionLevel": 1,
        "tradePlace": "3号宿舍楼下", "deliveryType": 1, "images": [],
    }).json()
    if body["code"] == 429:
        pytest.skip("发布接口限流（300 秒 10 次），本次跳过违禁词用例")
    assert body["code"] != 200
    assert "违规" in body.get("message", "") or body["code"] >= 3000
