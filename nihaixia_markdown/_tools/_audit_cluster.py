# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import REGISTRY, categorize
reg = json.loads(REGISTRY.read_text(encoding="utf-8"))["books"]
rows=[]
for b in reg:
    m=b["metrics"]
    rows.append((categorize(b['rel_pdf'],b['title']), m['verdict'], b['pages'], m['cjk'], b['title'], b['rel_pdf']))
for cat in ["renji","tianji","diji","transcript","case","essay","formula","classic","reference"]:
    bs=[r for r in rows if r[0]==cat]
    if not bs: continue
    print(f"\n===== {cat} ({len(bs)}) =====")
    for v,p,cjk,t,rel in sorted([(r[1],r[2],r[3],r[4],r[5]) for r in bs],key=lambda x:x[3]):
        print(f"  {v:4} p={p:3} cjk={cjk:6} | {t}")
