# -*- coding: utf-8 -*-
"""Build the vocabulary database (xlsx) for 新编基础印尼语一（单词）.

Data lives in data_*.py as LISTS of tuples:
    (词条, 词性, 中文释义, 课次[数字], 例句印尼语, 例句中文, 语法解释)
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from data_1 import WORDS as W1
from data_2 import WORDS as W2
from data_3 import WORDS as W3
from data_4 import WORDS as W4

ALL = W1 + W2 + W3 + W4

PHRASE_POS = {'复合名词', '复合动词', '复合副词', '复合连词', '复合介词', '复合词组', '复合形容词',
              '复合代词', '复合数词', '介词短语'}

# sort: by lesson then by headword
def sort_key(e):
    return (e[3], e[0].lower())

WORDS = sorted([e for e in ALL if e[1] not in PHRASE_POS], key=sort_key)
PHRASES = sorted([e for e in ALL if e[1] in PHRASE_POS], key=sort_key)

OUT = r'D:\dev\projects\indonesia_vocab\export\新编基础印尼语一（单词）-词汇数据库.xlsx'

HEADER_FILL = PatternFill('solid', fgColor='2F5597')
HEADER_FONT = Font(color='FFFFFF', bold=True, size=11)
THIN = Side(style='thin', color='BFBFBF')
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical='top')

HEAD1 = ['单词', '词性', '中文释义', '课次', '例句（印尼语）', '例句（中文）', '语法解释', '备注']
HEAD2 = ['复词/词组', '词性', '中文释义', '课次', '例句（印尼语）', '例句（中文）', '语法解释', '备注']
WIDTH1 = [18, 12, 30, 8, 46, 32, 44, 10]
WIDTH2 = [20, 12, 30, 8, 46, 32, 44, 10]

def write_sheet(ws, head, widths, rows):
    ws.append(head)
    for c in range(1, len(head) + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center')
        ws.column_dimensions[get_column_letter(c)].width = widths[c - 1]
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:{get_column_letter(len(head))}{len(rows) + 1}'
    for r in rows:
        row = list(r)
        row[3] = f'第{row[3]}课'
        row.append('印刷体')
        ws.append(row)
    for r in range(2, len(rows) + 2):
        for c in range(1, len(head) + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = BORDER
            cell.alignment = WRAP

def main():
    wb = Workbook()

    # Sheet 0: 说明
    ws0 = wb.active
    ws0.title = '0-说明'
    notes = [
        ['表', '内容', '来源'],
        ['1-单词', '单个词条：拼写、词性、释义、课次、造句、语法解释', '教材《新编基础印尼语（1）》词汇总表（印刷体）'],
        ['2-复词词组', '复合词/多词词组：如 sepak bola、di samping、uang tunai', '同上'],
        ['语法解释', '每个词条配：印尼语例句 + 中文翻译 + 用法/语法要点', '由我据印尼语语法知识编写'],
        ['课次', '按教材第1—15课记录，本表按课次→字母排序', '教材词汇总表（每词条末尾括号内数字）'],
        ['备注', '「印刷体」表示取自教材印刷文字，手写笔记已忽略', '教材印刷体'],
        ['词条数', f'单词 {len(WORDS)} 条；复词/词组 {len(PHRASES)} 条；合计 {len(ALL)} 条', ''],
    ]
    for r in notes:
        ws0.append(r)
    ws0.column_dimensions['A'].width = 12
    ws0.column_dimensions['B'].width = 56
    ws0.column_dimensions['C'].width = 46
    for c in range(1, 4):
        ws0.cell(row=1, column=c).fill = HEADER_FILL
        ws0.cell(row=1, column=c).font = HEADER_FONT

    # Sheet 1: 单词
    ws1 = wb.create_sheet('1-单词')
    write_sheet(ws1, HEAD1, WIDTH1, WORDS)

    # Sheet 2: 复词词组
    ws2 = wb.create_sheet('2-复词词组')
    write_sheet(ws2, HEAD2, WIDTH2, PHRASES)

    wb.save(OUT)
    print('saved:', OUT)
    print('words:', len(WORDS), 'phrases:', len(PHRASES), 'total:', len(ALL))
    # per-lesson distribution
    from collections import Counter
    cnt = Counter(e[3] for e in ALL)
    for k in sorted(cnt):
        print(f'  第{k}课: {cnt[k]}')

if __name__ == '__main__':
    main()
