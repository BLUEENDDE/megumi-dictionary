#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OCR《新编基础印尼语二》词汇总表扫描页，解析出词条，并和教材词表比对。

用法:
    python tools/ocr_textbook_vocab.py 图片目录 [--out 输出目录]

依赖 RapidOCR（rapidocr_onnxruntime）。页面上是两栏排版：
    词 （词性） 中文释义      （课次）
解析结果写成 entries.json；同时打印与 assets/newbase2.json 的差异。
"""

import argparse
import glob
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB2 = os.path.join(ROOT, 'assets', 'newbase2.json')

LATIN_START = re.compile(r'^[A-Za-zéÉ]')
LESSON = re.compile(r'^[（(]\s*(\d{1,2})\s*[）)]$')
ENTRY = re.compile(
    r'^(?P<w>[A-Za-zéÉ][A-Za-zéÉ\-–—\'’]*(?:\s+[A-Za-zéÉ][A-Za-zéÉ\-–—\'’]*)*)'
    r'\s*(?:[（(](?P<pos>[^）)]{1,8})[）)])?\s*(?P<g>.*)$')


def squash(w):
    s = ''.join(c for c in unicodedata.normalize('NFD', w) if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z]', '', s.lower().replace('=', ' ').replace('-', ''))


def parse_column(items):
    entries, lessons, cur = [], [], None
    for it in items:
        text = it['text'].strip()
        if not text:
            continue
        m = LESSON.match(text)
        if m:
            lessons.append((it['y'], int(m.group(1))))
            continue
        if LATIN_START.match(text):
            m = ENTRY.match(text)
            if m:
                cur = {'w': m.group('w').strip(), 'pos': (m.group('pos') or '').strip(),
                       'g': m.group('g').strip(), 'lesson': None, 'y': it['y']}
                entries.append(cur)
            continue
        if cur is not None:
            cur['g'] += text
    for ly, lv in lessons:
        if not entries:
            continue
        best = min(entries, key=lambda e: abs(e['y'] - ly))
        if abs(best['y'] - ly) < 34 and best['lesson'] is None:
            best['lesson'] = lv
    return entries


def clean(e):
    w = e['w'].replace('–', '-').replace('—', '-').strip(' -')
    g = re.sub(r'[（(]\s*\d{1,3}\s*[）)]', '', e['g'])
    g = re.sub(r'\d{1,3}$', '', g)
    g = re.sub(r'^[=＝\s，,。；;、]+', '', g)
    g = re.sub(r'\s+', '', g)
    if not w or not g:
        return None
    return {'w': w, 'pos': e['pos'], 'g': g, 'lesson': e['lesson']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('images')
    ap.add_argument('--out', default='')
    args = ap.parse_args()
    out_dir = args.out or os.path.join(args.images, 'ocr')
    os.makedirs(out_dir, exist_ok=True)

    from rapidocr_onnxruntime import RapidOCR
    import numpy as np
    from PIL import Image

    engine = RapidOCR()
    files = sorted(glob.glob(os.path.join(args.images, '*.jpg')))
    rows = []
    for i, path in enumerate(files, start=1):
        im = Image.open(path).convert('RGB')
        res, _ = engine(np.array(im))
        items = [{'x': min(p[0] for p in box), 'y': min(p[1] for p in box),
                  'text': text} for box, text, _ in (res or [])]
        mid = im.width / 2
        entries = parse_column(sorted([x for x in items if x['x'] < mid], key=lambda x: (x['y'], x['x']))) + \
            parse_column(sorted([x for x in items if x['x'] >= mid], key=lambda x: (x['y'], x['x'])))
        page = os.path.splitext(os.path.basename(path))[0]
        for e in entries:
            c = clean(e)
            if c:
                c['page'] = page
                rows.append(c)
        print('%d/%d %s  %d 条' % (i, len(files), page, len(entries)), flush=True)

    seen, uniq = set(), []
    for r in rows:
        k = squash(r['w'])
        if k and k not in seen:
            seen.add(k)
            uniq.append(r)
    json.dump(uniq, open(os.path.join(out_dir, 'entries.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('合计 %d 条，去重 %d' % (len(rows), len(uniq)))

    nb = json.load(open(NB2, encoding='utf-8'))
    nb_keys = {squash(x['w']) for x in nb}
    missing = [r for r in uniq if squash(r['w']) not in nb_keys]
    print('词表里没有的 %d 条：' % len(missing))
    for r in missing:
        print('  %-24s %-8s %s' % (r['w'], r['pos'], r['g'][:36]))


if __name__ == '__main__':
    main()
