#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
钱包对账工具（v0.21）

恒等式：**wallet.balance == SUM(wallet_flow.amount)**（该用户所有流水之和）

为什么需要它：
  钱包采用"余额字段 + 流水表"双写。正常情况两者一致；一旦某次写余额成功、写流水失败
  （或反过来），账面就悄悄不平了 —— 而用户只会看到"钱不对"，很晚才发现。
  对账脚本把这件事变成**每次部署都能跑的检查**。

检查项：
  1. 余额 ≠ 流水合计（账不平）
  2. 有流水但没有钱包记录（孤儿流水）
  3. 有钱包但没有流水却余额非 0（无来源余额）

用法：
    python tools/reconcile-wallet.py                # 两个库都查
    python tools/reconcile-wallet.py --db campus_trade_test
退出码：0 全部一致；1 存在不一致（可直接用于 CI/部署后自检）。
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

DBS = ('campus_trade', 'campus_trade_test')


def q(db, sql):
    r = subprocess.run([str(MYSQL), '-h', '127.0.0.1', '-P', '3306', '-u', 'root', '-p123456',
                        '-N', '-B', db, '-e', sql],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise SystemExit('SQL 失败: ' + (r.stderr or '')[:200])
    return [line.split('\t') for line in r.stdout.strip().splitlines() if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', choices=DBS, help='只查一个库')
    args = ap.parse_args()
    dbs = (args.db,) if args.db else DBS

    bad_total = 0
    for db in dbs:
        print(f'\n  === {db} ===')
        rows = q(db, """
            SELECT w.user_id,
                   w.balance,
                   COALESCE(SUM(f.amount), 0) AS flow_sum,
                   COUNT(f.id) AS flow_cnt
            FROM wallet w
            LEFT JOIN wallet_flow f ON f.user_id = w.user_id
            GROUP BY w.user_id, w.balance
            ORDER BY w.user_id
        """)
        if not rows:
            print('  没有钱包记录')
            continue

        print('  用户   余额        流水合计     流水数   结论')
        bad = 0
        for uid, balance, flow_sum, cnt in rows:
            b, s = float(balance), float(flow_sum)
            ok = abs(b - s) < 0.01
            if not ok:
                bad += 1
            print(f'  {uid:<5} {b:>10.2f} {s:>12.2f} {cnt:>8}   {"✓" if ok else "✗ 不平（差 " + format(b - s, ".2f") + "）"}')

        # 孤儿流水（有流水但没钱包）
        orphan = q(db, """
            SELECT f.user_id, COUNT(*), SUM(f.amount) FROM wallet_flow f
            LEFT JOIN wallet w ON w.user_id = f.user_id
            WHERE w.user_id IS NULL GROUP BY f.user_id
        """)
        for uid, cnt, amt in orphan:
            print(f'  ✗ 孤儿流水：user={uid} 共 {cnt} 条，合计 {amt}')
            bad += 1

        # 按类型汇总（便于人工核对业务量）
        types = q(db, "SELECT biz_type, COUNT(*), SUM(amount) FROM wallet_flow GROUP BY biz_type ORDER BY biz_type")
        label = {'1': '充值', '2': '支付', '3': '退款', '4': '结算'}
        for t, c, a in types:
            print(f'  流水类型 {t}（{label.get(t, "?")}）：{c} 条，合计 {float(a):+.2f}')

        print(f'  → {"✅ 账目一致" if bad == 0 else f"⚠ {bad} 处不一致"}')
        bad_total += bad

    print('\n' + '=' * 60)
    print('  对账结果：' + ('✅ 全部一致' if bad_total == 0 else f'⚠ {bad_total} 处不一致'))
    print('=' * 60)
    return 0 if bad_total == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
