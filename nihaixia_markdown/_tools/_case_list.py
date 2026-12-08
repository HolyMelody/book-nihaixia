# -*- coding: utf-8 -*-
"""列出 case 类各册体量与目录，供医案合册分组。"""
import json
import pathlib

SITE = pathlib.Path(r"D:\Book\nihaixia\文库")
reg = json.loads((SITE / "_registry.json").read_text(encoding="utf-8"))["books"]
rows = [b for b in reg if b["category"] == "case"]
rows.sort(key=lambda x: -x["metrics"].get("cjk", 0))
print("case", len(rows))
for b in rows:
    print(f"  {b['metrics'].get('cjk', 0):>7} {b['toc_count']:>4} {b['status'][:9]:<10} {b['title'][:46]}")
