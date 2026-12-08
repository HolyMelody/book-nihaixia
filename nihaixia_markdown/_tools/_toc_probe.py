# -*- coding: utf-8 -*-
import os, re, fitz
BASE = r"D:\Book\nihaixia"
checks = [
    "【14】倪海厦电子文档-2.74G\\【04】倪海厦医案及推荐文档（179本）\\【07】其他中医书籍\\桂林孤本伤寒杂病论.pdf",
]
# 从 state 取确切 rel
import json
st = json.load(open(os.path.join(BASE,"nihaixia_markdown","_state.json"),encoding="utf-8"))
for i in st:
    rel=i.get("rel","")
    if any(k in rel for k in ["孤本","内经完整版","方剂讲解.pdf","临床案例","合集.pdf"]):
        src=os.path.join(BASE,rel)
        if not os.path.exists(src): print("缺",rel); continue
        doc=fitz.open(src)
        toc=doc.get_toc()
        print("\n=== ",os.path.basename(rel),f" {doc.page_count}p 书签 {len(toc)}")
        for t in toc[:12]: print("   ",t[1][:38])
        doc.close()
