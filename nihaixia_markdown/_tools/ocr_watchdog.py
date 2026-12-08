# -*- coding: utf-8 -*-
"""OCR 看守：脱离 WorkBuddy 后台 shell 生命周期，循环调 ocr_resume.py 续跑。

背景：后台 shell 挂长任务约 20 分钟会被会话回收；本脚本由 Windows 计划任务以
pythonw 无窗口方式拉起，自身不依赖会话外壳。每轮 48 分钟封顶，结束后回收进程树，
心跳落盘 `_ocr_watchdog.heartbeat.jsonl`，无待跑（含 incomplete 续跑）即退出。

bad / error_ocr 册视为保留状态，不再自动重跑（图片/稀疏扫描，见质检报告）。
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import psutil

OUT = Path(r"D:\Book\nihaixia\nihaixia_markdown")
STATE = OUT / "_state.json"
TOOLS = OUT / "_tools"
WRAP = TOOLS / "ocr_resume.py"
BUILD = TOOLS / "build_all.py"
PY = r"C:\Users\xyh\AppData\Local\Programs\Python\Python313\python.exe"
HB = OUT / "_ocr_watchdog.heartbeat.jsonl"
OUTER_LIMIT_MIN = 360  # 看门狗自身总时长上限 6 小时，到点退出便于重新托管


def hb(msg: str) -> None:
    with open(HB, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "msg": msg},
                            ensure_ascii=False) + "\n")


def kill_tree(pid: int) -> None:
    try:
        p = psutil.Process(pid)
        for c in p.children(recursive=True):
            try:
                c.kill()
            except psutil.Error:
                pass
        try:
            p.kill()
        except psutil.Error:
            pass
    except psutil.Error:
        pass


def retriable() -> list[dict]:
    s = json.loads(STATE.read_text(encoding="utf-8"))
    return [x for x in s if str(x["status"]) in ("pending", "incomplete")]


def main() -> None:
    t0 = time.time()
    hb("watchdog 启动")
    while True:
        todo = retriable()
        if not todo:
            hb("无可续跑册，watchdog 退出")
            return
        if (time.time() - t0) / 60 > OUTER_LIMIT_MIN:
            hb(f"达外层 {OUTER_LIMIT_MIN} 分钟上限，退出待重新托管；剩余 {len(todo)}")
            return
        hb(f"本轮开始：待续跑 {len(todo)} 册")
        proc = subprocess.Popen([PY, "-X", "utf8", str(WRAP),
                                 "--max-minutes", "48", "--profile", "chill"])
        try:
            proc.wait()
        except Exception as e:  # noqa: BLE001
            hb(f"wrapper 异常：{type(e).__name__}: {e}")
        kill_tree(proc.pid)
        hb(f"本轮结束：剩余 {len(retriable())} 册；开始重建站点")
        rb = subprocess.run([PY, "-X", "utf8", str(BUILD)],
                             capture_output=True, text=True, encoding="utf-8", errors="ignore")
        hb(f"站点重建退出码 {rb.returncode}")
        time.sleep(10)


if __name__ == "__main__":
    sys.exit(main())
