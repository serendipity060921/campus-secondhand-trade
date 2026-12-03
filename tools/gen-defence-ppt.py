#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成答辩 PPT（16:9，15 页；用现有论文插图与界面截图）"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR  # noqa: E402
from pptx.util import Cm, Pt  # noqa: E402

R = Path(r"D:\campus-secondhand-trade")
FIG = R / "docs" / "figures"
SHOT = R / "docs" / "story-evidence"
OUT = Path(r"D:\毕业设计交付\4-答辩\黎钟_答辩PPT_20261203.pptx")
OUT.parent.mkdir(parents=True, exist_ok=True)

INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x6B, 0x6B, 0x6B)
DARK = RGBColor(0x1F, 0x5C, 0x55)     # 主色：深墨绿
ACCENT = RGBColor(0xA6, 0x40, 0x2D)   # 强调：砖红
LIGHT = RGBColor(0xF2, 0xF5, 0xF4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width = Cm(33.867)   # 13.333 in
prs.slide_height = Cm(19.05)   # 7.5 in


def slide():
    return prs.slides.add_slide(prs.slide_layouts[6])


def textbox(s, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tf


def put(tf, text, size=18, bold=False, color=INK, space_after=6, first=False, align=None):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    if align:
        p.alignment = align
    p.space_after = Pt(space_after)
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = "微软雅黑"
    return p


def rule(s, x, y, w, color=DARK, thick=0.12):
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(thick))
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()
    return bar


def header(s, kicker, title):
    """统一页头：左侧小标签 + 大标题 + 细分隔线"""
    tf = textbox(s, 1.6, 1.0, 26, 0.9)
    put(tf, kicker, size=12, color=ACCENT, bold=True, first=True)
    tf2 = textbox(s, 1.6, 1.55, 30, 1.4)
    put(tf2, title, size=27, bold=True, color=INK, first=True)
    rule(s, 1.6, 3.05, 3.2)
    return s


def footer(s, n):
    tf = textbox(s, 1.6, 17.6, 22, 0.8)
    put(tf, "AI 辅助下的校园二手交易平台设计与实现  ·  黎钟  ·  2023030203055", size=9, color=MUTED, first=True)
    tf2 = textbox(s, 30.4, 17.6, 2.6, 0.8, align=PP_ALIGN.RIGHT)
    put(tf2, f"{n}", size=10, color=MUTED, first=True)


def bullets(s, items, x=1.6, y=3.5, w=30.6, size=17, gap=10):
    tf = textbox(s, x, y, w, 12)
    for i, it in enumerate(items):
        if isinstance(it, tuple):
            head, detail = it
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(gap)
            r1 = p.add_run()
            r1.text = "▍" + head + "　"
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = DARK
            r1.font.name = "微软雅黑"
            r2 = p.add_run()
            r2.text = detail
            r2.font.size = Pt(size)
            r2.font.color.rgb = INK
            r2.font.name = "微软雅黑"
        else:
            put(tf, "· " + it, size=size, first=(i == 0), space_after=gap)


def table(s, headers, rows, x=1.6, y=3.6, w=30.6, h=9.0, size=11):
    shape = s.shapes.add_table(len(rows) + 1, len(headers), Cm(x), Cm(y), Cm(w), Cm(h))
    tbl = shape.table
    for i, htext in enumerate(headers):
        cell = tbl.cell(0, i)
        cell.text = ""
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = htext
        r.font.size = Pt(size + 1)
        r.font.bold = True
        r.font.color.rgb = WHITE
        r.font.name = "微软雅黑"
        cell.fill.solid()
        cell.fill.fore_color.rgb = DARK
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.text = ""
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(size)
            r.font.color.rgb = INK
            r.font.name = "微软雅黑"
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if ri % 2 else LIGHT
    return tbl


def image(s, path, x, y, w=None, h=None):
    if not Path(path).exists():
        tf = textbox(s, x, y, 12, 2)
        put(tf, f"（缺图：{Path(path).name}）", size=12, color=ACCENT, first=True)
        return
    kw = {}
    if w:
        kw["width"] = Cm(w)
    if h:
        kw["height"] = Cm(h)
    s.shapes.add_picture(str(path), Cm(x), Cm(y), **kw)


def big_number(s, x, y, num, label, w=6.4):
    tf = textbox(s, x, y, w, 2.4)
    put(tf, num, size=34, bold=True, color=DARK, first=True)
    put(tf, label, size=11, color=MUTED)


# ══════════ 1. 封面 ══════════
s = slide()
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid()
bg.fill.fore_color.rgb = LIGHT
bg.line.fill.background()

rule(s, 0, 0, 33.867, DARK, 0.45)
tf = textbox(s, 3.0, 4.2, 28, 1.2)
put(tf, "本科毕业设计（论文）答辩", size=15, color=ACCENT, bold=True, first=True)
tf = textbox(s, 3.0, 5.4, 28, 3.4)
put(tf, "AI 辅助下的校园二手交易平台", size=38, bold=True, color=INK, first=True)
put(tf, "设计与实现", size=38, bold=True, color=INK, space_after=18)
rule(s, 3.0, 9.6, 5.0, ACCENT)
tf = textbox(s, 3.0, 10.4, 20, 5)
for i, line in enumerate(["答辩人：黎　钟", "学号：2023030203055",
                          "专业班级：软件工程 · 软工 23EF", "指导教师：彭　程、牛泽允",
                          "电子科技大学中山学院 · 计算机学院"]):
    put(tf, line, size=14, color=INK if i < 4 else MUTED, first=(i == 0), space_after=9)
tf = textbox(s, 26.5, 10.6, 5.2, 4)
put(tf, "2026 年 12 月", size=13, color=MUTED, first=True)

# ══════════ 2. 目录 ══════════
s = slide()
header(s, "CONTENTS", "目录")
items = [("01", "问题与定位", "校园闲置交易的三个痛点；与同类实现的差异"),
         ("02", "系统设计", "架构、15 张表、订单状态机、支付闭环"),
         ("03", "关键实现", "内容审核、消息卡片、AI 辅助开发"),
         ("04", "质量保障", "1058 条用例、88.80% 覆盖率、四类缺陷模式"),
         ("05", "总结与展望", "做成了什么、还差什么")]
tf = textbox(s, 1.6, 3.9, 31, 12)
for i, (num, title, desc) in enumerate(items):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    p.space_after = Pt(20)
    r = p.add_run()
    r.text = num + "　"
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = ACCENT
    r.font.name = "微软雅黑"
    r2 = p.add_run()
    r2.text = title
    r2.font.size = Pt(21)
    r2.font.bold = True
    r2.font.color.rgb = INK
    r2.font.name = "微软雅黑"
    r3 = p.add_run()
    r3.text = "　　" + desc
    r3.font.size = Pt(13)
    r3.font.color.rgb = MUTED
    r3.font.name = "微软雅黑"
footer(s, 2)

# ══════════ 3. 背景与问题 ══════════
s = slide()
header(s, "01 问题与定位", "校园闲置交易，缺的不是货，是“闭环”")
bullets(s, [
    ("信息散", "QQ 群、微信群发一条就被刷走，翻历史靠人工，无法按分类检索"),
    ("无记录", "成交之后没有凭据；付了钱没发货、货不对板，双方只有几句聊天记录"),
    ("无治理", "代写代考、违禁物品、站外引流没有任何拦截手段"),
], size=18, gap=14)
cards = [("现状：QQ 群 / 公告栏", "发一条被刷走 · 无检索 · 无凭据"),
         ("本文：结构化目录", "分类筛选 · 详情页 · 收藏与搜索"),
         ("本文：交易可查", "六状态订单 · 支付流水 · 评价留痕")]
for i, (head, desc) in enumerate(cards):
    x = 1.6 + i * 10.4
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(x), Cm(8.4), Cm(9.8), Cm(3.4))
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE if i else RGBColor(0xF7, 0xE9, 0xE6)
    box.line.color.rgb = RGBColor(0xD8, 0xDE, 0xDC)
    tf = textbox(s, x + 0.7, 9.0, 8.6, 2.4)
    put(tf, head, size=13, bold=True, color=DARK if i else ACCENT, first=True, space_after=6)
    put(tf, desc, size=11.5, color=MUTED)
rule(s, 1.6, 12.9, 31, RGBColor(0xD8, 0xDE, 0xDC), 0.06)
tf = textbox(s, 1.6, 13.6, 31, 4)
put(tf, "本课题要做的，是把“发布 → 发现 → 沟通 → 交易 → 评价”接成一条链，", size=17, color=INK, first=True)
put(tf, "让一笔校园二手交易从头到尾都有据可查。", size=17, bold=True, color=DARK)
footer(s, 3)

# ══════════ 4. 同类对比与本文定位 ══════════
s = slide()
header(s, "01 问题与定位", "和同类开源实现比，差在哪三点")
table(s, ["对比项", "同类实现的一般做法", "本文的做法"],
      [["订单状态", "下单 / 完成两状态", "六状态机，待发货只能由支付写入"],
       ["资金流转", "多数无支付，直接标“已付款”", "虚拟余额扣款、流水幂等、退款回退、成交结算"],
       ["超时处理", "少见", "30 分钟未付自动取消并释放商品（6006）"],
       ["内容治理", "基本不拦", "违禁词拒绝 / 引流与异常价格转人工 / 机审日志"],
       ["消息形态", "仅普通聊天", "私信 + 订单卡片，按收件人视角、动作随状态失效"],
       ["质量证明", "多数无自动化测试", "1058 条用例、行覆盖率 88.80%、31 条缺陷记录"]],
      y=3.7, h=10.6, size=12)
tf = textbox(s, 1.6, 14.9, 31, 2)
put(tf, "取舍：不堆功能数量（求购、议价、关注卖家都没做），把交易与质量两条线做到底。",
    size=14, color=MUTED, first=True)
footer(s, 4)

# ══════════ 5. 系统架构 ══════════
s = slide()
header(s, "02 系统设计", "总体架构：只有三处需要长连接")
image(s, FIG / "fig-4-总体架构.png", 4.2, 3.4, w=25.5)
tf = textbox(s, 1.6, 15.6, 31, 2)
put(tf, "HTTP 走业务 · WebSocket 只负责聊天、订单卡片、在线状态 —— 靠轮询延迟与请求量都不划算",
    size=13, color=MUTED, first=True)
footer(s, 5)

# ══════════ 6. 数据与状态机 ══════════
s = slide()
header(s, "02 系统设计", "15 张表 · 六状态订单机")
image(s, FIG / "fig-1-订单状态机.png", 1.4, 3.5, h=12.6)
bullets(s, [
    ("资金三表", "orders 记状态、payment 记支付尝试、wallet_flow 记余额变动，用订单号串起来"),
    ("可对账", "流水按类型累加 = 余额；这一轮测试抓到过一次结算漏写"),
    ("一条硬约束", "通用状态接口拒绝把订单置为“待发货”，只能由支付服务写入"),
], x=17.4, y=4.2, w=15.0, size=14, gap=16)
footer(s, 6)

# ══════════ 7. 支付闭环 ══════════
s = slide()
header(s, "02 系统设计", "支付闭环：六步事务 + 幂等键")
image(s, FIG / "fig-3-支付时序.png", 1.4, 3.5, h=12.4)
bullets(s, [
    ("六步", "验归属 → 验状态 → 验余额 → 扣款写流水 → 改状态记时间 → 写支付单"),
    ("全回滚", "宁可失败让用户重试，也不能“钱扣了状态没变”"),
    ("幂等", "流水以“业务类型:订单号”建唯一索引，重复请求在存储层被拒"),
    ("退款", "仅待发货 / 待收货可退；终态退款返回 6008"),
], x=17.4, y=4.0, w=15.2, size=14, gap=14)
footer(s, 7)

# ══════════ 8. 内容审核 ══════════
s = slide()
header(s, "03 关键实现", "内容审核：三档规则，区别在“确定违规”与“可能另有隐情”")
table(s, ["档位", "触发条件", "处理"],
      [["R1 违禁词", "学术作弊、证件票据、危险物品、违禁品、赌博色情（约 30 词）", "直接拒绝"],
       ["R2 引流", "“微信 / 扫码 / http”等关键词；手机号、QQ 号正则", "转人工复核"],
       ["R3 价格", "≤ 0；> 100000", "拒绝 / 转人工"]],
      y=3.7, h=5.4, size=12)
bullets(s, [
    ("防规避", "匹配前归一化：去全角空格 → 全角转半角 → 只留字母数字汉字并小写"),
    ("为什么这样", "“代 写”“代*写”里的符号在这一步被抹掉，还原成“代写”后命中"),
    ("可追溯", "命中明细写机审日志，后台能看到“标题疑似留手机号”这种具体原因"),
], y=10.4, size=15, gap=12)
footer(s, 8)

# ══════════ 9. 消息与卡片 ══════════
s = slide()
header(s, "03 关键实现", "订单卡片：按收件人视角写，动作随状态失效")
table(s, ["阶段", "买家看到", "卖家看到"],
      [["下单", "我已下单，待付款 ［去支付］", "买家已拍下，待付款"],
       ["付款", "我已付款，等待卖家发货", "买家已付款，等待你发货 ［去发货］"],
       ["发货", "卖家已发货，等待你确认收货 ［去收货］", "你已发货，等待买家确认收货"],
       ["完成", "交易成功", "买家已确认收货，交易成功"]],
      y=3.6, h=6.4, size=12)
bullets(s, [
    ("踩过的坑", "第一版只发卖家、且用第三人称，买家在自己的会话里看到“买家已拍下”"),
    ("更隐蔽的坑", "卡片 from 记成收件人自己 → 历史按 (from,to) 成对查，卡片写进去了却永远查不出"),
    ("状态驱动", "订单每推进一步先清空历史卡片的动作，只保留当前步骤可点的那个按钮"),
], y=11.0, size=14, gap=12)
footer(s, 9)

# ══════════ 10. AI 辅助开发 ══════════
s = slide()
header(s, "03 关键实现", "AI 辅助：它给的是初稿速度，不是质量")
table(s, ["环节", "AI 做什么", "人做什么", "拿什么校验"],
      [["需求拆解", "拆成用户故事与验收标准草案", "定优先级、删不可验证的条目", "逐条确认可测"],
       ["编码", "生成控制器 / 服务 / 测试骨架", "定分层与接口契约", "编译 + 单测 + 实测"],
       ["测试", "生成边界与异常分支用例", "判断哪些边界真实存在", "覆盖率门禁"],
       ["缺陷定位", "根据堆栈给候选根因", "验证根因、定方案", "复现 → 修复 → 回归"]],
      y=3.6, h=6.2, size=11)
bullets(s, [
    ("风险一", "编译通过、页面空白：模板调了未导入的函数（管理员没头像，走不到那个分支，“恰好”正常）"),
    ("风险二", "框架隐性约束被忽略：模板多根节点 vs 过渡组件只认单根 → 离开该页必空白"),
    ("应对", "全局渲染错误兜底 + 静态检查脚本；“把约束写成脚本，而不是记在心里”"),
], y=10.4, size=14, gap=12)
footer(s, 10)

# ══════════ 11. 测试与质量 ══════════
s = slide()
header(s, "04 质量保障", "按“出错代价”分层的测试体系")
table(s, ["层次", "用例数", "主要内容"],
      [["后端单元测试", "760", "服务逻辑、状态机迁移、钱包与支付边界、缓存失效"],
       ["前端纯函数 / 组件", "107", "图片解析、卡片文案与按钮、评价与状态组件"],
       ["接口与业务", "61", "订单、支付、举报、审核的正常与异常分支"],
       ["安全", "68", "越权、令牌失效、参数注入、限流"],
       ["端到端（真浏览器）", "31", "注册到收货主链路、聊天实时性、卡片交互"],
       ["部署与界面验证", "28", "健康检查、三态完备、对比度与窄屏"],
       ["并发与对账", "3", "并发支付、并发下单、钱包对账"],
       ["合计", "1058", "后端行覆盖率 88.80%（门禁 83%，棘轮上调）"]],
      y=3.5, h=10.8, size=11)
big_number(s, 22.6, 15.0, "88.80%", "后端行覆盖率（门禁 83%）", w=10)
footer(s, 11)

# ══════════ 12. 缺陷驱动改进 ══════════
s = slide()
header(s, "04 质量保障", "四类缺陷模式，各自对应一个机制")
table(s, ["模式", "典型现象", "为什么测试没抓到", "沉淀的机制"],
      [["P1", "编译过、运行期静默失败", "构建与单测不执行模板表达式", "全局错误提示条 + 留痕"],
       ["P2", "框架隐性约束被违反", "生产环境静默，只在开发模式警告", "模板单根静态检查脚本"],
       ["P3", "缓存失效与依赖不一致", "单测不测派生数据新鲜度", "失效范围由单测固化"],
       ["P4", "状态与可操作性脱节", "只断言写入，没断言可检出 / 可操作", "按视角生成 + 推进时清空动作"]],
      y=3.6, h=7.4, size=11)
bullets(s, [
    ("一句总结", "能构建、能过单测，并不等于“能用”"),
    ("31 条缺陷", "每条都写了现象、根因、修复与验证 —— 质量证据，而不是“我测过了”"),
], y=11.8, size=15, gap=12)
footer(s, 12)

# ══════════ 13. 界面展示 ══════════
s = slide()
header(s, "03 关键实现", "界面一瞥")
shots = [("US-CHAT-02-1-消息已读回执.png", "私信与已读回执"),
         ("US-ADMIN-04-1-管理后台数据看板.png", "后台数据看板")]
for i, (name, cap) in enumerate(shots):
    x = 1.8 + i * 16.2
    path = SHOT / name
    if path.exists():
        image(s, path, x, 3.9, w=15.2)
    tf = textbox(s, x, 14.6, 15, 1.2)
    put(tf, cap, size=12, color=MUTED, first=True)
tf = textbox(s, 1.6, 16.0, 31, 1.4)
put(tf, "截图取自端到端测试归档（docs/story-evidence），与论文附录证据一致", size=11, color=MUTED, first=True)
footer(s, 13)

# ══════════ 14. 总结与展望 ══════════
s = slide()
header(s, "05 总结与展望", "做成了什么 · 还差什么")
tf = textbox(s, 1.6, 3.7, 15.2, 12)
put(tf, "做成了", size=18, bold=True, color=DARK, first=True, space_after=10)
for line in ["交易闭环：六状态 + 虚拟支付 + 超时 / 退款 / 结算",
             "内容治理：三档机审 + 举报 + 机审日志",
             "质量证明：1058 条用例、88.80% 覆盖率、31 条缺陷记录",
             "AI 辅助：形成“人定方向 / AI 出草稿 / 机制做校验”的协作方式"]:
    put(tf, "· " + line, size=14, space_after=8)
tf = textbox(s, 17.6, 3.7, 15.0, 12)
put(tf, "还差什么", size=18, bold=True, color=ACCENT, first=True, space_after=10)
for line in ["支付是虚拟余额，未接真实渠道与担保交易 / 提现",
             "内容审核靠规则，图片与语义变体识别不到",
             "推荐是规则加热度，尚未引入协同过滤",
             "缓存失效仍依赖人工维护的依赖清单",
             "缺少对 AI 生成内容的批量静态校验"]:
    put(tf, "· " + line, size=14, space_after=8)
footer(s, 14)

# ══════════ 15. 致谢 ══════════
s = slide()
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid()
bg.fill.fore_color.rgb = DARK
bg.line.fill.background()
tf = textbox(s, 1.6, 6.4, 31, 3)
put(tf, "感谢各位老师", size=40, bold=True, color=WHITE, first=True, align=PP_ALIGN.CENTER)
tf = textbox(s, 1.6, 10.2, 31, 3)
put(tf, "请批评指正", size=20, color=RGBColor(0xC8, 0xDA, 0xD6), first=True, align=PP_ALIGN.CENTER)
tf = textbox(s, 1.6, 13.4, 31, 2)
put(tf, "黎　钟　2023030203055　软件工程 · 软工 23EF", size=13,
    color=RGBColor(0xA8, 0xC0, 0xBB), first=True, align=PP_ALIGN.CENTER)

prs.save(OUT)
print(f"  ✓ 已生成 {OUT.name}：{len(prs.slides.__iter__.__self__._sldIdLst)} 页，{OUT.stat().st_size / 1024:.0f} KB")
