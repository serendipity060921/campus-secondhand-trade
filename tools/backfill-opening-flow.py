#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
补"期初充值"流水（v0.21）

背景：种子脚本给演示账号预置了 500 元，但只写了 `wallet.balance`，没写 `wallet_flow`。
于是对账恒等式 `balance == SUM(flow.amount)` 从第一天起就不成立（差 500）。

本脚本为每个"余额 > 流水合计"的钱包补一条 **充值（biz_type=1）** 流水：
    biz_no        = seed
    idempotent_key= 1:seed:<userId>   （唯一，重复执行不会重复补）
    amount        = 差额
    balance_after = 当前余额

用法：
    python tools/_backfill_opening_flow.py            # 只看
    python tools/_backfill_opening_flow.py --apply
"""
import argparse
import os
import pathlib
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
def _mysql_bin():
    """mysql 客户端路径：优先 MYSQL_BIN，其次 Windows 本机路径，最后退回 PATH（CI 在 Linux）。"""
    env = os.environ.get('MYSQL_BIN')
    if env:
        return env
    local = 'D:/major/tool/mysql-8.4.4-winx64/bin/mysql.exe'
    if os.path.exists(local):
        return local
    found = shutil.which('mysql')
    if found:
        return found
    raise SystemExit('  找不到 mysql 客户端：请设置 MYSQL_BIN 或确保 PATH 中有 mysql')


MYSQL = _mysql_bin()



def q(db, sql, quiet=False):
    r = subprocess.run([str(MYSQL), '-h', '127.0.0.1', '-P', '3306', '-u', 'root', '-p123456',
                        '-N', '-B', db, '-e', sql],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise SystemExit('SQL 失败: ' + (r.stderr or '')[:200])
    return [line.split('\t') for line in r.stdout.strip().splitlines() if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    for db in ('campus_trade', 'campus_trade_test'):
        print(f'\n  === {db} ===')
        rows = q(db, """
            SELECT w.user_id, w.balance, COALESCE(SUM(f.amount), 0)
            FROM wallet w LEFT JOIN wallet_flow f ON f.user_id = w.user_id
            GROUP BY w.user_id, w.balance
        """)
        todo = []
        for uid, bal, flow in rows:
            diff = round(float(bal) - float(flow), 2)
            if diff > 0.001:
                todo.append((int(uid), diff, float(bal)))
        if not todo:
            print('  无需补账')
            continue
        print(f'  需补期初充值 {len(todo)} 个钱包')
        for uid, diff, bal in todo:
            print(f'    user={uid} 差额={diff:.2f} 当前余额={bal:.2f}')
        if not args.apply:
            continue
        for uid, diff, bal in todo:
            exists = q(db, f"SELECT id FROM wallet_flow WHERE idempotent_key='1:seed:{uid}'")
            if exists:
                print(f'    - user={uid} 已补过，跳过')
                continue
            q(db, f"""INSERT INTO wallet_flow
                      (user_id, biz_type, biz_no, amount, balance_after, idempotent_key, create_time)
                      VALUES ({uid}, 1, 'seed', {diff}, {bal}, '1:seed:{uid}', NOW())""")
            print(f'    ✓ user={uid} 补录期初充值 {diff:.2f}')

    if not args.apply:
        print('\n  （检查模式，加 --apply 才写入）')


if __name__ == '__main__':
    main()
