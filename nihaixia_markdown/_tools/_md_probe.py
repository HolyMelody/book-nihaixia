# -*- coding: utf-8 -*-
import os, re, glob
MD = r"D:\Book\nihaixia\nihaixia_markdown"
targets = ["桂林", "内经PDF", "方剂讲解", "古本"]
for md in glob.glob(os.path.join(MD, "**", "*.md"), recursive=True):
    if "pages" in md or os.path.basename(md).startswith("_"): continue
    base = os.path.basename(md)
    if any(t in base for t in targets):
        txt = open(md, encoding="utf-8", errors="ignore").read()
        cjk = len(re.findall(r"[一-鿿]", txt))
        heads = [l.strip("# ").strip() for l in txt.splitlines() if l.startswith("#")][:6]
        print(f"\n=== {base} | {cjk} 字 | {len(txt.splitlines())} 行")
        for h in heads: print("   ", h[:40])
