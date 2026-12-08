# -*- coding: utf-8 -*-
"""把 case 类医案/日志册合并成一本《倪海厦医案全集》。

- 按卷编排：诊疗日志 → 临床合订本 → 医案文集 → 学生医案 → 文章医案集 → 人纪 B5
- 段落级去重（汉字 ≥30 的段落取指纹，首次出现保留，重复跳过并计数）
- 册内标题自动降级，日期行成小节，便于按日检索
- 产出 Markdown（可追溯）+ 单文件 HTML（复用站点样式，带侧栏目录与搜索）

用法：python _build_casebook.py [--include-pending]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import (MD_ROOT, SITE, esc, inline, CJK, trad_to_simp,  # noqa: E402
                      parse_front_matter, body_blocks_auto)
from build_books import BOOK_CSS  # noqa: E402

CJK_RE = re.compile(rf"[{CJK}]")
OUT_DIR = Path(r"D:\Book\nihaixia\合册")
OUT_MD = OUT_DIR / "倪海厦医案全集.md"
OUT_HTML = SITE / "合册" / "倪海厦医案全集.html"

# 卷 → 册标题匹配（按顺序；未匹配到的册进「附卷」）
VOLUMES: list[tuple[str, list[str]]] = [
    ("卷一 · 诊疗日志（漢唐中医 2008–2009）", [
        "诊疗日志-漢唐中醫（2008.09.04-12.27）",
        "诊疗日志-漢唐中醫（2009.01-07）",
        "诊疗日志-漢唐中醫（2009.08）",
        "诊疗日志-漢唐中醫（2009.09）",
        "诊疗日志精彩选",
    ]),
    ("卷二 · 临床医案合订本与内部案例（2008）", [
        "临床医案合订本2008年3-5月",
        "临床医案合订本2008年6月",
        "临床医案合订本2008年8月",
        "临床医案合订本2008年9月",
        "内部案例100篇",
    ]),
    ("卷三 · 医案与文集（2005–2007 各版合订）", [
        "医案１（文集和日志）",
        "医案２（诊疗日志）",
        "倪海厦医案",
        "文集及医案最新版",
        "=医案",
    ]),
    ("卷四 · 学生跟诊医案", [
        "学员医案",
        "人纪班学生医案1",
        "精彩的人纪班学生的诊疗案例",
    ]),
    ("卷五 · 文章与医案集", [
        "汉唐中医经典文章医案集",
    ]),
    ("卷六 · 人纪系列医案（B5 四册）与扶阳讲义", [
        "24本人纪系列医案第一册B5",
        "24本人纪系列医案第二册B5",
        "24本人纪系列医案第三册B5",
        "24本人纪系列医案第四册B5",
        "新版医案经方论治扶阳讲义",
    ]),
    ("附卷 · 其他医案与单篇日志", [
        "诊疗日志20",
        "诊疗日志大黄附子细辛汤症",
    ]),
]


def para_key(text: str) -> str:
    s = re.sub(r"[\s　]+", "", text)
    s = re.sub(r"[。．，,、；;：:！!？?“”\"'‘’（）()《》【】\[\]…·—\-]", "", s)
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:16]


def pick(shelf: list[dict]) -> list[tuple[str, dict]]:
    """按卷定义把册子分配到卷，返回 [(卷名, 册)]，顺序稳定且不重不漏。"""
    used: set[str] = set()
    out: list[tuple[str, dict]] = []
    for vol, keys in VOLUMES:
        for k in keys:
            exact = k.startswith("=")
            pat = k[1:] if exact else k
            for b in shelf:
                if b["id"] in used:
                    continue
                hit = (b["title"] == pat) if exact else (pat in b["title"])
                if hit:
                    out.append((vol, b))
                    used.add(b["id"])
                    break
    for b in shelf:
        if b["id"] not in used:
            out.append(("附卷 · 其他医案", b))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-pending", action="store_true", help="把已 OCR 完成、状态仍 pending 的册也纳入")
    args = ap.parse_args()

    reg = json.loads((SITE / "_registry.json").read_text(encoding="utf-8"))["books"]
    shelf = [b for b in reg if b["category"] == "case"]
    shelf.sort(key=lambda x: x["title"])

    seq = pick(shelf)
    seen: dict[str, str] = {}
    blocks: list[dict] = []
    toc: list[dict] = []
    stats: list[dict] = []
    dropped_total = 0
    h_n = 0
    cur_vol = None
    in_vol_books: list[str] = []

    def add(kind: str, text: str, anchor: str | None = None) -> None:
        nonlocal h_n
        if kind in ("h2", "h3", "h4"):
            h_n += 1
            anchor = anchor or f"c-{h_n}"
            toc.append({"level": kind, "text": text, "anchor": anchor})
        blocks.append({"kind": kind, "text": text, "anchor": anchor})

    for vol, b in seq:
        p = MD_ROOT / b["rel_md"] if b.get("rel_md") else None
        if not p or not p.exists():
            stats.append({"vol": vol, "title": b["title"], "kept": 0, "drop": 0, "note": "未识别"})
            continue
        body = parse_front_matter(p.read_text(encoding="utf-8", errors="ignore"))[1]
        bl, _ = body_blocks_auto(body)
        if vol != cur_vol:
            add("h2", vol)
            cur_vol = vol
            in_vol_books = []
        add("h3", f"{b['title']}（原册 {b.get('pages') or '?'} 页）")
        kept = dropped = 0
        for x in bl:
            k = x["kind"]
            if k == "marker":
                continue
            txt = x["text"].strip()
            if not txt:
                continue
            if k == "p":
                if len(CJK_RE.findall(txt)) >= 30:
                    h = para_key(txt)
                    if h in seen:
                        dropped += 1
                        continue
                    seen[h] = b["title"]
                kept += 1
                add("p", txt)
            elif k in ("h2", "h3"):
                add("h4" if k == "h2" else "h4", txt)
        dropped_total += dropped
        in_vol_books.append(b["title"])
        stats.append({"vol": vol, "title": b["title"], "kept": kept, "drop": dropped,
                      "note": ""})

    # ── Markdown ──
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    md = ["# 倪海厦医案全集（合册）", "",
          f"> 由 {len([s for s in stats if s['kept']])} 册医案/日志合并而成；"
          f"段落级去重合计 {dropped_total} 段；重复段落保留首次出现那份。", ""]
    for s in stats:
        md.append(f"> - {s['vol']}｜{s['title']}：保留 {s['kept']} 段，去重 {s['drop']} 段{s['note']}")
    md.append("")
    for blk in blocks:
        if blk["kind"] == "p":
            md.append(blk["text"])
        else:
            lvl = {"h2": "##", "h3": "###", "h4": "####"}[blk["kind"]]
            md.append(f"{lvl} {blk['text']}")
        md.append("")
    OUT_MD.write_text("\n".join(md), encoding="utf-8")

    # ── HTML ──
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    items = []
    for t in toc:
        cls = {"h2": "lv1", "h3": "lv2", "h4": "lv3"}[t["level"]]
        items.append(f'<li><a class="{cls}" href="#{t["anchor"]}">{inline(trad_to_simp(t["text"]))}</a></li>')

    body_html = []
    for blk in blocks:
        k = blk["kind"]
        if k == "p":
            body_html.append(f'<p>{inline(trad_to_simp(blk["text"]))}</p>')
        else:
            body_html.append(f'<{k} id="{blk["anchor"]}">{inline(trad_to_simp(blk["text"]))}</{k}>')

    html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>倪海厦医案全集（合册）</title>
<style>{BOOK_CSS}
h3{{font-size:1.12rem;color:var(--accent-dark);margin:2.2rem 0 .7rem;padding-bottom:.35rem;
  border-bottom:1px solid var(--line);scroll-margin-top:1rem}}
h4{{font-size:.98rem;color:#5d4b33;margin:1.5rem 0 .5rem;scroll-margin-top:1rem}}
#toc-list a.lv3{{font-size:.74rem;color:#9a8b74;padding-left:1.9rem}}
.cb-note{{font-size:.8rem;color:var(--ink2);line-height:1.7;border-left:3px solid var(--line);
  padding:.5rem .8rem;background:#fffdf6;margin:1rem 0 2rem}}
</style></head><body>
<div id="progress"></div>
<div class="shell">
<aside class="toc"><div class="toc-head">医案全集<small>卷 · 册 · 小节</small></div>
<input id="q" placeholder="搜索小节标题…" autocomplete="off">
<ul id="toc-list">
{''.join(items)}
</ul></aside>
<main><div class="sheet">
<header class="hero"><h1>倪海厦医案全集</h1>
<div class="sub">诊疗日志 · 临床合订本 · 医案文集 · 学生跟诊 · 文章医案集 · 人纪 B5</div>
<div class="badges"><span class="badge">合册版</span>
<span class="badge">去重 {dropped_total} 段</span>
<span class="badge">共 {len(toc)} 节</span></div></header>
<div class="prose">
{chr(10).join(body_html)}
</div></div></main>
</div>
<script>
const q=document.getElementById('q'),lis=[...document.querySelectorAll('#toc-list li')];
q.addEventListener('input',()=>{{const v=q.value.trim();
  lis.forEach(li=>{{li.style.display=!v||li.textContent.includes(v)?'':'none'}});}});
const links=[...document.querySelectorAll('#toc-list a')];
const map=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
const obs=new IntersectionObserver(es=>{{es.forEach(e=>{{if(!e.isIntersecting)return;
  links.forEach(a=>a.classList.remove('active'));
  const a=map.get(e.target.id); if(a){{a.classList.add('active');
    a.scrollIntoView({{block:'nearest'}});}}}});}},{{rootMargin:'-10% 0px -80% 0px'}});
document.querySelectorAll('main h2,main h3,main h4').forEach(h=>obs.observe(h));
</script></body></html>"""
    OUT_HTML.write_text(html, encoding="utf-8")

    print(f"合册完成：{len(seq)} 册 → {len([b for b in blocks])} 块，去重 {dropped_total} 段")
    print(f"  MD   {OUT_MD}")
    print(f"  HTML {OUT_HTML}  ({OUT_HTML.stat().st_size/1e6:.2f} MB)")
    for s in stats:
        print(f"   {s['vol'][:12]:<14} {s['title'][:34]:<36} 保留{s['kept']:>5} 去重{s['drop']:>4} {s['note']}")


if __name__ == "__main__":
    main()
