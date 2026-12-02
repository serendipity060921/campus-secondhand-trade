#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资金接口安全测试（C2 补充，v0.21）

为什么单独一组：钱包与支付是**钱**相关接口，除了业务正确性，还必须守住四条安全边界 ——

  一、认证     —— 未登录一律 401，不能靠"没传参数"绕过
  二、越权     —— 只能操作**自己**的订单与钱包（横向越权返回 6004）
  三、金额校验 —— 负数 / 零 / 超上限 / 非数字，一律拒绝（7002）
  四、限流     —— 连续请求触发 429，防止脚本刷支付

全部针对**部署形态**实测（默认打测试库 8082，避免污染演示数据）：
    python tests/security/test-payment-security.py
    WEB_BASE=http://127.0.0.1:8081 python tests/security/test-payment-security.py

结果写入同目录 payment-security-result.json（供测试用例表统计）。
"""
import json
import os
import time
import urllib.error
import urllib.request
import uuid

WEB = os.environ.get('WEB_BASE', 'http://127.0.0.1:8082').rstrip('/')

BUYER = ('stu_test01', 'abc12345')  # 专用付款人（与并发/界面用例的 stu_demo 分开，避免互相占满限流额度）
OTHER = ('admin', '123456')        # 越权对照账号（既不是买家也不是卖家）
ADMIN = ('admin', '123456')
DEMO = ('stu_demo', '123456')         # 多数商品的卖家

RESULTS = []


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
    body = resp[1]
    return body.get('code') if isinstance(body, dict) else None


def case(sid, group, name, ok, detail=''):
    RESULTS.append(dict(id=sid, group=group, name=name, ok=bool(ok), detail=str(detail)))
    print(f"  {'✓' if ok else '✗'} {sid:<4} {name}" + (f"    {detail}" if detail else ''))
    if not ok:
        # GitHub Actions 会把 ::error:: 渲染成注解 —— 看不到日志时这是唯一能拿到失败原因的通道
        print(f'::error::[{sid}] {name} {detail}')
    return bool(ok)


def wallet(token):
    r = http('GET', '/api/wallet', None, token)
    return float((r[1].get('data') or {}).get('balance') or 0)


def token_of(cred):
    r = http('POST', '/api/user/login', {'username': cred[0], 'password': cred[1]})
    return (r[1].get('data') or {}).get('token') if isinstance(r[1], dict) else None


def main():
    print('=' * 100)
    print(f'  资金接口安全测试  base={WEB}')
    print('=' * 100)

    buyer = token_of(BUYER)
    admin = token_of(ADMIN)
    demo = token_of(DEMO)
    if not (buyer and admin and demo):
        print('  ✗ 账号登录失败，无法继续')
        return 1

    buyer_id = (http('GET', '/api/wallet', None, buyer)[1].get('data') or {}).get('userId')
    # 选一件"卖家不是付款人"的在售商品，再把"既非买家、也非该商品卖家"的账号当越权对照
    prods = http('GET', '/api/product/list?page=1&size=50')[1]['data']['records']
    cands = [x for x in prods if x.get('status') == 1 and x.get('sellerId') != buyer_id]
    if not cands:
        print('  ✗ 找不到合适的在售商品（卖家不能是付款人）')
        return 1
    prod = sorted(cands, key=lambda x: float(x['price']))[0]
    seller_id = prod.get('sellerId')
    if seller_id == 1:
        other, other_name = demo, 'stu_demo'
    else:
        other, other_name = admin, 'admin'
    other_id = (http('GET', '/api/wallet', None, other)[1].get('data') or {}).get('userId')
    print(f'  准备：越权对照账号={other_name}(id={other_id})，商品卖家 id={seller_id}')

    # CI 从干净库起步，钱包余额为 0 —— 先充够钱，否则 P14/P15 会因"余额不足 7001"假失败
    if wallet(buyer) < 200:
        http('POST', '/api/wallet/recharge',
             {'amount': 500, 'requestId': f'sec-topup-{int(time.time())}'}, buyer)
        print(f'  余额不足，已模拟充值 → ¥{wallet(buyer):.2f}')

    created = http('POST', '/api/order/create', {'productId': prod['id'], 'deliveryType': 1}, buyer)
    order_id = (created[1].get('data') or {}).get('id')
    print(f'  准备：订单 #{order_id}（商品「{prod["title"][:14]}」¥{prod["price"]}）\n')

    # ---------------- 一、认证 ----------------
    print('  ── 一、未登录必须 401 ──')
    case('P1', '认证', '未登录查余额 → 401',
         code_of(http('GET', '/api/wallet')) == 401,
         f'code={code_of(http("GET", "/api/wallet"))}')
    case('P2', '认证', '未登录支付 → 401',
         code_of(http('POST', '/api/payment/pay', {'orderId': order_id, 'requestId': 'p2'})) == 401)
    case('P3', '认证', '未登录退款 → 401',
         code_of(http('POST', '/api/payment/refund', {'orderId': order_id})) == 401)
    case('P4', '认证', '未登录充值 → 401',
         code_of(http('POST', '/api/wallet/recharge', {'amount': 10, 'requestId': 'p4'})) == 401)

    # ---------------- 二、越权 ----------------
    print('  ── 二、横向越权（只能动自己的订单）──')
    r = http('POST', '/api/payment/pay', {'orderId': order_id, 'requestId': str(uuid.uuid4())}, other)
    case('P5', '越权', '他人订单支付 → 6004（不是自己的单不能付）',
         code_of(r) == 6004, f'code={code_of(r)}')

    r = http('POST', '/api/payment/refund', {'orderId': order_id}, other)
    case('P6', '越权', '他人订单退款 → 6004',
         code_of(r) == 6004, f'code={code_of(r)}')

    r = http('POST', '/api/payment/pay', {'orderId': 999999, 'requestId': str(uuid.uuid4())}, buyer)
    case('P7', '越权', '不存在的订单 → 6003（订单不存在，不会创建支付单）',
         code_of(r) == 6003, f'code={code_of(r)}')

    r = http('GET', '/api/wallet', None, buyer)
    me_id = (r[1].get('data') or {}).get('userId')
    case('P8', '越权', '查余额只能查自己（接口无 userId 参数，天然不可越权）',
         code_of(r) == 200 and me_id is not None, f'userId={me_id}')

    # ---------------- 三、金额校验 ----------------
    print('  ── 三、充值金额校验 ──')
    for sid, amount, label in (
        ('P9', -100, '负数'),
        ('P10', 0, '零'),
        ('P11', 1001, '超过上限 1000'),
        ('P12', 99999999, '超大金额'),
    ):
        r = http('POST', '/api/wallet/recharge', {'amount': amount, 'requestId': str(uuid.uuid4())}, buyer)
        case(sid, '金额校验', f'充值{label}（{amount}）被拒绝（参数校验 400 或业务码 7002）',
             code_of(r) in (400, 7002), f'code={code_of(r)}')

    r = http('POST', '/api/wallet/recharge', {'amount': 'abc', 'requestId': str(uuid.uuid4())}, buyer)
    case('P13', '金额校验', '充值金额为字符串 → 400/7002 拒绝',
         code_of(r) in (400, 7002), f'code={code_of(r)}')

    # ---------------- 四、重复支付与限流 ----------------
    print('  ── 四、重复支付与限流 ──')
    r1 = http('POST', '/api/payment/pay', {'orderId': order_id, 'requestId': str(uuid.uuid4())}, buyer)
    r2 = http('POST', '/api/payment/pay', {'orderId': order_id, 'requestId': str(uuid.uuid4())}, buyer)
    case('P14', '重复支付', '首次支付成功',
         code_of(r1) == 200, f'code={code_of(r1)}')
    case('P15', '重复支付', '★ 二次支付被拒绝（6005/6007，不会重复扣款）',
         code_of(r2) in (6005, 6007), f'code={code_of(r2)}')

    # 用例收尾：把这笔已支付订单退款 → 商品回到在售、钱退回买家，保证本套件可重复执行
    http('POST', '/api/payment/refund', {'orderId': order_id, 'reason': '安全用例回收'}, buyer)

    # 限流是"每用户 10 次 / 5 分钟"。这条用例放在**最后**、用**付款人本人**来打，
    # 因为它是本套件里唯一会占满额度的用例；前面所有用例都已完成，不会再被 429 影响。
    codes = []
    for i in range(12):
        r = http('POST', '/api/payment/pay',
                 {'orderId': 999999, 'requestId': f'rl-{int(time.time())}-{i}'}, buyer)
        codes.append(code_of(r))
    case('P16', '限流', '★ 连续 12 次支付触发限流（出现 429）',
         429 in codes, f'序列={codes[-4:]}')

    # ---------------- 汇总 ----------------
    ok = sum(1 for x in RESULTS if x['ok'])
    total = len(RESULTS)
    print('\n' + '=' * 100)
    print(f'  资金接口安全测试：{ok}/{total} 通过' + ('  ✅ 全部通过' if ok == total else '  ⚠ 存在未通过项'))
    groups = {}
    for x in RESULTS:
        g = groups.setdefault(x['group'], [0, 0])
        g[1] += 1
        if x['ok']:
            g[0] += 1
    for g, (o, t) in groups.items():
        print(f'    {g:<10} {o}/{t}' + ('' if o == t else '   ← 需关注'))
    print('=' * 100)

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'payment-security-result.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(dict(base=WEB, passed=ok, total=total, results=RESULTS,
                       generated_at=time.strftime('%Y-%m-%d %H:%M:%S')), f,
                  ensure_ascii=False, indent=1)
    print(f'  结果已保存：{out}')
    return 0 if ok == total else 1


if __name__ == '__main__':
    raise SystemExit(main())
