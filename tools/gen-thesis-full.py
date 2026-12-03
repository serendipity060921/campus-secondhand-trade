#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《论文完整版》：六章正文写满 + 四个附录（接口/错误码/故事/缺陷，数据取自仓库）"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from docx import Document  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

R = Path(r"D:\campus-secondhand-trade")
FIG = R / "docs" / "figures"
DATA = json.loads((R / "docs" / "_thesis_data.json").read_text(encoding="utf-8"))
OUT = Path(r"D:\毕业设计交付\1-论文\黎钟_2023030203055_AI辅助下的校园二手交易平台_20261203.docx")
OUT.parent.mkdir(parents=True, exist_ok=True)

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.5)
sec.left_margin, sec.right_margin = Cm(2.8), Cm(2.6)

normal = doc.styles["Normal"]
normal.font.name = "宋体"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(0)

WORDS = [0]


def _font(run, name="宋体", size=12, bold=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.element.rPr.rFonts.set(qn("w:eastAsia"), name)


def h(level, text):
    p = doc.add_paragraph(style={1: "Heading 1", 2: "Heading 2", 3: "Heading 3"}[level])
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run(text)
    _font(run, "黑体", {1: 16, 2: 14, 3: 12.5}[level], bold=True)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p


def body(text, indent=True, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    _font(p.add_run(text), "宋体", size)
    WORDS[0] += len(text)
    return p


def code_block(text):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.left_indent = Cm(1.0)
        _font(p.add_run(line), "Consolas", 9.5)


def bullets(items):
    for it in items:
        body(it)


def table(headers, rows, widths=None, size=9, header_size=9):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, name in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        _font(c.paragraphs[0].add_run(name), "黑体", header_size, bold=True)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            _font(cells[i].paragraphs[0].add_run(str(v)), "宋体", size)
    if widths:
        for i, w in enumerate(widths):
            for r in t.rows:
                r.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def figure(name, caption, width=15.5):
    path = FIG / name
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Cm(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(cap.add_run(caption), "宋体", 10.5)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ════════════════════ 封面 ════════════════════
for _ in range(2):
    doc.add_paragraph()
for text, size in (("电子科技大学中山学院", 18), ("本科毕业设计（论文）", 26), ("", 12),
                   ("AI 辅助下的校园二手交易平台设计与实现", 21)):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if text:
        _font(p.add_run(text), "黑体", size, bold=True)
for _ in range(3):
    doc.add_paragraph()
for k, v in (("学　　院", "计算机学院"), ("专　　业", "软件工程"), ("班　　级", "软工 23EF"),
             ("学　　号", "2023030203055"), ("姓　　名", "黎　钟"),
             ("指导教师", "彭　程、牛泽允"), ("完成日期", "2026 年 12 月")):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.8
    _font(p.add_run(f"{k}：{v}"), "宋体", 14)
page_break()

# ════════════════════ 摘要 ════════════════════
h(1, "摘　要")
body("随着高校学生消费更新的加快，教材、数码配件、生活用品等闲置物品大量沉淀在宿舍，"
     "而校内的信息传递仍依赖即时通信群与公告栏，存在信息分散、成交无记录、纠纷无凭据等问题。"
     "本文设计并实现了一个面向校园场景的二手交易平台，围绕“发布—发现—沟通—交易—评价”的完整链路，"
     "重点解决交易过程缺少闭环与缺少质量保障两个问题。")
body("本文的另一条主线是 AI 辅助开发的实践。在需求拆解、代码编写、测试用例生成、缺陷定位与文档撰写环节引入"
     "AI 编程助手，形成“人工定方向、AI 出草稿、人工复核与验证”的协作方式；"
     "并针对 AI 生成代码常见的“构建可过但运行期失败”“框架隐性约束被忽略”等问题，"
     "建立了静态检查与全局兜底机制。实践表明，AI 辅助能显著提升开发与测试效率，"
     "但必须配合可执行的校验手段，否则缺陷会以更隐蔽的形式出现。")
body("系统采用前后端分离架构。后端基于 Spring Boot 3 与 MyBatis-Plus 实现，使用 MySQL 存储业务数据，"
     "Redis 承担商品列表与分类缓存、登录态与限流，WebSocket 提供消息实时推送；前端基于 Vue 3 与 "
     "Element Plus 构建，采用单页应用与组件化方式组织页面。系统共实现 15 张数据表、64 个接口与 6 个前端模块。")
body("在业务设计上，本文实现了六状态订单状态机，并以虚拟余额支付代替真实资金流转，完成支付超时自动取消、"
     "支付幂等、退款回退余额与成交结算到卖家等闭环逻辑；引入商品内容机器审核（违禁词、联系方式引流、"
     "价格异常三类规则）与举报处理机制；将订单各阶段的状态变化以系统卡片消息的形式按收件人视角推送给交易双方，"
     "并使卡片动作随订单状态推进而失效，避免“已完成仍可操作”。")
body("在质量保障上，本文建立了分层自动化测试体系，共 1058 条用例，覆盖后端单元测试、接口测试、安全测试、"
     "并发与对账测试、前端纯函数与组件测试、端到端浏览器测试与界面验证，后端代码行覆盖率达 88.80%（门禁 83%）；"
     "并通过 31 条缺陷记录与四类问题模式的归纳，把真实使用中发现的问题沉淀为可复查的机制。"
     "测试结果表明系统功能完整、边界与越权处理正确，具备可维护性。")
p = doc.add_paragraph()
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.first_line_indent = Pt(24)
_font(p.add_run("关键词："), "黑体", 12, bold=True)
_font(p.add_run("校园二手交易；订单状态机；虚拟支付；内容审核；自动化测试"), "宋体", 12)
page_break()

h(1, "Abstract")
body("With the rapid turnover of consumer goods among college students, a large number of idle items such as "
     "textbooks, digital accessories and daily necessities accumulate in dormitories, while campus information "
     "exchange still relies on chat groups and bulletin boards, leading to scattered information, untraceable "
     "transactions and disputes without evidence. This paper designs and implements a campus-oriented "
     "second-hand trading platform covering the full chain of publishing, discovering, communicating, trading "
     "and evaluating, with emphasis on the lack of a closed trading loop and the lack of quality assurance.")
body("The system adopts a front-end and back-end separated architecture. The back end is built with Spring Boot 3 "
     "and MyBatis-Plus, using MySQL for business data, Redis for caches, login state and rate limiting, and "
     "WebSocket for real-time push. The front end is built with Vue 3 and Element Plus. The system contains 15 "
     "database tables, 64 interfaces and 6 front-end modules.")
body("Another thread of this paper is the practice of AI-assisted development. AI coding assistants were "
     "introduced in requirement decomposition, code writing, test case generation, defect localization and "
     "documentation, forming a collaboration pattern of 'human decides direction, AI drafts, human reviews and "
     "verifies'. For the typical problems of AI-generated code, such as code that builds successfully but fails "
     "at runtime and ignored framework constraints, static checks and global fallbacks were established. Practice "
     "shows that AI assistance improves efficiency, but must be accompanied by executable verification.")
body("In business design, a six-state order state machine is implemented with virtual balance payment, completing "
     "payment timeout cancellation, payment idempotency, refund to balance and settlement to the seller. A "
     "rule-based content moderation mechanism and a report handling process are introduced. Each order stage is "
     "pushed to both parties as a system card message from the recipient's perspective, and card actions expire "
     "as the order advances.")
body("For quality assurance, a layered automated testing system with 1058 cases is established, with 88.80% line "
     "coverage of the back end. Defects found in real use are recorded and generalized into four problem patterns "
     "with corresponding mechanisms. Test results show that the system is functionally complete, handles boundary "
     "and unauthorized cases correctly, and is maintainable.")
p = doc.add_paragraph()
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.first_line_indent = Pt(24)
_font(p.add_run("Key words: "), "黑体", 12, bold=True)
_font(p.add_run("campus second-hand trading; order state machine; virtual payment; content moderation; automated testing"),
      "宋体", 12)
page_break()

# ════════════════════ 目录 ════════════════════
h(1, "目　录")
p = doc.add_paragraph()
run = p.add_run()
for tag, attr, text in (("w:fldChar", "begin", None), ("w:instrText", None, 'TOC \\o "1-3" \\h \\z \\u'),
                        ("w:fldChar", "separate", None), ("w:t", None, "（右键此处 →「更新域」生成目录与页码）"),
                        ("w:fldChar", "end", None)):
    el = OxmlElement(tag)
    if attr:
        el.set(qn("w:fldCharType"), attr)
    if text:
        el.set(qn("xml:space"), "preserve")
        el.text = text
    run._r.append(el)
page_break()

# ════════════════════ 第 1 章 ════════════════════
h(1, "第 1 章　绪论")
h(2, "1.1　研究背景与意义")
body("高校学生每学期都会产生大量闲置物品：课程结束后不再使用的教材、换代下来的数码配件、"
     "毕业离校时无法带走的生活用品等。这类物品的共性是单价不高、成色尚可、交易半径小，"
     "通常在同一校区内完成交付，因此“校内当面交易”是最自然的形态。")
body("从规模看，高校是闲置物品流转的高密度场景。据教育部公布的数据，2024 届全国普通高校毕业生规模达 1179 万人，"
     "在校生规模更大；学生群体在教材、数码配件与生活用品上的更新频率高，而单件使用周期往往短于一学年，"
     "形成大量“仍有使用价值、但个人不再需要”的物品。")
body("从交易特征看，校园二手交易具有三点：一是商品标准化程度低，成色依赖主观描述；"
     "二是客单价低，用户对交易成本的敏感度高于对功能丰富度的要求；三是交易半径小，买卖双方通常在同一校区，"
     "具备当面交付的天然条件。因此平台的设计重点不应是复杂的物流与售后体系，"
     "而应是“让合适的物品被合适的人看见”与“让交易过程有据可查”。")
body("目前的校内渠道主要为即时通信群与公告栏，存在三方面问题：一是信息分散且易被刷屏淹没，缺少结构化检索；"
     "二是成交过程没有记录，一旦出现“付款未发货”“商品与描述不符”，双方都缺少可追溯的凭据；"
     "三是对违规内容（代写代考、违禁物品、站外引流）缺少审核手段。"
     "构建一个具备交易闭环与内容治理能力的校园二手交易平台，具有现实意义。")

h(2, "1.2　国内外研究现状")
body("综合类二手交易平台（如闲鱼、转转）功能完善，但面向全社会的交易场景，其信用体系、物流与售后流程"
     "对校内小额面交而言偏重；同时平台不提供校园身份约束，也难以与学校的审核与管理制度对接。")
body("在开源实现层面，GitHub 上存在多个以校园二手交易为主题的公开项目。例如以 Spring Boot 与 Vue 前后端分离实现的"
     "校园二手商品管理系统（luoye6/vue3_trade_backend），在商品管理之外集成了图表分析与聊天功能；"
     "将二手交易与校园论坛、表白墙整合在同一系统中的实现（giteecode/stuSecond-public）；"
     "以及面向移动端、基于小程序与云开发形态的交易应用（vancece/secondHandMiniprogram）。"
     "这些项目在功能覆盖与界面呈现上具有参考价值，但普遍以“功能可用”为目标，"
     "在交易状态建模、资金一致性与自动化测试方面投入有限。")
body("综上，现有研究与实现为本课题提供了技术选型与功能设计上的参照，但尚缺少三方面的系统性工作："
     "一是订单状态与资金流转的完整闭环设计；二是与校园场景匹配的内容治理机制；三是可量化、可复现的质量保障手段。"
     "本文针对这三点展开工作。")

h(2, "1.3　研究内容")
bullets([
    "（1）需求分析与建模：以用户故事配合验收标准的形式描述 28 条功能需求（共 92 条验收标准）与 9 条非功能需求，"
    "并按 MoSCoW 方法划分优先级；",
    "（2）系统设计：完成总体架构、数据库（15 张表）与接口（64 个）设计，重点设计订单状态机、"
    "支付与退款流程、缓存与限流策略、消息与卡片结构；",
    "（3）系统实现：实现虚拟余额支付与订单闭环（超时取消、幂等、退款、结算）、内容机器审核与举报处理、"
    "消息实时推送与订单卡片、评价与信用分等模块；",
    "（4）质量保障：建立分层自动化测试体系（1058 条用例，后端行覆盖率 88.80%），"
    "并对真实使用中发现的 31 条缺陷进行根因分析与机制沉淀；",
    "（5）AI 辅助开发：在需求、编码、测试、缺陷定位与文档环节引入 AI 助手，"
    "总结出“人工定方向、AI 出草稿、机制做校验”的协作方式，并分析其风险与边界。",
])

h(2, "1.4　论文组织结构")
body("全文共六章。第 1 章为绪论；第 2 章介绍相关技术并完成需求分析；第 3 章给出系统设计；"
     "第 4 章说明关键模块的实现；第 5 章阐述测试策略、结果与缺陷驱动改进；第 6 章总结全文并展望后续工作。"
     "附录给出接口清单、错误码表、用户故事清单与缺陷记录。")

h(2, "1.5　工作量统计")
body("表 1-1 统计了系统实现的规模，可作为工作量参考。")
table(["统计项", "数值", "说明"],
      [["后端 Java 文件", f"{DATA['stats']['java_files']} 个", "控制器、服务、数据访问、实体、配置与工具类"],
       ["后端测试类", f"{DATA['stats']['test_classes']} 个", "覆盖服务、控制器、工具与缓存等层次"],
       ["前端 Vue 组件与页面", f"{DATA['stats']['vue_files']} 个", "页面、布局与可复用组件"],
       ["数据库表", "15 张", "见 3.2 节"],
       ["后端接口", f"{len(DATA['api'])} 个", "见附录 A"],
       ["业务错误码", f"{len(DATA['codes'])} 个", "见附录 B"],
       ["用户故事 / 验收标准", "28 / 92", "见附录 C"],
       ["自动化用例", "1058 条", "见 5.1 节"],
       ["缺陷记录", f"{len(DATA['bugs'])} 条", "见附录 D"]],
      widths=[4.6, 2.6, 8.2], size=10)
page_break()

# ════════════════════ 第 2 章 ════════════════════
h(1, "第 2 章　相关技术与需求分析")
h(2, "2.1　技术选型")
table(["层次", "技术", "选型理由"],
      [["后端框架", "Spring Boot 3.2", "约定优于配置，生态成熟，便于分层组织控制器、服务与数据访问"],
       ["持久层", "MyBatis-Plus 3.5", "单表 CRUD 与分页开箱即用，复杂查询仍可写 XML，兼顾效率与可控性"],
       ["数据库", "MySQL 8.4", "事务与约束完备，适合订单、钱包等强一致场景"],
       ["缓存", "Redis", "承载商品列表与分类缓存、登录态、限流计数与浏览量去重"],
       ["实时通信", "WebSocket", "消息与订单卡片需实时推送，避免轮询带来的延迟与压力"],
       ["前端框架", "Vue 3 + Vite", "组合式 API 便于复用逻辑，构建速度快"],
       ["UI 组件", "Element Plus 2.7", "组件齐全、风格统一，适合管理系统与交易页面"],
       ["状态管理", "Pinia", "轻量、类型友好，用于登录态与钱包余额的跨组件共享"]],
      widths=[2.6, 4.2, 8.4], size=10)
body("关于认证方案，常见选择有基于 Session 的服务端会话、基于 JWT 的无状态令牌，以及 Shiro、Sa-Token 等框架。"
     "本文选择 JWT：其一是前后端分离部署下无需共享会话存储，横向扩容更方便；"
     "其二是令牌可携带用户标识与角色，便于在拦截器中完成登录校验与越权判断；"
     "其三是配合 Redis 黑名单即可实现主动登出。代价是令牌在有效期内难以即时吊销，"
     "因此本文通过缩短有效期与黑名单机制折中处理。")

h(2, "2.2　功能需求")
body("系统包含学生与管理员两类角色。学生可注册登录、发布与管理商品、搜索与收藏、与卖家私聊、下单支付、"
     "申请退款、确认收货、评价交易对方；管理员负责商品审核、用户管理、举报处理与数据看板。"
     "需求以用户故事配合验收标准的方式描述，共 28 条功能需求、92 条验收标准，"
     "按 MoSCoW 方法划分为必须、应该、可以三档：必须 14 条、应该 10 条、可以 4 条。"
     "完整清单见附录 C，表 2-1 摘录核心部分。")
rows = [[s["id"], s["title"], s["prio"], s["ac"]] for s in DATA["stories"][:14]]
table(["编号", "用户故事", "优先级", "AC 数"], rows, widths=[3.4, 8.0, 2.2, 1.8], size=9.5)
body("其余 14 条覆盖收藏、聊天、推荐、评价与管理后台等功能，结构与上表一致，附录 C 给出全量。")

h(2, "2.3　非功能需求")
table(["类别", "要求"],
      [["安全性", "接口需登录校验；越权访问（操作他人订单）必须拒绝并返回明确业务码"],
       ["一致性", "下单、支付、退款需在事务内完成；钱包流水与余额必须可对账"],
       ["性能", "热点数据（商品列表、分类）走缓存；接口按用户维度限流"],
       ["可用性", "页面具备加载、空、错误三态；异常不出现白屏"],
       ["可维护性", "缺陷可追溯（缺陷日志）；关键逻辑有自动化测试守护"],
       ["可访问性", "关键操作可键盘完成；正文对比度满足 AA 级"],
       ["内容治理", "违规内容需在发布环节拦截或转人工复核，并留存审核记录"]],
      widths=[3.0, 12.0], size=10)

h(2, "2.4　主要场景与例外流")
body("主成功场景（发布到完成）：学生 A 发布闲置商品并上传图片，系统机审通过后上架；"
     "学生 B 浏览或搜索到该商品，进入详情页并发起私聊；双方约定面交，B 下单并支付；"
     "A 确认发货，B 当面验货后确认收货；系统完成结算与信用分更新，双方互评。")
body("典型例外流包括：支付超时（30 分钟未付，订单自动取消并释放商品）、"
     "买家在待发货或待收货阶段申请退款（款项退回余额、商品恢复在售）、"
     "卖家在待收货阶段发起退款（同上）、买家取消待付款订单、"
     "非交易方尝试查看或操作订单（返回 6004）、发布内容命中违禁词或引流规则（拒绝或转人工复核）。")
page_break()

# ════════════════════ 第 3 章 ════════════════════
h(1, "第 3 章　系统设计")
h(2, "3.1　总体架构")
body("系统采用前后端分离的三层结构。前端为单页应用，通过 HTTP 接口访问后端，"
     "并在需要实时性的场景（聊天、订单卡片、在线状态）建立 WebSocket 长连接；"
     "后端按控制器层、服务层、数据访问层组织，横切关注点（登录校验、限流、缓存、异常处理）"
     "以拦截器与切面方式统一处理；数据层由 MySQL 承担持久化，Redis 承担缓存与计数。")
figure("fig-4-总体架构.png", "图 3-1　系统总体架构", width=15.5)
body("如图 3-1 所示，浏览器请求经 Nginx 转发：静态资源由 Nginx 直接托管，接口请求转发至后端，"
     "WebSocket 连接经协议升级后由后端维护。后端各层职责单一，横切关注点集中在拦截器与切面中实现，"
     "使业务代码不被打散。")

h(2, "3.2　数据库设计")
body("数据库共 15 张表，按职责分为四组：用户与权限、商品与内容、交易与资金、互动与数据。")
table(["分组", "表名", "说明"],
      [["用户", "user", "用户信息、角色、信用分、状态"],
       ["用户", "admin_log", "管理员操作日志（只追加）"],
       ["商品", "product", "商品主体、价格、成色、状态"],
       ["商品", "product_image", "商品图集，与商品一对多"],
       ["商品", "category", "两级分类"],
       ["商品", "favorite", "收藏关系"],
       ["内容治理", "moderation_log", "机审命中记录（只追加）"],
       ["内容治理", "report", "举报单与处理结果"],
       ["交易", "orders", "订单主体与状态、时间戳"],
       ["交易", "payment", "支付单（模拟支付），含外部单号与状态"],
       ["交易", "wallet", "用户虚拟余额"],
       ["交易", "wallet_flow", "钱包流水（只追加，幂等键唯一）"],
       ["互动", "message", "私信与系统卡片（type 区分）"],
       ["互动", "evaluation", "订单双向评价"],
       ["数据", "user_behavior", "浏览与收藏行为，推荐数据源"]],
      widths=[2.6, 4.0, 8.4], size=9.5)
body("资金相关的三张表（orders、payment、wallet_flow）构成交易账本：订单记录业务状态，支付单记录一次支付尝试，"
     "钱包流水记录每一次余额变动，三者以订单号关联，可逐笔对账。钱包流水以业务类型与订单号拼接的幂等键建唯一索引，"
     "从存储层保证“同一笔业务只入账一次”。")
figure("fig-2-支付三表关系.png", "图 3-2　支付相关三张表的关系")

h(2, "3.3　订单状态机")
body("订单状态机是交易闭环的核心，系统定义六个状态：0 待付款、1 待发货、2 待收货、3 已完成、4 已取消、5 已退款。"
     "状态迁移如表 3-1 与图 3-3 所示。")
table(["当前状态", "触发动作", "操作者", "结果状态", "约束与副作用"],
      [["0 待付款", "支付", "买家", "1 待发货", "校验归属与余额，扣款写流水，记录支付时间"],
       ["0 待付款", "取消订单", "买家", "4 已取消", "商品恢复在售"],
       ["0 待付款", "超时未付", "系统", "4 已取消", "上限 30 分钟；支付返回 6006 且不扣款"],
       ["1 待发货", "确认发货", "卖家", "2 待收货", "生成发货时间"],
       ["2 待收货", "确认收货", "买家", "3 已完成", "商品置已售出；结算给卖家；信用分 +1"],
       ["1 或 2", "申请退款", "买家/卖家", "5 已退款", "款项退回买家余额，商品恢复在售"],
       ["3/4/5", "任何操作", "—", "不变", "终态；退款返回 6008，改状态返回 6005"]],
      widths=[2.4, 2.6, 2.2, 2.4, 6.4], size=9)
figure("fig-1-订单状态机.png", "图 3-3　订单状态机")
body("为避免绕过支付，状态修改接口显式拒绝把状态置为 1（待发货），该状态只能由支付服务在扣款成功后写入。"
     "这一约束把“钱的变动”与“状态推进”绑定在一起，是保证资金一致性的关键设计。")

h(2, "3.4　支付、退款与结算")
body("系统以虚拟余额替代真实资金，界面明确标注“模拟支付·非真实资金”。支付流程为："
     "校验订单归属与状态 → 校验余额 → 扣减余额并写入流水（幂等键为“业务类型:订单号”）→ "
     "更新订单为待发货并记录支付时间 → 写入支付单 → 推送订单卡片。任一步失败即整体回滚。")
body("退款流程为：校验订单处于待发货或待收货 → 将金额退回买家余额并写入退款流水 → 订单置为已退款、"
     "商品恢复在售 → 推送卡片。结算发生在买家确认收货时：把货款记入卖家余额（流水类型为成交结算），"
     "并以“4:订单号”作为幂等键，保证重复确认不会重复入账。")
figure("fig-3-支付时序.png", "图 3-4　支付与结算时序")
body("三个流程共用同一套钱包服务，钱包服务的每一次余额变动都必须伴随一条流水；"
     "对账脚本按“流水累计 = 当前余额”逐用户校验，作为资金一致性的最后一道检查。")

h(2, "3.5　缓存与限流")
body("缓存采用 Cache-Aside 模式，键设计如表 3-2。失效遵循“按数据依赖清理”的原则：商品状态变更时，"
     "除清理商品详情与列表外，还需清理分类列表，因为分类列表中缓存了“各分类在售件数”这一派生数据。")
table(["键", "内容", "失效时机"],
      [["product:list:{条件指纹}", "商品列表分页结果", "商品新增/修改/状态变更/审核通过"],
       ["product:detail:{id}", "商品详情", "商品修改、状态变更、浏览量回写"],
       ["category:list[:top]", "分类树与各分类在售件数", "分类维护、商品状态变更（派生数据）"],
       ["view:dedup:{id}:{visitor}", "浏览量去重标记", "按时间窗口过期"],
       ["rateLimit:{业务}:{维度}", "限流计数", "按窗口过期"]],
      widths=[6.0, 5.0, 6.0], size=9.5)
body("限流针对高频写操作（支付、发消息）按用户维度计数，超阈值返回 429 与提示；"
     "浏览量采用 Redis 去重标记加计数回写的方式，避免每次浏览都写数据库。")

h(2, "3.6　接口与错误码设计")
body(f"系统共 {len(DATA['api'])} 个后端接口，按模块分为认证与用户、商品与分类、收藏、消息、订单、支付、钱包、"
     "评价、推荐、举报与后台管理，完整清单见附录 A。接口统一返回 {code, message, data} 结构。")
body(f"业务错误码共 {len(DATA['codes'])} 个，按模块分段：1xxx 通用、2xxx 用户、3xxx 商品、6xxx 订单与支付、"
     "7xxx 钱包、9xxx 评价。分段的错误码使前端可以按码给出针对性提示，也便于测试用例断言。"
     "核心错误码见附录 B，其中 6004 无权操作、6005 状态不允许、6006 支付超时、6007 已支付、6008 退款不合法、"
     "7001 余额不足是交易闭环中最常被触发的几个。")

h(2, "3.7　消息与订单卡片设计")
body("消息表同时承载私信与系统通知，以 type 字段区分：2 为普通私信，3 为订单卡片。"
     "订单卡片额外使用 order_id 关联订单、action 表示可执行动作、product_id 关联商品，"
     "前端据此渲染为居中的通知卡片并显示按钮。")
table(["字段", "含义", "在卡片中的作用"],
      [["type", "消息类型", "3 表示订单卡片，决定前端渲染样式"],
       ["order_id", "关联订单", "点击卡片跳转订单详情"],
       ["action", "可执行动作", "PAY 去支付 / DELIVER 去发货 / RECEIVE 去收货；为空则无按钮"],
       ["content", "卡片正文", "首行为标题，次行为说明"],
       ["from/to", "收发双方", "用于会话检索与收件人过滤"]],
      widths=[3.0, 4.0, 10.0], size=9.5)
body("卡片设计有两个要点。其一是“按收件人视角写文案”：同一事件对买卖双方生成不同文案，"
     "买家看到“我已下单，待付款”，卖家看到“买家已拍下，待付款”，避免用户被第三人称称呼。"
     "其二是“动作随状态失效”：订单每次推进时先清空该订单历史卡片的 action 字段，只保留当前步骤可执行的动作，"
     "避免出现“已完成仍显示去收货”的一致性缺陷。")
page_break()

# ════════════════════ 第 4 章 ════════════════════
h(1, "第 4 章　系统实现")
h(2, "4.1　用户与权限")
body("用户注册时校验用户名唯一与密码强度，密码以加盐哈希存储；登录成功后签发 JWT，前端将令牌存入本地存储"
     "并在请求头携带。后端以拦截器校验令牌，对需要登录的接口返回 401；对越权访问返回业务码 6004。")
body("前端路由守卫在无令牌时跳转登录页，形成“前端拦截 + 后端校验”的双重保护。"
     "关键代码结构如下（伪代码）：")
code_block("""
// 后端：拦截器中校验令牌与权限
token = request.header("Authorization")
if token 为空        -> 401
payload = verify(token)            // 校验签名与有效期
if payload 过期或进入黑名单 -> 401
request.setAttribute("userId", payload.userId)

// 服务层：越权判断（以订单为例）
order = orderMapper.selectById(orderId)
if order.buyerId != currentUserId && order.sellerId != currentUserId -> 6004
""")

h(2, "4.2　商品发布与内容审核")
body("商品发布需填写标题、描述、价格、分类、成色与交易地点并上传图片，提交后先经机器审核再决定是否上架。"
     "机审包含三类规则：违禁词规则命中即拒绝，词表覆盖学术作弊、证件票据、危险物品、违禁品与赌博色情五类；"
     "引流规则命中关键词或手机号、QQ 号正则时转人工复核；价格规则对非正数直接拒绝、对显著偏高转人工复核。")
body("为避免“代 写”“代*写”等规避写法，审核前对文本做归一化：去除全角空格、全角转半角、"
     "仅保留字母数字与汉字并统一小写，使变形写法在匹配前被还原。命中明细写入机审日志，供管理员复查。")
code_block("""
normalize(text):
    去掉 \\u3000（全角空格）
    全角 ASCII（\\uFF01-\\uFF5E）转半角
    仅保留字母、数字、汉字，统一转小写
规则判定：
    命中 REJECT_WORDS           -> 拒绝（R1）
    命中 REVIEW_WORDS / 手机号 / QQ -> 转人工（R2）
    价格 <= 0 -> 拒绝；价格 > 100000 -> 转人工（R3）
""")

h(2, "4.3　搜索、收藏与推荐")
body("搜索支持关键词、分类与状态组合过滤，并按最新、价格等维度排序；结果为空时展示空状态并提供引导入口。"
     "收藏以关系表实现，商品详情页展示收藏数并提供收藏与取消入口。")
body("推荐采用“候选生成 + 加权排序”两阶段策略。候选生成阶段取三类商品：与用户历史浏览或收藏同分类的在售商品、"
     "全站近期成交量较高的商品、以及随机抽样商品（用于探索）；排序阶段按加权分数降序取前若干条，"
     "权重依次为分类匹配度、商品新鲜度（按发布时间衰减）、热度（成交量与收藏量）与卖家信用分。")
body("该策略不依赖用户规模，冷启动阶段即可给出可解释的结果；不足是难以刻画细粒度偏好。"
     "相比之下协同过滤在行为数据充足时效果更好，但存在冷启动问题。考虑到校园平台行为数据稀疏，"
     "本文选择规则化方案作为基线，并把协同过滤列为后续改进方向。")

h(2, "4.4　私信、实时推送与订单卡片")
body("消息模块同时承载私信与系统通知。私信用于买卖双方沟通，消息落库后通过 WebSocket 推送给对方，"
     "前端收到后即时追加到会话并更新未读数；未读数由后端按会话聚合，进入会话后置为已读。")
body("WebSocket 端点在握手阶段校验令牌，连接建立后按用户维度维护会话集合，"
     "消息推送时按收件人查找连接并发送；若对方离线则仅落库，待其上线后通过历史接口拉取。")
body("订单卡片的实现分为三段：卡片生成（按阶段与收件人生成文案与动作）、卡片入库（写 message 表并推送）、"
     "卡片失效（订单推进时清空历史卡片的动作）。三段的顺序与异常处理为：先清空旧动作，再写入并推送新卡片；"
     "推送失败只记录日志，不影响订单状态，因为订单列表本身已能反映最新状态。")

h(2, "4.5　订单、虚拟支付与结算")
body("下单时校验商品状态与库存、禁止购买自己的商品，生成订单号并写入订单与商品占用，随后推送下单卡片。"
     "支付由独立的支付服务处理：校验归属与状态后调用钱包服务扣款，再更新订单状态并记录支付时间。"
     "若买家超过 30 分钟未支付，定时任务扫描超时订单，自动取消并释放商品。")
body("关键实现要点有三：一是所有写操作在同一事务内完成，避免“扣了钱没改状态”；"
     "二是钱包流水以幂等键加唯一索引，重复请求在存储层被拒绝，服务层捕获后按幂等处理；"
     "三是结算与退款的金额只来自订单记录，不重新计算，避免浮点与规则漂移。")
code_block("""
pay(orderId, requestId):
    开启事务
      order = lockAndLoad(orderId)                  // 悲观锁或乐观版本号
      if order.buyerId != current -> 6004
      if order.status != 0        -> 6005 / 6007
      walletService.pay(buyer, order.amount, key="2:" + order.orderNo)  // 幂等键
      order.status = 1; order.payTime = now()
      insert payment(...)
      orderCardService.notify(order, PAID, buyer)   // 推送卡片（失败不影响事务）
    提交事务
""")

h(2, "4.6　评价与信用分")
body("交易完成后买卖双方可各评价一次，评价包含评分与内容，支持匿名展示；系统限制同一订单对同一对象只能评价一次，"
     "防止刷分。确认收货时双方信用分 +1，评价结果汇总到卖家主页，形成可参考的口碑信息。")

h(2, "4.7　管理后台")
body("后台提供数据看板、商品审核、用户管理与举报处理四类功能。看板展示用户数、商品数、订单数与趋势；"
     "商品审核支持通过、驳回（填写原因）与查看机审日志；用户管理支持禁用账号；举报处理展示举报单与处理状态。"
     "管理员的所有操作写入操作日志表，便于追溯。")

h(2, "4.8　前端实现要点")
body("前端按“布局 + 页面 + 组件 + 组合式函数”组织：布局负责顶栏、导航与钱包展示；"
     "页面按业务模块划分；卡片、状态占位、评价区等抽象为组件；钱包余额以模块级单例共享，保证各页展示一致。"
     "路由采用懒加载，并对页面切换加淡入淡出过渡。")
body("健壮性方面，前端建立了三层兜底：其一是全局渲染错误捕获，组件渲染异常时在页面顶部显示可关闭的提示条"
     "并把错误写入本地存储，避免“白屏且无线索”；其二是图片加载失败的统一回退，避免展示“加载失败”占位；"
     "其三是构建产物更新后的自愈，检测到资源加载失败时自动刷新一次，减少“手动强刷”的运维成本。")
h(2, "4.9　AI 辅助开发的实践与反思")
body("本题目的完成过程大量借助 AI 编程助手，形成了一套相对稳定的协作方式，可分为四个环节，"
     "每个环节都明确“谁负责判断、谁负责产出、用什么校验”。")
table(["环节", "AI 承担的工作", "人工承担的工作", "校验手段"],
      [["需求拆解", "把功能描述拆成用户故事与验收标准草案", "确定优先级与范围，删除不可验证的条目",
        "逐条对照验收标准，确认可测"],
       ["编码实现", "生成控制器、服务、单元测试与前端页面骨架", "确定分层与接口契约，审查业务规则",
        "编译、单元测试、接口实测"],
       ["测试生成", "生成边界用例与异常分支用例", "判断哪些边界真实存在、哪些是伪需求",
        "覆盖率门禁 + 断言有效性检查"],
       ["缺陷定位", "根据报错与堆栈给出候选根因", "验证根因、决定修复方案", "复现 → 修复 → 回归"],
       ["文档撰写", "生成章节草稿、表格与示意图", "核对事实与数据，统一术语与口径", "数字与代码交叉核对"]],
      widths=[2.4, 5.4, 4.6, 4.2], size=8.5)
body("实践中最值得记录的是两类风险。第一类是“生成代码能构建但运行期失败”：AI 容易写出调用了未导入函数、"
     "或引用了不存在的变量的模板代码，而这类错误在构建期与单元测试中都不会暴露；"
     "本文的应对是增加全局渲染错误兜底与静态检查。第二类是“框架隐性约束被忽略”："
     "例如页面过渡组件要求单一根节点，AI 生成的模板却常带多个顶层节点，导致离开该页时新页面空白；"
     "本文的应对是把约束写成可执行脚本，纳入检查。")
body("由此得到的结论是：AI 辅助的收益主要体现在“初稿速度”，而质量的来源仍是人工设定的约束与自动化的校验。"
     "把 AI 产出当作待验证的候选，而不是可直接采信的结果，是使用它的前提。")
page_break()

# ════════════════════ 第 5 章 ════════════════════
h(1, "第 5 章　系统测试与质量保障")
h(2, "5.1　测试策略与分层")
body("系统采用分层自动化测试策略：以单元测试保证核心逻辑与边界，以接口与安全测试保证契约与权限，"
     "以并发与对账测试保证资金一致，以端到端与界面测试保证真实链路可用。")
table(["层次", "用例数", "主要内容"],
      [["后端单元测试", "760", "服务层逻辑、状态机迁移、钱包与支付边界、缓存失效、卡片生成"],
       ["前端纯函数测试", "92", "图片解析、订单动作判定、卡片文案与按钮映射"],
       ["前端组件测试", "15", "评价组件、状态组件等"],
       ["接口与业务测试", "61", "订单、支付、举报、审核接口的正常与异常分支"],
       ["安全测试", "68", "越权、令牌失效、参数注入、限流"],
       ["端到端（真实浏览器）", "31", "注册到收货的主链路、聊天实时性、卡片交互"],
       ["部署与界面验证", "28", "部署健康检查、三态完备、对比度与窄屏"],
       ["并发与对账", "3", "并发支付、并发下单、钱包对账"],
       ["合计", "1058", "后端代码行覆盖率 88.80%（门禁 83%）"]],
      widths=[4.0, 2.2, 8.8], size=9.5)
body("需求与用例之间通过《用户故事验证总表》逐条对应，做到 28 条功能需求全部有自动化覆盖；"
     "端到端与界面验证保留截图作为证据，便于回溯。")

h(2, "5.2　关键用例设计")
table(["编号", "场景", "输入/前置", "预期结果"],
      [["T-01", "支付幂等", "同一订单连续提交两次支付", "仅扣款一次；第二次返回 6007"],
       ["T-02", "支付超时", "订单超过时限未支付", "订单取消、商品恢复在售；此时支付返回 6006 且不扣款"],
       ["T-03", "越权操作", "非交易方操作他人订单", "返回 6004，订单状态不变"],
       ["T-04", "余额不足", "余额小于订单金额", "返回 7001，订单仍为待付款"],
       ["T-05", "退款", "待发货订单由买家申请退款", "返回已退款；余额加回；商品恢复在售"],
       ["T-06", "终态退款", "已完成订单申请退款", "返回 6008，状态不变"],
       ["T-07", "并发支付", "两线程同时支付同一订单", "仅一笔成功；对账后余额与流水一致"],
       ["T-08", "限流", "短时间内高频发起支付", "超过阈值返回 429"],
       ["T-09", "机审拦截", "标题包含违禁词", "发布被拒绝并提示命中内容"],
       ["T-10", "引流复核", "描述包含“微信”或手机号", "发布成功但状态转待审核"]],
      widths=[1.6, 3.0, 5.4, 7.4], size=9)
body("以 T-01 为例，测试同时校验三点：余额只减少一次、钱包流水只有一条、第二次调用返回的码为 6007。"
     "三点缺一不可，因为只断言返回码可能掩盖“扣了两次但第二次被回滚”的问题。")

h(2, "5.3　测试结果")
body("全部 1058 条用例通过，后端行覆盖率 88.80%，高于 83% 的门禁阈值。各层次执行结果如下表。")
table(["测试层次", "用例数", "通过", "失败", "执行方式"],
      [["后端单元测试", "760", "760", "0", "Maven Surefire，CI 阻断"],
       ["前端纯函数测试", "92", "92", "0", "Node 原生 test runner"],
       ["前端组件测试", "15", "15", "0", "Vitest + Vue Test Utils"],
       ["接口与业务测试", "61", "61", "0", "HTTP 脚本，CI 运行"],
       ["安全测试", "68", "68", "0", "HTTP 脚本，CI 阻断"],
       ["端到端（真实浏览器）", "31", "31", "0", "Playwright 驱动 Edge，CI 阻断"],
       ["部署与界面验证", "28", "28", "0", "健康检查 + 截图比对"],
       ["并发与对账", "3", "3", "0", "多线程并发 + 对账脚本"],
       ["合计", "1058", "1058", "0", "—"]],
      widths=[4.2, 2.0, 1.8, 1.6, 5.4], size=9.5)
body("需要说明的是，端到端与界面验证中有三类辅助步骤（数据清理、图片回落、覆盖率采集）被设置为"
     "“允许失败但记录结果”，用于在测试数据被其他套件改动时仍能输出诊断信息；核心断言为阻断式。")

h(2, "5.4　覆盖率与门禁")
body("覆盖率以 JaCoCo 采集，按行覆盖率计入门禁；门禁阈值随覆盖率提升而棘轮上调（当前 83%），"
     "防止覆盖率回退。覆盖率报告按包维度展示，其中订单、支付与钱包三个服务的覆盖率高于全局平均值，"
     "与测试投入的分布一致。")

h(2, "5.5　缺陷驱动改进")
body(f"系统实现完成后，本文采用“真实使用—缺陷记录—根因分析—机制沉淀”的闭环方式持续改进。"
     f"缺陷日志累计记录 {len(DATA['bugs'])} 条缺陷，每条包含现象、根因、修复与验证。"
     "对其中一轮集中实测发现的 8 条缺陷做归纳，得到四类具有普遍性的工程问题。")
table(["编号", "问题模式", "典型实例", "为何测试未发现", "沉淀的机制"],
      [["P1", "构建期不报错、运行时静默失败", "模板调用未导入的函数，卖家卡片整块不渲染",
        "构建与单元测试均不执行模板表达式", "全局渲染错误提示条与错误留痕"],
       ["P2", "框架隐性约束被违反", "模板多根节点与页面过渡不兼容，离开该页即空白",
        "生产环境静默失败，仅开发模式警告", "模板单根静态检查脚本"],
       ["P3", "缓存失效与数据依赖不一致", "分类栏件数与实际在售数量不符",
        "单测只测逻辑，不测派生数据新鲜度", "缓存失效单测固化清理范围"],
       ["P4", "状态与可操作性脱节", "卡片用第三人称称呼收件人；已完成仍显示去收货",
        "只断言写入成功，未断言可检出与可操作", "按视角生成文案；推进时清空历史动作"]],
      widths=[1.2, 3.6, 4.6, 3.6, 3.4], size=8.5)
body("以 P2 为例，问题表现为“从聊天页跳转到任何页面都空白”，而直接访问同一页面却正常。"
     "通过对比“直接访问”与“站内跳转”两种路径，结合路由匹配状态与元素渲染情况，"
     "最终定位为页面模板存在多个顶层节点，而外层过渡组件只能作用于单一根元素，导致离场过渡无法完成。"
     "修复后以静态扫描脚本检查全部页面，发现并修正另外五个同类页面，把该约束从口头约定变为可执行检查项。")
body("这一过程说明：对前端而言，“能构建、能通过单测”并不等于“能正确渲染”；"
     "对缓存而言，失效边界应由数据依赖推导；对消息类界面，按钮属状态派生 UI，不应固化在历史数据中。")

h(2, "5.6　测试结论")
body("测试结果表明：系统覆盖了需求分析中的 28 条用户故事与 92 条验收标准；"
     "越权、重复提交、超时、余额不足、状态非法等场景均返回预期业务码；"
     "并发与对账测试通过，钱包余额与流水可逐笔核对；缺陷有记录、模式有归纳、机制有固化。"
     "系统达到了设计目标，具备可维护性与一定的可扩展性。")
page_break()

# ════════════════════ 第 6 章 ════════════════════
h(1, "第 6 章　总结与展望")
h(2, "6.1　工作总结")
body("本文设计并实现了面向校园场景的二手交易平台，完成了从需求分析、系统设计到实现与测试的完整过程。"
     "主要工作与结论如下：")
bullets([
    "（1）以用户故事与验收标准的形式梳理了 28 条功能需求（92 条验收标准）与 9 条非功能需求，"
    "并通过验证总表与自动化用例逐条对应；",
    "（2）设计了六状态订单状态机与资金三表结构，实现了虚拟余额支付、超时取消、幂等控制、退款回退与成交结算，"
    "形成可对账的交易闭环；",
    "（3）实现了三类规则的内容机器审核与举报处理，配合人工复核形成内容治理链路；",
    "（4）建立了包含 1058 条用例的分层自动化测试体系，后端行覆盖率 88.80%，"
    "并以缺陷日志与四类问题模式支撑持续改进；",
    "（5）形成了 AI 辅助开发的协作方式，并识别出“构建可过、运行期失败”与“框架隐性约束被忽略”两类主要风险，"
    "以静态检查与全局兜底加以控制。",
])
h(2, "6.2　不足")
body("系统仍存在不足：其一，支付为虚拟余额，未接入真实支付渠道，也未设计担保交易与提现流程；"
     "其二，内容审核以规则匹配为主，对图片内容与语义变体的识别能力有限；"
     "其三，推荐以规则与热度结合，尚未引入协同过滤等模型方法；"
     "其四，缺少求购发布、关注卖家与议价等社交化交易功能；"
     "其五，缓存失效依赖人工梳理的数据依赖清单，尚未形成统一的命名空间与自动失效机制；"
     "其六，AI 辅助的产出仍以“草稿”的形式进入流程，缺少对生成内容的批量静态校验，"
     "部分风险依赖人工复核发现。")
h(2, "6.3　展望")
body("后续可从三个方向继续完善：一是引入图片与文本的多模态审核，提升违规内容识别率；"
     "二是把缓存组织为“实体—派生数据”两级命名空间，使失效按依赖自动传播；"
     "三是补充求购墙与关注上新，增强供需匹配与用户留存，并在推荐上尝试协同过滤与冷启动策略。")
page_break()

# ════════════════════ 参考文献 ════════════════════
h(1, "参考文献")
refs = [
    "[1] 教育部. 2024 届全国普通高校毕业生规模预计达 1179 万人[EB/OL]. http://www.moe.gov.cn/.",
    "[2] Spring 团队. Spring Boot Reference Documentation[EB/OL]. https://docs.spring.io/spring-boot/.",
    "[3] 苞米豆. MyBatis-Plus 官方文档[EB/OL]. https://baomidou.com/.",
    "[4] Vue.js 团队. Vue.js 官方文档（Vue 3）[EB/OL]. https://cn.vuejs.org/guide/.",
    "[5] 萨师煊, 王珊. 数据库系统概论[M]. 5 版. 北京: 高等教育出版社, 2014.",
    "[6] 张海藩, 牟永敏. 软件工程导论[M]. 6 版. 北京: 清华大学出版社, 2013.",
    "[7] luoye6. vue3_trade_backend：校园二手商品管理系统[EB/OL]. https://github.com/luoye6/vue3_trade_backend.",
    "[8] giteecode. stuSecond-public：校园二手交易与交流论坛系统[EB/OL]. https://github.com/giteecode/stuSecond-public.",
    "[9] vancece. secondHandMiniprogram：校园二手交易微信小程序[EB/OL]. https://github.com/vancece/secondHandMiniprogram.",
]
for r in refs:
    body(r, indent=False, size=11)

page_break()
h(1, "致　谢")
for line in [
    "本论文的完成离不开许多人的帮助。首先感谢我的指导教师彭程老师与牛泽允老师。从选题方向的确定、"
    "需求与设计的反复打磨，到中期检查与测试阶段的推敲，两位老师都给予了耐心细致的指导，"
    "并多次提醒我把工作做得更扎实、把结论说得更有依据。",
    "感谢在需求调研与试用阶段提供反馈的同学。系统在测试阶段暴露的许多问题，正是来自真实使用中的观察与追问；"
    "这些反馈促成了本文对订单闭环、消息一致性等设计的多轮修正，也让我体会到“可用”与“可靠”之间的距离。",
    "感谢同组同学在联调与部署环节的协助，感谢家人一如既往的理解与支持。",
    "最后，感谢学院提供的学习环境与实验条件。由于本人水平有限，论文中难免存在不足，恳请各位老师批评指正。",
]:
    body(line)

# ════════════════════ 附录 ════════════════════
page_break()
h(1, "附录 A　后端接口清单")
body(f"共 {len(DATA['api'])} 个接口，按控制器分组列出（路径省略统一的 /api 前缀）。")
MODULE_CN = {"Admin": "后台管理", "Auth": "认证", "Category": "分类查询", "CategoryManage": "分类管理",
             "CategoryModule": "分类", "Evaluation": "评价", "Favorite": "收藏", "Health": "健康检查",
             "Message": "消息", "Order": "订单", "Payment": "支付", "Product": "商品",
             "ProductModule": "商品管理", "ProductSearch": "搜索", "Recommend": "推荐", "Report": "举报",
             "User": "用户", "UserProfile": "用户资料", "Wallet": "钱包"}
rows = []
for a in DATA["api"]:
    path = a["path"].replace("/api", "", 1) or "/"
    cls = a["cls"].replace("Controller", "")
    rows.append([a["method"], path, MODULE_CN.get(cls, cls)])
table(["方法", "路径", "所属模块"], rows, widths=[2.0, 9.0, 4.0], size=8.5)

page_break()
h(1, "附录 B　业务错误码")
body(f"共 {len(DATA['codes'])} 个错误码，按模块分段：1xxx 通用、2xxx 用户、3xxx 商品、6xxx 订单与支付、"
     "7xxx 钱包、9xxx 评价。")
table(["错误码", "含义"], [[c["code"], c["msg"]] for c in DATA["codes"]], widths=[2.6, 12.4], size=8.5)

page_break()
h(1, "附录 C　用户故事与验收标准清单")
body("共 28 条功能需求、92 条验收标准，按 MoSCoW 方法划分优先级。")
table(["编号", "用户故事", "优先级", "AC 数"],
      [[s["id"], s["title"], s["prio"], s["ac"]] for s in DATA["stories"]],
      widths=[3.4, 8.2, 2.2, 1.6], size=9)

page_break()
h(1, "附录 D　缺陷记录清单")
body(f"共 {len(DATA['bugs'])} 条缺陷记录，按发现顺序排列；每条在缺陷日志中包含现象、根因、修复与验证。")
table(["编号", "级别", "问题描述"],
      [[b["id"], b["level"].replace(" · ", "/"), b["title"]] for b in DATA["bugs"]],
      widths=[2.2, 3.4, 9.4], size=8.5)

# ── 页脚页码 ──
footer = doc.sections[0].footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
_font(fp.add_run("第 "), "宋体", 9)
run = fp.add_run()
for tag, attr, text in (("w:fldChar", "begin", None), ("w:instrText", None, "PAGE"), ("w:fldChar", "end", None)):
    el = OxmlElement(tag)
    if attr:
        el.set(qn("w:fldCharType"), attr)
    if text:
        el.text = text
    run._r.append(el)
_font(fp.add_run(" 页"), "宋体", 9)

doc.save(OUT)
print(f"  ✓ 已生成 {OUT.name}")
print(f"    段落 {len(doc.paragraphs)} / 表 {len(doc.tables)} / 图 {len(doc.inline_shapes)} / 正文约 {WORDS[0]} 字")
print(f"    大小 {OUT.stat().st_size / 1024:.0f} KB")
