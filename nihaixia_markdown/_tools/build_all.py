# -*- coding: utf-8 -*-
"""一键重建文库站点：注册表 → 联动数据 → 书页 → 索引 → 质检 → 断链校验。

用法：python build_all.py
（OCR 不在此流程内；续跑见 ocr_resume.py）
"""
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PY = sys.executable

STEPS = [
    "build_registry.py",
    "build_linkage.py",
    "build_books.py",
    "build_casebook.py",
    "build_index.py",
    "build_qc.py",
    "link_check.py",
]

for step in STEPS:
    print(f"\n===== {step} =====", flush=True)
    r = subprocess.run([PY, "-X", "utf8", str(TOOLS / step)], capture_output=False)
    if r.returncode != 0:
        print(f"✗ {step} 退出码 {r.returncode}", flush=True)
        sys.exit(r.returncode)
print("\n✓ 站点重建完成")
