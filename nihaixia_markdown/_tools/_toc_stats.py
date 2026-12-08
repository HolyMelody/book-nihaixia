# -*- coding: utf-8 -*-
"""目录覆盖统计 + 页码标记残留抽检。"""
import json
import re
import pathlib

SITE = pathlib.Path(r"D:\Book\nihaixia\文库")
reg = json.loads((SITE / "_registry.json").read_text(encoding="utf-8"))["books"]

empty = [b for b in reg if not b.get("toc_count")]
few = [b for b in reg if 0 < (b.get("toc_count") or 0) <= 3]
good = [b for b in reg if (b.get("toc_count") or 0) >= 4]
print(f"目录空 {len(empty)} / <=3节 {len(few)} / >=4节 {len(good)} / 共 {len(reg)}")

print("\n-- 目录空（前25）--")
for b in empty[:25]:
    print("   ", b.get("toc_count"), b.get("title", "")[:30], "|", b.get("status"))

PAGE_RE = re.compile(r"第\s*\d{1,4}\s*页")
hit = 0
sample = []
for p in SITE.rglob("*.html"):
    if p.name.startswith("_"):
        continue
    t = p.read_text(encoding="utf-8", errors="ignore")
    n = len(PAGE_RE.findall(t))
    if n:
        hit += 1
        if len(sample) < 8:
            sample.append(f"{p.name} x{n}")
print(f"\n页码标记残留文件数 {hit}")
for s in sample:
    print("   ", s)
