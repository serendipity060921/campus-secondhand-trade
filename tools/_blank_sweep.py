#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""空白页排查：逐个访问/点击主要页面，记录内容长度、控制台错误、失败请求"""
import json
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = 'http://127.0.0.1:8092'

ROUTES = [
    '/home', '/product/list', '/product/mine', '/product/publish',
    '/messages', '/chat/1', '/orders/bought', '/orders/sold',
    '/profile', '/profile/edit', '/seller/1', '/seller/5',
    '/product/3', '/product/5', '/product/262', '/search?keyword=教材',
    '/admin', '/admin/product', '/admin/user', '/admin/report',
]

results = []


def check(page, label, url):
    errs, bad = [], []
    page.on('pageerror', lambda e: errs.append(str(e)[:90]))
    page.on('console', lambda m: errs.append('c:' + m.text[:80]) if m.type == 'error' and 'WebSocket' not in m.text else None)
    page.on('response', lambda r: bad.append(f'{r.status} {r.url.split("/")[-1][:26]}') if r.status >= 400 else None)
    page.goto(BASE + url, wait_until='networkidle', timeout=25000)
    page.wait_for_timeout(900)
    body = ' '.join(page.inner_text('body').split())
    # 去掉固定顶栏/页脚，估算"内容区"长度
    core = (body.replace('校园二手交易平台', '')
                .replace('首页 发布商品 我的商品 消息 订单', '')
                .replace('个人中心 余额', ''))
    results.append((label, url, len(core), errs[:2], bad[:2]))
    print(f'  {label:16s} {url:26s} 内容={len(core):<5} '
          f'{"空白 ✗" if len(core) < 60 else "正常 ✓"}'
          + (f'  错误={errs[:1]}' if errs else '')
          + (f'  失败={bad[:1]}' if bad else ''))


with sync_playwright() as pw:
    b = pw.chromium.launch(channel='msedge', headless=True)

    print('  === 未登录 ===')
    ctx = b.new_context(locale='zh-CN', viewport={'width': 1440, 'height': 1000})
    p = ctx.new_page(); p.set_default_timeout(15000)
    for r in ('/home', '/product/list', '/product/3', '/seller/1', '/login'):
        check(p, '未登录', r)
    ctx.close()

    print('\n  === 学生 stu_demo ===')
    ctx = b.new_context(locale='zh-CN', viewport={'width': 1440, 'height': 1000})
    p = ctx.new_page(); p.set_default_timeout(15000)
    p.goto(BASE + '/login', wait_until='domcontentloaded')
    p.get_by_placeholder('请输入用户名').fill('stu_demo')
    p.get_by_placeholder('请输入密码').fill('123456')
    p.get_by_role('button', name=re.compile(r'登\s*录')).click()
    p.wait_for_url(re.compile('/home'), timeout=20000); p.wait_for_timeout(700)
    for r in ROUTES:
        check(p, 'stu_demo', r)
    ctx.close()

    print('\n  === 管理员 admin ===')
    ctx = b.new_context(locale='zh-CN', viewport={'width': 1440, 'height': 1000})
    p = ctx.new_page(); p.set_default_timeout(15000)
    p.goto(BASE + '/login', wait_until='domcontentloaded')
    p.get_by_placeholder('请输入用户名').fill('admin')
    p.get_by_placeholder('请输入密码').fill('123456')
    p.get_by_role('button', name=re.compile(r'登\s*录')).click()
    p.wait_for_url(re.compile('/home'), timeout=20000); p.wait_for_timeout(700)
    for r in ('/admin', '/admin/product', '/admin/user', '/admin/report', '/orders/sold'):
        check(p, 'admin', r)
    ctx.close()
    b.close()

bad_pages = [x for x in results if x[2] < 60]
print(f'\n  === 空白页统计：{len(bad_pages)} / {len(results)} ===')
for label, url, n, errs, bad in bad_pages:
    print(f'    ✗ {label} {url}  内容={n}  错误={errs}  失败={bad}')
json.dump(results, open('C:/Users/26859/AppData/Local/Temp/blank-sweep.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
