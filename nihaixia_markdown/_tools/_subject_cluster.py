# -*- coding: utf-8 -*-
"""按主题聚类，输出候选重复版本与质量评分，供去重决策。"""
import json, re, os, difflib, collections

ROOT = r"D:\Book\nihaixia"
REG = os.path.join(ROOT, "文库", "_registry.json")
MD_ROOT = os.path.join(ROOT, "nihaixia_markdown")

reg = json.load(open(REG, encoding="utf-8"))
books = reg["books"]

SUBJ = [
    ("人纪-伤寒论", ["伤寒论"]),
    ("人纪-金匮", ["金匮"]),
    ("人纪-针灸", ["针灸", "针炙", "奇穴"]),
    ("人纪-神农本草", ["神农本草", "本草经"]),
    ("人纪-黄帝内经", ["黄帝内经", "内经"]),
    ("天纪-人间道", ["人间道"]),
    ("天纪-天机道", ["天机道"]),
    ("天纪-地脉道", ["地脉道"]),
    ("医案/文集/日志", ["医案", "医桉", "日志", "案例", "学员"]),
]

def subj(t, rel):
    for key, kws in SUBJ:
        if any(k in t or k in rel for k in kws):
            return key
    return None

def md_path(b):
    return os.path.join(MD_ROOT, b["rel_md"].replace("/", os.sep))

def read_md(b):
    p = md_path(b)
    if os.path.exists(p):
        return open(p, encoding="utf-8").read()
    return ""

def score(b):
    v = b["metrics"]["verdict"]; s = b["status"]
    vr = {"ok": 3, "warn": 2, "bad": 0, "pending": -1}.get(v, 1)
    sr = {"done_text": 3, "done_ocr": 3, "incomplete": 1, "pending": -1}.get(s, 1)
    return (sr, vr, b["metrics"]["cjk"], b["pages"])

groups = collections.defaultdict(list)
for b in books:
    k = subj(b["title"], b["rel_pdf"])
    if k:
        groups[k].append(b)

for key, items in groups.items():
    if len(items) < 2:
        continue
    print(f"\n===== {key}  ({len(items)}) =====")
    items.sort(key=lambda z: score(z), reverse=True)
    for x in items:
        m = x["metrics"]
        print(f"  [{x['category']:10}] {x['status']:11} {m['verdict']:5} cjk={m['cjk']:6} p={x['pages']:4} | {x['title']}")
        print(f"      {x['rel_pdf']}")
    # 两两相似度（仅已识别；医案/日志组多为不同病例集，不比相似度）
    if key != "医案/文集/日志":
        done = [x for x in items if x["metrics"]["cjk"] > 0]
        for i in range(len(done)):
            for j in range(i+1, len(done)):
                a, c = done[i], done[j]
                ta, tc = read_md(a), read_md(c)
                if ta and tc:
                    r = difflib.SequenceMatcher(None, ta[:1200], tc[:1200]).ratio()
                    print(f"      相似度 {a['title'][:18]} ↔ {c['title'][:18]} = {r:.2f}")
