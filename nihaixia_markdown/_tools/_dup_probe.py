# -*- coding: utf-8 -*-
import json, os, re
BASE = r"D:\Book\nihaixia"
MD = os.path.join(BASE, "nihaixia_markdown")
st = json.load(open(os.path.join(MD, "_state.json"), encoding="utf-8"))
watch = ["桂林", "内经", "方剂讲解", "合集", "临床案例", "孤本"]
for i in st:
    rel = i.get("rel","")
    if any(w in rel for w in watch):
        # 找对应 md
        cands = []
        for root,_,files in os.walk(MD):
            for f in files:
                if f.lower().endswith(".md") and "pages" not in f:
                    cands.append(os.path.join(root,f))
        # 简单：按 state 记录的 md 名
        cjk = i.get("cjk", "?")
        print(f"{str(i.get('status')):12} | {str(cjk):7} 字 | {os.path.basename(rel)}")
