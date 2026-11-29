# -*- coding: utf-8 -*-
"""OCR the scanned Indonesian vocabulary pages, output text + positions."""
import os, sys, json, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from rapidocr_onnxruntime import RapidOCR

SRC = r'C:\Users\1\indonesian_vocab_extract'
OUT = r'C:\Users\1\indonesian_vocab_extract\ocr_results'

def main():
    engine = RapidOCR()
    os.makedirs(OUT, exist_ok=True)
    files = sorted(f for f in os.listdir(SRC) if f.endswith('.jpg'))
    for f in files:
        path = os.path.join(SRC, f)
        result, _ = engine(path)
        lines = []
        if result:
            for box, text, score in result:
                # box is 4 points; take top-left y and x for reading order
                ys = [p[1] for p in box]
                xs = [p[0] for p in box]
                lines.append({
                    'x': round(min(xs), 1),
                    'y': round(min(ys), 1),
                    'text': text,
                    'score': round(float(score), 3),
                })
        # sort top-to-bottom, then left-to-right
        lines.sort(key=lambda d: (round(d['y'] / 15), d['x']))
        outpath = os.path.join(OUT, f.replace('.jpg', '.txt'))
        with io.open(outpath, 'w', encoding='utf-8') as fh:
            for d in lines:
                fh.write(f"{d['y']:7.1f} {d['x']:7.1f} [{d['score']:.2f}] {d['text']}\n")
        print(f"{f}: {len(lines)} text blocks -> {outpath}")

if __name__ == '__main__':
    main()
