"""认证与授权（pytest 版，对照原 tests/api 的登录相关断言）

注意本项目约定：**鉴权失败返回 HTTP 200 + 业务码 401**（统一响应体），
所以断言看 body["code"]，不看 HTTP status —— 这一点在写用例时容易踩错。
"""
from __future__ import annotations

import pytest

from tools.qa import ApiClient, login
from tools.qa.http import BUYER


def _code(resp) -> int:
    """取业务码（HTTP 可能是 200，也可能 4xx，统一按 body 判断）。"""
    try:
        return int(resp.json().get("code"))
    except Exception:
        return resp.status_code


@pytest.mark.smoke
def test_login_success(buyer):
    """正确账号密码可登录，且能拿到自己的资料。"""
    info = buyer.data("GET", "/user/info")
    assert info["username"] == BUYER[0]
    assert info["id"] > 0


def test_login_wrong_password():
    """密码错误返回 2003，且不下发令牌。"""
    api = ApiClient()
    body = api.post("/user/login", json={"username": BUYER[0], "password": "definitely-wrong"}).json()
    assert body["code"] == 2003
    assert "token" not in (body.get("data") or {})


def test_need_token(base_url):
    """未带令牌访问受保护接口 → 401（业务码）。"""
    api = ApiClient(base=base_url)
    assert _code(api.get("/wallet")) == 401


def test_invalid_token(base_url):
    """伪造令牌同样 401（不能靠"看起来像 JWT"通过）。"""
    api = ApiClient(token="abc.def.ghi", base=base_url)
    assert _code(api.get("/wallet")) == 401


def test_logout_invalidates_token():
    """登出后原令牌失效（黑名单）。

    注意两个坑（都是实测踩出来的）：
      1. 本项目同一秒内重复登录会拿到**完全相同的 JWT**，
         所以不能"拿共享账号重新登录再登出"——那会把其他用例的令牌一起打进黑名单；
      2. 因此这里**注册一个临时账号**，用它自己的令牌验证登出语义，互不影响。
    """
    import time

    name = f"qa_logout_{int(time.time())}"
    reg = ApiClient().post("/user/register", json={
        "username": name, "password": "abc12345", "nickname": "登出用例临时账号",
    }).json()
    assert reg["code"] == 200, f"临时账号注册失败：{reg}"

    tmp = login(name, "abc12345")
    token = tmp.session.headers["Authorization"].split(" ", 1)[1]
    assert _code(tmp.get("/wallet")) == 200

    assert _code(tmp.post("/user/logout")) == 200
    assert _code(ApiClient(token=token).get("/wallet")) == 401
