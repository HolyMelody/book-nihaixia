# -*- coding: utf-8 -*-
"""把旧版 chi_sim+eng 混跑、判定 bad 的 OCR 书退回待识别队列。

- 删除旧 garbled md 与同页缓存，避免续跑时被当成已完成；
- state 状态改回 pending，由 ocr_resume.py 用技能流水线（chi_sim 单语言）重跑。
"""
import json
from pathlib import Path

ROOT = Path(r"D:\Book\nihaixia")
MD_ROOT = ROOT / "nihaixia_markdown"
STATE = MD_ROOT / "_state.json"
REG = ROOT / "文库" / "_registry.json"

reg = json.loads(REG.read_text(encoding="utf-8"))
bad_ids = {b["id"] for b in reg["books"] if b["metrics"]["verdict"] == "bad" and "OCR" in (b["extraction"] or "")}

state = json.loads(STATE.read_text(encoding="utf-8"))
requeued = []
for item in state:
    stem = Path(item["rel"]).stem
    # 用文件名匹配注册表 bad OCR 册
    if any(stem in b["title"] for b in reg["books"] if b["id"] in bad_ids):
        md = MD_ROOT / (Path(item["rel"]).with_suffix(".md").as_posix())
        if md.exists():
            md.unlink()
        for side in md.parent.glob(md.stem + ".*"):
            if side.suffix in (".jsonl",):
                side.unlink()
        item["status"] = "pending"
        item["kind"] = "ocr"
        item["avg_chars"] = 0.0
        requeued.append(item["rel"])

STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"退回重识别 {len(requeued)} 册：")
for r in requeued:
    print("  ·", r)
