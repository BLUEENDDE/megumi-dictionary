#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《新编基础印尼语二_扩充分类学习数据库》xlsx 转成 assets/grammar.json 里的一本语法书。

用法:
    python tools/build_grammar_book2.py [--xlsx 路径] [--check]

- 只替换 book = 新编基础印尼语二（语法） 的条目，其它书原样保留。
- 输出字段与 lib/services/grammar_store.dart 的 GrammarPoint 一致：
  id / book / cat / related / title / summary / body / examples[{id,cn}] / practice[{q,options,answer,why}]
"""

import argparse
import hashlib
import json
import os
import re
import sys

import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_XLSX = os.path.join(ROOT, 'tools', 'source', '新编基础印尼语二_扩充分类学习数据库.xlsx')
DEFAULT_JSON = os.path.join(ROOT, 'assets', 'grammar.json')
BOOK = '新编基础印尼语二（语法）'

CAT_ORDER = ['句型', '连词与从句', '词缀', '介词', '否定与时态', '比较与程度', '词汇与搭配', '辨析']

# 教材内容整理「模块」→ 语法书分类
SHEET_S_CAT = {
    '副词/连接词': '连词与从句', '连接词': '连词与从句', '并列连接': '连词与从句',
    '转折连接': '连词与从句', '解释性连接': '连词与从句', '条件从句': '连词与从句',
    '时间从句': '连词与从句', '时间关系': '连词与从句', '伴随动作': '连词与从句',
    '结果表达': '连词与从句', '原因表达': '连词与从句', '并列/转折': '连词与从句',
    '系词': '句型', '系词辨析': '句型', '基本句型': '句型', '存在句': '句型',
    '疑问句': '句型', '句子结构': '句型',
    '词缀': '词缀', '名词化': '词缀', '后缀': '词缀', '词形重叠': '词缀',
    '词汇': '词汇与搭配', '词汇搭配': '词汇与搭配', '介词搭配': '词汇与搭配',
    '动词辨析': '词汇与搭配',
}

# 模型补充语法「语法模块」→ 分类
SHEET_M_CAT = {
    '语序': '句型', '疑问句': '句型', '被动': '句型',
    '否定': '否定与时态', '时态体貌': '否定与时态',
    '使动/结果': '词缀', '受益/方向': '词缀', '词缀': '词缀',
    '比较': '比较与程度', '程度': '比较与程度', '数量': '词汇与搭配',
    '条件': '连词与从句', '让步': '连词与从句', '目的': '连词与从句',
    '原因': '连词与从句', '结果': '连词与从句', '时间': '连词与从句',
    '关系从句': '连词与从句', '并列': '连词与从句', '选择': '连词与从句',
    '固定表达': '连词与从句',
}

# 介词表里不是典型介词、更像连词/篇章词的条目，仍留在「介词」类，但练习题按原表来
PREP_EXTRA_CATS = {}


def clean(s):
    if s is None:
        return ''
    s = str(s).replace('\u3000', ' ').replace('\xa0', ' ')
    s = re.sub(r'[ \t]+', ' ', s)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s.strip()


def first_sentence(text, limit=60):
    t = clean(text)
    if not t:
        return ''
    m = re.split(r'(?<=[。！？])', t)
    out = ''
    for part in m:
        if not part:
            continue
        if len(out) + len(part) > limit and out:
            break
        out += part
        if part.endswith(('。', '！', '？')):
            break
    out = out.strip().rstrip('；，、')
    if len(out) > limit:
        out = out[:limit].rstrip('，、；：') + '…'
    if out and out[-1] not in '。！？…':
        out += '。'
    return out


def split_pair(sentence, cn):
    """'A. / B.' + '甲。/乙。' → [(A,甲),(B,乙)]；对不上就整体当一条。"""
    s = clean(sentence)
    c = clean(cn)
    if re.search(r'\s*/\s*', s) and re.search(r'\s*/\s*', c):
        ss = [x.strip() for x in re.split(r'\s*/\s*', s) if x.strip()]
        cc = [x.strip() for x in re.split(r'\s*/\s*', c) if x.strip()]
        if len(ss) == len(cc) and len(ss) > 1:
            return list(zip(ss, cc))
    return [(s, c)]


def h(seed, n):
    return int(hashlib.md5(seed.encode('utf-8')).hexdigest(), 16) % n


def read_sheet(wb, name):
    ws = wb[name]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [clean(c) for c in rows[0]]
    out = []
    for r in rows[1:]:
        if all(c is None or clean(c) == '' for c in r):
            continue
        out.append({hdr[i]: clean(r[i]) for i in range(len(hdr)) if i < len(r)})
    return out


def build_from_sheet_s(rows):
    out = []
    for r in rows:
        code = r.get('编号', '')
        module = r.get('模块', '')
        cat = SHEET_S_CAT.get(module)
        if cat is None:
            raise SystemExit('未知模块: %r (%s)' % (module, code))
        point = r.get('知识点', '')
        struct = r.get('结构/形式', '')
        usage = r.get('中文解释与用法', '')
        note = r.get('辨析/注意', '')
        page = r.get('页码/范围', '')
        examples = [{'id': a, 'cn': b} for a, b in split_pair(r.get('印尼语例句', ''), r.get('中文翻译', ''))]

        body = []
        head = ['【类别】%s' % module]
        if page:
            head.append('教材第 %s 页' % page)
        head.append('教材明确')
        body.append(' · '.join(head))
        if struct:
            body.append('【结构】%s' % struct)
        if usage:
            body.append('【用法】%s' % usage)
        if note and note not in ('教材例句。', '教材原句。', '教材例句', '教材原句'):
            body.append('【注】%s' % note)

        out.append({
            'code': code,
            'cat': cat,
            'title': point,
            'summary': first_sentence(usage),
            'body': '\n'.join(body),
            'examples': examples,
            'practice': [],
            'origin': 'S',
        })
    return out


def build_from_sheet_m(rows):
    out = []
    for r in rows:
        code = r.get('编号', '')
        module = r.get('语法模块', '')
        cat = SHEET_M_CAT.get(module)
        if cat is None:
            raise SystemExit('未知语法模块: %r (%s)' % (module, code))
        point = r.get('知识点', '')
        struct = r.get('结构', '')
        explain = r.get('详细解释', '')
        risk = r.get('易错点', '')
        examples = [{'id': a, 'cn': b} for a, b in split_pair(r.get('印尼语例句', ''), r.get('中文翻译', ''))]

        body = ['【类别】%s · 模型补充（非教材原文）' % module]
        if struct:
            body.append('【结构】%s' % struct)
        if explain:
            body.append('【解释】%s' % explain)
        if risk:
            body.append('【易错】%s' % risk)

        out.append({
            'code': code,
            'cat': cat,
            'title': point,
            'summary': first_sentence(explain),
            'body': '\n'.join(body),
            'examples': examples,
            'practice': [],
            'origin': 'M',
        })
    return out


def build_from_preps(rows):
    out = []
    for r in rows:
        code = r.get('编号', '')
        prep = r.get('介词/结构', '')
        core = r.get('核心中文义', '')
        usage = r.get('详细用法', '')
        colloc = r.get('常见搭配', '')
        diff = r.get('易混辨析', '')
        src = r.get('来源标记', '')
        examples = [{'id': a, 'cn': b} for a, b in split_pair(r.get('印尼语例句', ''), r.get('中文翻译', ''))]

        body = ['【核心义】%s' % core]
        if usage:
            body.append('【用法】%s' % usage)
        if colloc:
            body.append('【常见搭配】%s' % colloc)
        if diff:
            body.append('【辨析】%s' % diff)
        body.append('【出处】%s' % (src or '教材补充'))

        summary = '%s：%s' % (core, first_sentence(usage)) if core else first_sentence(usage)
        out.append({
            'code': code,
            'cat': '介词',
            'title': prep,
            'summary': summary,
            'body': '\n'.join(body),
            'examples': examples,
            'practice': [],
            'origin': 'P',
        })
    return out


def is_sentence(s):
    s = clean(s)
    if not s:
        return False
    if ';' in s and '.' not in s:
        return False
    return ' ' in s.strip() and len(s.split()) >= 3


def build_from_affixes(rows):
    out = []
    for r in rows:
        code = r.get('编号', '')
        affix = r.get('词缀/搭配', '')
        struct = r.get('构词或搭配结构', '')
        func = r.get('功能/含义', '')
        raw_ex = r.get('词例/例句', '')
        raw_cn = r.get('中文翻译', '')
        note = r.get('备注', '')
        src = r.get('来源标记', '')
        cat = '词缀' if code in {'V%03d' % i for i in range(1, 17)} else '词汇与搭配'

        examples = []
        lines = []
        if is_sentence(raw_ex):
            examples = [{'id': a, 'cn': b} for a, b in split_pair(raw_ex, raw_cn)]
        else:
            words = [w.strip() for w in re.split(r'[;；]', raw_ex) if w.strip()]
            cns = [w.strip() for w in re.split(r'[;；]', raw_cn) if w.strip()]
            if len(words) == len(cns):
                for w, c in zip(words, cns):
                    lines.append('· %s —— %s' % (w, c))
            elif words:
                lines.append('· ' + '、'.join(words))
                if raw_cn:
                    lines.append(raw_cn)

        body = []
        if struct:
            body.append('【构词】%s' % struct)
        if func:
            body.append('【功能】%s' % func)
        if lines:
            body.append('【例词】\n' + '\n'.join(lines))
        if note:
            body.append('【注】%s' % note)
        if src:
            body.append('【出处】%s' % src)

        summary = first_sentence(func)
        out.append({
            'code': code,
            'cat': cat,
            'title': affix,
            'summary': summary,
            'body': '\n'.join(body),
            'examples': examples,
            'practice': [],
            'origin': 'V',
            '_struct': struct,
            '_func': func,
            '_words': lines,
            '_note': note,
            '_src': src,
            '_examples': examples,
        })
    return out


def func_short(s):
    """把「di：静态地点，在……」拆成 (di, 静态地点，在……)。"""
    s = clean(s)
    m = re.match(r'^([^：:]{1,12})[：:]\s*(.+)$', s)
    if m:
        return m.group(1).strip(), m.group(2).strip().rstrip('。')
    return '', s.rstrip('。')


def build_from_diff(rows):
    out = []
    for r in rows:
        code = r.get('编号', '')
        item = r.get('对比项目', '')
        a_raw = r.get('A 的功能', '')
        b_raw = r.get('B 的功能', '')
        _a, a_func = func_short(a_raw)
        _b, b_func = func_short(b_raw)
        remember = r.get('记忆方法', '')
        pairs = split_pair(r.get('对比例句（印尼语）', ''), r.get('中文翻译', ''))

        body = ['【A】%s' % a_raw]
        body.append('【B】%s' % b_raw)
        if remember:
            body.append('【记忆】%s' % remember)

        out.append({
            'code': code,
            'cat': '辨析',
            'title': item,
            'summary': '%s：%s｜%s：%s' % (_a, a_func, _b, b_func),
            'body': '\n'.join(body),
            'examples': [{'id': a, 'cn': b} for a, b in pairs],
            'practice': [],
            'origin': 'D',
            '_a': (_a, a_func), '_b': (_b, b_func), '_remember': remember,
            '_pairs': pairs,
        })
    return out


def blank_token(sentence, token):
    """把句子里独立出现的 token 换成 ___；返回 (新句, 是否成功)。"""
    if not token:
        return sentence, False
    pat = re.compile(r'(?<![A-Za-z])' + re.escape(token) + r'(?![A-Za-z])', re.IGNORECASE)
    m = pat.search(sentence)
    if not m:
        return sentence, False
    return sentence[:m.start()] + '___' + sentence[m.end():], True


def add_prep_practice(preps, drills):
    """介词条目：用「介词例句练习库」里现成的句子做填空，选项取其它介词。"""
    by_title = {p['title']: p for p in preps}
    drill_preps = [d.get('介词', '') for d in drills]
    pool = list(dict.fromkeys([x for x in drill_preps if x]))
    simple = [x for x in pool if ' ' not in x]
    compound = [x for x in pool if ' ' in x]

    used = 0
    for d in drills:
        prep = d.get('介词', '')
        target = None
        for title, p in by_title.items():
            if prep == title or prep in [t.strip() for t in title.split('/')]:
                target = p
                break
        if target is None:
            print('  [warn] 练习库介词没有对应条目: %r' % prep, file=sys.stderr)
            continue
        sent = d.get('印尼语例句', '')
        cn = d.get('中文翻译', '')
        blanked, ok = blank_token(sent, prep)
        if not ok:
            print('  [warn] 句子里找不到介词 %r: %s' % (prep, sent), file=sys.stderr)
            continue
        others = [x for x in pool if x != prep]
        # 单词介词配单词干扰项，组合介词配组合干扰项，选项长度才不突兀
        others = [x for x in (compound if ' ' in prep else simple) if x != prep]
        picks = unique_pick(others, 3, seed=target['code'])
        options = [prep] + picks
        # 打散，但保证答案在里面
        order = sorted(options, key=lambda o: h(target['code'] + o, 100))
        why = []
        if d.get('句子拆解'):
            why.append('拆解：%s' % d['句子拆解'])
        if d.get('练习提示'):
            why.append('提示：%s' % d['练习提示'])
        target['practice'].append({
            'q': '%s（%s）' % (blanked, cn),
            'options': order,
            'answer': prep,
            'why': '\n'.join(why) or '这一空要用 %s。' % prep,
        })
        used += 1
    return used


def unique_pick(items, n, seed):
    items = list(items)
    picked = []
    step = 1 if not items else max(1, h(seed, len(items)))
    start = h(seed + 'start', max(1, len(items)))
    i = start
    guard = 0
    while len(picked) < n and guard < len(items) * 4:
        cand = items[i % len(items)]
        if cand not in picked:
            picked.append(cand)
        i += step + 1
        guard += 1
    return picked


def add_diff_practice(diffs):
    """辨析条目：把对比句里的 A/B 词挖掉，两个选项就是这对词。"""
    n = 0
    for d in diffs:
        a_tok, a_func = d['_a']
        b_tok, b_func = d['_b']
        if not a_tok or not b_tok:
            continue
        sides = [(a_tok, b_tok, a_func, b_func), (b_tok, a_tok, b_func, a_func)]
        pairs = d['_pairs']
        for idx, (mine, other, my_func, other_func) in enumerate(sides):
            if idx >= len(pairs):
                continue
            sent, cn = pairs[idx]
            blanked, ok = blank_token(sent, mine)
            if not ok:
                continue
            options = [mine, other]
            why = []
            if d['_remember']:
                why.append('记忆：%s' % d['_remember'])
            why.append('%s：%s；%s：%s' % (mine, my_func, other, other_func))
            d['practice'].append({
                'q': '%s（%s）' % (blanked, cn),
                'options': options,
                'answer': mine,
                'why': '\n'.join(why),
            })
            n += 1
    return n


# 「教材内容整理」和「词缀与固定搭配」里同一词缀重复出现，合并到教材那条，
# 只把词缀表里的功能说明和词例补进去，避免同一分类里出现两张同名卡片。
MERGE_MAP = {
    'V001': 'S013', 'V002': 'S014', 'V003': 'S015', 'V004': 'S017',
    'V005': 'S018', 'V006': 'S019', 'V007': 'S020', 'V009': 'S021',
    'V010': 'S022', 'V011': 'S023', 'V013': 'S025',
    'V014': 'M022', 'V015': 'M021',
    'V017': 'S004', 'M024': 'S023', 'S048': 'S011',
}


def merge_duplicate_points(entries):
    by_code = {e['code']: e for e in entries}
    dropped = set()
    for src_code, dst_code in MERGE_MAP.items():
        src, dst = by_code.get(src_code), by_code.get(dst_code)
        if src is None or dst is None:
            raise SystemExit('合并表指向了不存在的条目: %s → %s' % (src_code, dst_code))
        if src['cat'] != dst['cat']:
            raise SystemExit('分类不同，不能合并: %s(%s) / %s(%s)'
                             % (src_code, src['cat'], dst_code, dst['cat']))
        extra = []
        func = src.get('_func', '')
        if func and func[:8] not in dst['body']:
            sig = set(re.sub(r'[^\u4e00-\u9fff]', '', func))
            if sig:
                hit = sum(1 for ch in sig if ch in dst['body'])
                if hit / len(sig) < 0.7:
                    extra.append('【功能】%s' % func)
        words = list(src.get('_words') or [])
        notes = []
        note = src.get('_note', '')
        if note:
            notes.append(note)
        # 合并进来的「例句」如果只是个短语，就当词例列进去
        real_examples = []
        for ex in src['examples']:
            if len(ex['id'].split()) < 3:
                words.append('· %s —— %s' % (ex['id'], ex['cn'].rstrip('。')))
            else:
                real_examples.append(ex)
        if words:
            if '【例词】' in dst['body']:
                dst['body'] = dst['body'].replace(
                    '【例词】\n', '【例词】\n' + '\n'.join(words) + '\n', 1)
            else:
                extra.append('【例词】\n' + '\n'.join(words))
        if extra:
            dst['body'] = dst['body'] + '\n' + '\n'.join(extra)
        body = dst['body']
        if notes:
            text = ' '.join(n.strip() for n in notes)
            if '【注】' in body:
                body = re.sub(r'【注】([^\n]*)',
                              lambda m: '【注】%s %s' % (m.group(1).strip(), text),
                              body, count=1)
            else:
                body = body + '\n【注】' + text
            dst['body'] = body
        seen = {e['id'] for e in dst['examples']}
        for ex in real_examples:
            if ex['id'] not in seen:
                dst['examples'].append(ex)
                seen.add(ex['id'])
        dropped.add(src_code)
    return [e for e in entries if e['code'] not in dropped]


def link_related(entries):
    """辨析 ↔ 介词互相挂上「相关语法」。"""
    preps = [e for e in entries if e['cat'] == '介词']
    diffs = [e for e in entries if e['cat'] == '辨析']
    by_title = {p['title']: p for p in preps}

    def find_prep(token):
        token = clean(token)
        if token in by_title:
            return by_title[token]
        # 「sesudah / setelah」「tentang / mengenai」这种
        for title, p in by_title.items():
            if token in [t.strip() for t in title.split('/')]:
                return p
        # 「di dalam」→ 先精确，再前缀
        for title, p in by_title.items():
            if title.startswith(token + ' ') or title == token:
                return p
        return None

    for d in diffs:
        for tok, _f in (d['_a'], d['_b']):
            p = find_prep(tok)
            if p and p['id'] not in d['related']:
                d['related'].append(p['id'])
    for d in diffs:
        for pid in d['related']:
            p = next(x for x in preps if x['id'] == pid)
            if d['id'] not in p['related']:
                p['related'].append(d['id'])


def to_public(e, idx_by_code):
    out = {
        'id': e['id'],
        'book': BOOK,
        'cat': e['cat'],
        'title': e['title'],
        'summary': e['summary'],
        'body': e['body'],
        'examples': e['examples'],
        'practice': e['practice'],
    }
    if e['related']:
        out['related'] = e['related']
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xlsx', default=DEFAULT_XLSX)
    ap.add_argument('--out', default=DEFAULT_JSON)
    ap.add_argument('--check', action='store_true', help='只校验，不写文件')
    args = ap.parse_args()

    wb = openpyxl.load_workbook(args.xlsx, data_only=True)
    s_rows = read_sheet(wb, '教材内容整理')
    m_rows = read_sheet(wb, '模型补充语法')
    p_rows = read_sheet(wb, '介词完整数据库')
    v_rows = read_sheet(wb, '词缀与固定搭配')
    d_rows = read_sheet(wb, '易混语法对比')
    e_rows = read_sheet(wb, '介词例句练习库')

    entries = []
    entries += build_from_sheet_s(s_rows)
    entries += build_from_sheet_m(m_rows)
    entries += build_from_preps(p_rows)
    entries += build_from_affixes(v_rows)
    entries += build_from_diff(d_rows)
    entries = merge_duplicate_points(entries)

    # id
    prefixes = {'S': 'b2-s', 'M': 'b2-m', 'P': 'b2-p', 'V': 'b2-v', 'D': 'b2-d'}
    counters = {}
    for e in entries:
        k = e['origin']
        counters[k] = counters.get(k, 0) + 1
        e['id'] = '%s%03d' % (prefixes[k], counters[k])
        e['related'] = []

    n_prep = add_prep_practice([e for e in entries if e['cat'] == '介词'], e_rows)
    n_diff = add_diff_practice([e for e in entries if e['cat'] == '辨析'])
    link_related(entries)

    # 排序：先按分类，类内按来源表、再按编号
    origin_rank = {'S': 0, 'M': 1, 'P': 2, 'V': 3, 'D': 4}
    entries.sort(key=lambda e: (CAT_ORDER.index(e['cat']), origin_rank[e['origin']], e['id']))
    public = [to_public(e, None) for e in entries]

    old = json.load(open(args.out, encoding='utf-8'))
    kept = [x for x in old if x.get('book') != BOOK]
    result = kept + public

    # 校验
    ids = [x['id'] for x in result]
    assert len(ids) == len(set(ids)), 'id 重复'
    for x in public:
        assert x['body'].strip(), '空正文 %s' % x['id']
        assert x['summary'].strip(), '空摘要 %s' % x['id']
        assert x['cat'] in CAT_ORDER, x['cat']
        for p in x['practice']:
            assert p['answer'] in p['options'], '答案不在选项里 %s' % x['id']
            assert len(p['options']) >= 2
            assert p['why'].strip()
        for ex in x['examples']:
            assert ex['id'].strip()

    cats = {}
    for x in public:
        cats[x['cat']] = cats.get(x['cat'], 0) + 1
    with_practice = sum(1 for x in public if x['practice'])
    print('条目 %d（保留其它书 %d，合计 %d）' % (len(public), len(kept), len(result)))
    print('分类：' + '，'.join('%s %d' % (c, cats[c]) for c in CAT_ORDER if c in cats))
    print('带练习的条目 %d，练习题 %d 道（介词 %d / 辨析 %d）'
          % (with_practice, sum(len(x['practice']) for x in public), n_prep, n_diff))
    print('例句 %d 条，无例句条目 %d'
          % (sum(len(x['examples']) for x in public),
             sum(1 for x in public if not x['examples'])))

    if not args.check:
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print('写入 %s' % args.out)


if __name__ == '__main__':
    main()
