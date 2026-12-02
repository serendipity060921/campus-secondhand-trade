#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""中期 Demo Day PPT：项目简介 + AI 开发经验（10 页，16:9）"""
import pathlib
import sys

sys.stdout.reconfigure(encoding='utf-8')
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

OUT = pathlib.Path(r'D:\文档\毕设-中期DemoDay-2026-11-15\PPT-项目简介与AI经验.pptx')

INK = RGBColor(0x1E, 0x24, 0x1F)      # 主文字
MUTED = RGBColor(0x5C, 0x66, 0x60)    # 次要
ACCENT = RGBColor(0x8A, 0x9A, 0x6B)   # 强调（橄榄绿）
PAPER = RGBColor(0xF5, 0xF5, 0xF0)    # 纸色
LINE = RGBColor(0xD8, 0xDC, 0xD1)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def bg(slide, color=PAPER):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def text(slide, x, y, w, h, s, size=20, bold=False, color=INK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.25):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = s.split('\n')
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = '微软雅黑'
    return box


def rule(slide, x, y, w, color=LINE, h=0.02):
    ln = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    ln.fill.solid()
    ln.fill.fore_color.rgb = color
    ln.line.fill.background()


def tag(slide, x, y, s, color=ACCENT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(3.2), Inches(0.36))
    p = box.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = s
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = color
    r.font.name = '微软雅黑'
    rule(slide, x, y + 0.34, 0.5, color, 0.03)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


# ───────── 1 封面 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
text(s, 0.9, 2.0, 11.5, 0.5, '毕业设计 · 中期分享', 18, color=ACCENT, bold=True)
text(s, 0.9, 2.6, 11.5, 1.6, 'AI 辅助下的\n校园二手交易平台设计与实现', 40, bold=True)
rule(s, 0.9, 4.5, 3.2, ACCENT, 0.05)
text(s, 0.9, 4.8, 11.5, 0.5, '黎钟 · 2023030203055 · 软件工程 · 电子科技大学中山学院', 15, color=MUTED)
text(s, 0.9, 5.3, 11.5, 0.5, '指导教师：彭程、牛泽允　｜　2026-11-15', 15, color=MUTED)
notes(s, '自我介绍一句话带过，直接进入定位。')

# ───────── 2 一句话定位 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, '项目简介')
text(s, 0.9, 1.4, 11.5, 1.2, '面向本校学生的二手教材与闲置交易平台', 34, bold=True)
text(s, 0.9, 2.7, 11.5, 0.5, '校内可信 · 当面交易 · 信息不发散', 22, color=ACCENT, bold=True)
rule(s, 0.9, 3.4, 11.5)
text(s, 0.9, 3.7, 5.4, 0.4, '现在在二手群里的三个问题', 16, bold=True, color=MUTED)
text(s, 0.9, 4.2, 5.4, 2.2,
     '· 不知道对方是谁，交易没有凭据\n· 约了不见，没有约束\n· 卖出去的东西还挂在列表里', 17, spacing=1.6)
text(s, 6.8, 3.7, 5.4, 0.4, '这个平台给出的答案', 16, bold=True, color=MUTED)
text(s, 6.8, 4.2, 5.4, 2.2,
     '· 学号实名 + 信用分 + 历史评价\n· 订单状态机约束双方动作\n· 下单即锁定，防一物多卖', 17, spacing=1.6)
notes(s, '这页讲 40 秒：先说平台是什么，再说二手群三个痛点，最后一行对上答案。')

# ───────── 3 技术栈 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, '项目简介 · 技术栈')
text(s, 0.9, 1.4, 11.5, 0.9, '前后端分离，单机可完整部署', 30, bold=True)
rule(s, 0.9, 2.5, 11.5)
cols = [
    ('后端', 'Spring Boot 3.2\nMyBatis-Plus 3.5\nMySQL 8.4\nRedis 缓存 / 限流'),
    ('实时与部署', 'WebSocket 私信\nNginx 反向代理\nActuator 健康检查\nGitHub Actions CI'),
    ('前端', 'Vue 3 + Vite\nElement Plus\nPinia + Vue Router\nPlaywright 自动化'),
]
for i, (h, body) in enumerate(cols):
    x = 0.9 + i * 3.9
    text(s, x, 2.9, 3.5, 0.4, h, 18, bold=True, color=ACCENT)
    text(s, x, 3.4, 3.5, 2.4, body, 16, spacing=1.7)
text(s, 0.9, 6.2, 11.5, 0.5, '部署形态：前端静态包 + Nginx 反代 → 后端 8080，一条命令起全套', 14, color=MUTED)
notes(s, '30 秒。不要念版本号，只强调“前后端分离 + 单机可完整部署 + 有 CI”。')

# ───────── 4 业务闭环 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, '项目简介 · 业务闭环')
text(s, 0.9, 1.4, 11.5, 0.9, '一笔交易要经过的六个状态', 30, bold=True)
rule(s, 0.9, 2.5, 11.5)
steps = ['待交易', '待交付\n（卖家）', '待收货\n（卖家）', '已完成\n（买家）']
for i, st in enumerate(steps):
    x = 0.9 + i * 3.0
    box = s.shapes.add_shape(1, Inches(x), Inches(3.0), Inches(2.5), Inches(1.15))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    box.line.color.rgb = LINE
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = st
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = INK
    r.font.name = '微软雅黑'
    if i < 3:
        text(s, x + 2.55, 3.35, 0.45, 0.4, '→', 22, bold=True, color=ACCENT)
text(s, 0.9, 4.5, 11.5, 1.8,
     '· 1 / 2 阶段可退款回「在售」，0 阶段可取消\n'
     '· 卖家不能替买家确认完成，越权返回 6004 / 6005\n'
     '· 完成后：商品自动「已售出」，双方信用分 +1，开启双向评价', 17, spacing=1.7)
notes(s, '40 秒。讲“为什么卖家要点两次”，以及“卖家不能替买家确认”这条被同学问出来的修正。')

# ───────── 5 三个数字 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, '项目简介 · 进度')
text(s, 0.9, 1.4, 11.5, 0.9, '现在的三个数字', 30, bold=True)
rule(s, 0.9, 2.4, 11.5)
nums = [('28', '条用户故事', '105 条验收标准\n每条都有浏览器场景与截图'),
        ('976', '条自动化用例', '后端 709 / 端到端 31\n部署 28 / 安全 52 / 前端 91'),
        ('87.11%', '后端覆盖率', '门禁 83%（棘轮）\n掉下来 CI 直接红')]
for i, (n, lab, sub) in enumerate(nums):
    x = 0.9 + i * 3.95
    text(s, x, 2.9, 3.6, 1.2, n, 54, bold=True, color=ACCENT)
    text(s, x, 4.15, 3.6, 0.4, lab, 18, bold=True)
    text(s, x, 4.7, 3.6, 1.2, sub, 14, color=MUTED, spacing=1.6)
text(s, 0.9, 6.3, 11.5, 0.5, '另有 23 条缺陷记录，每条含发现方式 / 根因 / 修复 / 教训', 14, color=MUTED)
notes(s, '40 秒。这三个数字结尾会再重复一次，加深印象。')

# ───────── 6 AI 经验：TDD ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, 'AI 开发经验 1 / 4')
text(s, 0.9, 1.4, 11.5, 0.9, 'TDD 让我发现自己读错了需求', 30, bold=True)
rule(s, 0.9, 2.4, 11.5)
text(s, 0.9, 2.8, 5.6, 3.6,
     '· 订单状态机先写测试：41 条\n· 一跑，红了 24 条\n· 其中 2 条不是代码错，是我把需求读错了\n· 测试把“我以为”变成“文档说的”', 18, spacing=1.8)
box = s.shapes.add_shape(1, Inches(7.0), Inches(2.8), Inches(5.4), Inches(3.0))
box.fill.solid()
box.fill.fore_color.rgb = RGBColor(0x1E, 0x24, 0x1F)
tf = box.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
r = p.add_run()
r.text = 'Tests run: 41, Failures: 24\n\n红色 → 实现 → 41/41 绿'
r.font.size = Pt(16)
r.font.color.rgb = RGBColor(0xF5, 0xF5, 0xF0)
r.font.name = 'Consolas'
notes(s, '45 秒。强调“测试不是给老师看的，是给我自己纠错的”。')

# ───────── 7 AI 经验：排障 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, 'AI 开发经验 2 / 4')
text(s, 0.9, 1.4, 11.5, 0.9, '看不见的地方，不能靠猜', 30, bold=True)
rule(s, 0.9, 2.4, 11.5)
text(s, 0.9, 2.8, 6.0, 3.6,
     '· CI 连续 6 轮失败，本地复现不了\n· 而且读不到 CI 日志\n· 先造观测手段：失败步骤加退出码注解\n· 靠注解里的 exit 127 定位', 18, spacing=1.8)
box = s.shapes.add_shape(1, Inches(7.2), Inches(2.8), Inches(5.2), Inches(2.4))
box.fill.solid()
box.fill.fore_color.rgb = RGBColor(0x1E, 0x24, 0x1F)
tf = box.text_frame
tf.word_wrap = True
for i, line in enumerate(['exit 127 = command not found', '', '两个 job 缺 working-directory', './mvnw 在仓库根不存在']):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    r = p.add_run()
    r.text = line
    r.font.size = Pt(14)
    r.font.color.rgb = RGBColor(0xF5, 0xF5, 0xF0)
    r.font.name = 'Consolas'
notes(s, '45 秒。核心是一句话：先造观测，再谈排障。')

# ───────── 8 AI 经验：对齐 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, 'AI 开发经验 3 / 4')
text(s, 0.9, 1.4, 11.5, 0.9, '文档之间的一致性，必须机器查', 30, bold=True)
rule(s, 0.9, 2.4, 11.5)
text(s, 0.9, 2.8, 5.8, 3.6,
     '· 脚本抽出 66 个业务错误码 + 12 个状态取值\n· 逐条问：用户故事里有对应描述吗？\n· 再扫全仓文档，抓出 5 处真矛盾\n· 例：文档说“发布后待审核”，代码实测是直接上架', 17, spacing=1.8)
for i, (n, lab) in enumerate([('66', '业务码'), ('12', '状态取值'), ('5', '文档矛盾')]):
    x = 7.0 + i * 1.85
    text(s, x, 3.0, 1.8, 0.9, n, 40, bold=True, color=ACCENT)
    text(s, x, 3.9, 1.8, 0.4, lab, 13, color=MUTED)
notes(s, '45 秒。强调“AI 写文档快，但一致性别靠人眼”。')

# ───────── 9 AI 经验：纠错 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
tag(s, 0.9, 0.8, 'AI 开发经验 4 / 4')
text(s, 0.9, 1.4, 11.5, 0.9, 'AI 会犯错，所以我改的是工具', 30, bold=True)
rule(s, 0.9, 2.4, 11.5)
text(s, 0.9, 2.8, 6.2, 3.6,
     '· 我为跑测试反复复位，删掉了同学真实发布的商品（两次）\n· 之后做了三件事：\n'
     '　① 默认库改成测试库\n　② 检测到非演示数据就拒绝执行\n　③ 每次清库前自动备份', 17, spacing=1.8)
box = s.shapes.add_shape(1, Inches(7.4), Inches(2.8), Inches(5.0), Inches(2.2))
box.fill.solid()
box.fill.fore_color.rgb = RGBColor(0x8A, 0x9A, 0x6B)
tf = box.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
r = p.add_run()
r.text = '关键不是“它不犯错”，\n而是“错了能被发现，\n下次犯不了”。'
r.font.size = Pt(18)
r.font.bold = True
r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
r.font.name = '微软雅黑'
notes(s, '45 秒。这页最能体现“工程成熟度”，讲慢一点。')

# ───────── 10 总结 ─────────
s = prs.slides.add_slide(BLANK)
bg(s)
text(s, 0.9, 2.3, 11.5, 1.0, '从需求到测试，每一步都能指给你看', 32, bold=True)
rule(s, 0.9, 3.4, 3.2, ACCENT, 0.05)
text(s, 0.9, 3.8, 11.5, 1.6,
     '28 条故事　·　105 条验收标准　·　976 条用例\n87.11% 覆盖率　·　23 条缺陷全部有根因', 20, color=MUTED, spacing=1.8)
text(s, 0.9, 5.6, 11.5, 0.5, '谢谢老师', 22, bold=True, color=ACCENT)
notes(s, '20 秒收尾，然后停住，等提问。')

prs.save(str(OUT))
print(f'  ✓ 已生成 {OUT.name}')
print(f'  页数: {len(prs.slides.__iter__.__self__._sldIdLst)}')
