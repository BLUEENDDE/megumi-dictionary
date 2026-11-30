# -*- coding: utf-8 -*-
"""重新生成 assets/families.json（词族）。

数据来源：
  - assets/affixes.json   词 → [词根, 词缀]，全覆盖的语素拆解
  - assets/dictionary.json 释义
  - 旧 families.json      当作人工校对过的部分保留（成员并集、干净的词根释义优先）

规则：
  1. 只要「词根在词库里」的族——没有词根释义的族在界面上没法显示；
  2. 剔除纯属格词缀（-nya / -ku / -mu）的派生词，这类不是构词；
  3. 一个族至少 2 个派生词才保留；
  4. 词根释义：旧族里干净的优先，否则取词库里该词的释义并截断。

用法：
    python tools/build_families.py --check   # 只统计
    python tools/build_families.py           # 写回 assets/families.json（先备份 .bak）
"""
import argparse
import json
import os
import re
import sys
import io
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'assets')
CLITICS = {'-nya', '-ku', '-mu', '-lah', '-kah', '-pun'}
MAX_RG = 28


def load(name):
    with open(os.path.join(ASSETS, name), encoding='utf-8') as fh:
        return json.load(fh)


def clean_gloss(text, limit=MAX_RG):
    """从词库释义里取一个适合当词根释义的短句。"""
    s = (text or '').strip()
    s = re.sub(r'^\[\S+?\]', '', s).strip()          # 去掉 [罕] [古] 之类
    s = re.split(r'[.。；;]', s)[0].strip()
    s = re.sub(r'[a-z]{4,}', '', s)                   # 去掉混进来的印尼语残片
    s = re.sub(r'[，,]\s*$', '', s)
    return s[:limit].strip(' ，,') or (text or '').strip()[:limit]


def ok_rg(text):
    """旧族的词根释义是否看着干净。"""
    s = (text or '').strip()
    if not s or len(s) > MAX_RG:
        return False
    if re.search(r'[a-z]{3,}', s):
        return False
    if s.count('，') >= 3 or s.count('（') > 1:
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    dic = {e['w']: e for e in load('dictionary.json')}
    affixes = load('affixes.json')
    old = load('families.json')

    groups = defaultdict(dict)       # root -> {form: affix}
    for w, (root, aff) in affixes.items():
        if w == root or w not in dic:
            continue
        if aff in CLITICS or aff.endswith('-nya'):
            continue
        groups[root][w] = aff

    old_rg = {}
    for f in old:
        r = f.get('r')
        if not r:
            continue
        old_rg[r] = f.get('rg') or ''
        for m in f.get('m', []):
            w = (m.get('w') or '').strip()
            if w and w in dic and w != r and m.get('a') not in CLITICS:
                groups[r].setdefault(w, m.get('a') or '')

    families = []
    for root, members in groups.items():
        if root not in dic or len(members) < 2:
            continue
        rg = old_rg.get(root) if ok_rg(old_rg.get(root)) else ''
        if not rg:
            rg = clean_gloss(dic[root].get('g', ''))
        families.append({
            'r': root,
            'rg': rg,
            'm': [
                {'w': w, 'a': a, 'g': dic[w].get('g', '')}
                for w, a in sorted(members.items())
            ],
        })
    families.sort(key=lambda f: f['r'])

    total = sum(len(f['m']) for f in families)
    print(f'族 {len(families)} 个，成员 {total} 条（旧：{len(old)} 族 / {sum(len(f["m"]) for f in old)} 条）')
    sizes = defaultdict(int)
    for f in families:
        sizes[min(len(f['m']), 10)] += 1
    print('族规模分布（10=10+）:', dict(sorted(sizes.items())))
    print('词根释义为空的族:', sum(1 for f in families if not f['rg']))

    if args.check:
        import random
        random.seed(7)
        for f in random.sample(families, 8):
            forms = '、'.join(m['w'] for m in f['m'][:5])
            print(f"  [{f['r']}] {f['rg']}  ← {forms} …（{len(f['m'])} 个）")
        return
    dst = os.path.join(ASSETS, 'families.json')
    if os.path.exists(dst):
        with open(dst, 'rb') as src, open(dst + '.bak', 'wb') as bak:
            bak.write(src.read())
    with open(dst, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(families, fh, ensure_ascii=False, separators=(',', ':'))
    print('写入', dst)


if __name__ == '__main__':
    main()
