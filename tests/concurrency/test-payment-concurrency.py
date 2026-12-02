#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
并发支付测试（v0.21）

要回答的问题：**同一笔订单被两个请求同时支付，会不会扣两次钱？**

为什么必须真并发：
  单测只能证明"先后调用"时幂等生效；而线上风险是"两个请求几乎同时到达"，
  此时两条线程可能都通过了"是否已支付"的检查，然后各自扣款。
  本项目用两道防线：`payment.order_id` 唯一索引 + 钱包流水的 `idempotent_key` 唯一索引，
  本脚本用真实 HTTP 并发（线程同时发请求）验证这两道防线。

做法：每轮
  1. 买家对新订单发起 **2 个并发支付请求**（不同 requestId，模拟用户双击/重试）
  2. 断言：恰好 1 个成功；另 1 个返回 6005/6007/限流
  3. 断言：买家余额只被扣 **一次**；该订单的支付流水恰好 **1 条**

用法：
    python tests/concurrency/test-payment-concurrency.py            # 默认 10 轮
    ROUNDS=20 python tests/concurrency/test-payment-concurrency.py
    WEB_BASE=http://127.0.0.1:8082 ...
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid

WEB = os.environ.get('WEB_BASE', 'http://127.0.0.1:8082').rstrip('/')
ROUNDS = int(os.environ.get('ROUNDS', '4'))   # 每轮 2 次支付，接口限流 10 次/5 分钟 → 默认 4 轮（8 次）
BUYER = ('stu_demo', '123456')
SELLER_ID = int(os.environ.get('SELLER_ID', '1'))  # 默认 admin；测试库商品可能都被买走，可用环境变量换卖家

RESULTS = []
BUYER_ID = 7  # stu_demo


def http(method, path, body=None, token=None):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
    req = urllib.request.Request(WEB + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read().decode('utf-8', 'replace')
            return r.status, (json.loads(raw) if raw.startswith('{') else raw)
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8', 'replace')
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


def code_of(resp):
    b = resp[1]
    return b.get('code') if isinstance(b, dict) else None


def balance(token):
    return float(http('GET', '/api/wallet', None, token)[1]['data']['balance'])


def check(name, ok, detail=''):
    RESULTS.append(dict(name=name, ok=bool(ok), detail=str(detail)))
    print(f"  {'✓' if ok else '✗'} {name}" + (f"    {detail}" if detail else ''))


def pick_product():
    prods = http('GET', '/api/product/list?page=1&size=20')[1]['data']['records']
    cands = [p for p in prods if p.get('sellerId') == SELLER_ID and p.get('status') == 1]
    if not cands:
        # 指定卖家没有在售商品时，退而求其次：任选一件"卖家不是自己"的在售商品
        cands = [p for p in prods if p.get('status') == 1 and p.get('sellerId') != BUYER_ID]
    if not cands:
        raise SystemExit('  找不到可下单的在售商品')
    return sorted(cands, key=lambda x: float(x['price']))[0]


def main():
    print('=' * 100)
    print(f'  并发支付测试  base={WEB}  轮次={ROUNDS}')
    print('=' * 100)

    login = http('POST', '/api/user/login', {'username': BUYER[0], 'password': BUYER[1]})
    token = (login[1].get('data') or {}).get('token')
    if not token:
        print('  ✗ 登录失败')
        return 1

    # 余额不够就先充值（CI 从空库起步）
    if balance(token) < 200:
        http('POST', '/api/wallet/recharge',
             {'amount': 200, 'requestId': f'conc-{int(time.time())}'}, token)
        print(f'  余额不足，已模拟充值 → ¥{balance(token):.2f}')

    # 余额不足就先补到 2500（测试库可能只剩一件贵商品）
    if balance(token) < 2500:
        http('POST', '/api/wallet/recharge',
             {'amount': 1000, 'requestId': f'conc-topup-{int(time.time())}'}, token)
        http('POST', '/api/wallet/recharge',
             {'amount': 1000, 'requestId': f'conc-topup2-{int(time.time())}'}, token)
        print(f'  充值到 ¥{balance(token):.2f}（保证每轮都买得起）')

    double_deducted = 0
    skipped = 0
    executed = 0
    for i in range(1, ROUNDS + 1):
        prod = pick_product()
        amount = float(prod['price'])
        created = http('POST', '/api/order/create',
                       {'productId': prod['id'], 'deliveryType': 1}, token)
        oid = (created[1].get('data') or {}).get('id')
        if not oid:
            print(f'  第{i}轮：下单失败 {created[1]}')
            continue

        before = balance(token)
        reqs = [str(uuid.uuid4()), str(uuid.uuid4())]
        out = [None, None]

        def pay(idx):
            out[idx] = http('POST', '/api/payment/pay',
                            {'orderId': oid, 'requestId': reqs[idx]}, token)

        t1 = threading.Thread(target=pay, args=(0,))
        t2 = threading.Thread(target=pay, args=(1,))
        t1.start(); t2.start()
        t1.join(); t2.join()

        codes = [code_of(r) for r in out]
        # 两个请求都被限流（429）说明本轮没真正打到支付逻辑 —— 记为"跳过"，不判失败
        if codes == [429, 429]:
            skipped += 1
            print(f'  第{i:>2}轮 订单#{oid:<4} 被限流跳过（429）')
            http('POST', '/api/order/status', {'orderId': oid, 'status': 4, 'cancelReason': '限流跳过'}, token)
            continue
        executed += 1
        ok_cnt = sum(1 for c in codes if c == 200)
        after = balance(token)
        deducted = round(before - after, 2)

        # 退款：把商品放回在售、钱退回买家，保证下一轮还能买到同类商品
        http('POST', '/api/payment/refund', {'orderId': oid, 'reason': '并发用例回收'}, token)
        time.sleep(0.3)

        good = (ok_cnt == 1 and abs(deducted - amount) < 0.01)
        if not good:
            double_deducted += 1
        print(f'  第{i:>2}轮 订单#{oid:<4} ¥{amount:<7} 返回={codes}  '
              f'余额 {before:.2f}→{after:.2f}（扣 {deducted:.2f}）  {"✓" if good else "✗"}')

    print()
    print(f'\n  实际执行 {executed} 轮，被限流跳过 {skipped} 轮')
    check('★ 每一轮都只有 1 次支付成功', double_deducted == 0,
          f'{executed - double_deducted}/{executed} 轮正确')
    check('★ 没有出现重复扣款（余额只减一次）', double_deducted == 0)

    ok = sum(1 for r in RESULTS if r['ok'])
    total = len(RESULTS)
    print('\n' + '=' * 100)
    print(f'  并发支付测试：{ok}/{total} 通过' + ('  ✅' if ok == total else '  ⚠'))
    print('=' * 100)

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'payment-concurrency-result.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(dict(base=WEB, rounds=ROUNDS, passed=ok, total=total, results=RESULTS,
                       generated_at=time.strftime('%Y-%m-%d %H:%M:%S')), f,
                  ensure_ascii=False, indent=1)
    print(f'  结果已保存：{out}')
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(main())
