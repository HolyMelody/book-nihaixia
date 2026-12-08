# -*- coding: utf-8 -*-
"""恢复两册被误删的文字层 Markdown（PyMuPDF 直提，不走 OCR）。

仅用于本轮 requeue 误伤的 done_text 册；重新生成旧版 md 格式并回写 state。
"""
import json
from datetime import date
from pathlib import Path

import fitz

ROOT = Path(r"D:\Book\nihaixia")
MD_ROOT = ROOT / "nihaixia_markdown"
STATE = MD_ROOT / "_state.json"

TARGETS = [
    r"【14】倪海厦电子文档-2.74G\【05】各课程用到的原著\神农本草经.pdf",
    r"【14】倪海厦电子文档-2.74G\【07 新增】视频文字实录\文字实录\神农本草.pdf",
]

state = json.loads(STATE.read_text(encoding="utf-8"))
by_rel = {x["rel"]: x for x in state}

for rel in TARGETS:
    item = by_rel[rel]
    pdf = ROOT / rel
    doc = fitz.open(pdf)
    n = doc.page_count
    parts = []
    for i, page in enumerate(doc, 1):
        text = page.get_text("text").strip()
        parts.append(f"<!-- page {i} / {n} -->\n\n{text}\n")
    stem = Path(rel).stem
    md_rel = Path(rel).with_suffix(".md").as_posix()
    md_path = MD_ROOT / md_rel
    md_path.parent.mkdir(parents=True, exist_ok=True)
    fm = (f'---\ntitle: "{stem}"\nsource_path: "{pdf}"\n'
          f'source_relative: "{rel}"\nextraction: "PyMuPDF text layer"\n'
          f'converted: "{date.today().isoformat()}"\npages: {n}\n---\n\n')
    md_path.write_text(fm + "\n".join(parts), encoding="utf-8")
    item["status"] = "done_text"
    item["extraction"] = "PyMuPDF text layer"
    item["pages"] = n
    item["avg_chars"] = 0.0
    print(f"恢复 {stem}：{n} 页 → {md_path.name}")

STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
