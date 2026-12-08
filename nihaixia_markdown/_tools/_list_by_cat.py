# -*- coding: utf-8 -*-
"""按分类列出各册目录节数与书名，便于定位需要补骨架的册。"""
import json
import pathlib

SITE = pathlib.Path(r"D:\Book\nihaixia\文库")
reg = json.loads((SITE / "_registry.json").read_text(encoding="utf-8"))["books"]
order = ["renji", "tianji", "classic", "transcript", "formula", "diji", "reference", "case", "essay"]
for cat in order:
    rows = [b for b in reg if b["category"] == cat]
    print(f"\n########## {cat}  {len(rows)} 册")
    for b in sorted(rows, key=lambda x: -x["toc_count"]):
        flag = "空" if not b["toc_count"] else ("少" if b["toc_count"] <= 3 else "  ")
        print(f"  {flag} {b['toc_count']:>4}  {b['title'][:44]}  [{b['status']}]")
