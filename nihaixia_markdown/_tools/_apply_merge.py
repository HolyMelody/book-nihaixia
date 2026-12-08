# -*- coding: utf-8 -*-
"""把近重复版本中定本缺失的零散段落，以「补遗」附到最佳定本 MD 末尾。
仅追加，不改正文；不删除任何文件。"""
import json, sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import REGISTRY, MD_ROOT, parse_front_matter, CJK_RE

reg = json.loads(REGISTRY.read_text(encoding="utf-8"))["books"]
by = {b["title"]: b for b in reg}

def paras(rel_md):
    md = MD_ROOT / rel_md
    if not md.exists(): return []
    txt = md.read_text(encoding="utf-8", errors="ignore")
    _, body = parse_front_matter(txt)
    out = []
    for ln in body.splitlines():
        s = ln.strip()
        if not s or s.startswith("<!--") or s.startswith("#"): continue
        if re.match(r"^[-*_]{3,}$", s): continue
        out.append(s)
    return out

def norm(s): return "".join(CJK_RE.findall(s))
def grams(t, n=5): return {t[i:i+n] for i in range(len(t)-n+1)}

def unique(keeper_rel, cand_rel):
    kp = [norm(p) for p in paras(keeper_rel) if len(norm(p)) >= 6]
    cp = [(p, norm(p)) for p in paras(cand_rel) if len(norm(p)) >= 6]
    kg = [grams(x) for x in kp]
    out = []
    for raw, c in cp:
        g = grams(c); hit = False
        for k in kg:
            if k and g and len(g & k) / min(len(g), len(k)) >= 0.8:
                hit = True; break
        if not hit: out.append(raw)
    return out

# 伤寒：实录(上) → 人纪定本
K = "倪海厦人纪系列之伤寒论"
C = "伤寒论(上)"
uniq = unique(by[K]["rel_md"], by[C]["rel_md"])
# 去掉纯标题/页眉行
uniq = [p for p in uniq if len(norm(p)) >= 8]
print(f"补遗段落 {len(uniq)} 段")

keeper_md = MD_ROOT / by[K]["rel_md"]
with open(keeper_md, "a", encoding="utf-8") as f:
    f.write("\n\n## 补遗（辑自视频文字实录《伤寒论(上)》）\n\n")
    f.write("> 以下为该版本中未见于人纪定本的零散按语、条文与剂量换算，留存备查。\n\n")
    for p in uniq:
        f.write(p + "\n\n")
print("已追加到:", keeper_md.relative_to(MD_ROOT).as_posix())
