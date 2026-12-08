# -*- coding: utf-8 -*-
"""验证引线目录反解效果。"""
import sys

sys.path.insert(0, r"D:\Book\nihaixia\nihaixia_markdown\_tools")
from site_lib import MD_ROOT, parse_front_matter, body_blocks_auto  # noqa

targets = ["倪海厦人纪系列之针灸教程", "倪海厦人纪系列之神农本草经", "倪海厦天纪系列之地脉道",
           "倪海厦天纪系列之人间道", "倪海厦注金匮要略", "倪海厦天纪系列之天机道"]
for key in targets:
    for p in MD_ROOT.rglob("*.md"):
        if key not in p.name:
            continue
        body = parse_front_matter(p.read_text(encoding="utf-8", errors="ignore"))[1]
        blocks, toc = body_blocks_auto(body)
        anchored = sum(1 for t in toc if t.get("anchor"))
        print(f"\n=== {p.name[:40]} | 目录 {len(toc)} 节，可跳 {anchored}")
        for t in toc[:8]:
            print("   ", t["level"], "√" if t.get("anchor") else "×", t["text"][:34])
        break
