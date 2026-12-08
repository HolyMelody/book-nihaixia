# -*- coding: utf-8 -*-
"""抽查页码残留上下文，判断是 marker 未跳过还是正文粘连文本。"""
import re
import pathlib

SITE = pathlib.Path(r"D:\Book\nihaixia\文库")
PAGE_RE = re.compile(r"第\s*\d{1,4}\s*页")
names = ["金匮要略(清晰版)", "神农本草", "黄帝内经PDF(上)", "思考中医"]

for p in SITE.rglob("*.html"):
    if not any(n in p.name for n in names):
        continue
    t = p.read_text(encoding="utf-8", errors="ignore")
    hits = list(PAGE_RE.finditer(t))
    print(f"\n=== {p.relative_to(SITE)}  x{len(hits)}")
    for m in hits[:4]:
        a = max(0, m.start() - 90)
        b = min(len(t), m.end() + 90)
        print("   ...", t[a:b].replace("\n", "⏎"))
