# -*- coding: utf-8 -*-
"""跨册联动对照页：按经方 / 病症 / 药物 / 穴位 / 主题扫描各册 Markdown，

产出：
- 五维词条命中次数、分库分布、首处上下文摘录；
- 病症 → 同册共现的药物 / 经方交叉；
- 讲稿 ↔ 原典 对读链；
- 同一主题下「讲稿定本 / 实录 / 原典 / 医案 / 参考」多文本对照簇；
- 课程骨架阅读路径。

生成 联动对照.html 与 _linkage.json。用法：python build_linkage.py
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import (MD_ROOT, SITE, REGISTRY, CATEGORIES, CAT_BY_ID,
                      CORE_RULES, esc, trad_to_simp)

DIMENSIONS = [
    ("formula", "经方", "汤方与丸散：讲稿、医案、方药方集里反复出现的固定处方。"),
    ("disease", "病症", "病证与主诉：按病症串起专题文章、临床日志与医案。"),
    ("herb", "药物", "单味药与配伍：附子、桂枝、麻黄等在不同册中的用法与议论。"),
    ("point", "穴位", "常用穴道：针灸讲稿、奇穴书与医案中出现的定位与主治。"),
    ("theme", "主题", "理论纲骨：阴阳、六经、辨证、脉诊等贯穿全库的概念。"),
]

TERMS: dict[str, list[str]] = {
    "formula": [
        "桂枝汤", "麻黄汤", "葛根汤", "小柴胡汤", "大柴胡汤", "白虎汤", "承气汤",
        "大承气汤", "小承气汤", "真武汤", "四逆汤", "附子汤", "乌梅丸", "半夏泻心汤",
        "生姜泻心汤", "甘草泻心汤", "当归四逆汤", "麻黄细辛附子汤", "射干麻黄汤",
        "厚朴三物汤", "大黄附子细辛汤", "芍药甘草附子汤", "乌头桂枝汤", "吴茱萸汤",
        "黄连汤", "炙甘草汤", "酸枣仁汤", "肾气丸", "栀子豉汤", "葛根芩连汤",
        "桃核承气汤", "五苓散", "苓桂术甘汤", "十枣汤",
    ],
    "disease": [
        "肝癌", "乳癌", "乳腺癌", "糖尿病", "高血压", "肝硬化", "失眠", "咳嗽", "感冒",
        "过敏", "鼻炎", "湿疹", "红斑狼疮", "类风湿", "胃痛", "便秘", "腹泻", "月经",
        "不孕", "心脏病", "中风", "头痛", "眩晕", "肾病", "尿毒症", "甲状腺", "皮肤病",
        "气喘", "痛风", "抑郁",
    ],
    "herb": [
        "附子", "桂枝", "麻黄", "石膏", "大黄", "柴胡", "黄芩", "半夏", "干姜", "细辛",
        "乌梅", "黄连", "人参", "当归", "芍药", "黄芪", "栀子", "葛根", "生姜", "白术", "茯苓",
    ],
    "point": [
        "足三里", "合谷", "曲池", "内关", "三阴交", "太冲", "百会", "人中", "涌泉",
        "关元", "气海", "风池", "列缺", "后溪", "神门",
    ],
    "theme": [
        "阴阳", "五行", "六经", "辨证", "望诊", "脉诊", "气血", "阳气", "扶阳", "风寒湿",
        "经络", "脏腑", "八纲", "寒热虚实", "情志",
    ],
}

# 讲稿 ↔ 原典 对读链（按书名关键词匹配注册表）
READING_PAIRS = [
    ("人纪 · 伤寒论讲稿", ["伤寒论"], ["伤寒杂病论", "桂林古本伤寒杂病论"]),
    ("人纪 · 金匮要略讲稿", ["金匮"], ["金匮要略吴迁本", "金匮要略PDF", "金匮要略"]),
    ("人纪 · 神农本草经讲稿", ["神农本草经", "本草经"], ["神农本草经", "神农本草"]),
    ("人纪 · 黄帝内经讲稿", ["黄帝内经"], ["黄帝内经完整版", "黄帝内经白话文", "黄帝内经素问", "黄帝内经PDF"]),
    ("人纪 · 针灸教程", ["针灸"], ["针灸大成", "董氏奇穴"]),
]

ROLE_BY_CAT = {
    "renji": "讲稿定本", "tianji": "天纪讲稿", "transcript": "视频实录",
    "classic": "原著经典", "case": "临床医案", "formula": "方药方集",
    "reference": "参考医家", "essay": "文集随笔", "diji": "地纪记录",
}
ROLE_ORDER = ["讲稿定本", "天纪讲稿", "视频实录", "原著经典", "临床医案",
               "方药方集", "参考医家", "文集随笔", "地纪记录"]

ALT_ONLY_KW = ("目录", "JT", "师承", "秦伯未", "杨继洲", "针灸大成", "白话文",
               "素问读本", "十二经脉", "学习记忆", "杂病浅说", "笔记", "记忆手册", "吴迁本")


def clean_text(t: str) -> str:
    t = re.sub(r"<!--.*?-->", " ", t)
    t = re.sub(r"^---.*?---", " ", t, flags=re.S)
    t = re.sub(r"[#>]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def _clean_ctx(text: str, i: int, term: str, width: int = 60) -> str:
    a = max(0, i - width // 2)
    b = min(len(text), i + len(term) + width // 2)
    s = text[a:b].strip()
    return ("…" if a > 0 else "") + s + ("…" if b < len(text) else "")


def snippet(text: str, term: str, width: int = 60) -> str:
    """取首个不含目录点引线的上下文。"""
    start = 0
    for _ in range(5):
        i = text.find(term, start)
        if i < 0:
            return ""
        ctx = text[max(0, i - 20): i + len(term) + 20]
        if not re.search(r"[.…·]{3,}", ctx):
            return _clean_ctx(text, i, term, width)
        start = i + 1
    return _clean_ctx(text, text.find(term), term, width)


def find_books(books: list[dict], kws: list[str], exclude: list[str] | None = None) -> list[dict]:
    exclude = exclude or []
    out = []
    for b in books:
        if not b["has_md"]:
            continue
        t = b["title"]
        if any(x in t for x in exclude):
            continue
        if any(k in t for k in kws):
            out.append(b)
    return out


def find_book(books: list[dict], kws: list[str], exclude: list[str] | None = None) -> dict | None:
    bs = find_books(books, kws, exclude)
    return bs[0] if bs else None


def _core_pref(b: dict) -> tuple[int, int, str]:
    t = b["title"]
    if any(k in t for k in ALT_ONLY_KW):
        rank = 3
    elif "人纪系列" in t or "倪海厦人纪" in t:
        rank = 0
    elif "人纪" in t:
        rank = 1
    else:
        rank = 2
    v = {"ok": 0, "warn": 1, "bad": 2}.get(b["metrics"]["verdict"], 3)
    return rank, v, t


def main() -> None:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    books = reg["books"]
    readable = [b for b in books if b["has_md"]]

    # 预读文本 + 每册词条向量
    texts: dict[str, str] = {}
    book_vec: dict[str, dict[str, dict[str, int]]] = {}
    for b in readable:
        p = MD_ROOT / b["rel_md"]
        try:
            texts[b["id"]] = clean_text(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            texts[b["id"]] = ""
        book_vec[b["id"]] = {dim: {} for dim in TERMS}

    linkage: dict[str, dict] = {}
    term_cat: dict[str, dict[str, dict[str, int]]] = {}
    term_books: dict[str, dict[str, set]] = {dim: {} for dim in TERMS}
    book_terms: dict[str, list[dict]] = {b["id"]: [] for b in readable}
    n_books = len(readable)

    for dim, terms in TERMS.items():
        linkage[dim] = {}
        term_cat[dim] = {}
        for term in terms:
            hits = []
            total = 0
            cat_count: dict[str, int] = {}
            for b in readable:
                t = texts[b["id"]]
                n = t.count(term)
                if n > 0:
                    hits.append({"id": b["id"], "title": b["title"], "html_rel": b["html_rel"],
                                 "category": b["category"], "count": n, "snippet": snippet(t, term)})
                    total += n
                    cat_count[b["category"]] = cat_count.get(b["category"], 0) + n
                    book_vec[b["id"]][dim][term] = n
                    term_books[dim].setdefault(term, set()).add(b["id"])
                    book_terms[b["id"]].append({"term": term, "dim": dim, "count": n})
            hits.sort(key=lambda x: -x["count"])
            linkage[dim][term] = {"total": total, "books": hits[:8], "all": len(hits)}
            term_cat[dim][term] = cat_count

    # 每册保留命中最高的 10 个主题词，供书页回链联动页
    for bid, arr in book_terms.items():
        arr.sort(key=lambda x: -x["count"])
        book_terms[bid] = arr[:10]

    # 病症 → 同册共现的药物 / 经方（按富集度排序：在该病证册中相对偏高发者优先）
    cooccur: dict[str, dict] = {}
    for disease in TERMS["disease"]:
        d_books = {b["id"] for b in readable
                   if book_vec[b["id"]]["disease"].get(disease, 0) > 0}
        if not d_books:
            continue
        agg: dict[str, dict] = {}
        for dim in ("herb", "formula"):
            for term, bset in term_books[dim].items():
                both = d_books & bset
                if not both:
                    continue
                enrich = (len(both) / len(d_books)) / (len(bset) / n_books) if bset else 0
                mentions = sum(min(book_vec[i]["disease"][disease],
                                   book_vec[i][dim][term]) for i in both)
                agg[term] = {"dim": dim, "books": len(both), "mentions": mentions,
                             "enrich": round(enrich, 2)}
        ranked = sorted(agg.items(), key=lambda kv: (-kv[1]["enrich"], -kv[1]["books"]))
        herbs = [{"term": k, "books": v["books"], "mentions": v["mentions"],
                  "enrich": v["enrich"]}
                 for k, v in ranked if v["dim"] == "herb"][:5]
        formulas = [{"term": k, "books": v["books"], "mentions": v["mentions"],
                     "enrich": v["enrich"]}
                    for k, v in ranked if v["dim"] == "formula"][:3]
        cooccur[disease] = {"herbs": herbs, "formulas": formulas}

    # 对读链
    pairs = []
    for label, main_kws, src_kws in READING_PAIRS:
        mains = find_books(books, main_kws, exclude=["目录", "JT", "师承", "笔记"])
        main = mains[0] if mains else None
        srcs = []
        for sk in src_kws:
            for s in find_books(books, [sk], exclude=["目录", "讲稿", "教程", "笔记"]):
                if main and s["id"] == main["id"]:
                    continue
                if s not in srcs:
                    srcs.append(s)
        src_pri = {"classic": 0, "transcript": 1, "reference": 2}
        srcs.sort(key=lambda s: src_pri.get(s["category"], 3))
        pairs.append({"label": label, "main": main, "sources": srcs[:3]})

    # 同题多文本对照簇（按核心读本分组）
    vgroups: dict[str, list[dict]] = {}
    for b in readable:
        if b["core"]:
            vgroups.setdefault(b["core"], []).append(b)
    for key, bs in vgroups.items():
        bs.sort(key=lambda b: (ROLE_ORDER.index(ROLE_BY_CAT[b["category"]])
                               if ROLE_BY_CAT[b["category"]] in ROLE_ORDER else 99,
                               *_core_pref(b)))

    # 课程骨架路径（CORE_RULES 顺序）
    spine = []
    for key, label, _kws in CORE_RULES:
        bs = vgroups.get(key, [])
        if not bs:
            continue
        main = bs[0]
        spine.append({"key": key, "label": label, "main": main, "alts": bs[1:]})

    # 精读示范：选覆盖分库最广的两个病证，按「定本对典 → 临床查案 → 旁参回验 → 方药」走一遍
    demos: list[dict] = []
    for disease, info in sorted(linkage["disease"].items(), key=lambda kv: -kv[1]["all"]):
        bs = info["books"]
        if len({b["category"] for b in bs}) < 3:
            continue
        by_cat: dict[str, list[dict]] = {}
        for b in bs:
            by_cat.setdefault(b["category"], []).append(b)
        chain = [
            ("定本 · 对典", by_cat.get("renji", []) + by_cat.get("transcript", []) + by_cat.get("classic", [])),
            ("临床 · 查案", by_cat.get("case", [])),
            ("旁参 · 回验", by_cat.get("reference", []) + by_cat.get("essay", []) + by_cat.get("formula", [])),
        ]
        cc = cooccur.get(disease, {"herbs": [], "formulas": []})
        demos.append({"term": disease, "chain": chain,
                       "herbs": cc["herbs"], "formulas": cc["formulas"]})
        if len(demos) == 2:
            break

    out_json = {
        "dimensions": DIMENSIONS, "terms": linkage, "term_cat": term_cat,
        "pairs": pairs, "book_terms": book_terms, "cooccur": cooccur,
        "version_groups": {k: [{"id": b["id"], "title": b["title"], "html_rel": b["html_rel"],
                                 "category": b["category"], "role": ROLE_BY_CAT[b["category"]]}
                                for b in v] for k, v in vgroups.items()},
        "spine": [{"key": s["key"], "label": s["label"],
                    "main": {"id": s["main"]["id"], "title": s["main"]["title"],
                             "html_rel": s["main"]["html_rel"]},
                    "alt_count": len(s["alts"])} for s in spine],
    }
    (SITE / "_linkage.json").write_text(
        json.dumps(out_json, ensure_ascii=False, indent=1), encoding="utf-8")

    # ─────────────────────────── 渲染 HTML ───────────────────────────
    css = """
:root{--desk:#e4dac7;--paper:#f8f3e6;--ink:#2c2620;--ink2:#6d6152;--line:#ddd0b8;
--accent:#9c3a20;--accent-dark:#7c2d15;--gold:#b3873a}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);font-family:"Noto Serif SC","Songti SC","SimSun",Georgia,serif;
 line-height:1.75;background-color:var(--desk);
 background-image:radial-gradient(1000px 420px at 50% -8%,#efe7d4 0%,var(--desk) 65%)}
.wrap{max-width:1120px;margin:22px auto;padding:0 22px 70px}
.sheet{background:var(--paper);border:1px solid #d9cbae;border-radius:14px;
 box-shadow:0 1px 3px rgba(70,55,30,.10),0 16px 44px rgba(70,55,30,.16);padding:2.4rem 2.8rem 3rem}
header{text-align:center;border-bottom:3px double var(--line);padding-bottom:1.4rem}
h1{font-size:2.1rem;letter-spacing:.2em;color:var(--accent-dark);margin:.2rem 0}
.sub{color:var(--ink2);font-size:.9rem}
.stats{margin-top:14px;font-size:12px;color:var(--ink2);font-family:system-ui,sans-serif;
 display:flex;gap:18px;justify-content:center;flex-wrap:wrap}
.stats b{color:var(--accent);font-size:16px;margin-right:3px}
.tools{position:sticky;top:0;z-index:9;display:flex;gap:10px;align-items:center;padding:10px 0;
 background:linear-gradient(var(--paper),rgba(248,243,230,.94));font-family:system-ui,sans-serif;font-size:13px}
.tools input{flex:1;border:1px solid var(--line);border-radius:6px;padding:8px 12px;font-size:14px}
h2{font-size:1.25rem;color:var(--accent-dark);letter-spacing:.12em;margin:2.6rem 0 1rem;
 border-left:5px solid var(--accent);padding-left:.8rem}
.sec-h{display:flex;align-items:baseline;gap:.8rem;margin:2.6rem 0 1rem}
.sec-h .num{font-family:system-ui,sans-serif;font-size:.8rem;color:#fff;background:var(--accent);
 border-radius:6px;padding:.15em .6em}
.sec-h h2{border:none;padding:0;margin:0}
.sec-h .hint{color:var(--ink2);font-size:.82rem;margin-left:auto}
.note{font-size:.84rem;color:var(--ink2);background:#fbf4e2;border:1px dashed #d9c8a0;border-radius:8px;padding:.8rem 1rem}
.tip{margin:1.2rem 0;padding:.85rem 1.1rem;border-left:3px solid var(--gold);background:#fbf4e2;
 border-radius:0 8px 8px 0;font-size:.86rem;color:#5c5038}
.tip b{color:var(--accent-dark)}
/* 读法步骤 */
.steps5{display:grid;grid-template-columns:repeat(5,1fr);gap:.8rem;margin:1.2rem 0}
.st5{background:#fffdf6;border:1px solid #e0d3b4;border-radius:10px;padding:.9rem .95rem}
.st5 .n{font-family:system-ui,sans-serif;color:var(--gold);font-size:1.1rem;font-weight:700}
.st5 h4{margin:.3rem 0 .3rem;font-size:.95rem;color:var(--accent-dark)}
.st5 p{margin:0;font-size:.8rem;color:var(--ink2);line-height:1.7}
.threeq{display:grid;grid-template-columns:repeat(3,1fr);gap:.8rem;margin:1rem 0}
.q3{background:#f6efdf;border:1px solid #e7d9bd;border-radius:10px;padding:.85rem 1rem}
.q3 b{color:var(--accent-dark)}
.q3 p{margin:.25rem 0 0;font-size:.82rem;color:var(--ink2)}
/* 骨架路径 */
.spine{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:.8rem;margin:1rem 0}
.sp{background:linear-gradient(165deg,#fffdf6,#fbf4e2);border:1px solid #d9c69f;border-radius:12px;
 padding:1rem 1.1rem;position:relative}
.sp .r{font-family:system-ui,sans-serif;font-size:.72rem;color:var(--gold);letter-spacing:.12em}
.sp h3{margin:.3rem 0 .2rem;font-size:1.02rem;color:var(--accent-dark)}
.sp p{margin:0 0 .5rem;font-size:.8rem;color:var(--ink2)}
.sp a{color:var(--ink);text-decoration:none;font-size:.84rem}
.sp a:hover{color:var(--accent-dark)}
.sp .alt{display:block;font-size:.74rem;color:var(--ink2);margin-top:.2rem}
/* 对读链 */
.pairs{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:.9rem;margin:1rem 0}
.pair{background:#fffdf6;border:1px solid #e0d3b4;border-radius:10px;padding:.9rem 1rem}
.pair b{color:var(--accent-dark)}
.pair .chain{margin-top:.5rem;font-size:.84rem;line-height:1.9}
.pair a{color:var(--ink);text-decoration:none}
.pair a:hover{color:var(--accent-dark)}
.pair .arr{color:var(--gold);margin:0 .4rem}
.pair .role{display:inline-block;font-family:system-ui,sans-serif;font-size:.66rem;color:#8a6a48;
 border:1px solid #d5c3a2;border-radius:3px;padding:0 5px;margin-right:5px;background:#fdf8ec}
/* 矩阵 */
.matrix{border:1px solid var(--line);border-radius:10px;overflow:auto;margin:.8rem 0;background:#fffdf6}
.matrix table{width:100%;border-collapse:collapse;font-family:system-ui,sans-serif;font-size:12px}
.matrix th,.matrix td{border-bottom:1px solid #efe7d4;padding:5px 8px;text-align:center}
.matrix th{background:#f0e7d4;color:#6d6152;font-weight:500;font-size:11px}
.matrix td.r{text-align:left;color:var(--ink);white-space:nowrap;cursor:default}
.matrix td.r a{color:var(--accent-dark);text-decoration:none}
.matrix td.c{cursor:pointer}
.matrix td.zero{color:#c9b99a}
.heat{display:inline-block;min-width:2.4em;border-radius:4px;padding:1px 6px;color:#fff;font-variant-numeric:tabular-nums}
/* 词条簇 */
.clusters{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:.8rem;margin:.9rem 0}
.cluster{background:#fffdf6;border:1px solid #e0d3b4;border-radius:10px;padding:.85rem .95rem}
.cluster h3{margin:0 0 .2rem;font-size:.98rem;color:var(--accent-dark)}
.cluster h3 .n{font-size:.74rem;color:var(--gold);font-weight:400;margin-left:.4rem}
.cluster .cats{display:flex;flex-wrap:wrap;gap:4px;margin:.35rem 0 .2rem}
.cluster .cats i{font-style:normal;font-family:system-ui,sans-serif;font-size:.66rem;color:#8a6a48;
 background:#f6efdf;border:1px solid #e7d9bd;border-radius:3px;padding:0 5px}
.cluster ul{list-style:none;margin:.5rem 0 0;padding:0}
.cluster li{padding:.4rem 0;border-top:1px dotted #ece0c6;font-size:.82rem}
.cluster li a{color:var(--ink);text-decoration:none}
.cluster li a:hover{color:var(--accent-dark)}
.cluster .cnt{display:inline-block;min-width:2.6em;color:var(--gold);font-variant-numeric:tabular-nums}
.cluster .snip{display:block;color:var(--ink2);font-size:.76rem;margin-top:.15rem;line-height:1.6}
/* 病症方药交叉 */
.coops{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:.8rem;margin:.9rem 0}
.coop{background:#fffdf6;border:1px solid #e0d3b4;border-radius:10px;padding:.85rem .95rem}
.coop h3{margin:0 0 .4rem;font-size:.96rem;color:var(--accent-dark)}
.coop .crow{margin:.3rem 0;font-size:.8rem}
.coop .clab{font-family:system-ui,sans-serif;font-size:.7rem;color:var(--gold);margin-right:.4rem}
.coop a{color:var(--ink);text-decoration:none}
.coop a:hover{color:var(--accent-dark)}
.coop .chip{display:inline-block;font-family:system-ui,sans-serif;font-size:.72rem;border:1px solid #d5c3a2;
 border-radius:999px;padding:1px 9px;margin:2px 4px 2px 0;background:#fdf8ec;color:#5c5038}
.coop .chip b{color:var(--accent);font-weight:600;margin-left:3px}
/* 多文本簇 */
.vgroups{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:.9rem;margin:1rem 0}
.vgroup{background:#fffdf6;border:1px solid #e0d3b4;border-radius:12px;padding:1rem 1.1rem}
.vgroup h3{margin:0 0 .6rem;font-size:1.02rem;color:var(--accent-dark)}
.vgroup ul{list-style:none;margin:0;padding:0}
.vgroup li{padding:.38rem 0;border-top:1px dotted #ece0c6;font-size:.84rem}
.vgroup li .role{display:inline-block;font-family:system-ui,sans-serif;font-size:.66rem;color:#8a6a48;
 border:1px solid #d5c3a2;border-radius:3px;padding:0 5px;margin-right:6px;background:#fdf8ec}
.vgroup li a{color:var(--ink);text-decoration:none}
.vgroup li a:hover{color:var(--accent-dark)}
/* 精读示范 */
.demos{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:.9rem;margin:1rem 0}
.demo{background:#fffdf6;border:1px solid #e0d3b4;border-radius:12px;padding:1rem 1.1rem}
.demo h3{margin:0 0 .5rem;font-size:1.02rem;color:var(--accent-dark)}
.demo .drow{margin:.42rem 0;font-size:.82rem;line-height:1.9}
.demo .clab{font-family:system-ui,sans-serif;font-size:.7rem;color:var(--gold);margin-right:.4rem}
.demo .role{display:inline-block;font-family:system-ui,sans-serif;font-size:.66rem;color:#8a6a48;
 border:1px solid #d5c3a2;border-radius:3px;padding:0 5px;margin-right:5px;background:#fdf8ec}
.demo a{color:var(--ink);text-decoration:none}
.demo a:hover{color:var(--accent-dark)}
.demo .chip{display:inline-block;font-family:system-ui,sans-serif;font-size:.72rem;border:1px solid #d5c3a2;
 border-radius:999px;padding:1px 9px;margin:2px 4px 2px 0;background:#fdf8ec;color:#5c5038}
.demo .chip b{color:var(--accent);font-weight:600;margin-left:3px}
.dimnav{display:flex;gap:.6rem;flex-wrap:wrap;margin:1rem 0}
.dimnav a{font-size:.82rem;color:var(--accent-dark);text-decoration:none;border:1px solid #d9cbae;
 border-radius:999px;padding:.3em .9em;background:#fffdf6}
.back{display:inline-block;margin-bottom:1rem;font-size:.85rem;color:var(--accent-dark);text-decoration:none}
.footer{text-align:center;color:#a2937c;font-size:.8rem;margin-top:2.4rem}
@media(max-width:860px){.steps5,.threeq{grid-template-columns:1fr 1fr}}
@media(max-width:560px){.steps5,.threeq{grid-template-columns:1fr}}
"""

    def book_link(b: dict) -> str:
        return f'<a href="{esc(b["html_rel"])}">{esc(trad_to_simp(b["title"]))}</a>'

    hit_terms = sum(1 for d in linkage.values() for i in d.values() if i["total"] > 0)
    total_terms = sum(len(v) for v in linkage.values())

    p = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         "<title>联动对照 · 倪海厦文献文库</title>", f"<style>{css}</style></head><body><div class='wrap'><div class='sheet'>",
         "<a class='back' href='index.html'>← 返回总索引</a>",
         "<header><h1>联动对照 · 跨册串读</h1>",
         "<div class='sub'>精读示范 · 课程骨架 · 讲稿对典 · 五维索引 · 病症方药 · 同题多文本</div>",
         f"<div class='stats'><span><b>{len(readable)}</b>册可读</span>"
         f"<span><b>{hit_terms}/{total_terms}</b>个词条有命中</span>"
         f"<span><b>{len(pairs)}</b>组讲稿对读链</span>"
         f"<span><b>{len(vgroups)}</b>组同题文本簇</span></div></header>",
         "<div class='tools'><input id='q' placeholder='过滤词条 / 书名，如：桂枝、失眠、附子、伤寒…'></div>"]

    # 01 读法
    p.append("""
<section><div class="sec-h"><span class="num">01</span><h2>怎么读这套文库</h2><span class="hint">先立骨架，再长血肉</span></div>
<div class="steps5">
<article class="st5"><div class="n">①</div><h4>定课</h4><p>按人纪五部顺序进入：内经 → 针灸 → 伤寒 → 金匮 → 本草；天纪三道另立一线。先看课程骨架，再翻细节。</p></article>
<article class="st5"><div class="n">②</div><h4>对典</h4><p>讲稿是倪师的讲解，原典是所依傍的经文。读讲稿遇到术语，回到《伤寒杂病论》《金匮》《本草经》《内经》对照原文。</p></article>
<article class="st5"><div class="n">③</div><h4>查案</h4><p>临床医案与诊疗日志是现场记录：同一病症在真实验案里怎么辨证、怎么出手，回到日志与医案册印证。</p></article>
<article class="st5"><div class="n">④</div><h4>辨方</h4><p>按经方、药物、穴位串读：一味药、一张方在讲稿、医案、方集中分别怎么说，配伍与禁忌落在何处。</p></article>
<article class="st5"><div class="n">⑤</div><h4>回验</h4><p>对照视频实录、课堂笔记与其他医家参考，看同一题目几种文本的异同；OCR 文本可能有同音错字，剂量方剂回原书核对。</p></article>
</div>
<div class="threeq">
<div class="q3"><b>病在哪</b><p>这一讲/一案说的是什么病证，主诉与病机落在何处。</p></div>
<div class="q3"><b>用何方</b><p>对应哪张经方、哪几味药，穴位取哪些。</p></div>
<div class="q3"><b>为何这样配伍</b><p>寒热虚实如何权衡，君臣佐使如何安排，禁忌与变证是什么。</p></div>
</div>
<div class="tip"><b>一条提醒</b>　本库 OCR 与提取文本仅作索引与初读线索：剂量、数字、方剂组成、人名穴位 <b>务必回原 PDF 核对</b>；同一题目存在讲稿、实录、原典、笔记多种文本，先读人纪讲稿定本，再旁参其余。</div>
</section>""")

    # 02 精读示范
    if demos:
        p.append("<section><div class='sec-h'><span class='num'>02</span>"
                 "<h2>精读示范 · 两个病证走通一套读法</h2>"
                 "<span class='hint'>按五步在真书里对一遍；书名可直接点开</span></div><div class='demos'>")
        for d in demos:
            p.append(f"<div class='demo' data-term='{esc(d['term'].lower())}'><h3>{esc(d['term'])}</h3>")
            for label, bs in d["chain"]:
                if not bs:
                    continue
                links = "".join(
                    f'<span class="role">{esc(ROLE_BY_CAT.get(b["category"], ""))}</span>{book_link(b)}'
                    for b in bs[:3])
                p.append(f"<div class='drow'><span class='clab'>{esc(label)}</span>{links}</div>")
            herb_chips = "".join(
                f'<a class="chip" href="#term-{esc(h["term"])}" title="同现 {h["books"]} 册 · 富集度 {h["enrich"]}">'
                f'{esc(h["term"])}<b>{h["books"]}册</b></a>' for h in d["herbs"])
            form_chips = "".join(
                f'<a class="chip" href="#term-{esc(f["term"])}" title="同现 {f["books"]} 册 · 富集度 {f["enrich"]}">'
                f'{esc(f["term"])}<b>{f["books"]}册</b></a>' for f in d["formulas"])
            p.append(f"<div class='drow'><span class='clab'>常配药物</span>{herb_chips or '—'}</div>")
            p.append(f"<div class='drow'><span class='clab'>常用经方</span>{form_chips or '—'}</div>")
            p.append("</div>")
        p.append("</div></section>")

    # 03 课程骨架路径
    if spine:
        p.append("<section><div class='sec-h'><span class='num'>03</span><h2>课程骨架 · 阅读路径</h2>"
                 "<span class='hint'>按授课次序串起核心读本</span></div><div class='spine'>")
        for s in spine:
            alt = f"<span class='alt'>另 {len(s['alts'])} 种文本（实录 / 原典 / 笔记等）</span>" if s["alts"] else ""
            p.append(
                f'<article class="sp"><div class="r">阅读顺序</div><h3>{esc(s["label"])}</h3>'
                f'<a href="{esc(s["main"]["html_rel"])}">{esc(trad_to_simp(s["main"]["title"]))}</a>{alt}</article>')
        p.append("</div></section>")

    # 04 对读链
    p.append("<section><div class='sec-h'><span class='num'>04</span><h2>讲稿 ↔ 原典 对读链</h2>"
             "<span class='hint'>讲解与经文并读</span></div><div class='pairs'>")
    for pair in pairs:
        main = pair["main"]
        inner = book_link(main) if main else "<span>（未匹配到讲稿）</span>"
        if pair["sources"]:
            src_parts = []
            for s in pair["sources"]:
                role = ROLE_BY_CAT.get(s["category"], "")
                src_parts.append(f'<span class="role">{esc(role)}</span>{book_link(s)}')
            src = "<span class='arr'>→</span>" + "<span class='arr'>／</span>".join(src_parts)
        else:
            src = "<span class='arr'>→</span><span style='color:var(--ink2)'>原典待补</span>"
        p.append(f"<div class='pair'><b>{esc(pair['label'])}</b><div class='chain'>{inner}{src}</div></div>")
    p.append("</div></section>")

    # 05 五维矩阵 + 词条簇
    p.append("<section><div class='sec-h'><span class='num'>05</span><h2>五维索引 · 分库分布</h2>"
             "<span class='hint'>颜色越深，该分库命中越多</span></div>")
    p.append("<div class='dimnav'>")
    for dim, dname, _desc in DIMENSIONS:
        p.append(f'<a href="#{dim}">{dname}</a>')
    p.append("</div>")

    cat_short = {cid: CAT_BY_ID[cid][1] for cid, _, _ in CATEGORIES}
    for dim, dname, desc in DIMENSIONS:
        terms_sorted = sorted(linkage[dim].items(), key=lambda kv: -kv[1]["total"])
        terms_sorted = [(k, v) for k, v in terms_sorted if v["total"] > 0]
        if not terms_sorted:
            continue
        # 该维度有命中的分库
        cats_present = sorted({c for v in term_cat[dim].values() for c in v})
        p.append(f'<h2 id="{dim}">{esc(dname)}</h2><div class="note">{esc(desc)}</div>')
        # 矩阵
        p.append('<div class="matrix"><table><thead><tr><th>词条</th>')
        for c in cats_present:
            p.append(f"<th>{esc(cat_short[c])}</th>")
        p.append("<th>总次 / 册</th></tr></thead><tbody>")
        maxv = max((max(term_cat[dim][t].values()) for t, _ in terms_sorted), default=1) or 1
        for term, info in terms_sorted:
            p.append(f'<tr class="mrow" data-term="{esc(term.lower())}"><td class="r"><a href="#term-{esc(term)}">{esc(term)}</a></td>')
            for c in cats_present:
                n = term_cat[dim][term].get(c, 0)
                if n == 0:
                    p.append('<td class="c zero">·</td>')
                else:
                    alpha = 0.25 + 0.65 * (n / maxv)
                    p.append(f'<td class="c"><span class="heat" style="background:rgba(156,58,32,{alpha:.2f})">{n}</span></td>')
            p.append(f'<td class="r">{info["total"]} · {info["all"]} 册</td></tr>')
        p.append("</tbody></table></div>")
        # 词条簇
        p.append('<div class="clusters">')
        for term, info in terms_sorted:
            cats_html = "".join(
                f"<i>{esc(cat_short[c])} {n}</i>" for c, n in
                sorted(term_cat[dim][term].items(), key=lambda kv: -kv[1]))
            books_html = []
            for b in info["books"]:
                snip = f'<span class="snip">{esc(b["snippet"][:90])}</span>' if b["snippet"] else ""
                books_html.append(
                    f'<li><a href="{esc(b["html_rel"])}"><span class="cnt">{b["count"]}</span>'
                    f'{esc(trad_to_simp(b["title"]))}</a>{snip}</li>')
            p.append(
                f'<div class="cluster" data-term="{esc(term.lower())}">'
                f'<h3 id="term-{esc(term)}">{esc(term)}<span class="n">{info["total"]} 次 · {info["all"]} 册</span></h3>'
                f'<div class="cats">{cats_html}</div><ul>{"".join(books_html)}</ul></div>')
        p.append("</div>")
    p.append("</section>")

    # 06 病症 → 方药交叉
    coop_items = [(d, v) for d, v in cooccur.items() if v["herbs"] or v["formulas"]]
    coop_items.sort(key=lambda kv: -(len(kv[1]["herbs"]) + len(kv[1]["formulas"])))
    if coop_items:
        p.append("<section id='cooccur'><div class='sec-h'><span class='num'>06</span><h2>病症 → 方药交叉</h2>"
                 "<span class='hint'>与该病证同册出现的药与方，按富集度排序（悬停看数值）</span></div><div class='coops'>")
        for disease, v in coop_items:
            herbs = "".join(
                f'<a class="chip" href="#term-{esc(h["term"])}" title="同现 {h["books"]} 册 · 富集度 {h["enrich"]}">'
                f'{esc(h["term"])}<b>{h["books"]}册</b></a>'
                for h in v["herbs"])
            formulas = "".join(
                f'<a class="chip" href="#term-{esc(f["term"])}" title="同现 {f["books"]} 册 · 富集度 {f["enrich"]}">'
                f'{esc(f["term"])}<b>{f["books"]}册</b></a>'
                for f in v["formulas"])
            p.append(
                f'<div class="coop" data-term="{esc(disease.lower())}"><h3>{esc(disease)}</h3>'
                f'<div class="crow"><span class="clab">常配药物</span>{herbs or "—"}</div>'
                f'<div class="crow"><span class="clab">常用经方</span>{formulas or "—"}</div></div>')
        p.append("</div></section>")

    # 07 同题多文本簇
    if vgroups:
        p.append("<section id='vgroups'><div class='sec-h'><span class='num'>07</span><h2>同题多文本对照簇</h2>"
                 "<span class='hint'>讲稿 / 实录 / 原典 / 医案 / 参考，一题多本</span></div><div class='vgroups'>")
        label_by_key = {k: label for k, label, _ in CORE_RULES}
        for key, bs in vgroups.items():
            items = []
            for b in bs:
                role = ROLE_BY_CAT.get(b["category"], "")
                items.append(
                    f'<li><span class="role">{esc(role)}</span>'
                    f'<a href="{esc(b["html_rel"])}">{esc(trad_to_simp(b["title"]))}</a></li>')
            p.append(f'<div class="vgroup"><h3>{esc(label_by_key.get(key, key))}</h3><ul>{"".join(items)}</ul></div>')
        p.append("</div></section>")

    p.append("<div class='footer'>倪海厦文献文库 · 联动对照页 · 离线静态生成 · 命中统计基于 Markdown 文本，OCR 错字可能漏计；方药剂量与人名穴位以原书为准</div>")
    p.append("</div></div>")

    p.append("""
<script>
const input=document.getElementById('q');
input.addEventListener('input',()=>{
  const q=input.value.trim().toLowerCase();
  document.querySelectorAll('.cluster,.coop,.mrow,.demo').forEach(el=>{
    const t=(el.dataset.term||'').toLowerCase();
    el.style.display=!q||t.includes(q)?'':'none';
  });
});
</script>""")
    p.append("</body></html>")

    (SITE / "联动对照.html").write_text("".join(p), encoding="utf-8")
    print(f"联动对照页写入：{hit_terms}/{total_terms} 个词条有命中；"
          f"对读链 {len(pairs)} 组；文本簇 {len(vgroups)} 组；病症交叉 {len(coop_items)} 条")


if __name__ == "__main__":
    main()
