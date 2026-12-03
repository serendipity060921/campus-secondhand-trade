#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""静态扫描：找出所有"模板有多个根节点"的 .vue（会被 FrontLayout 的 <transition> 卡住）"""
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

SELF_CLOSING = re.compile(r'<([a-zA-Z][\w-]*)((?:"[^"]*"|\'[^\']*\'|[^>"\'])*)/>')
OPEN = re.compile(r'<([a-zA-Z][\w-]*)((?:"[^"]*"|\'[^\']*\'|[^>"\'])*)>')
CLOSE = re.compile(r'</([a-zA-Z][\w-]*)\s*>')


def template_inner(text: str):
    m = re.search(r'<template>', text)
    if not m:
        return None
    i = m.end()
    depth = 1
    j = i
    while depth > 0 and j < len(text):
        nxt_open = text.find('<template', j)
        nxt_close = text.find('</template>', j)
        if nxt_close == -1:
            return None
        if nxt_open != -1 and nxt_open < nxt_close:
            depth += 1
            j = nxt_open + len('<template')
        else:
            depth -= 1
            j = nxt_close + len('</template>')
            if depth == 0:
                return text[i:nxt_close]
    return None


def top_level_roots(inner: str):
    """按标签深度扫描，返回顶层元素标签列表（跳过注释与自闭合）"""
    s = re.sub(r'<!--.*?-->', '', inner, flags=re.S)
    roots, depth, pos = [], 0, 0
    tag_re = re.compile(r'<(/?)([a-zA-Z][\w-]*)((?:"[^"]*"|\'[^\']*\'|[^>"\'])*)>')
    for m in tag_re.finditer(s):
        closing, name, attrs = m.group(1), m.group(2), m.group(3)
        self_closing = attrs.rstrip().endswith('/')
        if closing:
            depth = max(0, depth - 1)
        elif self_closing:
            if depth == 0:
                roots.append(name + '(self)')
        else:
            if depth == 0:
                roots.append(name)
            depth += 1
    return roots


print('  === 模板多根节点的页面（会被 <transition> 卡住）===')
bad = 0
for p in sorted(pathlib.Path(r'D:\campus-secondhand-trade\frontend/src/views').rglob('*.vue')):
    text = p.read_text(encoding='utf-8')
    inner = template_inner(text)
    if inner is None:
        continue
    roots = top_level_roots(inner)
    if len(roots) > 1:
        bad += 1
        print(f'  ✗ {p.relative_to(p.parents[3])}: {len(roots)} 个根 → {roots[:6]}')
print(f'\n  共 {bad} 个页面存在多根节点')
