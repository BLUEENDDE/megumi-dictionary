#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""释义修订 / 词条删除：把评审表的结果写进词库，并记进 gloss_overrides.json。

完整词库不进仓库（本地用 skip-worktree 挂着），所以逐条修正与删除都记在 overrides 里，
换机器、重装数据之后跑一遍就能复原。删掉的词条整条存进 tools/deleted_entries.json。

用法:
    # 1) 评审表 → overrides（默认看「建议释义」列，可用 --gloss-column 指定别的列）
    python tools/apply_gloss_overrides.py --import-xlsx 评审表.xlsx
    python tools/apply_gloss_overrides.py --import-xlsx 修订表.xlsx --gloss-column "当前释义"

    # 2) 对照原表，把「原表里有、修订表里没有」的词标记为删除
    python tools/apply_gloss_overrides.py --delete-missing 原表.xlsx

    # 3) 应用（改释义 + 删词条）
    python tools/apply_gloss_overrides.py --check
    python tools/apply_gloss_overrides.py
    python tools/apply_gloss_overrides.py --restore     # 把删掉的词条放回去
"""

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT = os.path.join(ROOT, 'assets', 'dictionary.json')
OVERRIDES = os.path.join(ROOT, 'tools', 'gloss_overrides.json')
DELETED = os.path.join(ROOT, 'tools', 'deleted_entries.json')
SAMPLE_HINT = 200  # 仓库里的示例词库只有几十条，正常数据是 4 万多条

UNDECIDABLE = '无法确定'
UNDECIDABLE_HINT = re.compile(r'无法(确认|扫描|确定|可靠确定)|暂不填写')


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def save_json(path, obj):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def read_sheet(path, gloss_column=None):
    """读评审表，返回 [(word, gloss)]；列名找「词」和释义列。"""
    from openpyxl import load_workbook

    wb = load_workbook(path, data_only=True)
    for ws in wb.worksheets:
        header = [str(c).strip() if c is not None else '' for c in
                  next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        if '词' not in header:
            continue
        w_col = header.index('词')
        if gloss_column:
            g_col = next((i for i, h in enumerate(header) if gloss_column in h), None)
            if g_col is None:
                raise SystemExit('表里没有包含「%s」的列，实际表头：%s' % (gloss_column, header))
        else:
            g_col = next((i for i, h in enumerate(header) if '建议释义' in h), None)
            if g_col is None:
                raise SystemExit('表里没有「建议释义」列，可用 --gloss-column 指定，实际表头：%s' % header)

        out = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row or w_col >= len(row):
                continue
            word = str(row[w_col]).strip() if row[w_col] is not None else ''
            gloss = str(row[g_col]).strip() if g_col < len(row) and row[g_col] is not None else ''
            if word:
                out.append((word, gloss))
        return out
    raise SystemExit('没找到含「词」表头的工作表：%s' % path)


def normalize(gloss):
    """把「无法确认…」「疑似 OCR 残缺，无法确定」这类批注统一成「无法确定」。"""
    if not gloss:
        return ''
    if UNDECIDABLE_HINT.search(gloss) and len(gloss) > 9:
        return UNDECIDABLE
    return gloss


def cmd_import(path, gloss_column, source):
    data = load_json(OVERRIDES, {'说明': '', 'fixes': [], 'deletes': []})
    data.setdefault('fixes', [])
    by_word = {f['w']: f for f in data['fixes']}
    entries = read_sheet(path, gloss_column)
    added = updated = skipped = undecidable = 0
    for word, gloss in entries:
        gloss = normalize(gloss)
        if not gloss:
            skipped += 1
            continue
        if gloss == UNDECIDABLE:
            undecidable += 1
        rec = {'w': word, 'g': gloss, 'why': '按《%s》确认' % source}
        if word in by_word:
            by_word[word].update(rec)
            updated += 1
        else:
            data['fixes'].append(rec)
            by_word[word] = rec
            added += 1
    save_json(OVERRIDES, data)
    print('导入 %s：新增 %d、更新 %d、空值 %d（其中记为「无法确定」%d）'
          % (os.path.basename(path), added, updated, skipped, undecidable))
    return 0


def read_words(path):
    """只读「词」列，用来做原表/修订表的差集。"""
    from openpyxl import load_workbook

    wb = load_workbook(path, data_only=True)
    for ws in wb.worksheets:
        header = [str(c).strip() if c is not None else '' for c in
                  next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
        if '词' not in header:
            continue
        c = header.index('词')
        words = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row and c < len(row) and row[c] is not None and str(row[c]).strip():
                words.append(str(row[c]).strip())
        return words
    raise SystemExit('没找到含「词」表头的工作表：%s' % path)


def cmd_delete_missing(original_path, source):
    data = load_json(OVERRIDES, {'说明': '', 'fixes': [], 'deletes': []})
    keep = {f['w'] for f in data.get('fixes', [])}
    words = read_words(original_path)
    missing = [w for w in words if w not in keep]
    data['deletes'] = [{'w': w, 'why': '不在《%s》里，判为 OCR 例词/残词' % source} for w in missing]
    save_json(OVERRIDES, data)
    print('原表 %d 条，修订表保留 %d 条，标记删除 %d 条'
          % (len(words), len(words) - len(missing), len(missing)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--import-xlsx', metavar='XLSX')
    ap.add_argument('--gloss-column', default='', help='释义所在列名（默认含「建议释义」的列）')
    ap.add_argument('--delete-missing', metavar='ORIGINAL_XLSX', help='删掉原表里有、修订表里没有的词')
    ap.add_argument('--restore', action='store_true', help='把 deleted_entries.json 里的词条放回去')
    ap.add_argument('--source', default='')
    args = ap.parse_args()

    if args.import_xlsx:
        return cmd_import(args.import_xlsx, args.gloss_column,
                          args.source or os.path.splitext(os.path.basename(args.import_xlsx))[0])
    if args.delete_missing:
        return cmd_delete_missing(args.delete_missing,
                                  args.source or os.path.splitext(os.path.basename(args.delete_missing))[0])

    data = json.load(open(DICT, encoding='utf-8'))
    if len(data) < SAMPLE_HINT:
        print('警告：%s 只有 %d 条，看起来是仓库里的示例数据。' % (DICT, len(data)))
        print('      完整词库存放在本机开发副本里，这个脚本要在那份数据上跑。')
        return 1

    if args.restore:
        archive = load_json(DELETED, {})
        have = {e['w'] for e in data}
        back = [v for k, v in archive.items() if k not in have]
        data.extend(back)
        data.sort(key=lambda e: e['w'])
        if back and not args.check:
            with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
                json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
        print('从存档恢复 %d 条（存档共 %d 条）' % (len(back), len(archive)))
        return 0

    overrides = load_json(OVERRIDES, {'fixes': [], 'deletes': []})
    fixes = overrides.get('fixes', [])
    deletes = overrides.get('deletes', [])

    index = {}
    for e in data:
        index.setdefault(e['w'], []).append(e)

    changed, missing, same = [], [], []
    for f in fixes:
        hits = index.get(f['w'])
        if not hits:
            missing.append(f['w'])
            continue
        for e in hits:
            touched = False
            if e.get('g') != f['g']:
                if not args.check:
                    print('%s：%r → %r' % (f['w'], e.get('g'), f['g']))
                e['g'] = f['g']
                touched = True
            # 可选：顺带清理/改写例句字段（OCR 常把别条的例句粘到本条）
            for key in ('ex', 'exc'):
                if key in f and e.get(key) != f[key]:
                    if not args.check:
                        print('%s.%s：%r → %r' % (f['w'], key, e.get(key), f[key]))
                    e[key] = f[key]
                    touched = True
            (changed if touched else same).append(f['w'])

    del_words = {d['w'] for d in deletes}
    removed = [e for e in data if e['w'] in del_words]
    remain = [e for e in data if e['w'] not in del_words]

    print('释义修正 %d 条：改动 %d，已是目标值 %d，词库中找不到 %d %s'
          % (len(fixes), len(changed), len(same), len(missing),
             ('（%s）' % '、'.join(missing[:5])) if missing else ''))
    print('词条删除 %d 条：命中 %d' % (len(deletes), len(removed)))

    if args.check:
        for e in removed[:10]:
            print('  - %s' % e['w'])
        if len(removed) > 10:
            print('  …共 %d 条' % len(removed))
        return 0

    if removed:
        archive = load_json(DELETED, {})
        for e in removed:
            archive[e['w']] = e
        save_json(DELETED, archive)
        print('已存档到 tools/deleted_entries.json（累计 %d 条）' % len(archive))

    # 新增词条（词典里本来没有的，比如「pekerja keras」这种短语）
    added_words = []
    additions = overrides.get('additions') or []
    for a in additions:
        w = (a.get('w') or '').strip()
        if not w or any(e['w'] == w for e in remain):
            continue
        rec = {'w': w, 'g': a.get('g', ''), 'p': a.get('p', 0), 'lvl': a.get('lvl', 2)}
        for key in ('pos', 'ex', 'exc'):
            if a.get(key):
                rec[key] = a[key]
        remain.append(rec)
        added_words.append(w)
    if added_words:
        remain.sort(key=lambda e: e['w'].lower())
        print('新增词条 %d 条：%s' % (len(added_words), '、'.join(added_words)))

    if changed or removed or added_words:
        os.replace(DICT, DICT + '.bak')
        with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(remain, fh, ensure_ascii=False, separators=(',', ':'))
        print('已写回 %s：%d → %d 条（备份 dictionary.json.bak）' % (DICT, len(data), len(remain)))

    # 语素拆解 / 词族补丁（同样是 skip-worktree 的本地数据，靠这里复原）
    affix_patch = overrides.get('affixes') or {}
    if affix_patch:
        path = os.path.join(ROOT, 'assets', 'affixes.json')
        aff = json.load(open(path, encoding='utf-8'))
        for word, val in affix_patch.items():
            aff[word] = val
        with open(path, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(aff, fh, ensure_ascii=False, separators=(',', ':'))
        print('affixes 补丁 %d 条' % len(affix_patch))

    families_add = overrides.get('families_add') or []
    if families_add:
        path = os.path.join(ROOT, 'assets', 'families.json')
        fam = json.load(open(path, encoding='utf-8'))
        have = {f.get('r') for f in fam}
        added = 0
        for fam_item in families_add:
            if fam_item.get('r') not in have:
                fam.append(fam_item)
                added += 1
        with open(path, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(fam, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print('families 补丁：新增 %d 族' % added)
    return 0


if __name__ == '__main__':
    sys.exit(main())
