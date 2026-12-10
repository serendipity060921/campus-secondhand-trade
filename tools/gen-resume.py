#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成一页纸简历（求职意向：测试开发 / 自动化测试，兼顾 Java 后端）

数字全部取自仓库可核验事实：
  · 1058 条自动化用例（分层构成见 README）
  · 后端行覆盖率 88.80%（JaCoCo，门禁 83% 棘轮）
  · GitHub Actions 5 个 job
  · 31 条缺陷记录、四类问题模式
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

import argparse  # noqa: E402

_ap = argparse.ArgumentParser(description="生成一页纸简历")
_ap.add_argument("--phone", default="【填写手机号】", help="手机号（不入仓库，仅写入生成的文档）")
_ap.add_argument("--email", default="【填写邮箱】", help="邮箱（不入仓库）")
_ap.add_argument("--github", default="github.com/serendipity060921", help="GitHub 主页")
_args = _ap.parse_args()

PHONE = _args.phone
EMAIL = _args.email
GITHUB = _args.github

OUT = Path(r"D:\毕业设计交付\5-求职\简历-黎钟-测试开发-20261210.docx")
OUT.parent.mkdir(parents=True, exist_ok=True)

INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x55, 0x55, 0x55)
ACCENT = RGBColor(0x1F, 0x5C, 0x55)

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = Cm(1.4)
sec.bottom_margin = Cm(1.2)
sec.left_margin = sec.right_margin = Cm(1.6)

normal = doc.styles["Normal"]
normal.font.name = "Microsoft YaHei"
normal.font.size = Pt(10)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
normal.element.rPr.rFonts.set(qn("w:ascii"), "Segoe UI")
normal.paragraph_format.line_spacing = 1.05
normal.paragraph_format.space_after = Pt(0)


def _font(run, size=10, bold=False, color=INK, name="微软雅黑"):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = color
    run.element.rPr.rFonts.set(qn("w:eastAsia"), name)


def para(space_before=0, space_after=0, align=None, indent_cm=0.0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.05
    if align is not None:
        pf.alignment = align
    if indent_cm:
        pf.left_indent = Cm(indent_cm)
    return p


def section_title(text):
    """章节标题：黑体 + 底部细线"""
    p = para(space_before=4, space_after=1)
    _font(p.add_run(text), 10.5, bold=True, color=ACCENT)
    pPr = p._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:color"), "1F5C55")
    bottom.set(qn("w:space"), "2")
    borders.append(bottom)
    pPr.append(borders)
    return p


def bullet(label, text, size=8.8):
    """条目：· 标签：内容（标签加粗）"""
    p = para(space_after=1, indent_cm=0.35)
    _font(p.add_run("· "), size, color=ACCENT)
    if label:
        _font(p.add_run(label + "："), 8.8, bold=True)
    _font(p.add_run(text), 8.8)
    return p


# ══════════ 抬头 ══════════
p = para(align=WD_ALIGN_PARAGRAPH.CENTER, space_after=1)
_font(p.add_run("黎　钟"), 22, bold=True)

p = para(align=WD_ALIGN_PARAGRAPH.CENTER, space_after=1)
_font(p.add_run("求职意向：测试开发 / 自动化测试（可兼投 Java 后端）　·　期望城市：深圳"),
      10, color=MUTED)

p = para(align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
_font(p.add_run(f"手机：{PHONE}　|　邮箱：{EMAIL}　|　GitHub：{GITHUB}"),
      9, color=MUTED)

# ══════════ 教育与技能 ══════════
section_title("教育背景")
p = para(space_after=1)
_font(p.add_run("电子科技大学中山学院 · 计算机学院 · 软件工程（软工 23EF）· 本科"), 9.2, bold=True)
_font(p.add_run("　|　2023.09 – 2027.06　|　学号 2023030203055"), 8.8, color=MUTED)

section_title("专业技能")
for label, text in [
    ("编程语言", "Java（主力）、Python（测试脚本）、JavaScript / Vue 3"),
    ("后端与中间件", "Spring Boot 3、MyBatis-Plus、JWT、WebSocket；MySQL（索引/事务/分页）、"
                     "Redis（缓存/限流/ZSet）"),
    ("测试与质量", "pytest + fixture / parametrize、JUnit 5 + Mockito、Playwright、"
                   "locust 压测、JaCoCo 覆盖率门禁、缺陷分级与回归"),
    ("工程化", "Git、GitHub Actions（多 job 流水线 / 路径过滤 / 注解诊断）、Nginx、Linux"),
]:
    bullet(label, text)

# ══════════ 项目经验 ══════════
section_title("项目经验")

p = para(space_after=1)
_font(p.add_run("AI 辅助下的校园二手交易平台（毕业设计 · 独立完成）"), 10.5, bold=True)
p = para(space_after=2)
_font(p.add_run("Spring Boot 3 · MyBatis-Plus · MySQL 8 · Redis · WebSocket · Vue 3 · Element Plus　|　"
                "2026.03 – 2026.12"), 9, color=MUTED)

for label, text in [
    ("业务闭环", "设计六状态订单机（待付款/待发货/待收货/已完成/已取消/已退款）与虚拟余额支付："
                 "支付幂等（钱包流水以「业务类型:订单号」建唯一索引）、30 分钟超时自动取消并释放商品、"
                 "退款回退余额、买家确认收货后结算给卖家；配一套对账脚本按「流水累计 = 当前余额」逐用户校验。"),
    ("质量体系", "搭 1058 条分层自动化用例：后端 JUnit 760、前端纯函数 92、组件 15、接口 61、"
                 "安全 68、部署验证 28、Playwright 端到端 31、界面 61、并发对账 3；"
                 "后端行覆盖率 88.80%，JaCoCo 门禁 83% 且棘轮只升不降。"),

    ("测试框架", "把接口与安全的主要分支用 pytest 重写（34 条）：conftest fixture 统一管理登录态/余额/商品池，"
                 "边界值用 parametrize 成表，产出 pytest-html 报告并接入 CI；"
                 "同时抽象内部测试库 tools/qa（ApiClient、数据夹具、钱包对账、结果报告），被 4 个套件复用。"),

    ("性能基线", "locust 压测 50 并发 / 60 秒：4 407 次请求、0 失败、汇总 74 QPS；商品列表 43.5 QPS（P95 12ms）。"
                 "定位两处瓶颈：登录 301ms（bcrypt 校验）、详情接口 P99 260ms（多表查询，待慢查询日志确认）。"),
    ("CI 建设", "GitHub Actions 5 个 job（设计令牌 / 前端构建+覆盖率 / 后端单测+覆盖率棘轮 / 安全套件 / "
                "Nginx 部署验证），并给文档类改动拆独立轻量工作流；为主流程中不稳定的用例补「失败现场采集」"
                "（页面文本 + 卡片数量 + 目标地址）并用 ::error:: 输出为注解，使其可在无日志权限下定位。"),
    ("内容与消息", "三档机审（违禁词即拒 / 引流与异常价格转人工 / 价格非正数拒绝），匹配前归一化"
                   "使「代 写」「代*写」仍被命中；订单卡片按收件人视角写文案并在推进时清空旧动作，"
                   "WebSocket 负责实时推送与已读回执。"),
    ("缺陷闭环", "记录并修复 31 条缺陷，归纳为四类问题模式（运行期静默失败、框架隐性约束、"
                 "缓存失效与依赖不一致、状态与可操作性脱节），各配一个自动化机制防止复发。"),
    ("可核验", "开源仓库 README 含分层测试表与覆盖率；28 条用户故事 / 92 条验收标准逐条对应测试。"),
]:
    bullet(label, text)

# ══════════ 实践经历 ══════════
section_title("实践经历")
p = para(space_after=1)
_font(p.add_run("企业信息系统实施支持（实习 / 项目实践）"), 10.5, bold=True)
p = para(space_after=2)
_font(p.add_run("【按你的实际单位与时间修改；若为课程/个人实践可改标题】"), 8.5, color=RGBColor(0xC0, 0x39, 0x2B))
for label, text in [
    ("单据与模板", "根据车间业务单据整理字段与打印模板（HTML/CSS 排版、二维码占位），"
                   "输出可直接使用的物料标识卡等模板，配合一线人员上线。"),
    ("文档沉淀", "编写操作流程说明与实施日志，把「推单—派单—报工—入库」的流程写成可复用的步骤文档。"),
]:
    bullet(label, text)

# ══════════ 自我评价 ══════════
section_title("自我评价")
for text in [
    "能独立完成需求→编码→测试→交付的完整链路，习惯用可验证的证据（覆盖率 / 用例数 / 缺陷记录）"
    "说明结果；对 AI 辅助有实际边界判断：AI 出草稿，静态检查、单测与 CI 做校验。",
]:
    p = para(space_after=1, indent_cm=0.35)
    _font(p.add_run("· "), 9.5, color=ACCENT)
    _font(p.add_run(text), 9.5)

doc.save(OUT)
print(f"  ✓ 已生成 {OUT.name}：{OUT.stat().st_size / 1024:.0f} KB")
