# -*- coding: utf-8 -*-
"""本草/金匮/天纪 正文形态侦察：确认能否按药名、篇名建骨架目录。"""
import sys
import re

sys.path.insert(0, r"D:\Book\nihaixia\nihaixia_markdown\_tools")
from site_lib import MD_ROOT, parse_front_matter  # noqa

NAME_RE = re.compile(r"^[\u4e00-\u9fa5]{2,6}$")
FLAVOR_RE = re.compile(r"味[甘苦辛酸咸淡涩平]|主[治]?|一名|生山谷|久服")

for key in ["神农本草.md", "神农本草经.md", "倪海厦注金匮要略", "天纪 地脉道", "倪海厦人纪系列之针灸教程"]:
    hits = [p for p in MD_ROOT.rglob("*.md") if key.rstrip(".md") in p.name]
    for p in hits[:1]:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        body = parse_front_matter(txt)[1]
        lines = [l.strip() for l in body.splitlines() if l.strip() and not l.startswith("<!--")]
        cand = 0
        for i, l in enumerate(lines[:-1]):
            if NAME_RE.match(l) and FLAVOR_RE.search(lines[i + 1]):
                cand += 1
        print(f"\n=== {p.name[:44]} 行{len(lines)} 药名候选{cand}")
        for l in lines[:12]:
            print("   ·", l[:70])
