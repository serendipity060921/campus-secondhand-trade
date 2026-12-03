#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从仓库里提取论文需要的结构化数据，输出 JSON 供生成器使用"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
R = Path(r"D:\campus-secondhand-trade")
out = {}

# ── 1. 用户故事（28 条：编号 / 标题 / 优先级 / AC 数）──
us = (R / "docs/user-stories.md").read_text(encoding="utf-8")
stories = []
for m in re.finditer(r"^### (US-[A-Z]+-\d+)\s+(.+?)(?:\s*【(必须|应该|可以)】)?$", us, re.M):
    sid, title, prio = m.group(1), m.group(2).strip(), m.group(3) or "—"
    body = us[m.end():us.find("### ", m.end()) if us.find("### ", m.end()) > 0 else len(us)]
    ac = len(re.findall(r"^\s*- AC", body, re.M))
    stories.append({"id": sid, "title": title, "prio": prio, "ac": ac})
out["stories"] = stories

# ── 2. 接口清单（从控制器注解提取）──
api = []
ctrl_dir = R / "backend/src/main/java/com/campus/trade/controller"
for f in sorted(ctrl_dir.glob("*.java")):
    text = f.read_text(encoding="utf-8")
    base = ""
    mb = re.search(r'@RequestMapping\("([^"]+)"\)', text)
    if mb:
        base = mb.group(1)
    for m in re.finditer(r'@(Get|Post|Put|Delete|Patch)Mapping(?:\("([^"]*)"\))?', text):
        method = m.group(1).upper()
        path = m.group(2) or ""
        full = (base + path).replace("//", "/")
        api.append({"method": method, "path": full, "cls": f.stem})
out["api"] = api

# ── 3. 错误码（从枚举里提取）──
codes = []
for f in (R / "backend/src/main/java/com/campus/trade").rglob("*.java"):
    if "ResultCode" not in f.name and "ErrorCode" not in f.name:
        continue
    text = f.read_text(encoding="utf-8")
    for m in re.finditer(r'(\d{4})\s*,\s*"([^"]+)"', text):
        codes.append({"code": m.group(1), "msg": m.group(2)})
seen = set()
uniq = []
for c in codes:
    if c["code"] not in seen:
        seen.add(c["code"])
        uniq.append(c)
out["codes"] = sorted(uniq, key=lambda x: x["code"])

# ── 4. 缺陷条目（编号 + 标题）──
dl = (R / "docs/defect-log.md").read_text(encoding="utf-8")
bugs = []
for m in re.finditer(r"^### (BUG-\d+)【([^】]*)】(.+)$", dl, re.M):
    bugs.append({"id": m.group(1), "level": m.group(2), "title": m.group(3).strip()})
out["bugs"] = bugs

# ── 5. 统计 ──
out["stats"] = {
    "java_files": len(list((R / "backend/src/main/java").rglob("*.java"))),
    "vue_files": len(list((R / "frontend/src").rglob("*.vue"))),
    "test_classes": len(list((R / "backend/src/test").rglob("*.java"))),
    "tables": 15,
}

dest = R / "docs" / "_thesis_data.json"
dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"  ✓ 提取完成：故事 {len(stories)} 条 / 接口 {len(api)} 个 / 错误码 {len(uniq)} 个 / 缺陷 {len(bugs)} 条")
print(f"    Java {out['stats']['java_files']} 个，Vue {out['stats']['vue_files']} 个，测试类 {out['stats']['test_classes']} 个")
print(f"    输出：{dest.relative_to(R)}")
