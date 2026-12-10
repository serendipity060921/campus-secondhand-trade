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
# 学院规范：上/下 2.5cm、左/右 2.0cm、装订线 0.5cm（左）
sec.top_margin = sec.bottom_margin = Cm(2.5)
sec.left_margin, sec.right_margin = Cm(2.0), Cm(2.0)
sec.gutter = Cm(0.5)
sec.header_distance, sec.footer_distance = Cm(1.5), Cm(1.5)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"          # 西文与数字
normal.font.size = Pt(12)                     # 小四
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
normal.element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
normal.paragraph_format.line_spacing = 1.25   # 多倍行距 1.25
normal.paragraph_format.space_after = Pt(0)

WORDS = [0]


def _font(run, name="宋体", size=12, bold=False, latin="Times New Roman"):
    """中文用 name（宋体/黑体），西文与数字统一 Times New Roman"""
    run.font.name = latin
    run.font.size = Pt(size)
    run.bold = bold
    run.element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.element.rPr.rFonts.set(qn("w:ascii"), latin)
    run.element.rPr.rFonts.set(qn("w:hAnsi"), latin)


def h(level, text, new_page=None):
    """正文标题：一级三号黑体、二级小三黑体、三级四号黑体（均黑体、不倾斜）"""
    p = doc.add_paragraph(style={1: "Heading 1", 2: "Heading 2", 3: "Heading 3"}[level])
    pf = p.paragraph_format
    pf.line_spacing = 1.25
    pf.space_before = Pt(18 if level == 1 else (12 if level == 2 else 6))
    pf.space_after = Pt(12 if level == 1 else 6)
    pf.keep_with_next = True
    run = p.add_run(text)
    _font(run, "黑体", {1: 16, 2: 15, 3: 14}[level], bold=True)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p


def front_title(text):
    """前置部分题头（摘要/Abstract/目录）：三号黑体居中，但不进目录。

    做法：不用 Heading 样式 —— Word 的目录域只收 Heading 1-3，
    这样"摘要/Abstract/目录"就不会出现在目录里（符合规范要求）。
    """
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.line_spacing = 1.25
    pf.space_before = Pt(6)
    pf.space_after = Pt(18)
    run = p.add_run(text)
    _font(run, "黑体", 16, bold=True)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p


def body(text, indent=True, size=12):
    text = text.replace("**", "")          # docx 不识别 Markdown 加粗，去掉星号
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.25
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)   # 首行缩进 2 字符
    _font(p.add_run(text), "宋体", size)
    WORDS[0] += len(text)
    return p


def code_block(text):
    for line in text.strip("\n").split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(1.0)
        _font(p.add_run(line), "Consolas", 9.5)


def bullets(items):
    for it in items:
        body(it)


# 表题按出现顺序自动取用（规范：表序表题小五宋体、置于表格上方，逐章编号）
TABLE_CAPTIONS = [
    "表 1-1　工作量统计",
    "表 2-1　技术选型",
    "表 2-2　功能需求（核心摘录）",
    "表 2-3　非功能需求",
    "表 2-4　与同类开源实现的差异",
    "表 3-1　数据库表清单",
    "表 3-2　订单状态迁移",
    "表 3-3　缓存键设计",
    "表 3-4　消息与订单卡片字段",
    "表 4-1　AI 辅助开发的环节分工",
    "表 5-1　分层测试构成",
    "表 5-2　关键用例设计",
    "表 5-3　分层执行结果",
    "表 5-4　四类问题模式与对应机制",
    "表 A-1　后端接口清单",
    "表 B-1　业务错误码",
    "表 C-1　用户故事与验收标准清单",
    "表 D-1　缺陷记录清单",
]
_TABLE_SEQ = [0]


def table(headers, rows, widths=None, size=9, header_size=9, caption=None):
    """三线表 + 表题（小五宋体，居中，置于表格上方）"""
    if caption is None and _TABLE_SEQ[0] < len(TABLE_CAPTIONS):
        caption = TABLE_CAPTIONS[_TABLE_SEQ[0]]
        _TABLE_SEQ[0] += 1
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.line_spacing = 1.25
        cap.paragraph_format.space_before = Pt(6)
        _font(cap.add_run(caption), "宋体", 9)      # 表序表题：小五号宋体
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
    cap.paragraph_format.line_spacing = 1.25
    cap.paragraph_format.space_after = Pt(6)
    _font(cap.add_run(caption), "宋体", 9)          # 图序图题：小五号宋体


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)



def _set_page_numbering(section, fmt, start=None):
    """设置节的页码格式：fmt 取 'lowerRoman' / 'decimal'"""
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))


def _add_page_field(section):
    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    _font(run, "Times New Roman", 9)          # 页码：Times New Roman 小五
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = "PAGE"
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, end):
        run._r.append(el)



# ════════════════════ 封面（按 2025 版范文）════════════════════
def _cover_line(text, size=16, font="仿宋_GB2312", bold=False, space_after=0):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    _font(run, font, size, bold=bold)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p


_cover_line("毕业论文（设计）", size=36, font="仿宋", bold=True, space_after=24)
_cover_line("AI 辅助下的校园二手交易平台", size=26, font="楷体", bold=True, space_after=0)
_cover_line("设计与实现", size=26, font="楷体", bold=True, space_after=36)

for label, value in (("教学单位", "计算机学院"), ("专业名称", "软件工程"),
                     ("班　　级", "软工 23EF"), ("学　　号", "2023030203055"),
                     ("学生姓名", "黎　钟"), ("指导教师", "彭　程　牛泽允"),
                     ("指导单位", "计算机学院"), ("完成时间", "2026 年 12 月")):
    _cover_line(f"{label}：{value}", size=16, space_after=6)

_cover_line("电子科技大学中山学院教务处制发", size=16)

page_break()

# ════════════════════ 摘要 ════════════════════
front_title("摘　要")
body("校园里的闲置物品并不少：课程结束后用不上的教材、换代下来的耳机、毕业带不走的小家电。"
     "它们的共同点是价格低、成色尚可、交易就在同一个校区内完成。真正的麻烦不在“有没有货”，"
     "而在三处：信息散在各种群里、成交之后没有任何记录、遇到纠纷双方都拿不出凭据。"
     "本文做的就是把这些环节接起来——从发布、发现、沟通，到下单、支付、交付、评价，"
     "让一笔校园二手交易从头到尾都有据可查。")
body("题目的前半部分“AI 辅助”不是修辞。从需求拆解、写代码、造测试用例，到定位缺陷、成文，"
     "整个过程中 AI 助手都在场，实际形成的分工是：人定方向、AI 出草稿、人复核并验证。"
     "这中间踩过坑——AI 写的代码可以编译通过、单测也过，但页面一打开就是空白；"
     "原因是模板里调了没导入的函数，或者模板有多个根节点。这类错误在构建阶段完全静默，"
     "只能靠运行期兜底与静态检查拦住。这一点构成了本文的一条支线，在第 4.9 节展开。")
body("实现上前后端分离：后端 Spring Boot 3 + MyBatis-Plus，MySQL 存业务数据，Redis 管缓存与限流，"
     "WebSocket 负责消息推送；前端 Vue 3 + Element Plus。最终落地 15 张表、64 个接口，"
     "前端按页面—组件—组合式函数三层组织。")
body("业务侧最关键的是订单状态机。六个状态之间只允许特定迁移，其中“待付款→待发货”只能由支付服务在扣款成功后写入，"
     "商品状态与订单状态修改接口都拒绝越权设置。围绕这台状态机，补上了三件容易被忽略的事："
     "超时 30 分钟未付自动取消并释放商品；重复提交支付只扣一次（钱包流水以“业务类型:订单号”做幂等键并建唯一索引）；"
     "买家确认收货时把货款结算给卖家。内容侧另做了机审与举报：违禁词直接拒绝，"
     "留联系方式或异常价格转人工。订单每推进一步，交易双方各收一张卡片，文案按收件人视角写——"
     "买家看到“我已下单”，卖家看到“买家已拍下”。")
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

front_title("Abstract")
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
front_title("目　录")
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

# ════════════════════ 正文（新分节：页码从 1 开始、阿拉伯数字）════════════════════
from docx.enum.section import WD_SECTION  # noqa: E402

body_sec = doc.add_section(WD_SECTION.NEW_PAGE)
body_sec.footer.is_linked_to_previous = False
_set_page_numbering(body_sec, "decimal", 1)
_add_page_field(body_sec)

h(1, "第 1 章　绪论")
h(2, "1.1　研究背景与意义")
body("讲具体一点。一门课结课，教材就闲置了；手机换新，旧耳机跟着落灰；毕业离校，台灯、衣架、小风扇"
     "带不走。这些东西单件几十元到两三百元，成色多半还不错，买家几乎都在同一个校区——"
     "走几步路就能当面验货、当面交钱。这让“校内面交”成为最自然的交易形态，"
     "也让平台不必承担物流与售后的复杂度。")
body("这不是个别现象。教育部公布的数据显示，2024 届全国普通高校毕业生达 1179 万人，在校生规模还要更大。"
     "学生群体的消费更新快，很多物品的实际使用周期不到一学年，于是持续产生“还能用、但我用不上了”的存量。")
body("这类交易有几个特点，直接决定了设计取舍。商品标准化程度低，“九成新”到底多新只能看图和当面判断；"
     "客单价低，用户不愿意为交易付太多额外成本；交易半径小，见个面就能交付。"
     "所以平台真正要解决的是两件事：让合适的物品被需要它的人看见，以及让这一笔交易留下可查的记录。"
     "物流、售后、担保这类通用电商的重资产环节，在校园场景里既没必要、也做不动。")
body("现有的两个渠道各有短板。QQ 群、微信群发一条就被刷走，翻历史记录要靠人工，也没法按分类筛；"
     "公告栏更是彻底的单向广播。更麻烦的是成交之后：付了钱对方没发货、商品和描述不符，"
     "双方手里只有几句聊天记录。此外，代写代考、违禁物品、把人往站外引的内容也没有任何拦截手段。"
     "把这几件事拢到一个系统里做，是本课题的出发点。")

h(2, "1.2　国内外研究现状")
body("闲鱼、转转这类综合平台功能很全，但它们是按全社会交易设计的：实名与芝麻信用、物流体系、"
     "售后仲裁、平台担保，一套下来对二十几元的面交来说太重。"
     "更关键的是它们不提供校园身份约束，出了问题也难与学校的管理制度衔接。")
body("开源侧面能看到不少同类实现。luoye6/vue3_trade_backend 用 Spring Boot + Vue3 + TS，"
     "在商品管理之外接了图表分析和聊天；giteecode/stuSecond-public 把二手交易、校园论坛、表白墙放在一起；"
     "vancece/secondHandMiniprogram 走小程序 + 云开发路线。它们的共同点是“能演示”："
     "商品能发、能搜、能聊、后台能管。真正薄弱的是三处——订单只有一个“下单/完成”的粗状态，"
     "钱怎么走没有闭环；违规内容基本不拦；几乎没有自动化测试。")
body("这些实现给了本文技术选型上的参照，也正好标出了空白：订单状态与资金如何严格对应、"
     "内容怎么在发布环节拦住、质量怎么证明而不是“我测过了”。以下三章分别对这三处作答。")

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
     "完整清单见附录 C，表 2-2 摘录核心部分。")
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

h(2, "2.4　与同类实现的差异")
body("把本文与第 1.2 节提到的几类实现放在一起对比，差异集中在交易闭环、内容治理与质量证明三点，见下表。"
     "表格里只列可核验的事实，不做主观评价。")
table(["对比项", "同类开源实现的一般做法", "本文的做法", "可核验依据"],
      [["订单状态", "下单 / 完成两状态，或以物流状态代替", "六状态机 + 迁移约束（待发货只能由支付写入）",
        "3.3 节表 3-1，章节 6.x 错误码"],
       ["资金流转", "多数无支付，或直接标记“已付款”", "虚拟余额扣款、流水幂等、退款回退、成交结算",
        "wallet_flow 唯一索引 + 对账脚本"],
       ["超时处理", "少见", "30 分钟未付自动取消并释放商品，支付返回 6006", "定时任务 + 用例 T-02"],
       ["内容治理", "基本不拦", "违禁词拒绝、引流与异常价格转人工、留存机审日志", "第 4.2 节，moderation_log"],
       ["消息形态", "仅普通聊天", "私信 + 订单卡片，卡片按收件人视角生成、动作随状态失效", "3.7 节字段表"],
       ["质量证明", "多数无自动化测试", "1058 条用例、行覆盖率 88.80%、31 条缺陷记录", "第 5 章与附录 D"]],
      widths=[2.2, 5.0, 5.6, 3.8], size=8.5)
body("这六行也说明了本文的取舍：没有去堆功能数量（求购、议价、关注卖家都没做），"
     "而是把交易与质量两条线做到底。")

h(2, "2.5　主要场景与例外流")
body("主成功场景按页面动作串起来是这样的：A 在发布页填入标题、价格、成色并上传图片，"
     "机审通过后商品出现在目录里；B 从首页或搜索结果进入详情，点“私聊卖家”约定时间地点；"
     "B 下单，进入订单页点“去支付”，余额扣减、状态转待发货；A 收到卡片后点“去发货”；"
     "B 当面收货，回订单页点“确认收货”；系统把货款结算给 A，双方信用分加一并开放评价入口。")
body("例外流在实现里都有对应的错误码：支付超时后再点支付返回 6006 且不扣款；"
     "非交易方打开别人订单返回 6004；状态不允许的操作返回 6005；重复支付返回 6005（实测，"
     "设计文档曾写 6007，见 5.5 节的缺陷记录）；"
     "对已完成订单申请退款返回 6008；余额不足返回 7001。发布环节的两个分支是："
     "命中违禁词直接拒绝，命中引流规则则保存为待审核由管理员判断。")
page_break()

# ════════════════════ 第 3 章 ════════════════════
h(1, "第 3 章　系统设计")
h(2, "3.1　总体架构")
body("整体是前端单页应用加后端分层服务。绝大多数交互走 HTTP，只有三处需要长连接："
     "聊天消息、订单卡片、对方是否在线——这三处如果靠轮询，延迟和请求量都不划算，所以走 WebSocket。"
     "后端按控制器、服务、数据访问三层划分，把登录校验、越权拦截、限流、缓存、异常处理这些"
     "每个接口都要做的事抽到拦截器与切面里，业务代码只写业务。")
figure("fig-4-总体架构.png", "图 3-1　系统总体架构", width=15.5)
body("请求怎么走看图 3-1 就清楚了：静态资源由 Nginx 直接给出去，省掉一次 Java 进程的转发；"
     "/api 开头的走反向代理到后端；/ws 的连接在握手时升级为 WebSocket，之后由后端按用户维护会话集合。"
     "这样分的好处是前端部署与后端重启互不影响。")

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
body("资金相关的三张表放在一起看才有意义。orders 记业务状态，payment 记一次支付尝试的结果，"
     "wallet_flow 记每一次余额变动，三者用订单号串起来。对账脚本做的事很朴素：把某个用户的流水按类型累加，"
     "和 wallet.balance 比一次，不等就报警。这一轮测试里它抓到过一次问题——结算漏写，"
     "余额和流水差了正好一笔货款。")
body("wallet_flow 的幂等键是“业务类型:订单号”拼出来的字符串，上面建了唯一索引。"
     "把幂等放到存储层而不是靠代码判断，是因为并发下“先查再写”本身就有窗口；"
     "唯一索引冲突时服务层捕获并当作幂等成功处理，接口保持幂等语义。")
figure("fig-2-支付三表关系.png", "图 3-2　支付相关三张表的关系")

h(2, "3.3　订单状态机")
body("订单状态机是交易闭环的核心，系统定义六个状态：0 待付款、1 待发货、2 待收货、3 已完成、4 已取消、5 已退款。"
     "状态迁移如表 3-2 与图 3-3 所示。")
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
body("这里有一条必须守住的约定：通用的状态修改接口显式拒绝把状态设成 1（待发货），"
     "这个状态只允许支付服务在扣款成功后写入。原因很直接——如果谁都能把订单改成“待发货”，"
     "买家没付钱也能发货，卖家没发货也能推进流程，后面的退款与结算就全乱了。"
     "把状态推进绑在资金动作上，是这套设计里最不该省的一条。")

h(2, "3.4　支付、退款与结算")
body("资金走虚拟余额，页面上一直标着“模拟支付·非真实资金”，避免误解。"
     "一次支付要做六件事：确认订单属于当前用户、确认状态是待付款、确认余额够、扣钱并写流水、"
     "把订单改成待发货并记下时间、写支付单。这六件在一个事务里，任何一步失败全回滚——"
     "宁可失败让用户重试，也不能出现“钱扣了状态没变”。")
body("退款只能发生在待发货与待收货两个阶段：钱退回买家余额、写一条退款流水、订单转已退款、"
     "商品重新上架。已完成、已取消、已退款的订单再申请退款，直接返回 6008。")
body("结算的时机放在买家确认收货那一刻，而不是发货。因为校园面交没有物流签收，"
     "只有买家说“收到了”，钱才该到卖家账上。结算同样用幂等键（4:订单号），"
     "买家连点两次确认收货，卖家也只会多一笔货款。")
figure("fig-3-支付时序.png", "图 3-4　支付与结算时序")
body("三个流程共用同一套钱包服务，钱包服务的每一次余额变动都必须伴随一条流水；"
     "对账脚本按“流水累计 = 当前余额”逐用户校验，作为资金一致性的最后一道检查。")

h(2, "3.5　缓存与限流")
body("缓存是 Cache-Aside：读先查缓存，没有就查库再写回。键的设计见表 3-3，都是“实体 + 条件”的扁平结构，"
     "方便在 redis-cli 里用 KEYS 直接排查。")
body("失效策略踩过一次坑。最初只在商品变更时清了商品详情和商品列表，分类列表没动；"
     "而分类列表里存着“各分类在售件数”，于是首页分类栏显示 11 件、点进去只有 9 张卡片，"
     "数字一直是旧的，直到 TTL 到期才自愈。教训是：**缓存失效要按数据依赖推导，"
     "不能按“哪个接口发生了变更”推导**——商品状态影响的不只是商品本身，还有件数这类派生数据。"
     "现在商品变更会同时清三类缓存，并有一条单测盯着这个行为。")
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
body(f"错误码共 {len(DATA['codes'])} 个，按业务线分段，见附录 B。分段的实际好处有两点："
     "前端可以按 code 直接决定提示文案与后续动作（6006 就提示“已超时，商品已重新上架”，"
     "而不是笼统的“支付失败”）；测试里断言 code 比断言中文提示稳定得多。"
     "交易闭环里最常出现的是 6004（越权）、6005（状态不允许）、6006（超时）、6007（已支付）、"
     "6008（退款不合法）和 7001（余额不足）。")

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
body("注册时只做必要的校验：用户名不能重复、密码长度达标，密码存加盐哈希而不是明文。"
     "登录成功签发 JWT，前端放本地存储，之后每个请求带在 Authorization 头里。"
     "后端的拦截器先把令牌验一遍，签名不对或过期直接 401；令牌有效再进业务，"
     "涉及订单的操作还要判断“你是不是这笔订单的买卖双方”，不是就返回 6004。")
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
body("发布页收标题、描述、价格、分类、成色、交易地点和图片，提交后先进机审，不是直接上架。"
     "规则分三档：违禁词命中直接拒（词表按学术作弊、证件票据、危险物品、违禁品、赌博色情五类组织，"
     "约三十个词）；描述里出现“微信”“扫码”或手机号、QQ 号则转人工，不直接拒；"
     "价格非正数拒，超过十万元转人工。三档的区别在于“确定违规”和“可能另有隐情”。")
body("绕过词表最常见的写法是插空格或符号，比如“代 写”“代*写”。所以匹配前先归一化："
     "去掉全角空格、把全角字符转半角、只留字母数字和汉字并转小写——插进去的符号在这一步被抹掉，"
     "“代*写”还原成“代写”后被命中。命中明细连同命中的字段写进机审日志，管理员在后台能看到"
     "“标题疑似留手机号”这种具体原因，而不是一个笼统的“审核未通过”。")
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
      if order.status != 0        -> 6005        # 非待付款一律拒绝；重复支付实测也返回 6005（BUG-44）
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
body("这一节的写法和其他章节不太一样：它记录的是过程，而不是结果。整个过程 AI 助手一直在场，"
     "但用法不是“一句话让它写完”，而是按环节分工——每个环节都先说清谁负责判断、谁负责产出、拿什么校验。")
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
body("有两类错误反复出现，值得单独记下来。第一类是“编译通过、页面空白”。最典型的一次是商品详情页："
     "管理员发布的商品一切正常，换成别的卖家就整块不出内容。查下去发现模板里调用了 resolveImageUrl，"
     "但 script 里根本没有导入它；管理员没有头像，三元表达式走不到那个分支，于是“恰好”正常。"
     "这类错误构建不报、单测也覆盖不到，只能在运行期兜底——现在全局会接住渲染异常并在页面顶部提示原因。")
body("第二类是“框架的隐性约定被忽略”。有一次从聊天页点对方头像进卖家主页，进去就是一片空白；"
     "换成直接输地址访问同一页面却正常。对比两条路径后才定位到：聊天的模板有三个顶层节点，"
     "而外层过渡组件只接受单一根节点，离场过渡卡住，新页面就永远进不来。"
     "顺着这个线索把全部页面扫了一遍，又找出五个同类页面。")
body("两件事指向同一个结论：AI 带来的主要是“初稿速度”，质量的来源仍然是人事先设定的约束与可执行的校验。"
     "把生成结果当成待验证的候选，而不是可以直接采信的结论——这是使用它的前提。")
page_break()

# ════════════════════ 第 5 章 ════════════════════
h(1, "第 5 章　系统测试与质量保障")
h(2, "5.1　测试策略与分层")
body("测试按“出错代价”分层。逻辑算错、边界漏判，用单元测试兜，跑得快、定位准；"
     "契约变了、权限漏了，用接口与安全测试兜；钱算错最贵，所以单独做并发与对账；"
     "至于“用户点了按钮到底发生了什么”，只能靠真实浏览器跑一遍。"
     "四层的比例是刻意安排的：760 条单元测试打底，31 条端到端只覆盖主链路，不追求数量。")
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
body("用例与需求的关系是逐条登记的：28 条用户故事、92 条验收标准，在《用户故事验证总表》里"
     "各自指向具体套件与用例编号，没有“写了但没验”的条目。端到端那 31 条还留了截图，"
     "需要回溯时可以直接翻。")

h(2, "5.2　关键用例设计")
table(["编号", "场景", "输入/前置", "预期结果"],
      [["T-01", "支付幂等", "同一订单连续提交两次支付", "仅扣款一次；第二次返回 6005（实测）"],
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
body("以 T-01 为例，测试同时校验三点：余额只减少一次、钱包流水只有一条、第二次调用被拒绝。"
     "三点缺一不可，因为只断言返回码可能掩盖“扣了两次但第二次被回滚”的问题。")

h(2, "5.3　测试结果")
body("1058 条全部通过，后端行覆盖率 88.80%，比 83% 的门禁高五个多点。逐层结果见下表。"
     "覆盖率最高的是订单、支付、钱包三个服务——因为这一块的每个分支都写了用例，"
     "包括“余额刚好等于金额”“幂等键重复”这种极端情况。")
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
body("有一点需要交代：端到端与界面验证里有三个辅助步骤不设阻断——数据清理、图片回落、覆盖率采集。"
     "原因是它们依赖测试库的当前状态，前面的套件改动数据就可能失败；但它们失败时仍会打印诊断信息，"
     "真问题照样能看到。核心断言则全部阻断，一条失败就构建失败。")

body("除脚本化用例外，本文还把接口与安全的主要分支用 pytest 重写了一遍（34 条，见 `tests/pytest`）："
     "登录态、余额、商品池、待付款订单等前置条件用 fixture 统一管理，边界值用参数化表达，"
     "产出 HTML 报告并接入 CI。这一步的收益不在用例数量，而在**可维护性**："
     "原来每个脚本各自实现登录与断言，改造后新增一条用例平均只需十几行。")

h(2, "5.4　性能测试")

body("功能与安全之外，本文对只读接口做了一轮压测作为性能基线（locust，50 并发、持续 60 秒，"
     "只读接口为主以避免产生业务数据）。汇总结果：4 407 次请求、**0 失败**、平均 74 QPS。"
     "分接口看，商品列表 43.5 QPS、P95 12 ms；商品详情 P95 32 ms；钱包 P95 12 ms。")
body("两处值得记录的现象。其一是登录接口平均 301 ms，明显高于其他接口 —— 原因是密码校验使用 bcrypt，"
     "属于安全与性能的正常取舍，可考虑在校园场景下适当降低计算强度。"
     "其二是列表与详情接口的 P99（92 ms / 260 ms）远高于 P95（12 ms / 32 ms），"
     "呈长尾分布，初步判断与 JIT 预热、GC 以及详情接口的多表查询有关，"
     "后续可通过慢查询日志确认并考虑合并查询或加缓存。")

h(2, "5.5　覆盖率与门禁")
body("覆盖率用 JaCoCo 采集，口径是行覆盖率。门禁阈值不是固定值，而是随覆盖率一起往上抬的棘轮"
     "（当前 0.83）：覆盖率涨了就抬门槛，跌了直接构建失败。这样做的效果是“只能变好不能变差”，"
     "避免新增代码不写测试却没人发现。")

h(2, "5.6　缺陷驱动改进")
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
body("迁移到 pytest 框架时还暴露了一处**文档与实现不一致**：设计文档写“重复支付返回 6007（已支付）”、"
     "“非法状态修改返回 6005”，而实现中重复支付落在 6005（状态不允许）分支，"
     "把订单直接改成待发货则被参数校验层以 400 拦下。用例最初照文档写断言，一跑就红——"
     "这正是把测试当作“规格核对工具”的价值：两处说法不同，本身就该被发现。"
     "处理方式是用例按真实行为断言并注明差异，同时记入缺陷日志（BUG-44），文档表述同步更正。")

body("P2 那次排查值得单独说。现象是“在消息里点对方头像进卖家主页，进去全白”，"
     "但把地址直接敲进浏览器却是正常的。同一页面、两条路径、两种结果，说明问题不在目标页，而在“怎么离开上一页”。"
     "顺着这个思路对比了两条路径的路由状态与元素渲染：路由确实匹配到了 SellerHome，"
     "但页面上一个元素都没有，接口也没发出请求。真正的原因是聊天页模板有三个顶层节点，"
     "而布局层的过渡组件只认单一根节点——离场过渡卡在中间，新页面永远进不来。"
     "修好之后写了个脚本扫全部页面，又找出五个同样的写法，现在这条约束由脚本守着，不再靠人记。")
body("四类问题其实指向同一件事：**能通过构建、能跑通单测，并不等于能用**。"
     "前端要真打开看，缓存要看派生数据新不新鲜，消息界面上的按钮要跟着状态走而不是钉死在历史里。"
     "这些都不是框架会替你检查的东西，只能自己立规矩、再把它变成脚本或断言。")

h(2, "5.7　测试结论")
body("回到需求本身：28 条用户故事、92 条验收标准，每一条都能指到具体用例，没有“写了但没验”的条目。"
     "边界行为也是确定的——越权 6004、状态非法 6005（重复支付同样落在这一码）、超时 6006、终态退款 6008、"
     "余额不足 7001，都有用例盯着。资金侧用对账脚本核对到每一笔流水，两个线程同时抢一笔订单也只会有一笔入账。"
     "至于缺陷，31 条记录里每一条都写了根因和验证方式；四类问题模式各自对应了静态检查、单测断言、"
     "全局兜底与状态驱动 UI 四种机制。")
page_break()

# ════════════════════ 第 6 章 ════════════════════
h(1, "第 6 章　总结与展望")
h(2, "6.1　工作总结")
body("从零到能跑通一笔完整交易，这篇论文记录了其中每一步：需求怎么拆、表怎么设计、"
     "状态机怎么约束、钱怎么保证不丢、缺陷怎么发现又不复发。下面按四点收拢。")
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
body("局限也很清楚。支付是虚拟余额，没有接真实渠道，也就谈不到担保交易与提现；"
     "内容审核靠规则匹配，“代写”能拦，换一种说法或者用图片就未必；"
     "推荐是规则加热度，行为数据一旦稀疏，效果就接近“按分类推热门”；"
     "求购、关注卖家、议价这些社交化功能一个都没做。缓存失效仍然依赖人工维护的数据依赖清单，"
     "新增派生数据时容易漏清——这一轮就漏过一次分类件数。")
body("还有一点是关于 AI 辅助自身的：目前对生成内容的校验是“出了问题再补机制”，"
     "缺少在提交代码前就批量执行的静态检查，部分风险仍靠人工复核发现。")
h(2, "6.3　展望")
body("后续可从三个方向继续完善：一是引入图片与文本的多模态审核，提升违规内容识别率；"
     "二是把缓存组织为“实体—派生数据”两级命名空间，使失效按依赖自动传播；"
     "三是补充求购墙与关注上新，增强供需匹配与用户留存，并在推荐上尝试协同过滤与冷启动策略。")
page_break()

# ════════════════════ 参考文献 ════════════════════
h(1, "参考文献")
refs = [
    "[1] 教育部. 2024 届全国普通高校毕业生规模预计达 1179 万人[EB/OL]. "
    "(2023-12-05)[2026-12-10]. http://www.moe.gov.cn/.",
    "[2] Spring Team. Spring Boot Reference Documentation[EB/OL]. "
    "[2026-12-10]. https://docs.spring.io/spring-boot/.",
    "[3] Vue.js Team. Vue.js Documentation (v3)[EB/OL]. "
    "[2026-12-10]. https://vuejs.org/guide/.",
    "[4] 苞米豆. MyBatis-Plus 官方文档[EB/OL]. "
    "[2026-12-10]. https://baomidou.com/.",
    "[5] OWASP Foundation. OWASP Top 10: 2021[EB/OL]. "
    "[2026-12-10]. https://owasp.org/Top10/.",
    "[6] Gamma E, Helm R, Johnson R, et al. Design Patterns: Elements of Reusable "
    "Object-Oriented Software[M]. Boston: Addison-Wesley, 1994: 1-395.",
    "[7] Fowler M. Patterns of Enterprise Application Architecture[M]. Boston: "
    "Addison-Wesley, 2002: 1-533.",
    "[8] luoye6. vue3_trade_backend: 校园二手商品管理系统[EB/OL]. "
    "[2026-12-10]. https://github.com/luoye6/vue3_trade_backend.",
    "[9] giteecode. stuSecond-public: 校园二手交易与交流论坛系统[EB/OL]. "
    "[2026-12-10]. https://github.com/giteecode/stuSecond-public.",
    "[10] vancece. secondHandMiniprogram: 校园二手交易微信小程序[EB/OL]. "
    "[2026-12-10]. https://github.com/vancece/secondHandMiniprogram.",
]
for r in refs:
    body(r, indent=False, size=10.5)     # 参考文献内容：五号宋体，左对齐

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

# ── 分节与页码（规范：前置部分罗马数字，正文起阿拉伯数字，页脚居中、TNR 小五）──
# 前置部分（封面 → 目录）用罗马数字；正文另起一节，页码从 1 开始
_set_page_numbering(doc.sections[0], "lowerRoman", 1)
_add_page_field(doc.sections[0])

doc.save(OUT)
print(f"  ✓ 已生成 {OUT.name}")
print(f"    段落 {len(doc.paragraphs)} / 表 {len(doc.tables)} / 图 {len(doc.inline_shapes)} / 正文约 {WORDS[0]} 字")
print(f"    大小 {OUT.stat().st_size / 1024:.0f} KB")
