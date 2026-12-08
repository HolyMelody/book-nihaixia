# -*- coding: utf-8 -*-
"""修复被百分号编码损坏的文件名：老中医坐堂%2B...pdf → 老中医坐堂+...pdf。
同步更新 _state.json，并删除旧的损坏命名 HTML，交由重建流程生成。
"""
import json
import re
from pathlib import Path

ROOT = Path(r"D:\Book\nihaixia")
STATE = ROOT / "nihaixia_markdown" / "_state.json"

old_sub = "老中医坐堂%2B皮肤科病诊治绝招（房家毅）.pdf"
new_sub = "老中医坐堂+皮肤科病诊治绝招（房家毅）.pdf"

pdf_old = ROOT / "【14】倪海厦电子文档-2.74G" / "【04】倪海厦医案及推荐文档（179本）" / "【07】其他中医书籍" / old_sub
pdf_new = pdf_old.with_name(new_sub)
if pdf_old.exists():
    pdf_old.rename(pdf_new)
    print("PDF 重命名：", pdf_new.name)
elif pdf_new.exists():
    print("PDF 已是新名：", pdf_new.name)

# 删除旧损坏 HTML
for h in (ROOT / "文库" / "books").rglob("*.html"):
    if "%2B" in h.name:
        h.unlink()
        print("删除旧 HTML：", h.name)

state = json.loads(STATE.read_text(encoding="utf-8"))
for item in state:
    if old_sub in item["rel"]:
        item["rel"] = item["rel"].replace(old_sub, new_sub)
        item["src"] = str(pdf_new)
        print("state 更新：", item["rel"])
STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
