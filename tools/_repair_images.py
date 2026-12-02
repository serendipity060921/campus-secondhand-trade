#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片修复：数据库里引用了 /upload/... 但磁盘上文件已不存在的情况，统一回落到默认图。
（2026-12-02：学生打开测试环境商品详情，整页图片「加载失败」，根因是文件缺失而非代码 bug）

用法：
    python tools/_repair_images.py            # 只检查，不改
    python tools/_repair_images.py --apply    # 真正执行修复
"""
import argparse
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')

MYSQL = r'D:\major\tool\mysql-8.4.4-winx64\bin\mysql.exe'
ROOT = pathlib.Path(r'D:\campus-secondhand-trade')
DEFAULT_IMG = '/demo-images/default.png'

ENVS = [
    ('campus_trade', ROOT / 'deploy/windows/uploads'),
    ('campus_trade_test', ROOT / 'deploy/windows/uploads-test'),
]


def q(db, sql):
    out = subprocess.run([MYSQL, '-h', '127.0.0.1', '-P', '3306', '-u', 'root', '-p123456',
                          '-N', '-B', db, '-e', sql],
                         capture_output=True, text=True, encoding='utf-8', errors='replace')
    if out.returncode != 0:
        raise SystemExit('  SQL 失败: ' + (out.stderr or '')[:200])
    return [line.split('\t') for line in out.stdout.strip().splitlines() if line.strip()]


def file_exists(upload_dir: pathlib.Path, url: str) -> bool:
    if not url or not url.startswith('/upload/'):
        return True          # 非 /upload/ 的（如 /demo-images/）由前端 dist 提供
    rel = url[len('/upload/'):]
    return (upload_dir / rel.replace('/', '\\')).exists()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    for db, up in ENVS:
        print(f'\n  === {db}（{up.name}）===')
        broken_cover, broken_imgs = [], []

        for pid, cover in q(db, 'SELECT id, cover_image FROM product'):
            if not file_exists(up, cover or ''):
                broken_cover.append((int(pid), cover))

        tables = [r[0] for r in q(db, "SHOW TABLES LIKE 'product_image%'")]
        if tables:
            t = tables[0]
            for pid, url in q(db, f'SELECT product_id, url FROM {t}'):
                if not file_exists(up, url or ''):
                    broken_imgs.append((int(pid), url))

        print(f'  封面缺失：{len(broken_cover)} 件')
        for pid, c in broken_cover[:5]:
            print(f'    #{pid}  {c}')
        print(f'  图集缺失：{len(broken_imgs)} 条')
        for pid, u in broken_imgs[:5]:
            print(f'    #{pid}  {u}')

        if not args.apply:
            continue

        if broken_cover:
            ids = ','.join(str(p) for p, _ in broken_cover)
            q(db, f"UPDATE product SET cover_image='{DEFAULT_IMG}' WHERE id IN ({ids})")
            print(f'    ✓ 已把 {len(broken_cover)} 件商品的封面回落到默认图')
        if broken_imgs and tables:
            for pid, _ in broken_imgs:
                q(db, f"UPDATE {t} SET url='{DEFAULT_IMG}' WHERE product_id={pid}")
            print(f'    ✓ 已把 {len(broken_imgs)} 条图集记录回落到默认图')

    if not args.apply:
        print('\n  （当前是检查模式，加 --apply 才会改数据）')


if __name__ == '__main__':
    main()
