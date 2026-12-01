# -*- coding: utf-8 -*-
"""把 docs/新编基础印尼语二-语法数据库.json 整体替换进 assets/grammar.json 的
《新编基础印尼语二（语法）》，保留另一本《新编印尼语（语法）》不动。

用法：
    python tools/import_grammar_book2.py --check   # 只统计
    python tools/import_grammar_book2.py           # 写回（先备份 .bak）
"""
import argparse
import json
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'docs', '新编基础印尼语二-语法数据库.json')
DST = os.path.join(ROOT, 'assets', 'grammar.json')
BOOK = '新编基础印尼语二（语法）'

# 旧 book2 的 id 变了，book1 里指向它们的 related 要跟着改，否则会悬空
RELINK = {'b2-p005': 'dengan-005'}


def relink(book1):
    for e in book1:
        rel = e.get('related')
        if rel:
            e['related'] = [RELINK.get(r, r) for r in rel]
    return book1


def load(name):
    with open(name, encoding='utf-8') as fh:
        return json.load(fh)


def convert(src):
    meta = src.get('meta') or {}
    book = meta.get('book') or BOOK
    out = []
    for cat in meta.get('categories') or []:
        for it in src.get(cat) or []:
            explain = (it.get('explain') or '').strip()
            lesson = (it.get('lesson') or '').strip()
            body = ''
            if lesson:
                body += '【课次】%s\n' % lesson
            if explain:
                body += '【说明】%s' % explain
            out.append({
                'id': (it.get('id') or '').strip(),
                'book': book,
                'cat': cat,
                'title': (it.get('term') or it.get('title') or '').strip(),
                'summary': (it.get('title') or '').strip(),
                'body': body,
                'examples': [
                    {'id': e.get('id', ''), 'cn': e.get('cn', '')}
                    for e in (it.get('examples') or [])
                ],
                'practice': [],
            })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    src = load(SRC)
    new_entries = convert(src)
    old = load(DST)
    book1 = relink([e for e in old if e.get('book') != BOOK])

    ids = {}
    for e in book1 + new_entries:
        ids[e['id']] = ids.get(e['id'], 0) + 1
    dup = {k: v for k, v in ids.items() if v > 1}
    empty = [e['title'] for e in new_entries if not e['id']]

    print('源 JSON：', {k: len(v) for k, v in src.items() if isinstance(v, list)})
    print('转换后 book2 条目：%d（旧 %d）；book1 保留 %d' % (
        len(new_entries), len([e for e in old if e.get('book') == BOOK]), len(book1)))
    print('重复 id：', dup if dup else '无')
    print('空 id 条目：', empty if empty else '无')

    if args.check:
        return

    result = book1 + new_entries
    if os.path.exists(DST):
        with open(DST, 'rb') as f, open(DST + '.bak', 'wb') as b:
            b.write(f.read())
    with open(DST, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(result, fh, ensure_ascii=False, separators=(',', ':'))
    print('写入 %s（共 %d 条）' % (DST, len(result)))


if __name__ == '__main__':
    main()
