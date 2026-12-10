"""钱包对账（可当库调用，也可当 CLI 跑）

原 `tools/reconcile-wallet.py` 是一个"脚本"：写死连库、只能整体运行、别的套件无法复用。
这里抽成库之后：

    from tools.qa.wallet import reconcile
    report = reconcile()                 # 全部用户
    assert report.ok, report.summary()   # 不一致直接让用例失败

命令行：
    python -m tools.qa.wallet                 # 对账全部用户
    python -m tools.qa.wallet --user 7        # 只对某个用户
    python -m tools.qa.wallet --json          # 输出 JSON（供 CI 归档）
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = os.environ.get("QA_DB", "campus_trade_test")


def _mysql_bin() -> str:
    """优先环境变量，其次 PATH，最后常见安装位置（与 tools/reconcile-wallet.py 一致的做法）。"""
    env = os.environ.get("MYSQL_BIN")
    if env and Path(env).exists():
        return env
    found = shutil.which("mysql")
    if found:
        return found
    for cand in (r"D:\major\tool\mysql-8.4.4-winx64\bin\mysql.exe", "/usr/bin/mysql"):
        if Path(cand).exists():
            return cand
    raise FileNotFoundError("找不到 mysql 客户端，请设置环境变量 MYSQL_BIN")


def _query(sql: str, db: str | None = None) -> list[list[str]]:
    db = db or DEFAULT_DB
    host = os.environ.get("QA_DB_HOST", "127.0.0.1")
    port = os.environ.get("QA_DB_PORT", "3306")
    user = os.environ.get("QA_DB_USER", "root")
    pwd = os.environ.get("QA_DB_PASSWORD", "123456")
    cmd = [_mysql_bin(), "-h", host, "-P", str(port), "-u", user, f"-p{pwd}",
           "-N", "-B", "-e", sql, db]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=30)
    if out.returncode != 0:
        raise RuntimeError(f"对账查询失败：{out.stderr[:300]}")
    return [line.split("\t") for line in out.stdout.strip().splitlines() if line]


@dataclass
class UserBalance:
    user_id: int
    balance: float
    flow_sum: float

    @property
    def ok(self) -> bool:
        return round(self.balance - self.flow_sum, 2) == 0

    @property
    def diff(self) -> float:
        return round(self.balance - self.flow_sum, 2)


@dataclass
class ReconcileReport:
    users: list[UserBalance] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(u.ok for u in self.users)

    @property
    def bad(self) -> list[UserBalance]:
        return [u for u in self.users if not u.ok]

    def summary(self) -> str:
        if self.ok:
            return f"对账通过：{len(self.users)} 个用户，余额 = 流水累计"
        rows = "；".join(f"user {u.user_id} 差 {u.diff}" for u in self.bad)
        return f"对账失败：{len(self.bad)}/{len(self.users)} 个用户不一致 —— {rows}"

    def to_dict(self) -> dict:
        return {"ok": self.ok,
                "checked": len(self.users),
                "mismatched": [{"user_id": u.user_id, "balance": u.balance,
                                "flow_sum": u.flow_sum, "diff": u.diff} for u in self.bad]}


def reconcile(user_ids: list[int] | None = None, db: str | None = None) -> ReconcileReport:
    """核对「钱包余额 == 钱包流水累计」。

    user_ids 为空时核对全部用户。流水包含期初、充值、支付（负数）、退款、结算。
    """
    where = ""
    if user_ids:
        ids = ",".join(str(int(i)) for i in user_ids)
        where = f" WHERE w.user_id IN ({ids})"
    rows = _query(
        "SELECT w.user_id, w.balance, IFNULL(SUM(f.amount), 0) "
        "FROM wallet w LEFT JOIN wallet_flow f ON f.user_id = w.user_id"
        f"{where} GROUP BY w.user_id, w.balance ORDER BY w.user_id",
        db=db,
    )
    users = [UserBalance(int(r[0]), float(r[1]), float(r[2])) for r in rows if len(r) >= 3]
    return ReconcileReport(users)


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="钱包对账：余额 == 流水累计")
    ap.add_argument("--user", type=int, action="append", help="只核对指定用户（可多次）")
    ap.add_argument("--db", default=None, help=f"库名，默认 {DEFAULT_DB}")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = ap.parse_args(argv)

    rep = reconcile(args.user, db=args.db)
    if args.json:
        print(json.dumps(rep.to_dict(), ensure_ascii=False, indent=1))
    else:
        for u in rep.users:
            mark = "✓" if u.ok else "✗"
            print(f"  {mark} user {u.user_id}: 余额 {u.balance:.2f} / 流水 {u.flow_sum:.2f}")
        print(f"\n  {rep.summary()}")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
