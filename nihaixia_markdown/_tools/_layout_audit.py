# -*- coding: utf-8 -*-
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import REGISTRY, MD_ROOT, parse_front_matter
reg = json.loads(REGISTRY.read_text(encoding="utf-8"))["books"]

# 1) 目录空册占比
empty=[]; small=[]; ok=[]
for b in reg:
    tc=b.get("toc_count",0)
    if tc==0: empty.append(b["title"])
    elif tc<=3: small.append(b["title"])
    else: ok.append(b["title"])
print(f"目录: 空 {len(empty)} / 仅≤3节 {len(small)} / ≥4节 {len(ok)} / 共 {len(reg)}")

# 2) 页码标记在 HTML 中的残留量
import glob
books_html=list((Path(r"D:\Book\nihaixia\文库\books")).rglob("*.html"))
marker_total=0
for h in books_html:
    t=h.read_text(encoding="utf-8",errors="ignore")
    marker_total+=len(re.findall(r'class="page-marker"',t))
print(f"HTML 中页码标记 div 总数: {marker_total}")

# 3) 抽样：找一册文字层长书，看正文里是否混有页眉/页脚/目录引线
sample=[b for b in reg if b["metrics"]["cjk"]>100000][:3]
for b in sample:
    md=MD_ROOT/b["rel_md"]
    if not md.exists(): continue
    txt=md.read_text(encoding="utf-8",errors="ignore")
    lines=[l.strip() for l in txt.splitlines() if l.strip()]
    print(f"\n--- 样例 {b['title']}（{len(lines)} 行）前 25 行 ---")
    for l in lines[:25]: print("  |", l[:70])
