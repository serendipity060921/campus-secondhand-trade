#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""前端模板单根检查（v0.22）

为什么需要：`FrontLayout` 的 `<router-view>` 外层套了 `<transition mode="out-in">`，
而 Vue 的 Transition **只能作用于单一根元素**。一个 `.vue` 页面若模板有多个顶层节点
（碎片根），那么**从该页面跳转到任何页面，新页面都渲染不出来**（表现为空白）。

Vue 只在开发模式给警告、生产环境静默失败，构建与单测都发现不了 —— 所以用静态扫描兜住。

用法
    python tools/check-frontend-roots.py          # 只报告，退出码 0/1
    python tools/check-frontend-roots.py --fix    # 自动为多根页面包一层 <div class="page-root">
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIEWS = ROOT / "frontend" / "src" / "views"

TAG_RE = re.compile(r'<(/?)([a-zA-Z][\w-]*)((?:"[^"]*"|\'[^\']*\'|[^>"\'])*)>')


def template_inner(text: str) -> str | None:
    """取出最外层 <template> 的内容（支持嵌套 template）"""
    m = re.search(r"<template>", text)
    if not m:
        return None
    i, depth, j = m.end(), 1, m.end()
    while depth > 0:
        nxt_open = text.find("<template", j)
        nxt_close = text.find("</template>", j)
        if nxt_close == -1:
            return None
        if nxt_open != -1 and nxt_open < nxt_close:
            depth += 1
            j = nxt_open + len("<template")
        else:
            depth -= 1
            j = nxt_close + len("</template>")
            if depth == 0:
                return text[i:nxt_close]
    return None


def top_level_roots(inner: str) -> list[str]:
    """按标签深度扫描，返回顶层节点名列表"""
    s = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
    roots: list[str] = []
    depth = 0
    for m in TAG_RE.finditer(s):
        closing, name, attrs = m.group(1), m.group(2), m.group(3)
        self_closing = attrs.rstrip().endswith("/")
        if closing:
            depth = max(0, depth - 1)
        elif self_closing:
            if depth == 0:
                roots.append(name + "(self)")
        else:
            if depth == 0:
                roots.append(name)
            depth += 1
    return roots


def fix(path: Path, text: str) -> str:
    m = re.search(r"<template>", text)
    end = text.rfind("</template>")
    if not m or end < 0:
        return text
    inner = text[m.end():end]
    return (
        text[:m.end()]
        + '\n  <!-- 单一根节点：<transition> 不支持碎片根，多根会导致"离开本页时新页面空白" -->\n'
        + '  <div class="page-root">'
        + inner
        + "  </div>\n"
        + text[end:]
    )


def main() -> int:
    apply_fix = "--fix" in sys.argv
    bad = 0
    total = 0
    for p in sorted(VIEWS.rglob("*.vue")):
        total += 1
        text = p.read_text(encoding="utf-8")
        inner = template_inner(text)
        if inner is None:
            continue
        roots = top_level_roots(inner)
        if len(roots) <= 1:
            continue
        bad += 1
        rel = p.relative_to(ROOT)
        print(f"  ✗ {rel}: {len(roots)} 个顶层节点 → {roots[:6]}")
        if apply_fix:
            p.write_text(fix(p, text), encoding="utf-8")
            print(f"    → 已包成单根（.page-root）")

    print(f"\n  扫描 {total} 个页面，多根节点 {bad} 个")
    if bad and apply_fix:
        print("  已自动修复，请重新构建并复扫")
        return 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
