#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""空白页排查 v2：完全用「点」的方式走一遍（模拟真实用户），捕获每次跳转后的内容与报错"""
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright  # noqa: E402

B = 'http://127.0.0.1:8092'


def core_len(p):
    t = ' '.join(p.inner_text('body').split())
    for fixed in ('校园二手交易平台', '首页', '发布商品', '我的商品', '消息', '订单', '个人中心', '余额'):
        t = t.replace(fixed, '')
    return len(t.strip())


with sync_playwright() as pw:
    b = pw.chromium.launch(channel='msedge', headless=True)
    ctx = b.new_context(locale='zh-CN', viewport={'width': 1440, 'height': 1000})
    p = ctx.new_page(); p.set_default_timeout(15000)
    errs = []
    p.on('pageerror', lambda e: errs.append(f'{p.url.split(B)[-1]} :: {str(e)[:70]}'))
    p.on('console', lambda m: errs.append(f'{p.url.split(B)[-1]} :: c:{m.text[:70]}')
         if m.type == 'error' and 'WebSocket' not in m.text else None)

    p.goto(B + '/login', wait_until='domcontentloaded')
    p.get_by_placeholder('请输入用户名').fill('stu_demo')
    p.get_by_placeholder('请输入密码').fill('123456')
    p.get_by_role('button', name=re.compile(r'登\s*录')).click()
    p.wait_for_url(re.compile('/home'), timeout=20000)
    p.wait_for_timeout(800)

    steps = []

    def record(label):
        p.wait_for_timeout(900)
        n = core_len(p)
        steps.append((label, p.url.split(B)[-1], n))
        mark = '空白 ✗' if n < 40 else '正常 ✓'
        print(f'  {label:22s} {p.url.split(B)[-1]:24s} 内容={n:<5} {mark}')

    record('登录后首页')

    # 顶栏导航逐个点
    for label in ('发布商品', '我的商品', '消息', '订单', '个人中心', '首页'):
        el = p.locator('.nav-menu .el-menu-item').filter(has_text=label)
        if el.count():
            el.first.click()
            record(f'点导航「{label}」')

    # 首页商品卡片 → 详情 → 返回
    p.goto(B + '/product/list', wait_until='networkidle'); p.wait_for_timeout(800)
    cards = p.locator('.catalogue-card, .product-card, .card')
    print(f'  目录页可点卡片: {cards.count()}')
    if cards.count():
        cards.first.click(); record('点第一张卡片')
        back = p.locator('text=返回商品列表')
        if back.count():
            back.first.click(); record('点「返回商品列表」')

    # 商品详情 → 私聊卖家
    p.goto(B + '/product/3', wait_until='networkidle'); p.wait_for_timeout(700)
    chat_btn = p.locator('button:visible').filter(has_text='私聊卖家')
    if chat_btn.count():
        chat_btn.first.click(); record('详情点「私聊卖家」')

    # 订单 tab 切换
    p.goto(B + '/orders/bought', wait_until='networkidle'); p.wait_for_timeout(800)
    for tab in ('待付款', '待发货', '待收货', '已完成', '已取消'):
        t = p.locator('.el-tabs__item').filter(has_text=tab)
        if t.count():
            t.first.click(); record(f'订单切「{tab}」')

    # 个人中心 → 编辑资料
    p.goto(B + '/profile', wait_until='networkidle'); p.wait_for_timeout(700)
    edit = p.locator('a,button').filter(has_text='编辑')
    if edit.count():
        edit.first.click(); record('个人中心点「编辑」')

    print()
    blanks = [s for s in steps if s[2] < 40]
    print(f'  === 共 {len(steps)} 次跳转，空白 {len(blanks)} 次 ===')
    for label, url, n in blanks:
        print(f'    ✗ {label} → {url}（内容 {n}）')
    print('  === 捕获到的错误 ===')
    for e in errs[:8]:
        print('    ' + e)
    if not errs:
        print('    无 ✓')
    b.close()
