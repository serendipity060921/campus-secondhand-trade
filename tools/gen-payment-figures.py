#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成论文用图（v0.20 模拟支付）：
  图1 订单状态机（含支付驱动与退款）
  图2 支付相关三表关系（wallet / wallet_flow / payment）
  图3 支付时序（下单 → 支付 → 发货 → 收货 / 超时取消 / 退款）

做法：mermaid.js（CDN）在无头 Edge 里渲染 → 截图 PNG → 存 docs/figures/
"""
import pathlib
import sys

sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright

OUT = pathlib.Path(r'D:\campus-secondhand-trade\docs\figures')
OUT.mkdir(parents=True, exist_ok=True)

PAGE = '''<!doctype html><html><head><meta charset="utf-8">
<style>
  body {{ margin:0; padding:24px; background:#fff; font-family:"Microsoft YaHei",sans-serif; }}
  h2 {{ font-size:18px; margin:0 0 14px; color:#1a1d19; }}
  #box {{ width:{w}px; }}
</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
</head><body>
<h2>{title}</h2>
<div id="box"><pre class="mermaid">{code}</pre></div>
<script>
  mermaid.initialize({{ startOnLoad: true, theme: 'neutral', flowchart: {{ htmlLabels: true, curve: 'basis' }} }});
</script>
</body></html>'''


def render(pw, name, title, code, width=980):
    html = OUT / f'_{name}.html'
    html.write_text(PAGE.format(title=title, code=code, w=width), encoding='utf-8')
    b = pw.chromium.launch(channel='msedge', headless=True)
    p = b.new_page(viewport={'width': width + 60, 'height': 900}, device_scale_factor=2)
    p.goto(html.as_uri(), wait_until='networkidle', timeout=60000)
    p.wait_for_timeout(1500)
    el = p.locator('#box').first
    png = OUT / f'{name}.png'
    el.screenshot(path=str(png))
    b.close()
    html.unlink(missing_ok=True)
    print(f'  ✓ {png.name}  {png.stat().st_size // 1024} KB')


STATE = '''
stateDiagram-v2
    direction TB
    [*] --> 待付款0 : 买家下单
    待付款0 --> 待发货1 : 买家支付成功
    待付款0 --> 已取消4 : 取消 / 超时30分钟
    待发货1 --> 待收货2 : 卖家确认发货
    待发货1 --> 已退款5 : 任一方申请退款
    待收货2 --> 已完成3 : 买家确认收货
    待收货2 --> 已退款5 : 任一方申请退款
    已完成3 --> [*]
    已取消4 --> [*]
    已退款5 --> [*]
'''

ER = '''
erDiagram
    USER ||--o| WALLET : "1:1 余额账户"
    USER ||--o{ WALLET_FLOW : "1:N 流水"
    ORDERS ||--o| PAYMENT : "1:1 支付单"
    USER ||--o{ ORDERS : "买家/卖家"

    WALLET {
        bigint user_id UK "用户ID"
        decimal balance "可用余额"
        int version "乐观锁"
    }
    WALLET_FLOW {
        bigint id PK
        tinyint biz_type "1充值 2支付 3退款"
        varchar biz_no "业务单号"
        decimal amount "正入账 负出账"
        decimal balance_after "记账后快照"
        varchar idempotent_key UK "类型:单号"
    }
    PAYMENT {
        bigint id PK
        bigint order_id UK "一单一支付单"
        tinyint status "0待支付 1已支付 2已退款 3已关闭"
        varchar idempotent_key UK "客户端幂等键"
        datetime expire_at "支付截止"
        datetime pay_time
    }
    ORDERS {
        bigint id PK
        tinyint status "0待付款 1待发货 2待收货 3已完成 4已取消 5已退款"
        tinyint pay_type "1模拟支付"
        datetime pay_time
    }
'''

SEQ = '''
sequenceDiagram
    autonumber
    participant B as 买家
    participant S as 卖家
    participant O as 订单服务
    participant P as 支付服务
    participant W as 钱包
    participant DB as 数据库

    B->>O: 下单（productId）
    O->>DB: orders(status=0 待付款) + 商品→交易中
    Note over O: 30 分钟内未支付将被定时任务关闭

    rect rgb(240,245,235)
    B->>P: POST /payment/pay (orderId, requestId)
    P->>DB: 校验：买家 + status=0 + 未超时
    P->>W: pay(buyerId, amount, orderNo)
    W->>DB: UPDATE wallet SET balance=balance-? WHERE balance>=?（条件更新）
    W->>DB: INSERT wallet_flow（幂等键 2:orderNo）
    P->>DB: UPDATE orders(status=1 待发货, pay_type=1, pay_time)
    P->>DB: INSERT payment(status=1, pay_time)
    P-->>B: 支付成功（返回余额）
    end

    S->>O: 确认发货
    O->>DB: orders(status=2 待收货)
    B->>O: 确认收货
    O->>DB: orders(status=3 已完成) + 商品→已售出 + 信用分+1

    alt 待发货/待收货阶段退款
        S->>P: POST /payment/refund
        P->>W: refund(buyerId, amount, orderNo:refund)
        W->>DB: UPDATE wallet 余额增加 + INSERT wallet_flow（幂等）
        P->>DB: orders(status=5 已退款) + payment(status=2) + 商品→在售
    else 超时未支付
        Note over P,DB: 定时任务每分钟扫 status=0 且超 30 分钟
        P->>DB: orders(status=4 已取消) + 商品→在售 + payment(status=3)
    end
'''


def main():
    with sync_playwright() as pw:
        render(pw, 'fig-1-订单状态机', '图 4-1　订单状态机（v0.20：支付驱动）', STATE, 900)
        render(pw, 'fig-2-支付三表关系', '图 4-2　模拟支付相关表关系', ER, 980)
        render(pw, 'fig-3-支付时序', '图 5-1　模拟支付时序（支付 / 超时 / 退款）', SEQ, 1000)
    print(f'\n  输出目录：{OUT}')


if __name__ == '__main__':
    main()
