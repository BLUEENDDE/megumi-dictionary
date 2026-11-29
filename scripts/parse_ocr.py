# -*- coding: utf-8 -*-
"""Reconstruct vocabulary entries from OCR text (two-column layout)."""
import os, re, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
SRC = r'C:\Users\1\indonesian_vocab_extract\ocr_results'

# page order: file names go 6702(page198) .. 6690(page210); we just read all
def parse_file(path):
    items = []
    with io.open(path, encoding='utf-8') as f:
        for ln in f:
            m = re.match(r'\s*([\d.]+)\s+([\d.]+)\s+\[([\d.]+)\]\s+(.*)', ln)
            if m:
                items.append((float(m.group(1)), float(m.group(2)), m.group(4)))
    return items

def build_columns(items):
    left, right = [], []
    for y, x, t in items:
        if x < 700:
            left.append((y, x, t))
        else:
            right.append((y, x, t))
    left.sort(key=lambda a: a[0])
    right.sort(key=lambda a: a[0])
    return left, right

# entry start: begins with a word (Latin/digit/-) then （词性）
START = re.compile(r'^([A-Za-zÀ-ÿ\'\-/ ]+?)\s*（([^）]+)）\s*(.*)$')

def reconstruct(col):
    entries = []
    cur = None
    for y, x, t in col:
        m = START.match(t)
        if m:
            if cur:
                entries.append(cur)
            cur = {'word': m.group(1).strip(), 'pos': m.group(2).strip(),
                   'rest': [m.group(3).strip()]}
        else:
            if cur is not None:
                cur['rest'].append(t)
    if cur:
        entries.append(cur)
    # extract trailing lesson (…（数字）)
    out = []
    for e in entries:
        rest = ' '.join(r for r in e['rest'] if r).strip()
        lesson = ''
        m = re.search(r'（(\d{1,2})）\s*$', rest)
        if m:
            lesson = m.group(1)
            rest = re.sub(r'（\d{1,2}）\s*$', '', rest).strip()
        out.append((e['word'], e['pos'], rest, lesson))
    return out

def main():
    files = sorted(os.listdir(SRC))
    allentries = []
    for f in files:
        items = parse_file(os.path.join(SRC, f))
        left, right = build_columns(items)
        el = reconstruct(left)
        er = reconstruct(right)
        allentries.append((f, el, er))
    out = io.open(r'C:\Users\1\indonesian_vocab_extract\_reconstructed.txt', 'w', encoding='utf-8')
    for f, el, er in allentries:
        out.write(f'===== {f} LEFT =====\n')
        for w, p, r, l in el:
            out.write(f'{w} | {p} | {r} | 课{l}\n')
        out.write(f'----- {f} RIGHT -----\n')
        for w, p, r, l in er:
            out.write(f'{w} | {p} | {r} | 课{l}\n')
    out.close()
    print('done; total files', len(files))

if __name__ == '__main__':
    main()
