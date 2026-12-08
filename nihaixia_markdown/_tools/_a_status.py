# -*- coding: utf-8 -*-
import json, os
BASE = r"D:\Book\nihaixia"
st = json.load(open(os.path.join(BASE,"nihaixia_markdown","_state.json"),encoding="utf-8"))
WL = ["医案第一册B5","医案第二册B5","医案第三册B5","医案第四册B5","扶阳讲义","汉唐中医方剂讲解.pdf","汉唐处方临床案例","汉唐中医倪海厦合集"]
for i in st:
    b=os.path.basename(i["rel"])
    if any(w in b for w in WL):
        print(f"{str(i.get('status')):14} | cjk={str(i.get('cjk','?')):6} | {i.get('pages')}p | {b}")
