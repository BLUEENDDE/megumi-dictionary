#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""释义修订：把评审表（xlsx）里的「建议释义」写进词库，并记进 gloss_overrides.json。

完整词库不进仓库（本地用 skip-worktree 挂着），所以逐条修正记在 overrides 里，
换机器、重装数据之后跑一遍就能复原。

用法:
    python tools/apply_gloss_overrides.py --import-xlsx 评审表.xlsx   # 先把表并入 overrides
    python tools/apply_gloss_overrides.py --check                     # 看会改什么
    python tools/apply_gloss_overrides.py                             # 写回 dictionary.json
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT = os.path.join(ROOT, 'assets', 'dictionary.json')
OVERRIDES = os.path.join(ROOT, 'tools', 'gloss_overrides.json')
SAMPLE_HINT = 200  # 仓库里的示例词库只有几十条，正常数据是 4 万多条


def load_overrides():
    with open(OVERRIDES, encoding='utf-8') as fh:
        raw = json.load(fh)
    raw.setdefault('fixes', [])
    return raw


def save_overrides(obj):
    with open(OVERRIDES, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def import_xlsx(path, source_label, dict_index):
    """读评审表：列名里找「词」和「建议释义」，空值跳过，「删」视为删除建议不写入。"""
    from openpyxl import load_workbook

    wb = load_workbook(path, data_only=True)
    sheet = None
    for ws in wb.worksheets:
        header = [str(c).strip() if c is not None else '' for c in
                  next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        if any(h == '词' for h in header) and any('建议释义' in h for h in header):
            sheet = ws
            break
    if sheet is None:
        raise SystemExit('没找到含「词」「建议释义」表头的工作表：%s' % path)

    header = [str(c).strip() if c is not None else '' for c in
              next(sheet.iter_rows(min_row=1, max_row=1, values_only=True))]
    w_col = header.index('词')
    g_col = next(i for i, h in enumerate(header) if '建议释义' in h)
    action_col = header.index('处理方式') if '处理方式' in header else None

    data = load_overrides()
    by_word = {f['w']: f for f in data['fixes']}
    added = updated = skipped_empty = deletions = missing = 0

    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not row or w_col >= len(row):
            continue
        word = str(row[w_col]).strip() if row[w_col] is not None else ''
        gloss = str(row[g_col]).strip() if g_col < len(row) and row[g_col] is not None else ''
        if not word:
            continue
        if not gloss:
            skipped_empty += 1
            continue
        if gloss in ('删', '删除', '删掉') or gloss.startswith('删'):
            deletions += 1
            print('  [跳过] %s 标了删除，未写入（删条目要单独确认）' % word)
            continue
        if dict_index.get(word) is None:
            missing += 1
            print('  [找不到] %s 不在词库里' % word)
            continue

        old = dict_index[word][0].get('g', '')
        rec = {
            'w': word,
            'g': gloss,
            'why': '按《%s》逐条确认' % source_label,
            'old': old,
        }
        if word in by_word:
            by_word[word].update(rec)
            updated += 1
        else:
            data['fixes'].append(rec)
            by_word[word] = rec
            added += 1

    data['说明'] = data.get('说明') or ''
    save_overrides(data)
    print('导入 %s：新增 %d、更新 %d、空建议 %d、删除标记 %d、词库中找不到 %d'
          % (os.path.basename(path), added, updated, skipped_empty, deletions, missing))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--import-xlsx', metavar='XLSX', help='把评审表并入 gloss_overrides.json')
    ap.add_argument('--source', default='', help='评审表名称，写进 why')
    args = ap.parse_args()

    data = json.load(open(DICT, encoding='utf-8'))
    if len(data) < SAMPLE_HINT:
        print('警告：%s 只有 %d 条，看起来是仓库里的示例数据。' % (DICT, len(data)))
        print('      完整词库存放在本机开发副本里，这个脚本要在那份数据上跑。')
        return 1

    index = {}
    for e in data:
        index.setdefault(e['w'], []).append(e)

    if args.import_xlsx:
        source = args.source or os.path.splitext(os.path.basename(args.import_xlsx))[0]
        return import_xlsx(args.import_xlsx, source, index)

    fixes = load_overrides()['fixes']
    changed, missing, same = [], [], []
    for f in fixes:
        hits = index.get(f['w'])
        if not hits:
            missing.append(f['w'])
            continue
        for e in hits:
            if e.get('g') == f['g']:
                same.append(f['w'])
            else:
                print('%s：%r → %r' % (f['w'], e.get('g'), f['g']))
                e['g'] = f['g']
                changed.append(f['w'])

    print('共 %d 条修正：改动 %d，已是目标值 %d，词库中找不到 %d %s'
          % (len(fixes), len(changed), len(same), len(missing),
             ('（%s）' % '、'.join(missing)) if missing else ''))

    if args.check:
        return 0
    if changed:
        if os.path.exists(DICT + '.bak'):
            os.remove(DICT + '.bak')
        os.replace(DICT, DICT + '.bak')
        with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
        print('已写回 %s（原文件备份为 dictionary.json.bak）' % DICT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
