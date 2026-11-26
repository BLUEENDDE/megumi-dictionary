#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 tools/gloss_overrides.json 里的释义修正应用到 assets/dictionary.json。

完整词库不进仓库（本地用 skip-worktree 挂着），所以逐条修正记在 overrides 里，
换机器、重装数据之后跑一遍就能复原。

用法:
    python tools/apply_gloss_overrides.py            # 应用并写回
    python tools/apply_gloss_overrides.py --check    # 只看会改什么
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT = os.path.join(ROOT, 'assets', 'dictionary.json')
OVERRIDES = os.path.join(ROOT, 'tools', 'gloss_overrides.json')
SAMPLE_HINT = 200  # 仓库里的示例词库只有几十条，正常数据是 4 万多条


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    data = json.load(open(DICT, encoding='utf-8'))
    if len(data) < SAMPLE_HINT:
        print('警告：%s 只有 %d 条，看起来是仓库里的示例数据。' % (DICT, len(data)))
        print('      完整词库存放在本机开发副本里，这个脚本要在那份数据上跑。')
        return 1

    fixes = json.load(open(OVERRIDES, encoding='utf-8'))['fixes']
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
