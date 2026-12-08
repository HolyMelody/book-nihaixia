# -*- coding: utf-8 -*-
"""医案类 32 册段落级重叠审计：谁和谁重复、重复多少，为合册定合并顺序与取舍。"""
import hashlib
import json
import pathlib
import re
import sys

sys.path.insert(0, r"D:\Book\nihaixia\nihaixia_markdown\_tools")
from site_lib import MD_ROOT, parse_front_matter  # noqa

SITE = pathlib.Path(r"D:\Book\nihaixia\文库")
reg = json.loads((SITE / "_registry.json").read_text(encoding="utf-8"))["books"]
rows = [b for b in reg if b["category"] == "case" and b["has_md"]]

CJK = re.compile(r"[一-鿿㐀-䶿]")


def paras(text: str) -> set[str]:
    out = set()
    for raw in text.splitlines():
        s = re.sub(r"[\s　]+", "", raw)
        s = re.sub(r"^[#>\-\*\d\.、（）()]+", "", s)
        if len(CJK.findall(s)) < 30:
            continue
        out.add(hashlib.md5(s.encode("utf-8")).hexdigest()[:16])
    return out


P = {}
S = {}
for b in rows:
    p = MD_ROOT / b["rel_md"]
    if not p.exists():
        continue
    body = parse_front_matter(p.read_text(encoding="utf-8", errors="ignore"))[1]
    P[b["id"]] = paras(body)
    S[b["id"]] = b["title"]

ids = sorted(P, key=lambda k: -len(P[k]))
print(f"参与审计 {len(ids)} 册\n")

# 两两重叠：重叠段 / 较小册段数
pairs = []
for i, a in enumerate(ids):
    for b2 in ids[i + 1:]:
        n = len(P[a] & P[b2])
        if n < 20:
            continue
        small = min(len(P[a]), len(P[b2]))
        pairs.append((n / small, n, small, a, b2))
pairs.sort(reverse=True)
print("重叠率  共享段  较小册段  甲 ←→ 乙")
for r, n, small, a, b2 in pairs[:24]:
    print(f"  {r:5.2f}  {n:6d}  {small:7d}  {S[a][:28]} ←→ {S[b2][:28]}")

# 每册独有段数（相对全体其他册）
print("\n册名 | 段数 | 独有段 | 独有占比")
for k in ids:
    others = set().union(*[P[o] for o in ids if o != k]) if len(ids) > 1 else set()
    uniq = P[k] - others
    print(f"  {S[k][:40]:<42} {len(P[k]):>6} {len(uniq):>6} {len(uniq)/max(1,len(P[k])):5.0%}")
