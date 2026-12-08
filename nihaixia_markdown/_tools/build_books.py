# -*- coding: utf-8 -*-
"""把注册表中的 Markdown 逐本生成离线 HTML。

用法：python build_books.py [--only 标题子串]
输出：D:\\Book\\nihaixia\\文库\\books\\<镜像路径>.html
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import (ROOT, MD_ROOT, SITE, BOOKS, REGISTRY, CATEGORIES, CAT_BY_ID,
                      parse_front_matter, body_blocks_auto, esc, inline, CJK, trad_to_simp)

BOOK_CSS = r"""
:root{
  --desk:#e4dac7; --paper:#f8f3e6; --card:#fffdf6; --ink:#2c2620; --ink2:#6d6152;
  --line:#ddd0b8; --rule:#b7a486; --accent:#9c3a20; --accent-dark:#7c2d15;
  --gold:#b3873a; --sidebar-w:300px; --warn:#a4551b;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--ink);font-size:16px;line-height:1.75;
  font-family:"Noto Serif SC","Source Han Serif SC","STSong","Songti SC","SimSun",Georgia,serif;
  background-color:var(--desk);
  background-image:radial-gradient(1100px 480px at 50% -8%,#efe7d4 0%,var(--desk) 62%)}
::selection{background:rgba(156,58,32,.18)}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
#progress{position:fixed;top:0;left:0;height:3px;width:0;z-index:100;
  background:linear-gradient(90deg,var(--accent),var(--gold));pointer-events:none}
.overlay{position:fixed;inset:0;background:rgba(46,40,28,.42);opacity:0;pointer-events:none;transition:.25s;z-index:84}
.overlay.show{opacity:1;pointer-events:auto}
.sheet{background-color:var(--paper);
  background-image:repeating-linear-gradient(0deg,rgba(122,102,64,.028) 0 1px,transparent 1px 3px),
  linear-gradient(180deg,#f8f3e6 0%,#f0e7d1 100%);
  border:1px solid #d9cbae;border-radius:12px;box-shadow:0 1px 3px rgba(70,55,30,.10),0 14px 40px rgba(70,55,30,.16)}
.shell{display:grid;grid-template-columns:var(--sidebar-w) minmax(0,1fr);min-height:100vh;align-items:start}
.toc{background:#f8f3e6;border-right:1px solid #d9cbae;padding:1.1rem .9rem;height:100vh;overflow-y:auto;
  position:sticky;top:0;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.toc-head{font-size:1rem;margin-bottom:.6rem;color:var(--accent-dark)}
.toc-head small{display:block;color:var(--ink2);font-weight:400;margin-top:.2rem}
.close-x{display:none;position:absolute;top:.1rem;right:.2rem;background:none;border:none;font-size:1.15rem;color:var(--ink2);cursor:pointer}
.toc input{width:100%;padding:.5rem .7rem;border:1px solid #d9cbae;border-radius:8px;background:#fffdf6;
  font-size:.85rem;margin-bottom:.5rem;outline:none}
.toc input:focus{border-color:var(--accent)}
#toc-list{list-style:none;margin:0;padding:0}
#toc-list li{margin:0}
#toc-list a{display:block;padding:.3rem .45rem;border-radius:6px;color:var(--ink2);text-decoration:none;
  font-size:.82rem;line-height:1.4}
#toc-list a.lv1{font-weight:600;color:var(--accent-dark);margin-top:.35rem}
#toc-list a.lv2{font-size:.78rem;color:#8a7a63;padding-left:1rem}
#toc-list a:hover{background:#f0e6cd}
#toc-list a.active{background:#f6e7d2;color:var(--accent-dark)}
#toc-list span.lv1,#toc-list span.lv2{display:block;padding:.3rem .45rem;font-size:.82rem;
  line-height:1.4;color:#9a8b74;cursor:default}
#toc-list span.lv1{font-weight:600;margin-top:.35rem}
#toc-list span.lv2{font-size:.78rem;padding-left:1rem}
#toc-list .toc-empty{font-size:.78rem;color:#9a8b74;line-height:1.7;padding:.3rem .45rem}
main{width:100%;max-width:54rem;margin:14px auto;align-self:start;padding:0 2.2rem 8rem}
.hero{text-align:center;padding:3rem 0 1.6rem;border-bottom:3px double var(--rule)}
.hero h1{font-size:1.9rem;letter-spacing:.12em;margin:0 0 .5rem;color:var(--accent-dark)}
.hero .sub{color:var(--ink2);font-size:.86rem;letter-spacing:.05em}
.badges{display:flex;gap:.5rem;justify-content:center;flex-wrap:wrap;margin-top:.8rem}
.badge{font-size:.74rem;padding:.2em .7em;border-radius:999px;border:1px solid #c9b185;color:var(--ink2);background:#fffdf6}
.badge.ocr{border-color:#c98a5a;color:var(--warn);background:#fdf3e6}
.badge.bad{border-color:#b04a3a;color:#8c2f1e;background:#fbeae6}
.banner{margin:1.4rem 0;padding:.85rem 1.1rem;border-left:4px solid var(--warn);background:#fdf3e6;
  color:#6b4a24;font-size:.85rem;line-height:1.7;border-radius:6px;font-family:-apple-system,"PingFang SC",sans-serif}
.banner a{color:var(--accent-dark)}
.page-marker{text-align:center;margin:2.2rem 0 1rem;scroll-margin-top:1rem}
.page-marker span{font-size:.72rem;color:#a2937c;letter-spacing:.15em;
  border-top:1px solid #e0d3b4;display:inline-block;padding-top:.35rem;min-width:7rem}
.prose h2{font-size:1.35rem;line-height:1.5;color:var(--accent-dark);margin:2.6rem 0 1rem;
  scroll-margin-top:1rem;border-left:4px solid var(--accent);padding-left:.8rem}
.prose h3{font-size:1.08rem;color:var(--ink);margin:1.8rem 0 .8rem;scroll-margin-top:1rem;letter-spacing:.04em}
.prose p{margin:0 0 .95em;text-indent:2em;text-align:justify;line-height:1.95}
.prose p.garble{color:#8a7a63;font-size:.9em;text-indent:0}
.prose div.quote{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--gold);
  padding:.75em 1em;margin:1.1em 0;font-size:.88em;color:var(--ink2);border-radius:6px;line-height:1.8}
.related{margin-top:3.5rem;border-top:1px dashed var(--line);padding-top:1.5rem}
.related h2{font-size:1.1rem;color:var(--accent-dark);border-left:4px solid var(--gold);padding-left:.8rem}
.related ul{list-style:none;padding:0;margin:.8rem 0}
.related li{padding:.35rem 0;border-bottom:1px dotted #ece0c6}
.related a{color:var(--ink);text-decoration:none;font-size:.88rem}
.related a:hover{color:var(--accent-dark)}
.related .tag{display:inline-block;font-size:.7rem;color:var(--gold);margin-right:.4rem}
.pager{display:flex;justify-content:space-between;gap:1rem;margin-top:3rem;padding-top:1rem;border-top:1px dashed var(--line);
  font-family:-apple-system,"PingFang SC",sans-serif}
.pager a{color:var(--accent-dark);text-decoration:none;font-size:.88rem;max-width:46%}
.pager .dim{color:#b3a58c;pointer-events:none}
#fab-top{position:fixed;right:18px;bottom:18px;z-index:70;display:none;width:44px;height:44px;border:none;
  border-radius:50%;cursor:pointer;background:var(--accent);color:#fff;font-size:1.1rem;box-shadow:0 4px 14px rgba(0,0,0,.25)}
footer{text-align:center;color:#a2937c;font-size:.8rem;padding:2rem 0 3rem}
@media(max-width:860px){
  .shell{display:block}
  #toc-toggle{position:fixed;left:0;top:50%;transform:translateY(-50%);z-index:88;
    writing-mode:vertical-rl;text-orientation:upright;padding:16px 9px;border:none;cursor:pointer;
    border-radius:0 12px 12px 0;background:linear-gradient(160deg,#9c3a20,#c05a2e);color:#fff;
    font-size:.85rem;font-weight:700;letter-spacing:.3em;box-shadow:3px 0 16px rgba(156,58,32,.35)}
  .toc{position:fixed;top:0;left:0;width:min(84vw,340px);z-index:86;height:100vh;
    transform:translateX(-105%);transition:transform .28s cubic-bezier(.2,.8,.3,1);box-shadow:4px 0 30px rgba(60,50,30,.3)}
  .toc.open{transform:none}
  .close-x{display:block}
  main{max-width:700px;margin:10px auto;padding:0 1.2rem 7rem}
  .hero h1{font-size:1.5rem}
  .prose p{line-height:2}
}
@media print{
  #progress,.overlay,.toc,#toc-toggle,#fab-top,.pager,.related{display:none!important}
  body{background:#fff}.sheet{border:none;box-shadow:none;max-width:none;margin:0;border-radius:0}
}
"""

BOOK_JS = r"""
const toc=document.getElementById('toc-list');
const toggle=document.getElementById('toc-toggle');
const drawer=document.querySelector('.toc');
const overlay=document.querySelector('.overlay');
function openToc(){drawer.classList.add('open');overlay.classList.add('show')}
function closeToc(){drawer.classList.remove('open');overlay.classList.remove('show')}
if(toggle)toggle.onclick=openToc;
overlay.onclick=closeToc;
document.querySelector('.close-x').onclick=closeToc;
const search=document.getElementById('toc-search');
search.addEventListener('input',()=>{
  const q=search.value.trim().toLowerCase();
  toc.querySelectorAll('li').forEach(li=>{
    const a=li.querySelector('a'); if(!a)return;
    li.style.display=!q||a.textContent.toLowerCase().includes(q)?'':'none';
  });
});
// 滚动进度 + scrollspy
const prog=document.getElementById('progress');
const links=[...toc.querySelectorAll('a[href^="#"]')];
const map=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
const secs=[...document.querySelectorAll('h2[id],h3[id]')];
addEventListener('scroll',()=>{
  const h=document.documentElement;
  prog.style.width=(h.scrollTop/(h.scrollHeight-h.clientHeight)*100)+'%';
  let cur=secs[0];
  for(const s of secs){if(s.getBoundingClientRect().top<120)cur=s;else break}
  links.forEach(a=>a.classList.remove('active'));
  if(cur&&map.has(cur.id)){map.get(cur.id).classList.add('active');map.get(cur.id).closest('li').style.display=''}
},{passive:true});
const fab=document.getElementById('fab-top');
addEventListener('scroll',()=>{fab.style.display=scrollY>500?'block':'none'},{passive:true});
fab.onclick=()=>scrollTo({top:0,behavior:'smooth'});
"""


def rel_href(target: Path, from_file: Path) -> str:
    return Path(__import__("os").path.relpath(target, from_file.parent)).as_posix()


def render_blocks(blocks: list[dict]) -> str:
    out = []
    for b in blocks:
        k = b["kind"]
        if k == "marker":
            continue  # PDF 分页边界不进入书页
        elif k in ("h2", "h3"):
            out.append(f'<{k} id="{esc(b["anchor"])}">{inline(trad_to_simp(b["text"]))}</{k}>')
        elif k == "quote":
            qlines = b.get("lines") or [b["text"]]
            inner = "".join(f"<div>{inline(trad_to_simp(q))}</div>" for q in qlines)
            out.append(f'<div class="quote">{inner}</div>')
        elif k == "p":
            text = b["text"]
            cjk = len(re.findall(rf"[{CJK}]", text))
            lat = len(re.findall(r"[A-Za-z]", text))
            cls = ' class="garble"' if lat > cjk and len(text) > 8 else ""
            pid = f' id="{esc(b["anchor"])}"' if b.get("anchor") else ""
            out.append(f"<p{pid}{cls}>{inline(trad_to_simp(text))}</p>")
    return "\n".join(out)


def toc_html(toc: list[dict]) -> str:
    if not toc:
        return '<li class="toc-empty">本册为连贯讲稿 / 日志，未识别到分节标题；可直接通读正文。</li>'
    li = []
    for t in toc:
        cls = "lv1" if t["level"] == "h2" else "lv2"
        txt = inline(trad_to_simp(t["text"]))
        if t.get("anchor"):
            li.append(f'<li><a class="{cls}" href="#{esc(t["anchor"])}">{txt}</a></li>')
        else:
            li.append(f'<li><span class="{cls} toc-loose">{txt}</span></li>')
    return "\n".join(li)


def quality_banner(book: dict) -> str:
    m = book["metrics"]
    if book["status"] == "pending" or not book["has_md"]:
        return ('<div class="banner">本册原书为扫描件，尚未完成文字识别，暂无可读正文。'
                '完成 OCR 后本页会自动生成。</div>')
    if m["verdict"] == "bad":
        return ('<div class="banner">⚠ 本册文本识别质量较差（汉字密度 '
                f'{m["density"]} 字/页，整行拉丁乱码占比 {m["latin_ratio"]:.0%}），'
                '疑为旧版 OCR 或图片页，正文仅供浏览线索；<b>方剂、剂量、穴位与人名请务必回原书核对</b>。'
                '已列入待重识别清单。</div>')
    if m["verdict"] == "warn":
        return ('<div class="banner">本册为 OCR 文本，可能存在错字与断行；'
                '关键剂量、数字、专有名词请对照原 PDF。</div>')
    if "OCR" in (book["extraction"] or "") or "Tesseract" in (book["extraction"] or ""):
        return '<div class="banner">本册经 OCR 识别，个别字句可能有偏差，引用前请核对原书。</div>'
    return ""


def related_html(book: dict, registry: list[dict], html_file: Path,
                 book_terms: dict[str, list[dict]] | None) -> str:
    out = []
    # 跨册主题词 → 联动对照页
    terms = (book_terms or {}).get(book["id"]) or []
    if terms:
        link_base = rel_href(SITE / "联动对照.html", html_file)
        chips = "".join(
            f'<li><a href="{link_base}#term-{esc(t["term"])}">{esc(t["term"])}'
            f'<span class="tag" style="margin-left:.3rem">{t["count"]}</span></a></li>'
            for t in terms[:10])
        out.append(f'<section class="related"><h2>本册主题词（跨册串读）</h2><ul>{chips}</ul></section>')
    sib = [b for b in registry if b["category"] == book["category"] and b["id"] != book["id"]]
    sib.sort(key=lambda b: b["title"])
    sib = sib[:8]
    if sib:
        items = []
        for b in sib:
            items.append(
                f'<li><span class="tag">{CAT_BY_ID[b["category"]][1]}</span>'
                f'<a href="{rel_href(SITE / b["html_rel"], html_file)}">{esc(trad_to_simp(b["title"]))}</a></li>')
        out.append(f'<section class="related"><h2>同册篇目</h2><ul>{"".join(items)}</ul></section>')
    return "".join(out)


def build_book(book: dict, registry: list[dict], prev_b: dict | None, next_b: dict | None,
               book_terms: dict[str, list[dict]] | None = None) -> Path:
    html_rel = book["html_rel"]
    html_file = SITE / html_rel
    html_file.parent.mkdir(parents=True, exist_ok=True)

    if book["has_md"]:
        md = MD_ROOT / book["rel_md"]
        text = md.read_text(encoding="utf-8", errors="ignore")
        fm, body = parse_front_matter(text)
        blocks, toc = body_blocks_auto(body)
        title = fm.get("title") or book["title"]
    else:
        blocks, toc, title = [], [], book["title"]

    cat = CAT_BY_ID[book["category"]]
    m = book["metrics"]
    badges = [f'<span class="badge">{esc(cat[1])}</span>']
    if book["pages"]:
        badges.append(f'<span class="badge">{book["pages"]} 页</span>')
    if m["verdict"] == "bad":
        badges.append('<span class="badge bad">质量待重修</span>')
    elif "OCR" in (book["extraction"] or "") or "Tesseract" in (book["extraction"] or ""):
        badges.append('<span class="badge ocr">OCR 文本</span>')

    def pager_link(b: dict | None, side: str) -> str:
        if not b:
            return f'<span class="dim">{"上一册" if side == "prev" else "下一册"}</span>'
        label = esc(trad_to_simp(b["title"]))
        return f'<a href="{rel_href(SITE / b["html_rel"], html_file)}">{"← " if side == "prev" else ""}{label}{" →" if side == "next" else ""}</a>'

    page_count = book["pages"] or len([b for b in blocks if b["kind"] == "marker"])
    doc = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>{BOOK_CSS}</style></head><body>
<div id="progress"></div><div class="overlay"></div>
<button id="toc-toggle">目录</button>
<div class="shell">
<aside class="toc">
  <button class="close-x">×</button>
  <div class="toc-head">{esc(cat[1])}<small>{esc(title)}</small></div>
  <input id="toc-search" type="text" placeholder="检索章节…">
  <ul id="toc-list">{toc_html(toc)}</ul>
</aside>
<main><div class="sheet">
  <header class="hero">
    <h1>{esc(trad_to_simp(title))}</h1>
    <div class="sub">{esc(cat[2])}</div>
    <div class="badges">{''.join(badges)}</div>
  </header>
  {quality_banner(book)}
  <div class="prose">
  {render_blocks(blocks)}
  </div>
  {related_html(book, registry, html_file, book_terms)}
  <nav class="pager">{pager_link(prev_b, 'prev')}{pager_link(next_b, 'next')}</nav>
  <footer>倪海厦文献文库 · 离线阅读版 · 共 {page_count} 页 · 文本仅作学习整理，版权归原作者与出版方</footer>
</div></main>
</div>
<button id="fab-top" title="回到顶部">↑</button>
<script>{BOOK_JS}</script>
</body></html>"""
    html_file.write_text(doc, encoding="utf-8")
    return html_file


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="只生成标题含该子串的书")
    args = ap.parse_args()

    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    books = reg["books"]
    linkage_path = SITE / "_linkage.json"
    book_terms = None
    if linkage_path.exists():
        book_terms = json.loads(linkage_path.read_text(encoding="utf-8")).get("book_terms")
    cat_order = {c[0]: i for i, c in enumerate(CATEGORIES)}
    books.sort(key=lambda b: (cat_order[b["category"]], b["title"]))
    if args.only:
        books = [b for b in books if args.only in b["title"]]

    n = 0
    for i, b in enumerate(books):
        prev_b = books[i - 1] if i > 0 else None
        next_b = books[i + 1] if i < len(books) - 1 else None
        build_book(b, reg["books"], prev_b, next_b, book_terms)
        n += 1
    print(f"已生成 {n} 册 HTML → {BOOKS}")


if __name__ == "__main__":
    main()
