#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模拟支付·界面验证（v0.20）

验证"支付这条路，用户真的走得通"，而不只是接口能返回 200：

  1. 用 API 让买家对「卖家的在售商品」下单 → 得到一笔「待付款」订单
  2. 买家打开订单详情 → 断言：状态「待付款」、按钮「去支付 + 取消订单」、顶栏有余额
  3. 点「去支付」→ 确认 → 断言：状态变「待发货」、按钮变「申请退款」、**顶栏余额变少**
  4. 卖家登录同一订单 → 断言有「确认发货」，点掉 → 状态变「待收货」
  5. 卖家「申请退款」→ 断言：状态变「已退款」、**余额回到原值**（钱真的退回去了）

每一步都落截图到 docs/story-evidence/。

前置：后端 + 前端 + 数据库可用；演示账号有模拟余额（种子脚本预置 500）。
用法：
    python tests/e2e/test-payment-ui.py                      # 默认打 8081（演示库）
    E2E_BASE=http://127.0.0.1:8092 python tests/e2e/test-payment-ui.py   # 打测试库
退出码：0 全通过；1 有失败。
"""
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from playwright.sync_api import sync_playwright

BASE = os.environ.get('E2E_BASE', 'http://127.0.0.1:8081').rstrip('/')
API = BASE + '/api'
BUYER = ('stu_demo', '123456')
SELLER = ('admin', '123456')   # 选 admin 出售的商品，方便切换卖家视角
SHOT_DIR = pathlib.Path(__file__).resolve().parents[2] / 'docs' / 'story-evidence'

results = []


def check(ok, name, detail=''):
    results.append({'name': name, 'ok': ok, 'detail': detail})
    print(f'  {"✓" if ok else "✗"} {name}' + (f'  {detail}' if detail else ''))
    if not ok:
        print(f'::error::[{name}] {detail or "断言失败"}')


def snap(page, name, note=''):
    try:
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        p = SHOT_DIR / f'{name}.png'
        page.screenshot(path=str(p), full_page=True)
        print(f'    📷 {name}.png  {p.stat().st_size // 1024} KB' + (f'  {note}' if note else ''))
    except Exception as e:
        print(f'    ⚠️ 截图失败 {name}: {str(e)[:60]}')


# ---------------- API 辅助 ----------------

def api(path, method='GET', token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        return json.loads(urllib.request.urlopen(req, timeout=20).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode())


def login_api(cred):
    return api('/user/login', 'POST', body={'username': cred[0], 'password': cred[1]})['data']['token']


def pick_near_seller_product():
    """挑一件卖家是 admin、且价格较低的待售商品（够演示、也不至于余额不足）"""
    records = api('/product/list?page=1&size=20')['data']['records']
    cands = [p for p in records if p.get('sellerId') == 1 and p.get('status') == 1]
    if not cands:
        raise SystemExit('  找不到 admin 的在售商品，无法创建订单')
    return sorted(cands, key=lambda x: float(x['price']))[0]


# ---------------- 浏览器辅助 ----------------

def login(page, cred):
    page.goto(f'{BASE}/login', wait_until='domcontentloaded')
    page.get_by_placeholder('请输入用户名').fill(cred[0])
    page.get_by_placeholder('请输入密码').fill(cred[1])
    page.get_by_role('button', name=re.compile(r'登\s*录')).click()
    page.wait_for_url(re.compile(r'/home'), timeout=30000)
    page.wait_for_timeout(1200)


def open_order(page, order_id):
    page.goto(f'{BASE}/orders/{order_id}', wait_until='domcontentloaded')
    page.wait_for_load_state('networkidle', timeout=15000)
    page.wait_for_timeout(900)


def click_confirm(page, texts=('确认', '确定')):
    for t in texts:
        btn = page.locator('.el-message-box__btns button:visible').filter(has_text=t)
        if btn.count():
            btn.first.click()
            page.wait_for_timeout(600)
            return True
    return False


def visible_actions(page):
    names = ('去支付', '取消订单', '确认发货', '确认收货', '申请退款')
    got = [t.strip() for t in page.locator('button:visible').all_inner_texts()]
    return [g for g in got if g in names]


def balance_text(page):
    chip = page.locator('.wallet-chip').first
    if not chip.count():
        return None
    txt = ' '.join(chip.inner_text().split())
    m = re.search(r'([\d.]+)', txt)
    return float(m.group(1)) if m else None


def main():
    buyer_token = login_api(BUYER)
    # CI 环境从干净库开始，演示账号余额可能是 0 —— 自己充够再测，
    # 这样套件不依赖"种子脚本预置余额"这一前提（也就不会因为数据准备而红）。
    wallet_now = float(api('/wallet', token=buyer_token)['data']['balance'])
    if wallet_now < 200:
        api('/wallet/recharge', 'POST', buyer_token,
            {'amount': 200, 'requestId': f'e2e-{int(__import__("time").time())}'})
        wallet_now = float(api('/wallet', token=buyer_token)['data']['balance'])
        print(f'  （余额不足，已自动模拟充值到 ¥{wallet_now:.2f}）')
    wallet_before = wallet_now
    prod = pick_near_seller_product()
    created = api('/order/create', 'POST', buyer_token,
                  {'productId': prod['id'], 'deliveryType': 1, 'tradePlace': '图书馆门口'})
    if created.get('code') != 200:
        raise SystemExit(f'  下单失败：{created}')
    order_id = created['data']['id']
    amount = float(prod['price'])
    print(f'  准备：商品 #{prod["id"]}「{prod["title"][:16]}」¥{amount}　订单 #{order_id}　'
          f'买家余额 ¥{wallet_before:.2f}')

    with sync_playwright() as pw:
        # CI 里没有系统 Edge，PW_CHANNEL 置空时用 Playwright 自带 Chromium；
        # 本地默认走系统 Edge（不额外下载浏览器）。
        channel = os.environ.get('PW_CHANNEL', 'msedge') or None
        browser = pw.chromium.launch(channel=channel, headless=True)
        ctx = browser.new_context(locale='zh-CN', viewport={'width': 1440, 'height': 1000})
        page = ctx.new_page()
        page.set_default_timeout(20000)

        # ---------- 买家：待付款 ----------
        login(page, BUYER)
        shown = balance_text(page)
        check(shown is not None, '顶栏显示模拟支付余额', f'¥{shown}')
        check(shown is not None and abs(shown - wallet_before) < 0.01,
              '顶栏余额与接口一致', f'界面 {shown} / 接口 {wallet_before}')

        open_order(page, order_id)
        body = page.inner_text('body')
        acts = visible_actions(page)
        check('待付款' in body, '订单初始状态为「待付款」')
        check('去支付' in acts, '买家能看到「去支付」', str(acts))
        check('取消订单' in acts, '待付款可取消', str(acts))
        check('确认发货' not in acts, '★ 买家看不到卖家动作（越权防护）', str(acts))
        snap(page, 'US-ORDER-12-S1-待付款')

        # ---------- 支付 ----------
        page.locator('button:visible').filter(has_text='去支付').first.click()
        page.wait_for_timeout(700)
        click_confirm(page)
        page.wait_for_timeout(2500)
        body = page.inner_text('body')
        acts = visible_actions(page)
        shown = balance_text(page)
        check('待发货' in body, '★ 支付后状态变为「待发货」')
        check('申请退款' in acts, '★ 待发货阶段出现「申请退款」', str(acts))
        check('去支付' not in acts, '支付后不再显示「去支付」', str(acts))
        check(shown is not None and shown < wallet_before - amount + 0.01,
              '★ 顶栏余额扣减了本次金额', f'{wallet_before} → {shown}（应减 {amount}）')
        snap(page, 'US-ORDER-12-S2-支付后待发货', '余额已扣减')

        order = api(f'/order/{order_id}', token=buyer_token)['data']
        check(order['status'] == 1, '后端订单状态 = 1 待发货', f'status={order["status"]}')
        check(order.get('payType') == 1, '后端记录支付方式 = 1 模拟支付', f'payType={order.get("payType")}')
        check(bool(order.get('payTime')), '后端记录支付时间', str(order.get('payTime'))[:19])

        # ---------- 卖家：确认发货 ----------
        seller_page = ctx.new_page()
        seller_page.set_default_timeout(20000)
        login(seller_page, SELLER)
        open_order(seller_page, order_id)
        acts = visible_actions(seller_page)
        check('确认发货' in acts, '卖家能看到「确认发货」', str(acts))
        check('去支付' not in acts, '★ 卖家看不到「去支付」（不能替买家付款）', str(acts))
        snap(seller_page, 'US-ORDER-12-S3-卖家待发货')

        seller_page.locator('button:visible').filter(has_text='确认发货').first.click()
        seller_page.wait_for_timeout(700)
        click_confirm(seller_page)
        seller_page.wait_for_timeout(2200)
        body = seller_page.inner_text('body')
        check('待收货' in body, '★ 确认发货后状态变为「待收货」')
        snap(seller_page, 'US-ORDER-12-S4-待收货')

        # ---------- 退款：钱要真的回去 ----------
        seller_page.locator('button:visible').filter(has_text='申请退款').first.click()
        seller_page.wait_for_timeout(800)
        click_confirm(seller_page)
        seller_page.wait_for_timeout(2600)
        body = seller_page.inner_text('body')
        check('已退款' in body, '★ 退款后状态变为「已退款」')

        wallet_after = float(api('/wallet', token=buyer_token)['data']['balance'])
        check(abs(wallet_after - wallet_before) < 0.01,
              '★ 退款后买家余额回到原值', f'{wallet_before:.2f} → {wallet_after:.2f}')
        order = api(f'/order/{order_id}', token=buyer_token)['data']
        check(order['status'] == 5, '后端订单状态 = 5 已退款', f'status={order["status"]}')
        snap(seller_page, 'US-ORDER-12-S5-已退款')

        browser.close()

    passed = sum(1 for r in results if r['ok'])
    total = len(results)
    print(f'\n  === 通过 {passed} / {total} ===')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
