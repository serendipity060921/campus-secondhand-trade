#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「独创性声明」模板（等学校正式表下来可直接替换）

依据：《毕业论文（设计）撰写格式规范》装订要求第 10 条 ——「独创性声明（单独存档）」，
     并在目录要求里写明「独创性声明…不收录在目录中」。
老师发来的三份材料里没有该表格（范文无、规范只有文字、zip 里只有三份评分标准），
所以先给一份通用模板：打印后手写签名，等学院下发正式表再替换。
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt  # noqa: E402

OUT = Path(r"D:\毕业设计交付\1-论文\独创性声明-模板（待学校正式表替换）.docx")
OUT.parent.mkdir(parents=True, exist_ok=True)

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.5)
sec.left_margin = sec.right_margin = Cm(2.0)

normal = doc.styles["Normal"]
normal.font.name = "宋体"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def line(text, size=12, bold=False, align=None, first_indent=0, space_before=0, space_after=0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if align is not None:
        pf.alignment = align
    if first_indent:
        pf.first_line_indent = Pt(first_indent)
    r = p.add_run(text)
    r.font.name = "宋体"
    r.font.size = Pt(size)
    r.bold = bold
    r.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    return p


def blank(n=1):
    for _ in range(n):
        doc.add_paragraph()


# 抬头
line("电子科技大学中山学院", 16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
line("本科毕业设计（论文）独创性声明", 18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)

line("本人郑重声明：所呈交的毕业设计（论文）《AI 辅助下的校园二手交易平台设计与实现》，"
     "是本人在指导教师的指导下，独立进行研究工作所取得的成果。除文中已经注明引用的内容外，"
     "本论文不包含任何其他个人或集体已经发表或撰写过的作品成果。对本文的研究做出重要贡献的"
     "个人和集体，均已在文中以明确方式标明。本人完全意识到本声明的法律结果由本人承担。",
     first_indent=24, space_after=18)

line("作者签名：＿＿＿＿＿＿＿＿　　　　日期：＿＿＿＿年＿＿月＿＿日", space_before=12, space_after=36)

line("毕业设计（论文）使用授权说明", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)

line("本人完全了解学校有关保留、使用毕业设计（论文）的规定，即：学校有权保留送交论文的复印件和"
     "电子文档，允许论文被查阅和借阅，可以采用影印、缩印或扫描等复制手段保存、汇编本论文。"
     "同意学校向国家有关部门或机构送交论文的复印件和电子文档。",
     first_indent=24, space_after=18)

line("作者签名：＿＿＿＿＿＿＿＿　　导师签名：＿＿＿＿＿＿＿＿", space_before=12, space_after=8)
line("日期：＿＿＿＿年＿＿月＿＿日　　　　日期：＿＿＿＿年＿＿月＿＿日", space_after=36)

blank()
line("（说明：本页为模板。学校/学院若下发统一的《独创性声明》表格，请以官方表格为准——"
     "本页仅用于提前准备签字内容。按《毕业论文（设计）撰写格式规范》装订要求第 10 条，"
     "该页单独存档、不装订进论文正文，也不收录在目录中。）", 9)

doc.save(OUT)
print(f"  ✓ 已生成 {OUT.name}：{OUT.stat().st_size / 1024:.0f} KB")
