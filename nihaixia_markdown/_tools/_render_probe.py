# -*- coding: utf-8 -*-
"""抽一册正文渲染结果，肉眼核对分节与段落是否成句。"""
import pathlib
import re

SITE = pathlib.Path(r"D:\Book\nihaixia\文库\books")

def show(key, n=26):
    for p in SITE.rglob("*.html"):
        if key not in p.name:
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        body = t.split('<div class="prose">', 1)[-1]
        parts = re.findall(r"<h2[^>]*>(.*?)</h2>|<h3[^>]*>(.*?)</h3>|<p[^>]*>(.*?)</p>", body)
        print(f"\n===== {p.name[:46]}")
        print("  段落长度分布：", end="")
        lens = [len(re.sub(r"<[^>]+>", "", x[2])) for x in parts if x[2]]
        if lens:
            lens.sort()
            print(f"中位 {lens[len(lens)//2]} / 最长 {lens[-1]} / 段数 {len(lens)}")
        for tag in parts[:n]:
            if tag[0]:
                print("  H2", re.sub(r"<[^>]+>", "", tag[0])[:40])
            elif tag[1]:
                print("   h3", re.sub(r"<[^>]+>", "", tag[1])[:40])
            else:
                s = re.sub(r"<[^>]+>", "", tag[2])
                print("     ", s[:56])
        break

show("人纪系列之神农本草经")
show("注金匮要略")
show("人纪系列之针灸教程")
