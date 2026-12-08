# -*- coding: utf-8 -*-
"""生成质检报告：质检报告.html + 质检报告.md。

按质量分级列出各册，附密度、乱码占比、来源与原书链接；供人工复核与重跑 OCR 参考。
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import SITE, REGISTRY, CATEGORIES, CAT_BY_ID, esc

QC_CSS = r"""
:root{--desk:#e4dac7;--paper:#f8f3e6;--ink:#2c2620;--ink2:#6d6152;--line:#ddd0b8;
--accent:#9c3a20;--accent-dark:#7c2d15;--gold:#b3873a;--warn:#a4551b}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);font-family:"Noto Serif SC","Songti SC","SimSun",Georgia,serif;
 line-height:1.75;background:var(--desk);background-image:radial-gradient(1000px 420px at 50% -8%,#efe7d4 0%,var(--desk) 65%)}
.wrap{max-width:1080px;margin:22px auto;padding:0 22px 70px}
.sheet{background:var(--paper);border:1px solid #d9cbae;border-radius:14px;padding:2.2rem 2.6rem 3rem;
 box-shadow:0 1px 3px rgba(70,55,30,.10),0 16px 44px rgba(70,55,30,.16)}
header{text-align:center;border-bottom:3px double var(--line);padding-bottom:1.2rem}
h1{font-size:1.9rem;letter-spacing:.18em;color:var(--accent-dark);margin:.2rem 0}
.sub{color:var(--ink2);font-size:.88rem}
h2{font-size:1.15rem;color:var(--accent-dark);border-left:5px solid var(--accent);padding-left:.8rem;margin:2.2rem 0 .9rem}
table{width:100%;border-collapse:collapse;font-size:.84rem}
th,td{padding:.5rem .7rem;border-bottom:1px solid #ece0c6;text-align:left;vertical-align:top}
th{color:var(--ink2);font-weight:600;font-size:.76rem}
td a{color:var(--accent-dark);text-decoration:none}
.num{font-variant-numeric:tabular-nums;color:var(--ink2)}
.tag{display:inline-block;font-size:.7rem;padding:.1em .55em;border:1px solid #cbb68f;border-radius:999px;color:var(--ink2)}
.tag.bad{border-color:#b04a3a;color:#8c2f1e}
.tag.warn{border-color:#c9a85a;color:#8a6d2a}
.note{font-size:.84rem;color:var(--ink2);background:#fbf4e2;border:1px dashed #d9c8a0;border-radius:8px;padding:.8rem 1rem}
.back{display:inline-block;margin-bottom:1rem;font-size:.85rem;color:var(--accent-dark);text-decoration:none}
"""


def reason(b: dict) -> str:
    m = b["metrics"]
    rs = []
    if m["density"] < 100:
        rs.append(f"汉字密度低（{m['density']} 字/页）")
    if m["latin_ratio"] >= 0.15:
        rs.append(f"整行拉丁乱码 {m['latin_ratio']:.0%}")
    if "OCR" in (b["extraction"] or ""):
        rs.append("旧版 OCR")
    return "；".join(rs) or "指标临界，建议抽查"


def row(b: dict) -> str:
    m = b["metrics"]
    title = f'<a href="{esc(b["html_rel"])}">{esc(b["title"])}</a>'
    if b["rel_pdf"]:
        title += f'　<a href="../{esc(b["rel_pdf"])}" style="font-size:.74rem">PDF</a>'
    return (f"<tr><td>{title}</td><td>{CAT_BY_ID[b['category']][1]}</td>"
            f'<td class="num">{b["pages"]}</td><td class="num">{m["density"]}</td>'
            f'<td class="num">{m["latin_ratio"]:.0%}</td><td>{reason(b)}</td></tr>')


def main() -> None:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    books = reg["books"]
    s = reg["summary"]
    bad = [b for b in books if b["metrics"]["verdict"] == "bad"]
    warn = [b for b in books if b["metrics"]["verdict"] == "warn"]
    pending = [b for b in books if not b["has_md"]]
    ok = [b for b in books if b["metrics"]["verdict"] == "ok"]

    def tbl(bs: list[dict]) -> str:
        if not bs:
            return '<p class="note">无。</p>'
        rows = "".join(row(b) for b in sorted(bs, key=lambda x: x["title"]))
        return ("<table><thead><tr><th>书名</th><th>分类</th><th>页</th><th>字/页</th>"
                "<th>乱码行</th><th>判定依据</th></tr></thead><tbody>" + rows + "</tbody></table>")

    # ── HTML ──
    h = [f'<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         "<title>质检报告 · 倪海厦文献文库</title>", f"<style>{QC_CSS}</style></head><body><div class='wrap'><div class='sheet'>",
         "<a class='back' href='index.html'>← 返回总索引</a>",
         "<header><h1>质检报告</h1>",
         f"<div class='sub'>共 {s['total']} 册 · 可读 {s['with_md']} · 待识别 {s['pending']} · "
         f"清洁 {len(ok)} · 待校 {len(warn)} · 待重修 {len(bad)}</div></header>",
         "<div class='note'>指标基于 Markdown 正文自动统计：字/页 = 汉字数 ÷ 页数；乱码行 = 拉丁字母多于汉字的行长句占比。"
         "OCR 文本可能有同音错字与断行，方剂、剂量、穴位与人名请回原书核对。图片扫描册（整页为照片/插图）文字密度天然偏低，不代表识别失败。</div>",
         f"<h2>一、待重修（{len(bad)}）</h2>", tbl(bad),
         f"<h2>二、待校（{len(warn)}）</h2>", tbl(warn),
         f"<h2>三、待识别（{len(pending)}）</h2>",
         "<p class='note'>扫描件排队 OCR 中；完成后自动生成 HTML 与目录。清单如下：</p>",
         tbl(pending),
         "</div></div></body></html>"]
    (SITE / "质检报告.html").write_text("".join(h), encoding="utf-8")

    # ── Markdown ──
    md = [f"# 质检报告", "",
          f"- 共 {s['total']} 册；可读 {s['with_md']}；待识别 {s['pending']}",
          f"- 清洁 {len(ok)}；待校 {len(warn)}；待重修 {len(bad)}", "",
          "## 一、待重修", ""]
    if bad:
        md += ["| 书名 | 分类 | 页 | 字/页 | 依据 |", "|---|---|---|---|---|"]
        for b in sorted(bad, key=lambda x: x["title"]):
            m = b["metrics"]
            md.append(f"| {b['title']} | {CAT_BY_ID[b['category']][1]} | {b['pages']} | {m['density']} | {reason(b)} |")
    md += ["", "## 二、待校", ""]
    if warn:
        md += ["| 书名 | 分类 | 页 | 字/页 | 依据 |", "|---|---|---|---|---|"]
        for b in sorted(warn, key=lambda x: x["title"]):
            m = b["metrics"]
            md.append(f"| {b['title']} | {CAT_BY_ID[b['category']][1]} | {b['pages']} | {m['density']} | {reason(b)} |")
    md += ["", "## 三、待识别", ""]
    for b in sorted(pending, key=lambda x: x["title"]):
        md.append(f"- {b['title']}（{CAT_BY_ID[b['category']][1]}，{b['pages']} 页）")
    (SITE / "质检报告.md").write_text("\n".join(md), encoding="utf-8")
    print(f"质检报告：bad {len(bad)} / warn {len(warn)} / pending {len(pending)}")


if __name__ == "__main__":
    main()
