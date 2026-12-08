# -*- coding: utf-8 -*-
"""看这些册子里原始的「目录引线 dump」长什么样，评估能否反解成目录骨架。"""
import sys
import re

sys.path.insert(0, r"D:\Book\nihaixia\nihaixia_markdown\_tools")
from site_lib import MD_ROOT, parse_front_matter, LEADER_RE  # noqa

for key in ["倪海厦人纪系列之针灸教程", "倪海厦人纪系列之神农本草经", "倪海厦注金匮要略", "倪海厦天纪系列之地脉道", "倪海厦天纪系列之人间道"]:
    for p in MD_ROOT.rglob("*.md"):
        if key not in p.name:
            continue
        body = parse_front_matter(p.read_text(encoding="utf-8", errors="ignore"))[1]
        lines = [l.strip() for l in body.splitlines() if l.strip()]
        dumps = [l for l in lines if LEADER_RE.search(l)]
        print(f"\n=== {p.name[:40]} 引线行 {len(dumps)}")
        for l in dumps[:14]:
            print("   ·", l[:88])
        break
