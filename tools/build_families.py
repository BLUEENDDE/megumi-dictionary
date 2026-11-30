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


def repair_root(root, affix, dic):
    """语素拆解有时把后缀留在词根里（keairan → 词根记成 airan + ke-）。

    只在前缀型词缀、且词根以 -an / -kan 结尾、去掉后缀后是真词条时才修：
    airan+ke- → air+ke--an。
    """
    # me-/pe- 被错拆：mengurus 拆成 ngurus + me-，实际是 meN- + urus
    if affix.startswith(('me-', 'pe-')) and root.startswith(('ng', 'ny')) and root[2:] in dic:
        head = 'me' if affix.startswith('me') else 'pe'
        return root[2:], head + 'N' + affix[2:]
    if not affix.endswith('-') and '--' in affix:
        # 词缀两侧都有，如 ke--an / peN--an：词根若还带着后缀，说明拆解时漏拆了
        for suf in ('-kan', '-an'):
            if affix.endswith(suf) and root.endswith(suf[1:]):
                stem = root[: -len(suf) + 1] if suf == '-kan' else root[:-2]
                if len(stem) >= 3 and stem in dic:
                    return stem, affix
        return root, affix
    if not affix.endswith('-'):
        return root, affix
    for suf in ('-kan', '-an'):
        stem = root[: -len(suf) + 1] if suf == '-kan' else root[:-2]
        if len(stem) >= 3 and root.endswith(suf[1:]) and stem in dic:
            return stem, affix[:-1] + suf
    return root, affix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    dic = {e['w']: e for e in load('dictionary.json')}
    affixes = load('affixes.json')
    old = load('families.json')

    groups = defaultdict(dict)       # root -> {form: affix}
    repaired = 0
    for w, (root, aff) in affixes.items():
        if w == root or w not in dic:
            continue
        if aff in CLITICS or aff.endswith('-nya'):
            continue
        # 很短的词根 + 单前缀 ke-/se-/per-，多半是把独立词误拆（kelak / selak / perlak）
        if len(root) <= 3 and aff in ('ke-', 'se-', 'per-'):
            continue
        new_root, new_aff = repair_root(root, aff, dic)
        if new_root != root:
            repaired += 1
            root, aff = new_root, new_aff
        groups[root][w] = aff

    old_rg = {}
    for f in old:
        r = f.get('r')
        if not r:
            continue
        old_rg[r] = f.get('rg') or ''
        for m in f.get('m', []):
            w = (m.get('w') or '').strip()
            # 语素拆解里有的词以拆解结果为准（旧族的词根可能是拆错的），只用来补拆解里没有的
            if w and w in dic and w != r and w not in affixes and m.get('a') not in CLITICS:
                groups[r].setdefault(w, m.get('a') or '')

    families = []
    for root, members in groups.items():
        if root not in dic or len(members) < 2:
            continue
        # 词根释义以词库为准（改 overrides 后重跑即同步），词库那条不可用时才退回旧族
        rg = clean_gloss(dic[root].get('g', ''))
        if not ok_rg(rg):
            rg = old_rg.get(root) if ok_rg(old_rg.get(root)) else rg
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
