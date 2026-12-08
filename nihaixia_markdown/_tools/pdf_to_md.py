# -*- coding: utf-8 -*-
"""批量把 D:\\Book\\nihaixia 下的 PDF 转成 AI 易读的 Markdown。

用法：
  python pdf_to_md.py init
  python pdf_to_md.py text
  python pdf_to_md.py ocr --workers 8 --dpi 250
  python pdf_to_md.py index
"""
import os
import re
import sys
import json
import time
import argparse
import subprocess
import tempfile
from collections import Counter
from multiprocessing import Pool

import pymupdf
import numpy as np
import cv2

ROOT = r'D:\Book\nihaixia'
OUT = r'D:\Book\nihaixia_markdown'
TESS = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
STATE = os.path.join(OUT, '_state.json')
LOG = os.path.join(OUT, '_convert.log')

CJK = r'\u4e00-\u9fff\u3400-\u4dbf'
PUNCT_END = tuple('。！？；：.!?;:）」』】〉》”’')
HEAD_RE = re.compile(r'^(第[一二三四五六七八九十百千零〇\d]+[章节篇部卷回讲]|[一二三四五六七八九十]+[、．])')


def log(msg):
    line = time.strftime('[%H:%M:%S] ') + str(msg)
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def rel(path):
    return os.path.relpath(path, ROOT)


def md_path(path):
    return os.path.join(OUT, os.path.splitext(rel(path))[0] + '.md')


def load_state():
    with open(STATE, encoding='utf-8') as f:
        return json.load(f)


def save_state(state):
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


def repeated_lines(raw_pages, n):
    cnt = Counter()
    for text in raw_pages:
        for line in text.split('\n'):
            line = line.strip()
            if 2 <= len(line) <= 26 and not line.endswith(PUNCT_END):
                cnt[line] += 1
    threshold = max(4, int(n * 0.3))
    return {line for line, c in cnt.items() if c >= threshold}


def clean_text(raw, repeated=None):
    repeated = repeated or set()
    s = raw.replace('\r\n', '\n').replace('\r', '\n')
    s = re.sub(r'[\u3000\xa0]+', ' ', s)
    s = re.sub(r'(?<=[' + CJK + r']) +(?=[' + CJK + r'])', '', s)
    lines = []
    for line in s.split('\n'):
        line = line.strip()
        if not line:
            continue
        if line in repeated:
            continue
        if re.fullmatch(r'(第\s*)?\d+(\s*页)?', line):
            continue
        if re.fullmatch(r'第\s*\d+\s*页(\s*/\s*共\s*\d+\s*页)?', line):
            continue
        lines.append(line)
    # 竖排标题常被拆成单字行，把连续单字行合并
    fixed = []
    buf = ''
    for line in lines:
        if len(line) == 1 and re.fullmatch(r'[' + CJK + r']', line):
            buf += line
            continue
        if buf:
            if len(buf) >= 3:
                fixed.append(buf)
            else:
                fixed.extend(list(buf))
            buf = ''
        fixed.append(line)
    if buf:
        fixed.append(buf if len(buf) >= 3 else buf)
    lines = fixed
    merged = []
    for line in lines:
        if merged:
            prev = merged[-1]
            joinable = (len(prev) > 18 and not prev.endswith(PUNCT_END)
                        and not HEAD_RE.match(line))
            if joinable:
                if re.match(r'^[A-Za-z0-9]', line) and re.search(r'[A-Za-z0-9]$', prev):
                    merged[-1] = prev + ' ' + line
                else:
                    merged[-1] = prev + line
                continue
        merged.append(line)
    return '\n\n'.join(merged)


def front_matter(title, item, method):
    data = {
        'title': title,
        'source_path': item['src'],
        'source_relative': item['rel'],
        'pages': item['pages'],
        'extraction': method,
        'converted': time.strftime('%Y-%m-%d'),
    }
    return '---\n' + '\n'.join(f'{k}: {json.dumps(v, ensure_ascii=False)}' for k, v in data.items()) + '\n---\n\n'


def write_md(item, page_texts, method):
    title = os.path.splitext(os.path.basename(item['src']))[0]
    target = md_path(item['src'])
    os.makedirs(os.path.dirname(target), exist_ok=True)
    parts = [front_matter(title, item, method), f'# {title}\n\n']
    total = item['pages']
    for i, text in enumerate(page_texts, 1):
        parts.append(f'<!-- page {i} / {total} -->\n\n')
        parts.append((text or '<!-- 本页未提取到文字 -->').strip() + '\n\n')
    tmp = target + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(''.join(parts))
    os.replace(tmp, target)
    return target


def classify():
    items = []
    for dp, dns, fns in os.walk(ROOT):
        for fn in fns:
            if fn.lower().endswith('.pdf'):
                items.append(os.path.join(dp, fn))
    state = []
    for path in sorted(items):
        try:
            doc = pymupdf.open(path)
            n = doc.page_count
            chars = 0
            for i in range(min(n, 8)):
                chars += len(doc[i].get_text().strip())
            avg = chars / max(1, min(n, 8))
            kind = 'text' if avg > 100 else 'ocr'
            doc.close()
            state.append({'src': path, 'rel': rel(path), 'pages': n,
                          'kind': kind, 'avg_chars': round(avg, 1),
                          'status': 'pending'})
        except Exception as e:
            state.append({'src': path, 'rel': rel(path), 'pages': -1,
                          'kind': 'error', 'status': 'error: ' + str(e)})
    save_state(state)
    log('init: %d PDFs, text=%d, ocr=%d, error=%d' % (
        len(state),
        sum(1 for x in state if x['kind'] == 'text'),
        sum(1 for x in state if x['kind'] == 'ocr'),
        sum(1 for x in state if x['kind'] == 'error')))


def do_text():
    state = load_state()
    todo = [x for x in state if x['kind'] == 'text' and x['status'] != 'done_text']
    log('text phase: %d files' % len(todo))
    for idx, item in enumerate(todo, 1):
        try:
            doc = pymupdf.open(item['src'])
            raws = [doc[i].get_text('text', sort=True) for i in range(doc.page_count)]
            doc.close()
            repeated = repeated_lines(raws, len(raws))
            texts = [clean_text(r, repeated) for r in raws]
            write_md(item, texts, 'PyMuPDF text layer')
            item['status'] = 'done_text'
            log('[%d/%d] %s (%d pages)' % (idx, len(todo), item['rel'], item['pages']))
        except Exception as e:
            item['status'] = 'error_text: ' + str(e)
            log('ERROR %s :: %s' % (item['rel'], e))
        if idx % 10 == 0:
            save_state(state)
    save_state(state)


def ocr_one_page(args):
    pdf, i, dpi = args
    try:
        doc = pymupdf.open(pdf)
        pix = doc[i].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
        doc.close()
        a = np.frombuffer(pix.samples, dtype='uint8').reshape(pix.height, pix.width)
        a = cv2.medianBlur(a, 3)
        th = cv2.threshold(a, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        with tempfile.TemporaryDirectory() as td:
            img = os.path.join(td, 'p.png')
            cv2.imwrite(img, th)
            r = subprocess.run(
                [TESS, img, 'stdout', '-l', 'chi_sim+eng', '--psm', '6'],
                capture_output=True, text=True, encoding='utf-8', errors='ignore',
                timeout=180)
            return i, r.stdout or ''
    except Exception as e:
        return i, ''


def do_ocr(workers, dpi):
    state = load_state()
    todo = [x for x in state if x['kind'] == 'ocr' and x['status'] != 'done_ocr']
    log('ocr phase: %d files, workers=%d, dpi=%d' % (len(todo), workers, dpi))
    pool = Pool(workers)
    for idx, item in enumerate(todo, 1):
        t0 = time.time()
        try:
            doc = pymupdf.open(item['src'])
            raws = [doc[i].get_text('text', sort=True) for i in range(doc.page_count)]
            doc.close()
            jobs = [(item['src'], i, dpi) for i, t in enumerate(raws) if len(t.strip()) < 100]
            results = dict(pool.map(ocr_one_page, jobs)) if jobs else {}
            texts = []
            for i, raw in enumerate(raws):
                texts.append(clean_text(raw) if len(raw.strip()) >= 100 else clean_text(results.get(i, '')))
            repeated = repeated_lines([t.replace('\n\n', '\n') for t in texts], len(texts))
            texts = [clean_text(t.replace('\n\n', '\n'), repeated) for t in texts]
            write_md(item, texts, 'Tesseract OCR chi_sim+eng / PyMuPDF hybrid')
            item['status'] = 'done_ocr'
            log('[%d/%d] %s (%d pages, %d OCR, %.1fs)' % (
                idx, len(todo), item['rel'], item['pages'], len(jobs), time.time() - t0))
        except Exception as e:
            item['status'] = 'error_ocr: ' + str(e)
            log('ERROR %s :: %s' % (item['rel'], e))
        if idx % 3 == 0:
            save_state(state)
    pool.close(); pool.join()
    save_state(state)


def do_index():
    state = load_state()
    lines = ['# 倪海厦资料库 Markdown 索引', '',
             '源文件目录：`' + ROOT + '`', '',
             '转换状态：' + str(sum(1 for x in state if x['status'].startswith('done'))) + ' / ' + str(len(state)) + '', '']
    lines += ['| 文档 | 页数 | 方式 | 状态 |', '| --- | ---: | --- | --- |']
    for x in sorted(state, key=lambda v: v['rel']):
        md = os.path.splitext(x['rel'])[0] + '.md'
        lines.append('| [%s](%s) | %s | %s | %s |' % (
            x['rel'].replace('|', '\\|'), md.replace(' ', '%20'),
            x['pages'], x['kind'], x['status']))
    with open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    log('index written')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['init', 'text', 'ocr', 'index'])
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--dpi', type=int, default=250)
    a = ap.parse_args()
    {'init': classify, 'text': do_text, 'ocr': lambda: do_ocr(a.workers, a.dpi),
     'index': do_index}[a.cmd]()
