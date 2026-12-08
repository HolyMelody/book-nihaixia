# -*- coding: utf-8 -*-
"""对照磁盘 PDF 与注册表：孤儿 PDF、注册表缺失、同名聚类、可疑非医。"""
import json, re, os, collections, glob

ROOT = r"D:\Book\nihaixia"
SRC = os.path.join(ROOT, "【14】倪海厦电子文档-2.74G")
SRC_PARENT = os.path.dirname(SRC)
REG = os.path.join(ROOT, "文库", "_registry.json")

reg = json.load(open(REG, encoding="utf-8"))
books = reg["books"]
reg_rel = {b["rel_pdf"].replace("/", "\\") for b in books}

# 磁盘 PDF（相对【14】上一级，与注册表前缀对齐）
disk = []
for dp, _, fns in os.walk(SRC):
    for fn in fns:
        if fn.lower().endswith(".pdf"):
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, SRC_PARENT)
            disk.append(rel)
disk_set = set(disk)

orphan = sorted(disk_set - reg_rel)
missing = sorted(reg_rel - disk_set)
print(f"磁盘 PDF {len(disk)} · 注册表 {len(books)}")
print(f"\n===== 磁盘有、注册表无（孤儿 PDF，{len(orphan)}）=====")
for r in orphan:
    print("  " + r)
print(f"\n===== 注册表有、磁盘无（{len(missing)}）=====")
for r in missing:
    print("  " + r)

# 归一标题
def norm(t):
    s = t.replace("倪海夏", "倪海厦").replace("针炙", "针灸")
    s = re.sub(r"[\[\]（）()【】《》〈〉「」『』·.,，。:：;；!！?？\-—_～~\"'“”‘’*+ ]", "", s)
    for w in ["人纪", "天纪", "地纪", "系列", "教程", "简体", "横版", "打印版",
              "清晰版", "校正版", "整理稿", "电子书", "扫描版", "完整版", "合集", "笔记"]:
        s = s.replace(w, "")
    return s

by = collections.defaultdict(list)
for b in books:
    by[norm(b["title"])].append(b)

print("\n===== 归一标题相同的重复组 =====")
for k, items in sorted(by.items(), key=lambda kv: -len(kv[1])):
    if len(items) < 2:
        continue
    print(f"\n### {k}")
    for x in items:
        m = x["metrics"]
        print(f"  [{x['category']:10}] {x['status']:11} {m['verdict']:5} cjk={m['cjk']:6} p={x['pages']:4} | {x['title']}")
        print(f"      {x['rel_pdf']}")

# 可疑非医关键词
suspect = ["成功", "人脉", "博弈", "励志", "致富", "营销", "股票", "投资", "佛", "禅",
           "解脱", "灵性", "星座", "塔罗", "风水", "八字", "咒语", "道教", "圣经", "基督"]
print("\n===== 标题命中非医可疑词 =====")
for b in books:
    if any(w in b["title"] for w in suspect):
        print(f"  [{b['category']}] {b['title']}")
