# -*- coding: utf-8 -*-
"""把教材词汇数据库 xlsx 转成 App 读的 assets/newbase1.json。

用法：
    python tools/build_newbase1.py            # 生成
    python tools/build_newbase1.py --check    # 只统计，不写文件

输入：export/新编基础印尼语一（单词）-词汇数据库.xlsx（由 scripts/build_db.py 生成）
输出：assets/newbase1.json，字段 w/pos/g/ex/exc/lesson/gr，按（课次, 单词）排序。
"""
import argparse
import json
import os
import re
import sys
import io

import openpyxl

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'export', '新编基础印尼语一（单词）-词汇数据库.xlsx')
DST = os.path.join(ROOT, 'assets', 'newbase1.json')

SHEETS = ['1-单词', '2-复词词组']


def lesson_no(v):
    m = re.search(r'\d+', str(v or ''))
    return int(m.group()) if m else 99


def load(src=SRC):
    wb = openpyxl.load_workbook(src, data_only=True)
    rows = []
    for name in SHEETS:
        ws = wb[name]
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r or not r[0]:
                continue
            w = str(r[0]).strip()
            rows.append({
                'w': w,
                'pos': str(r[1] or '').strip(),
                'g': str(r[2] or '').strip(),
                'lesson': str(r[3] or '').strip(),
                'ex': str(r[4] or '').strip(),
                'exc': str(r[5] or '').strip(),
                'gr': str(r[6] or '').strip(),
            })
    rows.sort(key=lambda e: (lesson_no(e['lesson']), e['w'].lower()))
    return merge_same_word(rows)


def merge_same_word(rows):
    """同一个拼写出现在两条以上（如 dalam 既是介词又是名词）时合并成一条。

    App 的进度按单词字符串作 key，重复词条会让同一个词在词单里出现两次，
    所以这里把释义用「；」拼起来、词性用「/」拼起来，例句取第一条非空的。
    """
    out, index = [], {}
    for e in rows:
        key = e['w'].lower()
        if key not in index:
            index[key] = len(out)
            out.append(e)
            continue
        cur = out[index[key]]
        for part, sep in (('pos', '/'), ('g', '；'), ('gr', ' ')):
            if e[part] and e[part] not in cur[part]:
                cur[part] = f"{cur[part]}{sep}{e[part]}" if cur[part] else e[part]
        for part in ('ex', 'exc'):
            if not cur[part] and e[part]:
                cur[part] = e[part]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='只统计不写文件')
    ap.add_argument('--src', default=SRC)
    args = ap.parse_args()

    rows = load(args.src)
    dup = {}
    for e in rows:
        dup.setdefault(e['w'].lower(), []).append(e)

    print(f'读入 {len(rows)} 条')
    from collections import Counter
    print('课次分布:', dict(sorted(Counter(e['lesson'] for e in rows).items(),
                                 key=lambda kv: lesson_no(kv[0]))))
    print('缺词性:', sum(1 for e in rows if not e['pos']),
          ' 缺释义:', sum(1 for e in rows if not e['g']),
          ' 缺例句:', sum(1 for e in rows if not e['ex']))
    repeated = {k: v for k, v in dup.items() if len(v) > 1}
    if repeated:
        print('重复词条:', {k: len(v) for k, v in repeated.items()})

    if args.check:
        return
    with open(DST, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('写入', DST)


if __name__ == '__main__':
    main()
