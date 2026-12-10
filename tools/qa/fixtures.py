"""测试数据构造器（可被 api / security / e2e / perf 套件复用）

为什么要有它：此前每个套件都自己"找商品 / 下单 / 充值"，一旦演示库被前面的套件买空，
后面的套件就整条挂掉（CI 上真实发生过）。这里统一成"不够就自己造"。

用法：
    from tools.qa import login
    from tools.qa.fixtures import publish_product, create_order, recharge, ensure_products

    seller = login("admin", "123456")
    buyer = login("stu_demo", "123456")
    p = publish_product(seller, price=9.9)      # 卖家发一件（含机审通过）
    o = create_order(buyer, p["id"])            # 买家下单
    recharge(buyer, 500)                        # 余额不足时充值
"""
from __future__ import annotations

import time
from typing import Any

from .http import ApiClient


def recharge(api: ApiClient, amount: float = 500.0) -> dict:
    """充值（幂等键带时间戳，避免重复键冲突）。"""
    return api.data("POST", "/wallet/recharge",
                    json={"amount": amount, "requestId": f"qa-{int(time.time() * 1000)}"})


def ensure_balance(api: ApiClient, min_amount: float = 500.0) -> float:
    """余额不足时自动充值，返回当前余额。"""
    bal = api.balance()
    if bal < min_amount:
        recharge(api, min_amount - bal + 100)
        bal = api.balance()
    return bal


def publish_product(api: ApiClient, price: float = 9.9, title: str | None = None,
                    category_id: int = 8) -> dict:
    """发布一件商品（卖家账号调用）。返回 {id, title, price, ...}

    默认分类 8（其他闲置），标题带时间戳避免重名；机审正常通过（不含敏感词）。
    """
    title = title or f"QA 工具临时商品-{int(time.time() * 1000)}"
    created = api.data("POST", "/product/publish", json={
        "title": title,
        "description": "由 tools.qa.fixtures 自动创建，用于测试，可随时清理",
        "price": price,
        "categoryId": category_id,
        "conditionLevel": 1,
        "tradePlace": "3号宿舍楼下",
        "deliveryType": 1,
        "images": [],
    })
    pid = created.get("id") if isinstance(created, dict) else created
    assert pid, f"发布商品失败：{created}"
    # 部分环境机审转人工 → 让管理员直接通过
    detail = api.data("GET", f"/product/{pid}")
    if detail.get("status") != 1:
        api.put("/admin/product/audit", json={"productId": pid, "status": 1, "reason": ""})
        detail = api.data("GET", f"/product/{pid}")
    return detail


def create_order(buyer: ApiClient, product_id: int, delivery_type: int = 1) -> dict:
    """下单，返回订单详情 dict。"""
    created = buyer.data("POST", "/order/create",
                         json={"productId": product_id, "deliveryType": delivery_type})
    oid = created.get("id") if isinstance(created, dict) else created
    assert oid, f"下单失败：{created}"
    return buyer.data("GET", f"/order/{oid}")


def pick_on_sale(seller: ApiClient, seller_id: int, limit: int = 50) -> dict | None:
    """从商品列表里挑一件该卖家的在售商品（挑最便宜的，减少余额占用）。"""
    records = seller.data("GET", f"/product/list?page=1&size={limit}")["records"]
    cands = [p for p in records if p.get("status") == 1 and p.get("sellerId") == seller_id]
    if not cands:
        return None
    return sorted(cands, key=lambda x: float(x["price"]))[0]


def ensure_products(seller: ApiClient, count: int = 1, price: float = 9.9) -> list[dict]:
    """确保卖家有 count 件可售商品：先复用，不够再自己发。"""
    seller_id = seller.user_id()
    have = [p for p in seller.data("GET", "/product/list?page=1&size=50")["records"]
            if p.get("status") == 1 and p.get("sellerId") == seller_id]
    out = have[:count]
    while len(out) < count:
        out.append(publish_product(seller, price=price))
    return out


def pay(buyer: ApiClient, order_id: int) -> dict:
    return buyer.data("POST", "/payment/pay",
                      json={"orderId": order_id, "requestId": f"qa-pay-{int(time.time() * 1000)}"})


def seller_ship(seller: ApiClient, order_id: int) -> dict:
    return seller.data("PUT", "/order/status", json={"orderId": order_id, "status": 2})


def buyer_receive(buyer: ApiClient, order_id: int) -> dict:
    return buyer.data("PUT", "/order/status", json={"orderId": order_id, "status": 3})


def refund(buyer: ApiClient, order_id: int, reason: str = "qa 退款") -> dict:
    return buyer.data("POST", "/payment/refund", json={"orderId": order_id, "reason": reason})


def create_products_direct(count: int = 5, seller_id: int = 1, price: float = 9.9,
                           db: str | None = None) -> list[int]:
    """直接往库里插在售商品，返回商品 id 列表。

    为什么要这个：`/product/publish` 有「300 秒最多 10 次」的限流，
    测试里每次靠接口发商品很快会打满，导致用例成批 skip/fail —— 那是环境限流，
    不是功能缺陷。测试夹具直接造数据更稳定（CI 里由 seed 保证不依赖它）。

    注意：**仅供测试夹具使用**，不要在产品代码里这么干。
    """
    from . import db as _db

    rows = _db.run(
        "SELECT category_id FROM product WHERE seller_id = %d AND deleted = 0 ORDER BY id LIMIT 1" % seller_id,
        db=db,
    )
    category_id = rows[0][0] if rows else "8"
    values = ",".join(
        "(CONCAT('QA 池商品-', %d), 'pytest 商品池', %s, %d, %.2f, 19.90, 1, '东校区', '3号宿舍楼下', 1, NOW(), 0, 0, NOW(), NOW(), 0)"
        % (i, category_id, seller_id, price)
        for i in range(1, count + 1)
    )
    _db.run(
        "INSERT INTO product (title, description, category_id, seller_id, price, original_price,"
        " condition_level, campus, trade_place, status, shelf_time, view_count, favorite_count,"
        " create_time, update_time, deleted) VALUES " + values,
        db=db,
    )
    ids = _db.run(
        "SELECT id FROM product WHERE seller_id = %d AND status = 1 AND title LIKE 'QA 池商品-%%'"
        " ORDER BY id DESC LIMIT %d" % (seller_id, count),
        db=db,
    )
    return [int(r[0]) for r in ids]
