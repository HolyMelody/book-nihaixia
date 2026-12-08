# -*- coding: utf-8 -*-
import json, os
BASE = r"D:\Book\nihaixia"
st = json.load(open(os.path.join(BASE, "nihaixia_markdown", "_state.json"), encoding="utf-8"))
keys = ["B5", "桂林", "脏腑图", "孤本"]
for i in st:
    rel = i.get("rel","")
    if any(k in rel for k in keys):
        print(f"{str(i.get('status','?')):12} | {str(i.get('pages')):5}p | {os.path.basename(rel)}")
print("---- 全状态计数 ----")
from collections import Counter
c = Counter(str(i.get("status","?")) for i in st)
for k,v in c.items(): print(f"{k}: {v}")
