# -*- coding: utf-8 -*-
"""排版残留抽检：重复书名前缀、口号串、版本号/敬校、连续重复短行。"""
import re
import pathlib
from collections import Counter

SITE = pathlib.Path(r"D:\Book\nihaixia\文库\books")
CHECKS = {
    "重复书名拖尾": re.compile(r"(金匮要略?|伤寒论|神农本草经|黄帝内经)[^\n<]{0,4}\1{2,}"),
    "口号/页脚串": re.compile(r"勤求古訓|博采眾方|群龙无首|小桂枝"),
    "版本敬校": re.compile(r"V\d+\s*[-—]\s*\d{6,}|敬校|校排|民间中医爱好者"),
    "页码脚注": re.compile(r"第\s*\d{1,4}\s*页\s*共\s*\d{1,4}\s*页"),
    "表格竖线残留": re.compile(r"^<p>\s*\|"),
}
hits = {k: [] for k in CHECKS}
for p in SITE.rglob("*.html"):
    t = p.read_text(encoding="utf-8", errors="ignore")
    for name, rx in CHECKS.items():
        n = len(rx.findall(t))
        if n:
            hits[name].append((n, p.name))
for name, rows in hits.items():
    rows.sort(reverse=True)
    print(f"\n## {name}: {len(rows)} 册")
    for n, f in rows[:6]:
        print(f"   {n:>4}  {f[:52]}")
