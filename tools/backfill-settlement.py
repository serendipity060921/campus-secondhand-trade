#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BUG-31 补账：把"已完成"订单的货款补结算给卖家。

背景：v0.21 之前支付只从买家扣款、退款只退回买家，
      订单一完成，这笔钱没有任何一方收到（对账上是"凭空消失"）。
本脚本扫描 status=3 且没有结算流水（biz_type=4）的订单，补一笔入账。

用法：
    python tools/_backfill_settle.py            # 只检查
    python tools/_backfill_settle.py --apply    # 执行
"""
import argparse
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')

MYSQL = r'D:\major\tool\mysql-8.4.4-winx64\bin\mysql.exe'


def q(db, sql):
    r = subprocess.run([MYSQL, '-h', '127.0.0.1', '-P', '3306', '-u', 'root', '-p123456', '-N', '-B', db, '-e', sql],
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
        rows = q(db, "SELECT id, order_no, seller_id, amount FROM orders WHERE status = 3 ORDER BY id")
        if not rows:
            print('  没有已完成的订单')
            continue

        todo = []
        for oid, ono, seller, amount in rows:
            hit = q(db, f"SELECT id FROM wallet_flow WHERE idempotent_key = '4:{ono}'")
            if not hit:
                todo.append((int(oid), ono, int(seller), amount))

        print(f'  已完成订单 {len(rows)} 笔，其中未结算 {len(todo)} 笔')
        for oid, ono, seller, amount in todo[:10]:
            print(f'    #{oid} {ono} seller={seller} 金额={amount}')

        if not args.apply or not todo:
            continue

        sql = []
        for oid, ono, seller, amount in todo:
            # 卖家钱包不存在则建
            sql.append(f"INSERT INTO wallet (user_id, balance, version, create_time, update_time) "
                       f"SELECT {seller}, 0, 0, NOW(), NOW() FROM DUAL "
                       f"WHERE NOT EXISTS (SELECT 1 FROM wallet WHERE user_id = {seller});")
            sql.append(f"UPDATE wallet SET balance = balance + {amount}, update_time = NOW() WHERE user_id = {seller};")
            sql.append(f"INSERT INTO wallet_flow (user_id, biz_type, biz_no, amount, balance_after, idempotent_key, create_time) "
                       f"SELECT {seller}, 4, '{ono}', {amount}, w.balance, '4:{ono}', NOW() FROM wallet w WHERE w.user_id = {seller};")
        path = pathlib.Path(r'C:\Users\26859\AppData\Local\Temp\dsh-sqlval\backfill.sql')
        path.write_text('\n'.join(sql), encoding='utf-8')
        with path.open('rb') as fh:
            r = subprocess.run([MYSQL, '-h', '127.0.0.1', '-P', '3306', '-u', 'root', '-p123456', db],
                               stdin=fh, capture_output=True, text=True, encoding='utf-8', errors='replace')
        ok = r.returncode == 0
        print(f'    {"✓ 已补账" if ok else "✗ 失败：" + (r.stderr or "")[:120]}')

        bal = q(db, "SELECT user_id, balance FROM wallet ORDER BY user_id")
        print('    补后余额：' + '  '.join(f'{u}:{b}' for u, b in bal))

    if not args.apply:
        print('\n  （检查模式，加 --apply 才执行）')


if __name__ == '__main__':
    main()
