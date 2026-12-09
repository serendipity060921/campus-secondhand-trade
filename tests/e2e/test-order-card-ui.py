#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
订单卡片 + 结算 + 实时推送 · 界面验证（v0.21）

一次覆盖三件之前没有自动化的事：

  1. **系统卡片**：下单/支付/发货/收货/退款，卡片是否出现在**该看到它的那一方**会话里
  2. **实时推送（WebSocket）**：卖家页面**不刷新**，买家支付后卡片是否自己出现
     （这是 ChatPushService 的唯一真实链路验证，单元测试覆盖不到）
  3. **成交结算**：买家确认收货后，**卖家余额增加订单金额**

前置：后端 + 前端 + 数据库可用；演示账号有余额（不足会自动模拟充值）。
用法：
    python tests/e2e/test-order-card-ui.py
    E2E_BASE=http://127.0.0.1:8092 python tests/e2e/test-order-card-ui.py   # 本地测试库
    python tests/e2e/test-order-card-ui.py                    # 默认 8081（Nginx 部署形态）
退出码：0 全通过；1 有失败。
"""
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
import uuid

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from playwright.sync_api import sync_playwright

# 默认走 Nginx 部署形态（8081），与 CI 一致；本地测试库用 E2E_BASE=http://127.0.0.1:8092 覆盖。
# 之前这里默认写死 8092，导致 CI 上连接被拒绝 —— 不是环境差异，是默认值写错了。
BASE = os.environ.get('E2E_BASE', 'http://127.0.0.1:8081').rstrip('/')
API = BASE + '/api'
BUYER = ('stu_demo', '123456')
SELLER = ('admin', '123456')
SHOT_DIR = pathlib.Path(__file__).resolve().parents[2] / 'docs' / 'story-evidence'

RESULTS = []
CURRENT_PAGE = {}   # 记录当前正在操作的 page，断言失败时用于采集现场


def check(ok, name, detail=''):
    RESULTS.append(dict(name=name, ok=bool(ok), detail=str(detail)))
    print(f'  {"✓" if ok else "✗"} {name}' + (f'  {detail}' if detail else ''))
    if not ok:
        print(f'::error::[{name}] {detail or "断言失败"}')
        dump_context(name)


def dump_context(name):
    """断言失败时把现场打出来 —— CI 上这就是唯一能看到的东西。

    记录：当前页面 URL、页面可见文本（截断）、所有 .order-card 的文案。
    这样即使是 Linux 缺中文字体、WebSocket 慢半拍、或演示库数据不同，
    也能从日志直接判断是哪一类问题。
    """
    pg = CURRENT_PAGE.get('page')
    if pg is None:
        return
    try:
        url = pg.url
        text = ' '.join(pg.inner_text('body').split())[:400]
        cards = card_texts(pg)
        print(f'  ↳ 失败现场[{name}] url={url}')
        print(f'  ↳ 页面文本: {text}')
        print(f'  ↳ 卡片({len(cards)}): ' + ' | '.join(c[:60] for c in cards[-4:]))
        # 同时用 ::error:: 输出，这样即使拿不到完整日志，
        # 也能从 GitHub 的 annotations（检查注解）里读到现场信息。
        print(f'::error::DIAG url={url}')
        print(f'::error::DIAG 页面文本: {text[:300]}')
        print(f'::error::DIAG 卡片: ' + ' | '.join(c[:80] for c in cards[-4:]))
    except Exception as e:  # 诊断本身不能再抛
        print(f'  ↳ 失败现场采集失败: {e}')


def snap(page, name):
    try:
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOT_DIR / f'{name}.png'), full_page=False)
        print(f'    📷 {name}.png')
    except Exception as e:
        print(f'    ⚠️ 截图失败：{str(e)[:50]}')


def http(method, path, body=None, token=None):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {'code': e.code}


def login_api(cred):
    return http('POST', '/user/login', {'username': cred[0], 'password': cred[1]})['data']['token']


def wallet(token):
    return float(http('GET', '/wallet', None, token)['data']['balance'])


def login_ui(page, cred):
    page.goto(f'{BASE}/login', wait_until='domcontentloaded')
    page.get_by_placeholder('请输入用户名').fill(cred[0])
    page.get_by_placeholder('请输入密码').fill(cred[1])
    page.get_by_role('button', name=re.compile(r'登\s*录')).click()
    page.wait_for_url(re.compile(r'/home'), timeout=30000)
    page.wait_for_timeout(1200)


def card_texts(page):
    return [' '.join(t.split('\n')) for t in page.locator('.order-card').all_inner_texts()]


def main():
    print(f'  BASE={BASE} 买家={BUYER[0]} 卖家={SELLER[0]}')   # BASE 与账号：CI 上一眼确认连的是哪个部署形态
    buyer_token = login_api(BUYER)
    seller_token = login_api(SELLER)
    buyer_id = http('GET', '/wallet', None, buyer_token)['data']['userId']
    seller_id = http('GET', '/wallet', None, seller_token)['data']['userId']

    # 余额不足先充值（CI 从干净库起步）
    if wallet(buyer_token) < 500:
        http('POST', '/wallet/recharge', {'amount': 500, 'requestId': f'card-{int(time.time())}'}, buyer_token)

    prods = http('GET', '/product/list?page=1&size=50')['data']['records']
    cands = [p for p in prods if p.get('status') == 1 and p.get('sellerId') == seller_id]
    if not cands:
        # 自给自足：CI 上其他 UI 套件可能已经把演示库的在售商品买光，
        # 这里由卖家自己发一件再下单，避免"找不到商品"就整条套件失败。
        print('  ℹ 演示库没有 admin 的在售商品，现场发布一件用于验证')
        title = f'卡片套件临时商品-{int(time.time())}'
        pub = http('POST', '/product/publish', {
            'title': title,
            'description': '订单卡片套件自建数据，用于验证卡片推送与结算',
            'price': 15.0,
            'categoryId': 8,
            'conditionLevel': 1,
            'tradePlace': '3号宿舍楼下',
            'deliveryType': 1,
            'images': [],
        }, seller_token)
        new_id = (pub.get('data') or {}).get('id')
        if not new_id:
            raise SystemExit(f'  发布临时商品失败：{pub}')
        prods = http('GET', '/product/list?page=1&size=50')['data']['records']
        cands = [p for p in prods if p.get('id') == new_id]
        if not cands:
            raise SystemExit('  临时商品未出现在列表中（可能被机审拦下）')
    prod = sorted(cands, key=lambda x: float(x['price']))[0]
    amount = float(prod['price'])

    seller_before = wallet(seller_token)
    created = http('POST', '/order/create', {'productId': prod['id'], 'deliveryType': 1}, buyer_token)
    order_id = created['data']['id']
    print(f'  准备：订单 #{order_id}「{prod["title"][:14]}」¥{amount}　卖家余额 {seller_before:.2f}')

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.environ.get('PW_CHANNEL', 'msedge') or None, headless=True)
        # 卖家会话先打开并保持，用于验证实时推送
        s_ctx = browser.new_context(locale='zh-CN', viewport={'width': 1440, 'height': 1000})
        sp = s_ctx.new_page(); sp.set_default_timeout(20000)
        CURRENT_PAGE['page'] = sp
        login_ui(sp, SELLER)
        sp.goto(f'{BASE}/chat/{buyer_id}', wait_until='networkidle'); sp.wait_for_timeout(1500)

        cards = card_texts(sp)
        check(any('买家已拍下' in c for c in cards), '卖家会话出现「买家已拍下，待付款」卡片', f'共 {len(cards)} 张')
        check(not any('去收货' in c for c in cards), '★ 卖家看不到「去收货」（BUG-30 回归）')
        snap(sp, 'US-ORDER-16-S1-卖家收到待付款卡片')

        # ---------- 实时推送：买家支付后，卖家页面不刷新 ----------
        pay = http('POST', '/payment/pay', {'orderId': order_id, 'requestId': str(uuid.uuid4())}, buyer_token)
        check(pay.get('code') == 200, '买家支付成功', f'code={pay.get("code")}')

        appeared = False
        for _ in range(12):   # 最多等 ~6 秒，不刷新页面
            sp.wait_for_timeout(500)
            if any('买家已付款' in c for c in card_texts(sp)):
                appeared = True
                break
        check(appeared, '★ 卖家页面未刷新即收到「买家已付款」卡片（WebSocket 实时推送）')
        btns = [t.strip() for t in sp.locator('.order-card-btn').all_inner_texts()]
        check('去发货' in btns, '卡片带「去发货」按钮', str(btns))
        snap(sp, 'US-ORDER-16-S2-实时收到待发货卡片')

        # 点按钮应跳订单详情
        if '去发货' in btns:
            sp.locator('.order-card-btn').filter(has_text='去发货').last.click()
            sp.wait_for_timeout(2000)
            check(f'/orders/{order_id}' in sp.url, '点「去发货」跳到该订单详情', sp.url.split(BASE)[-1])

        # ---------- 卖家发货 → 买家实时收到「去收货」 ----------
        b_ctx = browser.new_context(locale='zh-CN', viewport={'width': 1440, 'height': 1000})
        bp = b_ctx.new_page(); bp.set_default_timeout(20000)
        CURRENT_PAGE['page'] = bp
        login_ui(bp, BUYER)
        bp.goto(f'{BASE}/chat/{seller_id}', wait_until='networkidle'); bp.wait_for_timeout(1200)

        deliver = http('PUT', '/order/status', {'orderId': order_id, 'status': 2}, seller_token)
        check(deliver.get('code') == 200, '卖家确认发货', f'code={deliver.get("code")}')

        got_receive = False
        for _ in range(12):
            bp.wait_for_timeout(500)
            if any('卖家已发货' in c for c in card_texts(bp)):
                got_receive = True
                break
        check(got_receive, '★ 买家页面未刷新即收到「卖家已发货」卡片')
        snap(bp, 'US-ORDER-16-S3-买家实时收到去收货')

        # ---------- 买家收货 → 结算给卖家 ----------
        finish = http('PUT', '/order/status', {'orderId': order_id, 'status': 3}, buyer_token)
        check(finish.get('code') == 200, '买家确认收货', f'code={finish.get("code")}')
        seller_after = wallet(seller_token)
        check(abs(seller_after - seller_before - amount) < 0.01,
              '★ 成交后卖家余额增加订单金额（结算）',
              f'{seller_before:.2f} → {seller_after:.2f}（应 +{amount}）')

        # 注意：刚才点「去发货」把卖家页面带到了订单详情，断言卡片前要先回到会话页
        sp.goto(f'{BASE}/chat/{buyer_id}', wait_until='networkidle')
        sp.wait_for_timeout(1500)
        check(any('交易成功' in c for c in card_texts(sp)),
              '卖家会话出现「交易成功」卡片（该卡片只发给"另一方"，触发者是买家）')
        snap(sp, 'US-ORDER-16-S4-交易成功与结算')

        browser.close()

    ok = sum(1 for r in RESULTS if r['ok'])
    total = len(RESULTS)
    print(f'\n  === 通过 {ok} / {total} ===')
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'order-card-ui-result.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(dict(base=BASE, passed=ok, total=total, results=RESULTS,
                       generated_at=time.strftime('%Y-%m-%d %H:%M:%S')), f, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


def _run_with_diagnostics():
    """入口包装：任何未捕获异常都先打出现场，再按失败退出。

    CI 上这条套件红了但日志只有 step 名，说明失败发生在断言之前的准备阶段
    （登录 / 充值 / 找商品 / 下单）。这里把异常连同接口返回与页面状态一起打出来，
    并且用 ::error:: 输出，便于从 GitHub 注解里直接读到。
    """
    import traceback

    try:
        return main()
    except SystemExit as e:                      # 准备阶段的 SystemExit（我们自己抛的）
        msg = str(e.code if e.code is not None else e)
        print(f'::error::DIAG-EXC 准备阶段退出: {msg}')
        print(f'::error::DIAG-EXC BASE={BASE} BUYER={BUYER[0]} SELLER={SELLER[0]}')
        raise
    except Exception as e:
        tb = traceback.format_exc()
        print(f'::error::DIAG-EXC {type(e).__name__}: {e}')
        print(f'::error::DIAG-EXC BASE={BASE}')
        for line in tb.strip().split('\n')[-12:]:
            print(f'::error::DIAG-EXC {line}')
        try:
            pg = CURRENT_PAGE.get('page')
            if pg is not None:
                print(f'::error::DIAG-EXC url={pg.url}')
                print('::error::DIAG-EXC 页面文本: ' + ' '.join(pg.inner_text("body").split())[:300])
                print('::error::DIAG-EXC 卡片: ' + ' | '.join(c[:70] for c in card_texts(pg)[-3:]))
        except Exception:
            pass
        raise


if __name__ == '__main__':
    sys.exit(_run_with_diagnostics())
