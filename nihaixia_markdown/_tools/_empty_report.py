# -*- coding: utf-8 -*-
"""空目录 80 册的构成 + OCR 竖排乱序嫌疑检测。"""
import json
import pathlib
import re
import sys
from collections import Counter

sys.path.insert(0, r"D:\Book\nihaixia\nihaixia_markdown\_tools")
from site_lib import MD_ROOT, parse_front_matter  # noqa

SITE = pathlib.Path(r"D:\Book\nihaixia\文库")
reg = json.loads((SITE / "_registry.json").read_text(encoding="utf-8"))["books"]
empty = [b for b in reg if not b["toc_count"]]
print("空目录", len(empty), Counter(b["category"] for b in empty))
print("其中未OCR", sum(1 for b in empty if not b["has_md"]))

# 竖排 OCR 乱序特征：单字/双字顿号密集、短句碎片多
def garble_score(txt):
    lines = [l for l in txt.splitlines() if l.strip()]
    if not lines:
        return 0
    frag = sum(1 for l in lines if len(l) <= 6)
    return frag / len(lines)

print("\n-- 已OCR但目录空、疑似竖排乱序 --")
for b in empty:
    if not b["has_md"]:
        continue
    p = MD_ROOT / b["rel_md"]
    if not p.exists():
        continue
    body = parse_front_matter(p.read_text(encoding="utf-8", errors="ignore"))[1]
    sc = garble_score(body)
    if sc > 0.55:
        print(f"  {sc:.2f}  {b['title'][:34]}  [{b['category']}]")
