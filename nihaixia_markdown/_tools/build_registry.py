# -*- coding: utf-8 -*-
"""扫描 state.json 与 Markdown，生成文库站点注册表 _registry.json。

用法：python build_registry.py
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import (ROOT, MD_ROOT, SITE, STATE, REGISTRY, categorize, core_key,
                      parse_front_matter, body_blocks_auto, metrics, is_excluded, normalize_title)


def slugify(s: str) -> str:
    return re.sub(r"[^0-9A-Za-z一-鿿㐀-䶿]+", "-", s).strip("-") or "sec"


def posix(p: Path, base: Path) -> str:
    return p.relative_to(base).as_posix()


def main() -> None:
    state = json.loads(STATE.read_text(encoding="utf-8"))
    books = []
    for item in state:
        rel_pdf = item["rel"]
        if is_excluded(rel_pdf):
            continue
        stem = Path(rel_pdf).stem
        md_rel = Path(rel_pdf).with_suffix(".md").as_posix()
        md_path = MD_ROOT / md_rel
        has_md = md_path.exists()
        title = stem
        ext = item.get("extraction") or ""
        status = item["status"]
        pages = int(item.get("pages") or 0)
        met = {"cjk": 0, "lines": 0, "latin_lines": 0, "latin_ratio": 0.0,
               "space_split": 0, "density": 0.0, "verdict": "pending"}
        toc_count = 0
        extraction = ext
        if has_md:
            text = md_path.read_text(encoding="utf-8", errors="ignore")
            fm, body = parse_front_matter(text)
            title = normalize_title(fm.get("title") or stem)
            extraction = fm.get("extraction") or ext
            _, toc = body_blocks_auto(body)
            toc_count = len(toc)
            ocr = "OCR" in extraction or "Tesseract" in extraction
            met = metrics(text, pages or max(1, len(body_blocks_auto(body)[0])), ocr=ocr)
        cat = categorize(rel_pdf, title)
        core = core_key(title)
        html_rel = "books/" + Path(rel_pdf).with_suffix(".html").as_posix()
        books.append({
            "id": slugify(rel_pdf),
            "title": title,
            "rel_pdf": rel_pdf.replace("\\", "/"),
            "rel_md": md_rel,
            "html_rel": html_rel,
            "pages": pages,
            "status": status,
            "extraction": extraction,
            "category": cat,
            "core": core,
            "toc_count": toc_count,
            "has_md": has_md,
            "metrics": met,
        })

    # 磁盘上有、state 里没有的 md（兜底）
    known = {b["rel_md"] for b in books}
    for md in MD_ROOT.rglob("*.md"):
        rel = posix(md, MD_ROOT)
        if rel in known or md.name == "README.md":
            continue
        rel_pdf_fb = Path(rel).with_suffix(".pdf").as_posix()
        if is_excluded(rel_pdf_fb):
            continue
        title = normalize_title(md.stem)
        text = md.read_text(encoding="utf-8", errors="ignore")
        fm, body = parse_front_matter(text)
        title = normalize_title(fm.get("title") or title)
        _, toc = body_blocks_auto(body)
        met = metrics(text, 1, ocr="OCR" in (fm.get("extraction") or ""))
        books.append({
            "id": slugify(rel), "title": title, "rel_pdf": "",
            "rel_md": rel, "html_rel": "books/" + Path(rel).with_suffix(".html").as_posix(),
            "pages": int(fm.get("pages") or 0), "status": "done_text",
            "extraction": fm.get("extraction") or "", "category": categorize(rel, title),
            "core": core_key(title), "toc_count": len(toc), "has_md": True, "metrics": met,
        })

    SITE.mkdir(parents=True, exist_ok=True)
    summary = {
        "total": len(books),
        "with_md": sum(1 for b in books if b["has_md"]),
        "pending": sum(1 for b in books if not b["has_md"]),
        "by_category": {},
        "verdicts": {},
    }
    for b in books:
        summary["by_category"][b["category"]] = summary["by_category"].get(b["category"], 0) + 1
        v = b["metrics"]["verdict"]
        summary["verdicts"][v] = summary["verdicts"].get(v, 0) + 1
    REGISTRY.write_text(json.dumps({"summary": summary, "books": books},
                                    ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"注册表 {REGISTRY}：{summary}")


if __name__ == "__main__":
    main()
