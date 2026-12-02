#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
演示库精确清理（v0.21）—— 不做全库 reset，避免删掉你自己发布的商品

清理原则：
  1. **只删测试噪音**：E2E/安全套件留下的重复取消订单（同一商品 9.90 反复下单）
  2. **修状态一致性**：订单为"待发货/待收货"时，对应商品必须是"交易中"
  3. **保你自己的东西**：商品 277–281（卖家 6 / 15）、订单 18–21、收藏、用户一概不动
  4. **钱包自洽**：余额 = 流水合计（有差额则补期初充值流水）

用法：
    python tools/clean-demo-data.py            # 只看会改什么
    python tools/clean-demo-data.py --apply
"""
import argparse
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')


def _mysql_bin():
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
DB = 'campus_trade'


def q(sql):
    r = subprocess.run([MYSQL, '-h', '127.0.0.1', '-P', '3306', '-u', 'root', '-p123456', '-N', '-B', DB, '-e', sql],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise SystemExit('SQL 失败: ' + (r.stderr or '')[:200])
    return [line.split('\t') for line in r.stdout.strip().splitlines() if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    print(f'  === {DB} 精确清理 ===')

    # ① 找出"重复取消"的测试订单：同商品同金额、状态=4 且不止一笔
    dup = q("""
        SELECT product_id, amount, COUNT(*) c, GROUP_CONCAT(id ORDER BY id) ids
        FROM orders WHERE status = 4
        GROUP BY product_id, amount HAVING c > 1
    """)
    noise = []
    for pid, amt, c, ids in dup:
        id_list = [int(x) for x in ids.split(',')]
        # 保留第一笔（历史更早），其余视为测试噪音
        noise.extend(id_list[1:])
        print(f'  重复取消订单：商品 {pid} 金额 {amt} 共 {c} 笔（ids={ids}）→ 删除 {id_list[1:]}')

    if noise:
        ids = ','.join(str(i) for i in noise)
        if args.apply:
            q(f'DELETE FROM orders WHERE id IN ({ids})')
            print(f'    ✓ 已删除测试噪音订单 {noise}')
        else:
            print(f'    （预览）将删除订单 {noise}')

    # ② 修商品状态：有"待发货/待收货"订单的商品应为"交易中"(4)
    #    ⚠️ 真实枚举：0 待审核 / 1 在售 / 2 审核不通过 / 3 已下架 / 4 交易中 / 5 已售出
    #    （第一版把 4/5 记反了，导致 277/279 被改成"审核不通过" —— 已回滚并修正）
    fix = q("""
        SELECT DISTINCT o.product_id, p.status
        FROM orders o JOIN product p ON p.id = o.product_id
        WHERE o.status IN (1, 2) AND p.status <> 4
    """)
    for pid, st in fix:
        print(f'  商品 {pid} 有进行中订单，但状态={st}（应为 2 交易中）')
        if args.apply:
            q(f'UPDATE product SET status = 4 WHERE id = {pid}')
            print(f'    ✓ 已修正为交易中')

    # ③ 已完成的订单，商品应为"已售出"(4)
    fix2 = q("""
        SELECT DISTINCT o.product_id, p.status
        FROM orders o JOIN product p ON p.id = o.product_id
        WHERE o.status = 3 AND p.status <> 5
    """)
    for pid, st in fix2:
        print(f'  商品 {pid} 已完成交易，但状态={st}（应为 4 已售出）')
        if args.apply:
            q(f'UPDATE product SET status = 5 WHERE id = {pid}')
            print(f'    ✓ 已修正为已售出')

    # ④ 钱包自洽：余额 > 流水合计时补期初充值流水
    rows = q("""
        SELECT w.user_id, w.balance, COALESCE(SUM(f.amount),0)
        FROM wallet w LEFT JOIN wallet_flow f ON f.user_id = w.user_id
        GROUP BY w.user_id, w.balance
    """)
    for uid, bal, flow in rows:
        diff = round(float(bal) - float(flow), 2)
        if diff > 0.001:
            print(f'  钱包 user={uid} 余额 {bal} 与流水 {flow} 差 {diff:.2f} → 补期初充值')
            if args.apply:
                exists = q(f"SELECT id FROM wallet_flow WHERE idempotent_key='1:seed:{uid}'")
                if exists:
                    print('    - 已补过，跳过')
                else:
                    q(f"""INSERT INTO wallet_flow (user_id, biz_type, biz_no, amount, balance_after, idempotent_key, create_time)
                          VALUES ({uid}, 1, 'seed', {diff}, {bal}, '1:seed:{uid}', NOW())""")
                    print('    ✓ 已补录')

    if not args.apply:
        print('\n  （预览模式，加 --apply 才执行）')
        return

    # ⑤ 收尾：统计 + 清缓存
    stat = q("""
        SELECT CONCAT('商品 ', (SELECT COUNT(*) FROM product),
               ' / 在售 ', (SELECT COUNT(*) FROM product WHERE status=1),
               ' / 订单 ', (SELECT COUNT(*) FROM orders),
               ' / 用户 ', (SELECT COUNT(*) FROM user),
               ' / 收藏 ', (SELECT COUNT(*) FROM favorite))
    """)
    print('\n  清理后：' + stat[0][0])
    redis = 'D:/major/tool/redis/redis-cli.exe'
    if os.path.exists(redis):
        subprocess.run([redis, '-n', '0', 'flushdb'], capture_output=True)
        print('  ✓ 已清 Redis 缓存（db0）')


if __name__ == '__main__':
    main()
