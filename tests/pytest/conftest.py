"""pytest 公共夹具（fixture）

三个实测踩出来的坑，都在这层解决了：

1. **发布限流**：`/product/publish` 有 300 秒 10 次的上限（429）。
   所以不能"每条用例发一件商品"，改为 **session 级商品池**：先复用卖家已有在售商品，
   不够才发；真被限流则 skip 而不是 fail（避免把环境限流当成功能缺陷）。
2. **登出会污染共享令牌**：同一秒重复登录拿到的 JWT 完全相同，
   所以登出类用例必须用临时账号（见 test_auth.py）。
3. **余额不足**：买家余额低于阈值时自动充值，避免用例因"演示库被买空"而失败。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

# 让 `tools.qa` 可被 import（仓库根目录加入 sys.path）
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.qa import fixtures, login  # noqa: E402
from tools.qa.http import API_BASE, BUYER, SELLER, THIRD  # noqa: E402


@pytest.fixture(scope="session")
def buyer():
    return login(*BUYER)


@pytest.fixture(scope="session")
def seller():
    return login(*SELLER)


@pytest.fixture(scope="session")
def third():
    """第三方账号：用于验证越权（非交易方）必须被拒绝。"""
    return login(*THIRD)


@pytest.fixture(scope="session")
def base_url() -> str:
    return API_BASE


@pytest.fixture(scope="session")
def rich_buyer(buyer):
    """确保买家余额充足（低于 300 自动充值）。"""
    fixtures.ensure_balance(buyer, 300)
    return buyer




def _take_on_sale(seller, pool, rich_buyer):
    """从池里取一件**仍在售**的商品；取不到就补货。

    踩坑记录：池子是按"当时的在售列表"建的，但订单用例会把商品改成"交易中"（status=4），
    如果直接 pop 旧快照，后续用例下单就会拿到 6001（商品已下架或已被预订）。
    这里每次都回查一次实时状态。
    """
    while pool:
        cand = pool.pop(0)
        try:
            detail = rich_buyer.data("GET", f"/product/{cand['id']}")
        except AssertionError:
            # 池里的 id 可能在别的库里（例如手工在不同库跑过造数）——直接跳过
            continue
        if detail.get("status") == 1:
            return detail
    ids = fixtures.create_products_direct(count=6, seller_id=seller.user_id())
    fresh = []
    for pid in ids:
        try:
            d = rich_buyer.data("GET", f"/product/{pid}")
        except AssertionError:
            continue
        if d.get("status") == 1:
            fresh.append(d)
    if not fresh:
        pytest.skip("无法造出可下单的商品（可能被机审拦截）")
    pool.extend(fresh[1:])
    return fresh[0]


@pytest.fixture(scope="session")
def product_pool(seller):
    """商品池：优先复用卖家已有的在售商品，最多补 3 件（受发布限流约束）。"""
    pool: list[dict] = []
    try:
        pool = fixtures.ensure_products(seller, count=20, price=9.9)
    except AssertionError as e:
        # 429 发布限流：复用现有结果即可，不要因此让整条套件失败
        if "429" not in str(e):
            raise
        seller_id = seller.user_id()
        records = seller.data("GET", "/product/list?page=1&size=50")["records"]
        pool = [p for p in records if p.get("status") == 1 and p.get("sellerId") == seller_id][:20]
    assert pool, "演示库里没有可售商品，且发布被限流 —— 请先执行 seed 或等待限流窗口"
    return pool


@pytest.fixture
def fresh_product(product_pool, seller, rich_buyer):
    """取一件仍在售的商品（池空自动补货，不依赖发布接口）。"""
    return _take_on_sale(seller, product_pool, rich_buyer)


@pytest.fixture(scope="session")
def shared_pending_order(rich_buyer, product_pool, seller):
    """会话级共享的待付款订单（给安全/越权用例用）。

    安全用例只做"非法操作应被拒绝"，不会改变订单状态，
    所以共享一笔即可 —— 否则每条用例都要消耗一件商品，商品池很快见底。
    """
    product = _take_on_sale(seller, product_pool, rich_buyer)
    return fixtures.create_order(rich_buyer, product["id"])


@pytest.fixture
def pending_order(rich_buyer, fresh_product):
    """一笔待付款订单：买家已下单、未支付。"""
    return fixtures.create_order(rich_buyer, fresh_product["id"])


@pytest.fixture
def paid_order(rich_buyer, pending_order):
    """一笔已支付订单（状态=待发货）。"""
    fixtures.pay(rich_buyer, pending_order["id"])
    return rich_buyer.data("GET", f"/order/{pending_order['id']}")
