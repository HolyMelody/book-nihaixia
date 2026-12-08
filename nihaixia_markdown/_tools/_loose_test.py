# -*- coding: utf-8 -*-
"""单册 loose 解析试验：看日期/方号行是否被识别为标题。"""
import sys
import pathlib

sys.path.insert(0, r"D:\Book\nihaixia\nihaixia_markdown\_tools")
from site_lib import MD_ROOT, parse_front_matter, body_blocks, DATE_LINE_RE, HT_NO_RE, ORD_RE  # noqa

targets = ["倪海厦医案２（诊疗日志）", "倪海厦汉唐药方全集", "02事实评论二"]

for p in MD_ROOT.rglob("*.md"):
    if not any(t in p.name for t in targets):
        continue
    body = parse_front_matter(p.read_text(encoding="utf-8", errors="ignore"))[1]
    b0, t0 = body_blocks(body)
    b1, t1 = body_blocks(body, loose=1)
    print(f"\n=== {p.name[:40]} | 强判定标题 {len(t0)} | 宽松 {len(t1)}")
    # 找候选行样本
    import re
    cand = [l.strip() for l in body.splitlines() if l.strip()
            and (DATE_LINE_RE.match(l.strip()) or HT_NO_RE.match(l.strip()) or ORD_RE.match(l.strip()))]
    print("   候选行", len(cand), cand[:6])
    for t in t1[:6]:
        print("   toc>", t["level"], t["text"][:30])
