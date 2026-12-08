# -*- coding: utf-8 -*-
import os, json, fitz
BASE = r"D:\Book\nihaixia"
OUT = os.path.join(BASE, "nihaixia_markdown", "_tools", "_probe_img")
os.makedirs(OUT, exist_ok=True)
st = json.load(open(os.path.join(BASE,"nihaixia_markdown","_state.json"),encoding="utf-8"))
want = ["孤本","内经完整版"]
for i in st:
    rel=i.get("rel","")
    if any(k in rel for k in want):
        src=os.path.join(BASE,rel)
        doc=fitz.open(src)
        tag="guiben" if "孤本" in rel else "neijing"
        for pno in [0,1,2]:
            if pno>=doc.page_count: continue
            pix=doc[pno].get_pixmap(dpi=110)
            fp=os.path.join(OUT,f"{tag}_{pno+1}.png")
            pix.save(fp)
            print(fp)
        doc.close()
