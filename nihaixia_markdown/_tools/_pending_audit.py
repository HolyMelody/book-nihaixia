# -*- coding: utf-8 -*-
import json, re, os
BASE = r"D:\Book\nihaixia"
ST = os.path.join(BASE, "nihaixia_markdown", "_state.json")
st = json.load(open(ST, encoding="utf-8"))
pend = [i for i in st if "pending" in str(i.get("status", ""))]
print(f"pending 总数: {len(pend)}\n")
# 已有文字/已识别册名（用于重复比对）
done = [i for i in st if str(i.get("status","")).startswith("done")]
def key(s):
    return re.sub(r"[\s\(\)（）【】\[\]．.·《》\-_=+：:，,。、]", "", str(s))
done_keys = {key(i.get("rel","")): i for i in done}
for i in sorted(pend, key=lambda x: (str(x.get("category","")), x.get("pages") or 0)):
    rel = i.get("rel","")
    pages = i.get("pages")
    cat = i.get("category","?")
    # 粗匹配近名
    k = key(os.path.basename(rel))
    near = [d.get("rel","") for d in done if k[:6] and k[:6] in key(os.path.basename(d.get("rel","")))]
    dup = "  ~ 近名: " + " || ".join(os.path.basename(n) for n in near[:2]) if near else ""
    print(f"[{cat}] {pages}p  {os.path.basename(rel)}{dup}")
