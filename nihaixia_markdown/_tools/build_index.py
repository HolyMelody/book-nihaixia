# -*- coding: utf-8 -*-
"""生成文库总索引 index.html（离线静态，file:// 可用）。

用法：python build_index.py
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import SITE, REGISTRY, CATEGORIES, CAT_BY_ID, CORE_RULES, esc, trad_to_simp

INDEX_CSS = r"""
:root{--desk:#e4dac7;--paper:#f8f3e6;--ink:#2c2620;--ink2:#6d6152;--line:#ddd0b8;
--accent:#9c3a20;--accent-dark:#7c2d15;--gold:#b3873a;--warn:#a4551b}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);font-family:"Noto Serif SC","Songti SC","SimSun",Georgia,serif;
 line-height:1.75;background-color:var(--desk);
 background-image:radial-gradient(1000px 420px at 50% -8%,#efe7d4 0%,var(--desk) 65%)}
.wrap{max-width:1080px;margin:22px auto;padding:0 22px 70px}
.sheet{background:var(--paper);border:1px solid #d9cbae;border-radius:14px;
 box-shadow:0 1px 3px rgba(70,55,30,.10),0 16px 44px rgba(70,55,30,.16);padding:2.4rem 2.8rem 3rem}
header{text-align:center;border-bottom:3px double var(--line);padding-bottom:1.4rem}
h1{font-size:2.1rem;letter-spacing:.2em;color:var(--accent-dark);margin:.2rem 0}
.sub{color:var(--ink2);font-size:.9rem}
.stats{display:flex;gap:1.4rem;justify-content:center;flex-wrap:wrap;margin-top:1rem;font-size:.85rem;color:var(--ink2)}
.stats b{color:var(--accent-dark);font-size:1.1rem}
h2{font-size:1.25rem;color:var(--accent-dark);letter-spacing:.12em;margin:2.6rem 0 1rem;
 border-left:5px solid var(--accent);padding-left:.8rem}
h3{font-size:1rem;color:var(--ink2);margin:1.6rem 0 .7rem}
.gdesc{font-size:.84rem;color:var(--ink2);margin:-.4rem 0 .9rem}
.toolbar{display:flex;gap:.7rem;align-items:center;margin:1rem 0}
.toolbar input{flex:1;max-width:380px;padding:.55rem .8rem;border:1px solid #d9cbae;border-radius:8px;
 background:#fffdf6;font-size:.9rem;outline:none}
.toolbar input:focus{border-color:var(--accent)}
.toolbar .count{font-size:.8rem;color:var(--ink2)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:.85rem}
.card{background:#fffdf6;border:1px solid #e0d3b4;border-radius:10px;padding:.9rem 1rem;transition:.18s}
.card:hover{border-color:var(--accent);box-shadow:0 6px 18px rgba(90,60,30,.12)}
.card .title{font-size:.98rem;color:var(--accent-dark);line-height:1.45}
.card .title a{color:inherit;text-decoration:none}
.card .meta{color:#9a8b74;font-size:.76rem;margin-top:.45rem;display:flex;gap:.6rem;flex-wrap:wrap}
.card.pending{opacity:.62}
.tag{display:inline-block;font-size:.7rem;padding:.1em .55em;border:1px solid #cbb68f;border-radius:999px;color:var(--ink2)}
.tag.ocr{border-color:#c98a5a;color:var(--warn)}
.tag.bad{border-color:#b04a3a;color:#8c2f1e}
.tag.warn{border-color:#c9a85a;color:#8a6d2a}
.cores{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:.9rem;margin:1rem 0}
.core{position:relative;background:linear-gradient(165deg,#fffdf6,#fbf4e2);border:1px solid #d9c69f;
 border-radius:12px;padding:1.05rem 1.15rem 1rem;box-shadow:0 2px 8px rgba(90,60,30,.06)}
.core::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;border-radius:12px 0 0 12px;
 background:linear-gradient(180deg,var(--accent),var(--gold))}
.core .ctag{font-size:.68rem;letter-spacing:.12em;color:var(--gold)}
.core h3{margin:.3rem 0 .1rem;font-size:1.06rem;color:var(--accent-dark)}
.core .cbooks{margin-top:.5rem;display:flex;flex-direction:column;gap:.3rem}
.core .cbooks a{font-size:.84rem;color:var(--ink);text-decoration:none}
.core .cbooks a:hover{color:var(--accent-dark)}
.core .cbooks .alt{font-size:.76rem;color:var(--ink2)}
.note{font-size:.84rem;color:var(--ink2);background:#fbf4e2;border:1px dashed #d9c8a0;border-radius:8px;padding:.8rem 1rem}
.linkbanner{display:block;background:linear-gradient(120deg,#7c2d15,#9c3a20);color:#fff;
 border-radius:10px;padding:.9rem 1.1rem;margin:.7rem 0 .9rem;text-decoration:none;box-shadow:0 4px 14px rgba(124,45,21,.25)}
.linkbanner b{display:block;font-size:1.02rem}
.linkbanner span{display:block;font-size:.8rem;color:#f6e3d3;margin-top:.3rem}
.footer{text-align:center;color:#a2937c;font-size:.8rem;margin-top:2.4rem}
@media(max-width:640px){.wrap{margin:0}.sheet{border-radius:0;border:none;padding:1.4rem}h1{font-size:1.55rem}}
"""

INDEX_JS = r"""
const input=document.getElementById('q');
const cards=[...document.querySelectorAll('.card')];
const count=document.getElementById('count');
input.addEventListener('input',()=>{
  const q=input.value.trim().toLowerCase();let n=0;
  cards.forEach(c=>{
    const ok=!q||c.dataset.t.toLowerCase().includes(q);
    c.style.display=ok?'':'none';if(ok)n++;
  });
  count.textContent=n+' / '+cards.length;
});
"""

VERDICT_TAG = {"bad": '<span class="tag bad">待重修</span>',
               "warn": '<span class="tag warn">OCR 待校</span>',
               "ok": ""}

# 顶层三大分库：倪师本人著作讲稿 / 学员跟诊医案 / 其他名著参考
TOP_GROUPS = [
    ("倪海厦本人著作与授课讲稿",
     "人纪定本、天纪三道、地纪游记、同步文稿实录、倪师文集评论与汉唐处方。",
     ["renji", "tianji", "diji", "transcript", "essay", "formula"]),
    ("学员跟诊与临床医案",
     "人纪班学员诊疗案例、跟诊记录与临床医案日志。",
     ["case"]),
    ("其他名著与参考医籍",
     "课程依傍的原典、其他医家著作、针灸奇穴、火神派与方药参考。",
     ["classic", "reference"]),
]


def card(b: dict) -> str:
    v = b["metrics"]["verdict"]
    tags = VERDICT_TAG.get(v, "")
    if not b["has_md"]:
        tags = '<span class="tag">待识别</span>'
    elif "OCR" in (b["extraction"] or "") or "Tesseract" in (b["extraction"] or ""):
        tags += ' <span class="tag ocr">OCR</span>'
    meta = f'{b["pages"]} 页'
    if b["toc_count"]:
        meta += f' · {b["toc_count"]} 节'
    cls = "card pending" if not b["has_md"] else "card"
    return (f'<div class="{cls}" data-t="{esc(b["title"])}">'
            f'<div class="title"><a href="{b["html_rel"]}">{esc(trad_to_simp(b["title"]))}</a></div>'
            f'<div class="meta"><span>{meta}</span>{tags}</div></div>')


ALT_ONLY_KW = ("目录", "JT", "师承", "秦伯未", "杨继洲", "针灸大成", "白话文", "素问读本",
               "十二经脉", "学习记忆", "杂病浅说", "笔记", "记忆手册", "吴迁本")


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


def core_section(books: list[dict]) -> str:
    groups: dict[str, list[dict]] = {}
    for b in books:
        if b["core"] and b["has_md"]:
            groups.setdefault(b["core"], []).append(b)
    cards = []
    for key, label, _kws in CORE_RULES:
        bs = groups.get(key, [])
        if not bs:
            continue
        bs.sort(key=_core_pref)
        main = bs[0]
        alts = bs[1:]
        alt_html = "".join(
            f'<a class="alt" href="{x["html_rel"]}">{esc(trad_to_simp(x["title"]))}</a>' for x in alts[:4])
        cards.append(
            f'<div class="core"><div class="ctag">人纪 / 天纪定本</div><h3>{esc(label)}</h3>'
            f'<div class="cbooks"><a href="{main["html_rel"]}">{esc(trad_to_simp(main["title"]))}</a>{alt_html}</div></div>')
    return '<div class="cores">' + "".join(cards) + "</div>"


def main() -> None:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    books = reg["books"]
    summary = reg["summary"]
    by_cat: dict[str, list[dict]] = {c[0]: [] for c in CATEGORIES}
    for b in books:
        by_cat[b["category"]].append(b)

    parts = [f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>倪海厦文献文库</title><style>{INDEX_CSS}</style></head><body><div class="wrap"><div class="sheet">
<header><h1>倪海厦文献文库</h1>
<div class="sub">人纪 · 天纪 · 地纪 · 医案日志 · 原著经典 · 方剂药方 · 参考医籍 · 视频实录 —— 离线阅读版</div>
<div class="stats">
 <span><b>{summary['total']}</b> 册</span>
 <span><b>{summary['with_md']}</b> 册可读</span>
 <span><b>{summary['pending']}</b> 册待 OCR</span>
 <span>质量：{summary['verdicts'].get('ok', 0)} 清洁 · {summary['verdicts'].get('warn', 0)} 待校 · {summary['verdicts'].get('bad', 0)} 待重修</span>
</div></header>
<div class="note" style="margin-top:1.2rem">
读本库建议按<b>课程骨架</b>进入：人纪五部（内经 → 针灸 → 伤寒 → 金匮 → 本草）是倪师授课定本，
天纪三道讲易经与风水形气，临床医案与日志是现场记录，原著经典是课程依傍的原典。
同一主题在多册中重复出现，可到「联动对照」按经方、病症、药物、穴位、主题跨册串读。</div>
<a class="linkbanner" href="联动对照.html"><b>联动对照 · 跨册串读</b>
<span>按经方、病症、药物、穴位、主题五个维度，把散在各册里的同一线索串到一起，并附讲稿与原典的对读链。</span></a>
<a class="linkbanner" href="合册/倪海厦医案全集.html"><b>医案全集 · 合册版</b>
<span>把诊疗日志、临床医案合订本、医案文集、学生跟诊、文章医案集合并成一册，段落级去重后按卷编排，可按日期检索。</span></a>
<h2>一、课程骨架 · 核心读本</h2>
{core_section(books)}
<h2>二、全部分库</h2>
<div class="toolbar"><input id="q" type="text" placeholder="检索书名 / 篇目…"><span class="count" id="count"></span></div>
"""]
    for gname, gdesc, cids in TOP_GROUPS:
        members = [(cid, by_cat[cid]) for cid in cids if by_cat.get(cid)]
        if not members:
            continue
        total = sum(len(bs) for _, bs in members)
        parts.append(f"<h2>{esc(gname)} · {total} 册</h2>")
        parts.append(f"<p class='gdesc'>{esc(gdesc)}</p>")
        for cid, bs in members:
            bs = sorted(bs, key=lambda b: b["title"])
            parts.append(f"<h3>{esc(CAT_BY_ID[cid][1])} · {len(bs)} 册</h3><div class='grid'>")
            parts.extend(card(b) for b in bs)
            parts.append("</div>")

    parts.append(f"""
<div class="footer">
<div style="margin-bottom:.5rem"><a href="联动对照.html" style="color:var(--accent-dark)">联动对照</a> · <a href="质检报告.html" style="color:var(--accent-dark)">质检报告</a> · <a href="OCR质量待补清单.md" style="color:var(--accent-dark)">OCR 待补清单</a></div>
倪海厦文献文库 · 离线静态页 · 文本由 PDF 提取 / OCR 整理，仅供学习研究；方剂剂量与人名请以原书为准 · 生成于本地</div>
</div></div><script>{INDEX_JS}</script></body></html>""")

    (SITE / "index.html").write_text("".join(parts), encoding="utf-8")
    print(f"index.html 写入：{SITE / 'index.html'}")


if __name__ == "__main__":
    main()
