"""最小数据库访问封装（给测试夹具用）

只做两件事：执行 SQL、查列表。刻意保持很薄 —— 测试代码里出现复杂 SQL 是味道，
复杂查询应该走被测系统的接口。
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

DEFAULT_DB = os.environ.get("QA_DB", "campus_trade_test")


def mysql_bin() -> str:
    env = os.environ.get("MYSQL_BIN")
    if env and Path(env).exists():
        return env
    found = shutil.which("mysql")
    if found:
        return found
    for cand in (r"D:\major\tool\mysql-8.4.4-winx64\bin\mysql.exe", "/usr/bin/mysql"):
        if Path(cand).exists():
            return cand
    raise FileNotFoundError("找不到 mysql 客户端，请设置 MYSQL_BIN")


def run(sql: str, db: str | None = None, batch: bool = True) -> list[list[str]]:
    """执行 SQL，返回按行切分的结果（-N -B 模式）。"""
    db = db or DEFAULT_DB
    host = os.environ.get("QA_DB_HOST", "127.0.0.1")
    port = os.environ.get("QA_DB_PORT", "3306")
    user = os.environ.get("QA_DB_USER", "root")
    pwd = os.environ.get("QA_DB_PASSWORD", "123456")
    cmd = [mysql_bin(), "-h", host, "-P", str(port), "-u", user, f"-p{pwd}", "-N", "-B", "-e", sql, db]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=30)
    if out.returncode != 0:
        raise RuntimeError(f"SQL 执行失败：{out.stderr[:300]}")
    return [line.split("\t") for line in out.stdout.strip().splitlines() if line]
