# -*- coding: utf-8 -*-
"""生成 OCR 质量待补清单：bad / warn / pending 分组，附汉字量、页数、分类。"""
import json
from pathlib import Path

ROOT = Path(r"D:\Book\nihaixia")
REG = ROOT / "文库" / "_registry.json"
OUT = ROOT / "文库" / "OCR质量待补清单.md"

reg = json.loads(REG.read_text(encoding="utf-8"))
books = reg["books"]
summary = reg["summary"]

CAT_NAME = {
    "renji": "人纪教程", "tianji": "天纪系列", "diji": "地纪游记",
    "classic": "原著经典", "case": "临床医案与日志", "essay": "文集与评论",
    "formula": "方剂与药方集", "reference": "中医参考书籍", "transcript": "视频实录与文稿",
}


def row(b):
    m = b["metrics"]
    return (f"| {b['title']} | {b['pages']} | {m.get('cjk', 0)} | "
            f"{m.get('lines', 0)} | {CAT_NAME.get(b['category'], b['category'])} |")


groups = [
    ("bad", "一、待重修（OCR 质量差，需更清晰版本）",
     "文字量极低或整页乱码/图片扫描，现有 OCR 结果不可读；建议更换高清扫描版或文字版后再识别。"),
    ("warn", "二、待校（可读但稀疏/残缺，建议核对原书）",
     "能提取部分文字，但篇幅残缺、条目稀少；多为单页秘方档或低对比扫描，使用前须回原书核对。"),
    ("pending", "三、暂停识别（尚未 OCR，等确认版本质量）",
     "暂未识别的扫描件，已暂停自动 OCR；确认底版清晰后再跑，避免产出低质文本。"),
]

lines = ["# OCR 质量待补清单", ""]
lines.append(f"总册 {summary['total']} · 可读 {summary['with_md']} · "
             f"待识别 {summary['pending']}；质量口径："
             f"清洁 {summary['verdicts'].get('ok', 0)} · "
             f"待校 {summary['verdicts'].get('warn', 0)} · "
             f"待重修 {summary['verdicts'].get('bad', 0)}。")
lines.append("")

for key, title, desc in groups:
    rows = [b for b in books if b["metrics"]["verdict"] == key]
    rows.sort(key=lambda x: x["metrics"].get("cjk", 0))
    lines.append(f"## {title}（{len(rows)} 册）")
    lines.append("")
    lines.append(desc)
    lines.append("")
    if rows:
        lines.append("| 书名 | 页数 | 汉字数 | 行数 | 分类 |")
        lines.append("|---|---:|---:|---:|---|")
        lines.extend(row(b) for b in rows)
    else:
        lines.append("（无）")
    lines.append("")

OUT.write_text("\n".join(lines), encoding="utf-8")
print(f"写入 {OUT}")
for key, _t, _d in groups:
    print(key, sum(1 for b in books if b["metrics"]["verdict"] == key))
