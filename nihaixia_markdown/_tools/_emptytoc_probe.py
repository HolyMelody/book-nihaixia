# -*- coding: utf-8 -*-
"""空目录册侦察：分类分布 + 正文前几行 + 可抽取的结构线索（日期/方名/章节）。"""
import json
import re
import pathlib
import sys

sys.path.insert(0, r"D:\Book\nihaixia\nihaixia_markdown\_tools")
from site_lib import MD_ROOT, parse_front_matter  # noqa: E402

SITE = pathlib.Path(r"D:\Book\nihaixia\文库")
reg = json.loads((SITE / "_registry.json").read_text(encoding="utf-8"))["books"]
empty = [b for b in reg if not b.get("toc_count")]
print("空目录册数", len(empty))
from collections import Counter
print(Counter(b["category"] for b in empty))

DATE_RE = re.compile(r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日")
SEC_RE = re.compile(r"^第[一二三四五六七八九十百]+[章节篇]")

for b in empty:
    if not b.get("has_md"):
        print(f"\n[待OCR] {b['title'][:26]} | {b['category']}")
        continue
    p = MD_ROOT / b["rel_md"]
    if not p.exists():
        print(f"\n[缺MD] {b['title'][:26]}")
        continue
    txt = parse_front_matter(p.read_text(encoding="utf-8", errors="ignore"))[1]
    lines = [l.strip() for l in txt.splitlines() if l.strip() and not l.startswith("<!--")]
    body = [l for l in lines if len(l) > 4][:6]
    nd = len(DATE_RE.findall(txt))
    ns = sum(1 for l in lines if SEC_RE.match(l))
    print(f"\n=== {b['title'][:30]} | {b['category']} | 行{len(lines)} 日期{nd} 章节{ns} | cjk{b['metrics'].get('cjk',0)}")
    for l in body[:3]:
        print("    ·", l[:60])
