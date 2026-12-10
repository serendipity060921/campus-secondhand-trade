"""压测脚本（locust）：登录 / 商品列表 / 商品详情

跑法（先确认后端在跑，且已跳过本机限流，否则会被 429 干扰）：

    pip install locust
    locust -f tools/perf/locustfile.py --host http://127.0.0.1:8082 \
           --headless -u 50 -r 10 -t 60s --csv=tools/perf/out/run --html=tools/perf/out/report.html

参数含义：
    -u 50    并发用户数
    -r 10    每秒启动 10 个用户（爬坡）
    -t 60s   持续 60 秒

设计说明（面试会问）：
  · 只读为主（列表 3 : 详情 1 : 登录 1），因为写接口会产生订单、污染数据，
    压测应尽量只读；
  · 登录只在 on_start 做一次，令牌复用 —— 模拟真实用户，而不是每请求都登录；
  · 商品列表走 `?page=1&size=12`，与首页真实请求一致（含缓存路径）。
"""
from __future__ import annotations

import itertools
import os
import random

from locust import HttpUser, between, task

PRODUCT_IDS = [int(x) for x in os.environ.get("PERF_PRODUCT_IDS", "1,2,3,4,5").split(",")]


class CampusUser(HttpUser):
    """模拟一个浏览商品的学生：登录一次，然后不断刷列表与详情。"""

    wait_time = between(0.3, 1.0)

    def on_start(self):
        r = self.client.post("/api/user/login",
                             json={"username": os.environ.get("PERF_USER", "stu_demo"),
                                   "password": os.environ.get("PERF_PASSWORD", "123456")},
                             name="POST /api/user/login")
        if r.status_code == 200 and r.json().get("code") == 200:
            token = r.json()["data"]["token"]
            self.client.headers["Authorization"] = f"Bearer {token}"
        else:
            self.environment.runner.quit()

    @task(3)
    def browse_list(self):
        page = random.randint(1, 2)
        self.client.get(f"/api/product/list?page={page}&size=12", name="GET /api/product/list")

    @task(1)
    def view_detail(self):
        pid = random.choice(PRODUCT_IDS)
        self.client.get(f"/api/product/{pid}", name="GET /api/product/{id}")

    @task(1)
    def check_wallet(self):
        """带令牌的轻量接口，用来覆盖"鉴权 + 缓存"路径。"""
        self.client.get("/api/wallet", name="GET /api/wallet")
