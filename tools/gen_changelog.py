#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 git log 生成 CHANGELOG.md。

用法（在仓库根目录）:
    python tools/gen_changelog.py
"""

import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, 'CHANGELOG.md')


def run(*args):
    out = subprocess.run(
        ['git', *args], cwd=REPO, capture_output=True, text=True, encoding='utf-8'
    )
    if out.returncode != 0:
        raise SystemExit(out.stderr.strip() or 'git 命令失败')
    return out.stdout.strip()


def main():
    log = run('log', '--date=short', '--pretty=format:%ad\x1f%h\x1f%s')
    rows = []
    for line in log.splitlines():
        if not line.strip():
            continue
        date, sha, subject = line.split('\x1f', 2)
        rows.append((date, sha, subject))

    by_date = {}
    for date, sha, subject in rows:
        by_date.setdefault(date, []).append((sha, subject))

    lines = ['# 更新日志', '',
             'megumi辞書（印尼语背词 App）的变更记录，按日期倒序。', '',
             '仓库：https://github.com/BLUEENDDE/megumi-dictionary', '',
             '共 %d 次提交。' % len(rows), '']

    for date in sorted(by_date, reverse=True):
        lines.append('## %s' % date)
        lines.append('')
        for sha, subject in by_date[date]:
            lines.append('- %s (`%s`)' % (subject, sha))
        lines.append('')

    lines += ['---', '', '## 版本对照', '',
              '| 版本 | 说明 |', '| --- | --- |',
              '| 3.41.0 | 语法书《新编基础印尼语二》换成扩充分类数据库（149 条 / 8 类 / 54 道练习） |',
              '| 3.10.0 | 自建词库接入首页与测验、词根查询修复、搜索去重 |',
              '| 3.9.0 | 词条去页码、补例句与例句翻译、补词性 |',
              '| 3.8.0 | 例句补中文翻译，详情页汇总单词信息 |',
              '| 3.7.0 | 释义清理印尼语片段、序号与残缺括号；补词性 |',
              '| 3.5.0 | 语素拆解覆盖全量可拆词 |',
              '| 3.4.0 | 词族按词缀排序对比 |',
              '| 3.0.0 | 词族审计修正，鼻音同化规则 |',
              '| 2.5.0 | 取消对比词对，改单词记忆 |',
              '| 2.4.0 | 词典按词频分三级并入词单 |',
              '| 2.3.0 | 词典 OCR 完成并接入 |', '']

    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines))
    print('写入 %s（%d 次提交，%d 行）' % (OUT, len(rows), len(lines)))


if __name__ == '__main__':
    sys.exit(main())
