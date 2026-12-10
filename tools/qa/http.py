"""HTTP 客户端与登录（测试库用，依赖 requests）

用法：
    from tools.qa import ApiClient, login

    api = login("stu_demo", "123456")          # 返回带 Authorization 头的 client
    r = api.get("/wallet")                     # 自动拼 API_BASE + /api
    r = api.post("/order/create", json={...})

环境变量：
    API_BASE   默认 http://127.0.0.1:8082      （CI 用 8081：Nginx 部署形态）
    API_PREFIX 默认 /api
"""
from __future__ import annotations

import os
from typing import Any

import requests

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8082").rstrip("/")
API_PREFIX = os.environ.get("API_PREFIX", "/api")


class ApiClient:
    """带统一前缀与超时的轻量封装；断言用返回的 JSON 即可。"""

    def __init__(self, token: str | None = None, base: str | None = None, timeout: float = 20.0):
        self.base = (base or API_BASE) + API_PREFIX
        self.timeout = timeout
        self.session = requests.Session()
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    # —— 基础动作 ——
    def request(self, method: str, path: str, **kw) -> requests.Response:
        kw.setdefault("timeout", self.timeout)
        return self.session.request(method, self.base + path, **kw)

    def get(self, path: str, **kw):
        return self.request("GET", path, **kw)

    def post(self, path: str, **kw):
        return self.request("POST", path, **kw)

    def put(self, path: str, **kw):
        return self.request("PUT", path, **kw)

    # —— 便捷方法：直接拿 data，断言更短 ——
    def data(self, method: str, path: str, **kw) -> Any:
        r = self.request(method, path, **kw)
        body = r.json()
        assert body.get("code") == 200, f"{method} {path} 失败: {body}"
        return body.get("data")

    def code(self, method: str, path: str, **kw) -> int:
        """只关心业务码时用（例如断言 6004 / 6007）。"""
        return self.request(method, path, **kw).json().get("code")

    def balance(self) -> float:
        return float(self.data("GET", "/wallet")["balance"])

    def user_id(self) -> int:
        return int(self.data("GET", "/wallet")["userId"])


def login(username: str, password: str, base: str | None = None) -> ApiClient:
    """登录并返回带令牌的客户端（令牌失效会抛断言，便于早失败）。"""
    api = ApiClient(base=base)
    body = api.post("/user/login", json={"username": username, "password": password}).json()
    assert body.get("code") == 200, f"登录失败：{body}"
    api.session.headers["Authorization"] = f"Bearer {body['data']['token']}"
    return api


# —— 演示账号（CI 与本地演示库一致；可用环境变量覆盖）——
BUYER = (os.environ.get("QA_BUYER", "stu_demo"), os.environ.get("QA_BUYER_PWD", "123456"))
SELLER = (os.environ.get("QA_SELLER", "admin"), os.environ.get("QA_SELLER_PWD", "123456"))
THIRD = (os.environ.get("QA_THIRD", "stu_test01"), os.environ.get("QA_THIRD_PWD", "abc12345"))
