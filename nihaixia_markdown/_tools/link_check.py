# -*- coding: utf-8 -*-
"""校验文库内所有 HTML 的本地链接是否可达，输出断链清单。

用法：python link_check.py
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_lib import SITE, REGISTRY

HREF_RE = re.compile(r'(?:href|src)="([^"]+)"')


def main() -> None:
    broken = []
    checked = 0
    htmls = list(SITE.rglob("*.html"))
    for h in htmls:
        base = h.parent
        text = h.read_text(encoding="utf-8", errors="ignore")
        for m in HREF_RE.finditer(text):
            href = m.group(1)
            if href.startswith(("#", "http", "mailto:", "javascript:")):
                continue
            href = unquote(href.split("#", 1)[0])
            if not href:
                continue
            target = (base / href).resolve()
            checked += 1
            if not target.exists():
                broken.append((h.relative_to(SITE).as_posix(), href))

    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    missing_pdf = [b["title"] for b in reg["books"] if b["rel_pdf"] and not (SITE.parent / b["rel_pdf"]).exists()]

    report = {
        "html_files": len(htmls),
        "links_checked": checked,
        "broken_links": broken,
        "missing_pdf": missing_pdf,
    }
    out = SITE / "_link_check.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"校验 {len(htmls)} 个 HTML，{checked} 条链接；断链 {len(broken)} 条；缺 PDF {len(missing_pdf)} 个")
    for f, href in broken[:30]:
        print(f"  ✗ {f} → {href}")
    if missing_pdf:
        print("缺 PDF：", missing_pdf[:10])


if __name__ == "__main__":
    main()
