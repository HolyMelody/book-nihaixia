# -*- coding: utf-8 -*-
"""盘点重复版本与候选无关书：输出聚类表，供人工复核后再删除。"""
import json, re, sys, collections, os

REG = r"D:\Book\nihaixia\文库\_registry.json"

with open(REG, encoding="utf-8") as f:
    reg = json.load(f)
books = reg["books"]

# 主题归一关键词（按优先级）
SUBJECT = [
    ("shanghan", ["伤寒论", "伤寒杂病论", "伤寒"]),
    ("jinkui", ["金匮"]),
    ("zhenjiu", ["针灸", "针炙", "奇穴"]),
    ("bencao", ["神农本草", "本草经", "本草"]),
    ("neijing", ["黄帝内经", "内经"]),
    ("nanjing", ["八十一难经", "难经"]),
    ("renji_anli", ["24本人纪系列医案", "人纪班学生", "人纪系列医案"]),
    ("renji_rizhi", ["诊疗日志", "诊疗日誌"]),
    ("renji_fangji", ["汉唐处方", "汉唐药方", "方剂讲解", "经方", "药方全集"]),
    ("renji_wenji", ["文章全集", "文集", "文章集锦", "真言", "病机十九条", "事实评论"]),
    ("tianji_rj", ["人间道"]),
    ("tianji_td", ["天机道"]),
    ("tianji_dmd", ["地脉道"]),
    ("diji", ["地纪", "地紀"]),
    ("yian", ["医案", "医桉", "医案全集"]),
]

def norm(t: str) -> str:
    s = t
    s = s.replace("倪海夏", "倪海厦").replace("针炙", "针灸")
    s = re.sub(r"[\[\]（）()【】《》〈〉「」『』·.,，。:：;；!！?？\-—_～~\"'“”‘’*+ ]", "", s)
    for w in ["人纪", "天纪", "地纪", "系列", "教程", "简体", "横版", "打印版",
              "清晰版", "校正版", "整理稿", "电子书", "扫描版", "完整版", "合集",
              "笔记", "录", "讲稿", "简体横版"]:
        s = s.replace(w, "")
    return s

def subject(title: str, rel: str) -> str:
    for key, kws in SUBJECT:
        if any(k in title or k in rel for k in kws):
            return key
    return "other:" + norm(title)

clusters = collections.defaultdict(list)
for b in books:
    clusters[subject(b["title"], b["rel_pdf"])].append(b)

print(f"总册 {len(books)}\n")
print("===== 同主题多版本聚类（≥2） =====")
for key, items in sorted(clusters.items(), key=lambda kv: -len(kv[1])):
    if len(items) < 2:
        continue
    print(f"\n### {key}  ({len(items)})")
    for x in sorted(items, key=lambda z: z["title"]):
        m = x["metrics"]
        print(f"  [{x['category']:10}] {x['status']:11} {m['verdict']:5} cjk={m['cjk']:6} p={x['pages']:4} | {x['title']}")
        print(f"      rel: {x['rel_pdf']}")

print("\n\n===== 单册（other，待判无关/医学） =====")
for key, items in sorted(clusters.items()):
    if len(items) == 1 and key.startswith("other:"):
        x = items[0]
        m = x["metrics"]
        print(f"  [{x['category']:10}] {x['status']:11} {m['verdict']:5} cjk={m['cjk']:6} p={x['pages']:4} | {x['title']}")
